"""Cached Parquet data loaders with optional Kaggle auto-download and RAM-efficient filtering."""

import os
from pathlib import Path
import pandas as pd
import streamlit as st

from src.config import (
    DM_NETWORK_PATH,
    DM_TRENDS_PATH,
    GOLD_V2_PATH,
    SILVER_PATH,
    TEST_PREDS_PATH,
)

DEFAULT_KAGGLE_SLUG = "julyandre/gdelt-virality-data"  # Dapat di-override lewat Streamlit Secrets (KAGGLE_DATASET_SLUG)


def _get_secret_or_env(key: str, default: str = "") -> str:
    val = os.environ.get(key, "")
    if val:
        return val
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return default


@st.cache_resource(show_spinner="Mengunduh dataset dari Kaggle (hanya saat pertama kali jalan)...")
def _download_kaggle_dataset(slug: str) -> Path | None:
    if not slug:
        return None
    for cred_key in ("KAGGLE_USERNAME", "KAGGLE_KEY"):
        cred_val = _get_secret_or_env(cred_key)
        if cred_val:
            os.environ[cred_key] = cred_val
    import kagglehub  # lazy import so local runs don't require kagglehub if data/ is complete

    return Path(kagglehub.dataset_download(slug))


def ensure_kaggle_data() -> Path | None:
    """Download dataset from Kaggle if any main Parquet file is missing locally."""
    local_ready = all(
        p.exists() for p in (DM_TRENDS_PATH, DM_NETWORK_PATH, TEST_PREDS_PATH, GOLD_V2_PATH)
    )
    if local_ready:
        return None
    slug = _get_secret_or_env("KAGGLE_DATASET_SLUG", DEFAULT_KAGGLE_SLUG).strip()
    if not slug:
        return None
    return _download_kaggle_dataset(slug)


def resolve_data_path(local_path: Path) -> Path:
    """Return local_path if present, otherwise search inside the downloaded Kaggle dataset directory."""
    if local_path.exists():
        return local_path
    kaggle_dir = ensure_kaggle_data()
    if kaggle_dir is None:
        return local_path
    candidate = kaggle_dir / local_path.name
    if candidate.exists():
        return candidate
    matches = list(kaggle_dir.rglob(local_path.name))
    return matches[0] if matches else local_path


@st.cache_data(show_spinner="Memuat Data Mart Tren Bulanan...")
def _load_monthly_trends_cached(path_str: str) -> pd.DataFrame:
    df = pd.read_parquet(path_str)
    df["year_month"] = pd.to_datetime(
        df["year"].astype(str) + "-" + df["month"].astype(str).str.zfill(2) + "-01"
    )
    return df


def load_monthly_trends() -> pd.DataFrame | None:
    """Load datamart_monthly_trends.parquet if available (never caches None)."""
    path = resolve_data_path(DM_TRENDS_PATH)
    if not path.exists():
        return None
    return _load_monthly_trends_cached(str(path))


@st.cache_data(show_spinner="Memuat Data Mart Jejaring Media...")
def _load_media_network_cached(path_str: str) -> pd.DataFrame:
    return pd.read_parquet(path_str)


def load_media_network() -> pd.DataFrame | None:
    """Load datamart_media_network.parquet if available (never caches None)."""
    path = resolve_data_path(DM_NETWORK_PATH)
    if not path.exists():
        return None
    return _load_media_network_cached(str(path))


@st.cache_data(show_spinner="Memuat Hasil Prediksi Test Set 2026...")
def _load_test_predictions_cached(path_str: str) -> pd.DataFrame:
    return pd.read_parquet(path_str)


def load_test_predictions() -> pd.DataFrame | None:
    """Load precomputed 2026 test predictions if available (never caches None)."""
    path = resolve_data_path(TEST_PREDS_PATH)
    if not path.is_file():
        return None
    return _load_test_predictions_cached(str(path))


