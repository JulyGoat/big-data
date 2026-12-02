"""Model loading and single-article inference for CatBoost v2, ViralNetV2, and Ensemble."""

import pickle
import numpy as np
import pandas as pd
import streamlit as st
import torch
from catboost import CatBoostClassifier, Pool

from src.config import (
    BASELINE_RATE_ALL,
    CB_CAT_COLS,
    CB_FEATURE_COLS,
    CB_MODEL_PATH,
    CB_TEXT_COLS,
    ENSEMBLE_WEIGHT_CB,
    ENSEMBLE_WEIGHT_NN,
    ID_STOPWORDS,
    NN_ART_PATH,
    NN_BINARY_COLS,
    NN_LOG_SCALE_COLS,
    NN_MODEL_PATH,
    NN_STD_SCALE_COLS,
)
from src.nn_model import ViralNetV2


@st.cache_resource(show_spinner="Memuat Model CatBoost v2...")
def _load_catboost_cached() -> CatBoostClassifier:
    model = CatBoostClassifier()
    model.load_model(str(CB_MODEL_PATH))
    return model


def load_catboost_model() -> CatBoostClassifier | None:
    """Load trained CatBoost v2 classifier if the file exists (never caches None)."""
    if not CB_MODEL_PATH.is_file():
        return None
    return _load_catboost_cached()


@st.cache_resource(show_spinner="Memuat Model Multi-Modal MLP (PyTorch)...")
def _load_nn_bundle_cached() -> tuple[ViralNetV2, dict, torch.device]:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    with open(NN_ART_PATH, "rb") as f:
        artifacts = pickle.load(f)

    seq_vocabs = artifacts["seq_vocabs"]
    cat_vocabs = artifacts["cat_vocabs"]
    cat_cols = artifacts["cat_cols"]

    model = ViralNetV2(
        seq_vocab_sizes={k: len(v) for k, v in seq_vocabs.items()},
        cat_vocab_sizes=[len(cat_vocabs[c]) for c in cat_cols],
        num_features=len(artifacts["num_cols"]),
        n_cont=len(NN_LOG_SCALE_COLS) + len(NN_STD_SCALE_COLS),
    ).to(device)
    state_dict = torch.load(NN_MODEL_PATH, map_location=device, weights_only=True)
    model.load_state_dict(state_dict)
    model.eval()
    return model, artifacts, device


def load_nn_bundle() -> tuple[ViralNetV2, dict, torch.device] | None:
    """Load ViralNetV2 weights and preprocessing artifacts if both files exist."""
    if not NN_MODEL_PATH.is_file() or not NN_ART_PATH.is_file():
        return None
    return _load_nn_bundle_cached()


def _tokenize_themes_single(v2_themes: str) -> list[str]:
    if not v2_themes:
        return []
    clean = []
    for item in str(v2_themes).split(";"):
        if not item.strip():
            continue
        tok = item.rsplit(",", 1)[0].strip().upper()
        if tok and tok != "NONE":
            clean.append(tok)
    return list(dict.fromkeys(clean))


def _tokenize_slug_single(slug_text: str) -> list[str]:
    if not slug_text or str(slug_text).strip().lower() == "none":
        return []
    return [
        w
        for w in str(slug_text).lower().split()
        if len(w) >= 3 and not w.isdigit() and w not in ID_STOPWORDS
    ]


def _encode_idf_sequence(
    tokens: list[str], vocab: dict, idf_lookup: dict, max_len: int
) -> tuple[torch.Tensor, torch.Tensor]:
    mat_ids = np.zeros((1, max_len), dtype=np.int64)
    mat_wts = np.zeros((1, max_len), dtype=np.float32)
    truncated = tokens[:max_len]
    if truncated:
        unk_id = vocab["<UNK>"]
        raw_w = np.zeros(len(truncated), dtype=np.float32)
        for j, t in enumerate(truncated):
            tid = vocab.get(t, unk_id)
            mat_ids[0, j] = tid
            raw_w[j] = idf_lookup[tid]
        w_sum = raw_w.sum()
        if w_sum > 0:
            mat_wts[0, : len(truncated)] = raw_w / w_sum
    return torch.from_numpy(mat_ids), torch.from_numpy(mat_wts)


