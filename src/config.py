"""Centralized configuration, paths, and feature definitions."""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("GDELT_DATA_DIR", PROJECT_ROOT / "data"))
NN_DIR = DATA_DIR / "neural_network"

# Data Marts & Datasets
GOLD_V2_PATH = DATA_DIR / "gold_ml_features_v2.parquet"
SILVER_PATH = DATA_DIR / "silver_articles_2019_2026.parquet"
DM_TRENDS_PATH = DATA_DIR / "datamart_monthly_trends.parquet"
DM_NETWORK_PATH = DATA_DIR / "datamart_media_network.parquet"
TEST_PREDS_PATH = DATA_DIR / "test_predictions_2026.parquet"
DOMAIN_LOOKUP_PATH = DATA_DIR / "domain_lookup.parquet"
VALID_ACTORS_PATH = DATA_DIR / "valid_actors.parquet"
VALID_THEMES_PATH = DATA_DIR / "valid_themes.parquet"

# Trained Model Artifacts
CB_MODEL_PATH = DATA_DIR / "catboost_viral_substantive_v2.cbm"
NN_MODEL_PATH = NN_DIR / "best_nn_multientity_v2.pt"
NN_ART_PATH = NN_DIR / "nn_vocab_scaler_v2.pkl"
NN_TENSOR_PATH = NN_DIR / "nn_preprocessed_v2.pt"

# Baseline Rates & Constants
BASELINE_RATE_ALL = 0.0086
BASELINE_RATE_TEST_2026 = 0.00707
VIRAL_DOMAIN_THRESHOLD = 8
ENSEMBLE_WEIGHT_CB = 0.5
ENSEMBLE_WEIGHT_NN = 0.5

# CatBoost v2 Feature Schema (33 Features)
META_COLS = [
    "clean_url",
    "ts_wib",
    "year",
    "split",
    "id_domains_24h",
    "is_viral",
]
CB_TEXT_COLS = ["clean_slug_text"]
CB_CAT_COLS = [
    "source_domain",
    "primary_event_code",
    "primary_event_root",
    "primary_actor1_type",
    "primary_actor2_type",
    "primary_actor1_name",
    "primary_adm1_code",
    "primary_lead_theme",
]
CB_NUM_COLS = [
    "n_extracted_events",
    "has_root_event",
    "primary_quad_class",
    "primary_goldstein",
    "abs_goldstein",
    "primary_geo_type",
    "is_cross_actor",
    "has_foreign_actor",
    "gkg_tone",
    "abs_gkg_tone",
    "gkg_activity_ref",
    "gkg_self_ref",
    "gkg_word_count",
    "has_amounts",
    "dayofweek_wib",
    "is_weekend",
    "eco_vol_prev_6h",
    "actor1_burst_prev_24h",
    "theme_burst_prev_6h",
    "domain_prev_articles",
    "domain_hist_viral_rate",
    "slug_char_len",
    "slug_has_number",
    "slug_has_quote_cue",
]
CB_FEATURE_COLS = CB_TEXT_COLS + CB_CAT_COLS + CB_NUM_COLS

# ViralNetV2 Preprocessing Constants (matching Cell 30 of MonyongBerak77.ipynb)
ID_STOPWORDS = {
    "yang", "dan", "di", "ke", "dari", "untuk", "pada", "dengan", "ini", "itu",
    "juga", "jika", "soal", "usai", "tak", "tidak", "akan", "ada", "bisa", "jadi",
    "dalam", "oleh", "saat", "atas", "bagi", "agar", "para", "telah", "sudah",
    "masih", "belum", "lebih", "hanya", "demi", "hingga", "sampai", "secara",
    "terkait", "sebagai", "atau", "karena", "namun", "tapi", "bahwa", "pun", "nya",
    "none", "read", "berita", "news", "artikel",
}

NN_LOG_SCALE_COLS = [
    "n_extracted_events",
    "gkg_self_ref",
    "gkg_word_count",
    "actor1_burst_prev_24h",
    "theme_burst_prev_6h",
    "domain_prev_articles",
    "n_persons_raw",
    "n_orgs_raw",
    "actor_dominance_ratio",
]

NN_STD_SCALE_COLS = [
    "primary_goldstein",
    "abs_goldstein",
    "gkg_tone",
    "abs_gkg_tone",
    "gkg_activity_ref",
    "eco_vol_prev_6h",
    "slug_char_len",
    "domain_hist_viral_rate_clean",
    "domain_power_x_actor",
    "domain_power_x_theme",
]

NN_BINARY_COLS = [
    "has_root_event",
    "is_cross_actor",
    "has_foreign_actor",
    "has_amounts",
    "is_weekend",
    "slug_has_number",
    "slug_has_quote_cue",
    "is_new_domain",
]


def get_artifact_status(resolver=None) -> dict[str, dict]:
    """Return existence and size status for all expected local or Kaggle-cached artifacts."""
    items = {
        "Gold ML v2 Dataset": (GOLD_V2_PATH, True),
        "Monthly Trends Data Mart": (DM_TRENDS_PATH, False),
        "Media Network Data Mart": (DM_NETWORK_PATH, False),
        "Precomputed Test 2026 Preds": (TEST_PREDS_PATH, True),
        "CatBoost v2 Model": (CB_MODEL_PATH, True),
        "Model Multi-Modal MLP Weights (.pt)": (NN_MODEL_PATH, True),
        "Model Multi-Modal MLP Vocab & Scaler (.pkl)": (NN_ART_PATH, True),
    }
    status = {}
    for label, (path, must_be_file) in items.items():
        resolved = resolver(path) if resolver is not None else path
        exists = resolved.is_file() if must_be_file else resolved.exists()
        if resolved.is_file():
            size_bytes = resolved.stat().st_size
        elif resolved.is_dir():
            size_bytes = sum(f.stat().st_size for f in resolved.rglob("*") if f.is_file())
        else:
            size_bytes = 0
        size_mb = round(size_bytes / (1024 * 1024), 2)
        status[label] = {
            "path": str(resolved),
            "exists": exists,
            "size_mb": size_mb,
        }
    return status