def _count_unique_entities(val: object) -> float:
    if val is None or (isinstance(val, float) and pd.isna(val)) or val == "":
        return 0.0
    tokens = []
    for item in str(val).split(";"):
        if not item:
            continue
        tok = item.rsplit(",", 1)[0].strip().upper()
        if tok and tok != "NONE":
            tokens.append(tok)
    return float(len(dict.fromkeys(tokens)))


@st.cache_data(show_spinner="Memuat Sampel Artikel Test 2026...")
def _load_test_sample_cached(gold_path_str: str, silver_path_str: str | None, limit: int = 400) -> pd.DataFrame:
    # Filter di level PyArrow agar hanya memuat split 'test' (hemat RAM di cloud)
    test_df = pd.read_parquet(gold_path_str, filters=[("split", "=", "test")])
    viral = test_df[test_df["is_viral"] == 1].head(limit // 2)
    non_viral = test_df[test_df["is_viral"] == 0].head(limit - len(viral))
    sample = pd.concat([viral, non_viral], ignore_index=True)

    if silver_path_str:
        urls = sample["clean_url"].dropna().unique().tolist()
        silver_df = pd.read_parquet(
            silver_path_str,
            columns=["clean_url", "V2Themes", "V2Persons", "V2Organizations"],
            filters=[("clean_url", "in", urls)],
        ).drop_duplicates(subset=["clean_url"])
        sample = sample.merge(silver_df, on="clean_url", how="left")
        sample["n_persons_raw"] = sample["V2Persons"].apply(_count_unique_entities)
        sample["n_orgs_raw"] = sample["V2Organizations"].apply(_count_unique_entities)
    return sample


def load_test_sample(limit: int = 400) -> pd.DataFrame | None:
    """Load a stratified sample of 2026 test rows from gold_ml_features_v2.parquet."""
    gold_path = resolve_data_path(GOLD_V2_PATH)
    if not gold_path.is_file():
        return None
    silver_path = resolve_data_path(SILVER_PATH)
    silver_str = str(silver_path) if silver_path.exists() else None
    return _load_test_sample_cached(str(gold_path), silver_str, limit=limit)


@st.cache_data(show_spinner="Memuat daftar kategori unik...")
def _load_category_options_cached(gold_path_str: str, cols: tuple[str, ...]) -> dict[str, list[str]]:
    df = pd.read_parquet(gold_path_str, columns=list(cols), filters=[("split", "=", "test")])
    out = {}
    for col in cols:
        top_vals = df[col].astype(str).value_counts().head(100).index.tolist()
        out[col] = top_vals
    return out


def load_category_options() -> dict[str, list[str]]:
    """Return top/unique category values from gold_ml_features_v2.parquet for UI dropdowns."""
    defaults = {
        "source_domain": ["kompas.com", "detik.com", "antaranews.com", "cnnindonesia.com", "tempo.co", "republika.co.id", "tribunnews.com"],
        "primary_event_code": ["010", "020", "040", "042", "043", "051", "112", "173"],
        "primary_actor1_type": ["GOV", "NONE", "COP", "CVL", "BUS", "JUD", "EDU", "MED"],
        "primary_actor2_type": ["NONE", "GOV", "CVL", "COP", "BUS", "JUD"],
        "primary_actor1_name": ["INDONESIA", "JOKO WIDODO", "PRABOWO SUBIANTO", "NONE", "RARE_ACTOR"],
        "primary_adm1_code": ["ID", "ID04", "ID07", "ID10", "ID30", "UNKNOWN"],
        "primary_lead_theme": ["ELECTION", "LEGISLATION", "CORRUPTION", "PROTEST", "TAXATION", "NONE", "OTHER_THEME"],
    }
    gold_path = resolve_data_path(GOLD_V2_PATH)
    if not gold_path.is_file():
        return defaults
    out = _load_category_options_cached(str(gold_path), tuple(defaults.keys()))
    return {k: (v if v else defaults[k]) for k, v in out.items()}