def predict_single_article(payload: dict) -> dict:
    """Run CatBoost v2, ViralNetV2, Ensemble Blend, and local SHAP for one article."""
    cb_model = load_catboost_model()
    nn_bundle = load_nn_bundle()

    row_df = pd.DataFrame([payload])
    for col in CB_CAT_COLS:
        row_df[col] = row_df[col].fillna("NONE").astype(str)
    row_df["clean_slug_text"] = row_df["clean_slug_text"].fillna("none").astype(str)

    prob_cb = None
    shap_df = None
    if cb_model is not None:
        pool = Pool(
            row_df[CB_FEATURE_COLS],
            cat_features=CB_CAT_COLS,
            text_features=CB_TEXT_COLS,
        )
        prob_cb = float(cb_model.predict_proba(pool)[0, 1])
        shap_vals = cb_model.get_feature_importance(pool, type="ShapValues")[0, :-1]
        shap_df = (
            pd.DataFrame({"feature": CB_FEATURE_COLS, "shap_value": shap_vals})
            .assign(abs_shap=lambda d: d["shap_value"].abs())
            .sort_values("abs_shap", ascending=False)
        )

    prob_nn = None
    if nn_bundle is not None:
        nn_model, artifacts, device = nn_bundle
        themes_toks = _tokenize_themes_single(payload.get("V2Themes", payload.get("primary_lead_theme", "")))
        slug_toks = _tokenize_slug_single(payload.get("clean_slug_text", ""))

        th_ids, th_wts = _encode_idf_sequence(
            themes_toks,
            artifacts["seq_vocabs"]["themes"],
            artifacts["seq_idfs"]["themes"],
            max_len=45,
        )
        sl_ids, sl_wts = _encode_idf_sequence(
            slug_toks,
            artifacts["seq_vocabs"]["slug"],
            artifacts["seq_idfs"]["slug"],
            max_len=18,
        )

        cat_cols = artifacts["cat_cols"]
        cat_vocabs = artifacts["cat_vocabs"]
        cat_arr = np.array(
            [
                [
                    cat_vocabs[c].get(str(payload.get(c, "NONE")).strip(), 0)
                    for c in cat_cols
                ]
            ],
            dtype=np.int64,
        )

        raw_hist = float(payload.get("domain_hist_viral_rate", -1.0))
        is_new_dom = 1.0 if raw_hist < 0 else 0.0
        hist_clean = 0.0 if raw_hist < 0 else raw_hist
        actor_burst = max(0.0, float(payload.get("actor1_burst_prev_24h", 0.0)))
        theme_burst = max(0.0, float(payload.get("theme_burst_prev_6h", 0.0)))
        eco_vol = max(0.0, float(payload.get("eco_vol_prev_6h", 0.0)))

        enriched = dict(payload)
        enriched.update(
            {
                "is_new_domain": is_new_dom,
                "domain_hist_viral_rate_clean": hist_clean,
                "domain_power_x_actor": hist_clean * np.log1p(actor_burst),
                "domain_power_x_theme": hist_clean * np.log1p(theme_burst),
                "actor_dominance_ratio": actor_burst / (eco_vol + 1.0),
                "n_persons_raw": float(payload.get("n_persons_raw", 0.0)),
                "n_orgs_raw": float(payload.get("n_orgs_raw", 1.0)),
            }
        )

        x_log = np.log1p(
            np.clip(
                np.array([[float(enriched.get(c, 0.0)) for c in NN_LOG_SCALE_COLS]], dtype=np.float32),
                0.0,
                None,
            )
        )
        x_std = np.array([[float(enriched.get(c, 0.0)) for c in NN_STD_SCALE_COLS]], dtype=np.float32)
        x_bin = np.array([[float(enriched.get(c, 0.0)) for c in NN_BINARY_COLS]], dtype=np.float32)

        x_cont = np.nan_to_num(np.hstack([x_log, x_std]), nan=0.0, posinf=0.0, neginf=0.0)
        x_cont_scaled = artifacts["scaler"].transform(x_cont).astype(np.float32)
        x_num = torch.from_numpy(np.hstack([x_cont_scaled, x_bin]).astype(np.float32))

        with torch.no_grad():
            logit = nn_model(
                th_ids.to(device),
                th_wts.to(device),
                sl_ids.to(device),
                sl_wts.to(device),
                torch.from_numpy(cat_arr).to(device),
                x_num.to(device),
            )
            prob_nn = float(torch.sigmoid(logit).item())

    if prob_cb is not None and prob_nn is not None:
        prob_blend = ENSEMBLE_WEIGHT_CB * prob_cb + ENSEMBLE_WEIGHT_NN * prob_nn
    elif prob_cb is not None:
        prob_blend = prob_cb
    elif prob_nn is not None:
        prob_blend = prob_nn
    else:
        prob_blend = None

    risk_multiplier = (prob_blend / BASELINE_RATE_ALL) if prob_blend is not None else None

    return {
        "prob_cb": prob_cb,
        "prob_nn": prob_nn,
        "prob_blend": prob_blend,
        "risk_multiplier": risk_multiplier,
        "shap_df": shap_df,
    }
