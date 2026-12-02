"""Live GDELT 2.0 Translingual fetcher & 24-hour context feature builder."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
import io
import re
from urllib.parse import urlparse
import zipfile

import numpy as np
import pandas as pd
import requests
import streamlit as st

from src.config import DOMAIN_LOOKUP_PATH, VALID_ACTORS_PATH, VALID_THEMES_PATH

GDELT_LASTUPDATE_TRANSLATION_URL = "http://data.gdeltproject.org/gdeltv2/lastupdate-translation.txt"
GDELT_BASE_URL = "http://data.gdeltproject.org/gdeltv2"

# GDELT 2.0 Events CSV column indices (no header, tab-delimited)
EV_COLS = {
    0: "GLOBALEVENTID",
    1: "SQLDATE",
    6: "Actor1Code",
    7: "Actor1Name",
    8: "Actor1CountryCode",
    12: "Actor1Type1Code",
    16: "Actor2Code",
    17: "Actor2Name",
    18: "Actor2CountryCode",
    22: "Actor2Type1Code",
    25: "IsRootEvent",
    26: "EventCode",
    29: "QuadClass",
    30: "GoldsteinScale",
    51: "ActionGeo_Type",
    53: "ActionGeo_CountryCode",
    54: "ActionGeo_ADM1Code",
    59: "DATEADDED",
    60: "SOURCEURL",
}

# GDELT 2.0 GKG CSV column indices (no header, tab-delimited)
GKG_COLS = {
    1: "gkg_date",
    4: "gkg_url",
    7: "V2Themes",
    11: "V2Persons",
    13: "V2Organizations",
    15: "V2Tone",
    23: "Amounts",
    25: "TranslationInfo",
}


def _clean_url(url: object) -> str:
    if not url or not isinstance(url, str):
        return ""
    u = url.strip().lower()
    u = re.sub(r"\?.*$", "", u)
    u = re.sub(r"^(https?://)?(www\.)?", "", u)
    return u


def _extract_domain(url: object) -> str:
    if not url or not isinstance(url, str):
        return "unknown"
    try:
        host = urlparse(url.strip()).netloc.lower()
        return re.sub(r"^www\.", "", host) or "unknown"
    except Exception:
        return "unknown"


def _extract_slug_features(clean_url: str) -> dict:
    m = re.search(r"/([^/]+)$", clean_url)
    raw_slug = m.group(1) if m else ""
    slug_stripped = re.sub(r"(?:-[0-9]{5,15}|\.(?:html|htm|php|aspx))$", "", raw_slug)
    text = re.sub(r"[-_]+", " ", slug_stripped).strip()
    clean_slug_text = text if len(text) > 0 else "none"
    return {
        "clean_slug_text": clean_slug_text,
        "slug_char_len": len(slug_stripped),
        "slug_has_number": 1 if re.search(r"[0-9]", slug_stripped) else 0,
        "slug_has_quote_cue": 1
        if re.search(
            r"(?:^|-)(?:kata|ujar|sebut|tegas|ungkap|klaim|kritik|sindiran|bantah)(?:-|$)",
            slug_stripped,
        )
        else 0,
    }


def _extract_lead_theme(v2_themes: object, valid_themes: set[str] | None = None) -> str:
    if not v2_themes or (isinstance(v2_themes, float) and np.isnan(v2_themes)):
        return "NONE"
    for item in str(v2_themes).split(";"):
        if not item.strip():
            continue
        parts = item.split(",")
        if len(parts) >= 2:
            try:
                offset = int(parts[1])
            except ValueError:
                continue
            if offset <= 600:
                theme = parts[0].strip()
                if theme:
                    if valid_themes is not None and theme not in valid_themes:
                        return "OTHER_THEME"
                    return theme
    return "NONE"


def _count_unique_entities(val: object) -> float:
    if val is None or (isinstance(val, float) and np.isnan(val)) or val == "":
        return 0.0
    tokens = []
    for item in str(val).split(";"):
        if not item:
            continue
        tok = item.rsplit(",", 1)[0].strip().upper()
        if tok and tok != "NONE":
            tokens.append(tok)
    return float(len(dict.fromkeys(tokens)))


def _download_zip_csv(url: str, col_map: dict[int, str], timeout: int = 12) -> pd.DataFrame | None:
    try:
        resp = requests.get(url, timeout=timeout)
        if resp.status_code != 200:
            return None
        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            names = zf.namelist()
            if not names:
                return None
            with zf.open(names[0]) as f:
                usecols = sorted(col_map.keys())
                df = pd.read_csv(
                    f,
                    sep="\t",
                    header=None,
                    usecols=usecols,
                    dtype=str,
                    on_bad_lines="skip",
                    encoding="utf-8",
                    encoding_errors="replace",
                )
                df = df.rename(columns=col_map)
                return df
    except Exception:
        return None


def _load_lookups() -> tuple[dict[str, tuple[int, float]], set[str] | None, set[str] | None]:
    dom_map: dict[str, tuple[int, float]] = {}
    if DOMAIN_LOOKUP_PATH.is_file():
        d = pd.read_parquet(DOMAIN_LOOKUP_PATH)
        for _, r in d.iterrows():
            dom_map[str(r["source_domain"])] = (
                int(r["domain_prev_articles"]),
                float(r["domain_hist_viral_rate"]),
            )
    valid_actors = None
    if VALID_ACTORS_PATH.is_file():
        valid_actors = set(pd.read_parquet(VALID_ACTORS_PATH)["actor"].astype(str))
    valid_themes = None
    if VALID_THEMES_PATH.is_file():
        valid_themes = set(pd.read_parquet(VALID_THEMES_PATH)["theme"].astype(str))
    return dom_map, valid_actors, valid_themes


def _get_latest_translation_urls() -> tuple[str, str, str]:
    resp = requests.get(GDELT_LASTUPDATE_TRANSLATION_URL, timeout=15)
    resp.raise_for_status()
    export_url = ""
    gkg_url = ""
    ts_str = ""
    for line in resp.text.strip().splitlines():
        parts = line.strip().split()
        if len(parts) >= 3:
            u = parts[2]
            if u.endswith(".translation.export.CSV.zip"):
                export_url = u
                m = re.search(r"/(\d{14})\.", u)
                if m:
                    ts_str = m.group(1)
            elif u.endswith(".translation.gkg.csv.zip"):
                gkg_url = u
    if not export_url or not gkg_url:
        raise RuntimeError("Gagal membaca URL file GDELT Translingual terbaru.")
    return export_url, gkg_url, ts_str


def _floor_15min(dt: datetime) -> datetime:
    minute = (dt.minute // 15) * 15
    return dt.replace(minute=minute, second=0, microsecond=0)


@st.cache_data(ttl=900, show_spinner="Mengambil daftar berita Indonesia terbaru dari GDELT 2.0...")
def fetch_latest_id_articles(lookback_batches: int = 8) -> tuple[pd.DataFrame, str]:
    """Fetch recent Indonesian political articles (ActionGeo_CountryCode='ID' & srclc:ind)."""
    latest_export, _, ts_str = _get_latest_translation_urls()
    latest_dt = datetime.strptime(ts_str, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)

    export_urls = []
    gkg_urls = []
    for i in range(lookback_batches):
        dt_i = latest_dt - timedelta(minutes=15 * i)
        stamp = dt_i.strftime("%Y%m%d%H%M%S")
        export_urls.append(f"{GDELT_BASE_URL}/{stamp}.translation.export.CSV.zip")
        gkg_urls.append(f"{GDELT_BASE_URL}/{stamp}.translation.gkg.csv.zip")

    ev_frames = []
    gkg_frames = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        ev_futs = [pool.submit(_download_zip_csv, u, EV_COLS) for u in export_urls]
        gkg_futs = [pool.submit(_download_zip_csv, u, GKG_COLS) for u in gkg_urls]
        for fut in as_completed(ev_futs):
            df_ev = fut.result()
            if df_ev is not None and not df_ev.empty:
                df_ev = df_ev[df_ev["ActionGeo_CountryCode"] == "ID"].copy()
                if not df_ev.empty:
                    ev_frames.append(df_ev)
        for fut in as_completed(gkg_futs):
            df_g = fut.result()
            if df_g is not None and not df_g.empty:
                df_g = df_g[df_g["TranslationInfo"].fillna("").str.contains("srclc:ind", na=False)].copy()
                if not df_g.empty:
                    gkg_frames.append(df_g)

    if not ev_frames or not gkg_frames:
        return pd.DataFrame(), ts_str

    ev_all = pd.concat(ev_frames, ignore_index=True)
    ev_all["clean_url"] = ev_all["SOURCEURL"].apply(_clean_url)
    ev_all = ev_all[ev_all["clean_url"] != ""].copy()
    ev_all["IsRootEvent_num"] = pd.to_numeric(ev_all["IsRootEvent"], errors="coerce").fillna(0)
    ev_all["abs_goldstein"] = pd.to_numeric(ev_all["GoldsteinScale"], errors="coerce").fillna(0.0).abs()
    ev_all["n_extracted_events"] = ev_all.groupby("clean_url")["GLOBALEVENTID"].transform("nunique")
    ev_all["has_root_event"] = ev_all.groupby("clean_url")["IsRootEvent_num"].transform("max").astype(int)

    # Deduplicate to 1 primary event per clean_url
    ev_dedup = (
        ev_all.sort_values(
            ["IsRootEvent_num", "abs_goldstein", "GLOBALEVENTID"],
            ascending=[False, False, True],
        )
        .drop_duplicates(subset=["clean_url"])
        .copy()
    )

    gkg_all = pd.concat(gkg_frames, ignore_index=True)
    gkg_all["clean_url"] = gkg_all["gkg_url"].apply(_clean_url)
    gkg_dedup = gkg_all[gkg_all["clean_url"] != ""].drop_duplicates(subset=["clean_url"]).copy()

    merged = ev_dedup.merge(gkg_dedup, on="clean_url", how="inner")
    if merged.empty:
        return pd.DataFrame(), ts_str

    merged["source_domain"] = merged["SOURCEURL"].apply(_extract_domain)
    merged["ts_utc"] = pd.to_datetime(merged["DATEADDED"], format="%Y%m%d%H%M%S", errors="coerce", utc=True)
    merged = merged[merged["ts_utc"].notna()].copy()
    merged["ts_wib_str"] = merged["ts_utc"].dt.tz_convert("Asia/Jakarta").dt.strftime("%Y-%m-%d %H:%M WIB")
    merged["slug_preview"] = merged["clean_url"].apply(lambda u: _extract_slug_features(u)["clean_slug_text"])
    merged = merged.sort_values("ts_utc", ascending=False).reset_index(drop=True)
    return merged, ts_str


@st.cache_data(ttl=900, show_spinner="Menarik konteks 24 jam sebelum berita terbit...")
def fetch_24h_context_and_build_payload(article_dict: dict) -> tuple[dict, dict]:
    """Fetch [t - 24h, t) Events and [t - 6h, t) GKG to build exact 33-feature payload."""
    dom_map, valid_actors, valid_themes = _load_lookups()

    ts_utc = pd.to_datetime(article_dict["DATEADDED"], format="%Y%m%d%H%M%S", utc=True)
    t_epoch = int(ts_utc.timestamp())
    base_dt = _floor_15min(ts_utc.to_pydatetime())

    # 96 batches = 24 hours of Events; 24 batches = 6 hours of GKG
    ev_urls = [
        f"{GDELT_BASE_URL}/{(base_dt - timedelta(minutes=15 * i)).strftime('%Y%m%d%H%M%S')}.translation.export.CSV.zip"
        for i in range(96)
    ]
    gkg_urls = [
        f"{GDELT_BASE_URL}/{(base_dt - timedelta(minutes=15 * i)).strftime('%Y%m%d%H%M%S')}.translation.gkg.csv.zip"
        for i in range(24)
    ]

    ev_frames = []
    gkg_frames = []
    with ThreadPoolExecutor(max_workers=12) as pool:
        ev_futs = [pool.submit(_download_zip_csv, u, EV_COLS) for u in ev_urls]
        gkg_futs = [pool.submit(_download_zip_csv, u, GKG_COLS) for u in gkg_urls]
        for fut in as_completed(ev_futs):
            df_ev = fut.result()
            if df_ev is not None and not df_ev.empty:
                df_ev = df_ev[df_ev["ActionGeo_CountryCode"] == "ID"].copy()
                if not df_ev.empty:
                    ev_frames.append(df_ev)
        for fut in as_completed(gkg_futs):
            df_g = fut.result()
            if df_g is not None and not df_g.empty:
                df_g = df_g[df_g["TranslationInfo"].fillna("").str.contains("srclc:ind", na=False)].copy()
                if not df_g.empty:
                    gkg_frames.append(df_g)

    # Compute momentum strictly in [t - window, t - 1s]
    eco_vol_6h = 0
    actor_burst_24h = 0
    theme_burst_6h = 0

    raw_actor1 = str(article_dict.get("Actor1Name") or "").strip().upper()
    if not raw_actor1:
        raw_actor1 = "NONE"
    if raw_actor1 == "NONE":
        capped_actor1 = "NONE"
    elif valid_actors is not None and raw_actor1 not in valid_actors:
        capped_actor1 = "RARE_ACTOR"
    else:
        capped_actor1 = raw_actor1

    capped_lead_theme = _extract_lead_theme(article_dict.get("V2Themes"), valid_themes)

    if ev_frames:
        ev_ctx = pd.concat(ev_frames, ignore_index=True)
        ev_ctx["clean_url"] = ev_ctx["SOURCEURL"].apply(_clean_url)
        ev_ctx = ev_ctx[ev_ctx["clean_url"] != ""].copy()
        ev_ctx["ts"] = pd.to_datetime(ev_ctx["DATEADDED"], format="%Y%m%d%H%M%S", errors="coerce", utc=True)
        ev_ctx = ev_ctx[ev_ctx["ts"].notna()].copy()
        ev_ctx["epoch"] = (
            (ev_ctx["ts"] - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds().astype("int64")
        )

        # Keep 1 row per unique article URL in context
        ev_ctx = ev_ctx.sort_values("epoch").drop_duplicates(subset=["clean_url"])
        ev_ctx = ev_ctx[(ev_ctx["epoch"] >= t_epoch - 86400) & (ev_ctx["epoch"] <= t_epoch - 1)].copy()
        ev_ctx["actor_norm"] = ev_ctx["Actor1Name"].fillna("").astype(str).str.strip().str.upper().replace("", "NONE")
        if valid_actors is not None:
            ev_ctx["actor_capped"] = np.where(
                ev_ctx["actor_norm"] == "NONE",
                "NONE",
                np.where(ev_ctx["actor_norm"].isin(valid_actors), ev_ctx["actor_norm"], "RARE_ACTOR"),
            )
        else:
            ev_ctx["actor_capped"] = ev_ctx["actor_norm"]

        ev_6h = ev_ctx[ev_ctx["epoch"] >= t_epoch - 21600]
        eco_vol_6h = int(len(ev_6h))
        if capped_actor1 not in ("NONE", "RARE_ACTOR"):
            actor_burst_24h = int((ev_ctx["actor_capped"] == capped_actor1).sum())

        if gkg_frames and capped_lead_theme not in ("NONE", "OTHER_THEME"):
            gkg_ctx = pd.concat(gkg_frames, ignore_index=True)
            gkg_ctx["clean_url"] = gkg_ctx["gkg_url"].apply(_clean_url)
            gkg_ctx = gkg_ctx.drop_duplicates(subset=["clean_url"])
            gkg_6h = ev_6h[["clean_url"]].merge(gkg_ctx[["clean_url", "V2Themes"]], on="clean_url", how="inner")
            gkg_6h["lead_theme"] = gkg_6h["V2Themes"].apply(lambda v: _extract_lead_theme(v, valid_themes))
            theme_burst_6h = int((gkg_6h["lead_theme"] == capped_lead_theme).sum())

    # Parse target article features (t = 0)
    clean_url = str(article_dict["clean_url"])
    slug_feats = _extract_slug_features(clean_url)
    source_domain = str(article_dict.get("source_domain") or _extract_domain(article_dict.get("SOURCEURL", "")))
    dom_prev, dom_hist_rate = dom_map.get(source_domain, (0, -1.0))

    tone_parts = str(article_dict.get("V2Tone") or "").split(",")

    def _tone_val(idx: int, default: float = 0.0) -> float:
        try:
            return float(tone_parts[idx]) if idx < len(tone_parts) and tone_parts[idx] != "" else default
        except ValueError:
            return default

    gkg_tone = _tone_val(0, 0.0)
    gkg_act_ref = _tone_val(4, 0.0)
    gkg_self_ref = _tone_val(5, 0.0)
    gkg_word_count = int(_tone_val(6, 200))

    goldstein = float(pd.to_numeric(article_dict.get("GoldsteinScale"), errors="coerce") or 0.0)
    event_code = str(article_dict.get("EventCode") or "NONE").strip() or "NONE"
    actor1_type = str(article_dict.get("Actor1Type1Code") or "NONE").strip() or "NONE"
    actor2_type = str(article_dict.get("Actor2Type1Code") or "NONE").strip() or "NONE"
    c1 = str(article_dict.get("Actor1CountryCode") or "").strip()
    c2 = str(article_dict.get("Actor2CountryCode") or "").strip()

    ts_wib = ts_utc.tz_convert("Asia/Jakarta")
    # PySpark dayofweek: 1=Sunday, 2=Monday, ..., 7=Saturday
    spark_dow = ((ts_wib.weekday() + 1) % 7) + 1

    payload = {
        "clean_slug_text": slug_feats["clean_slug_text"],
        "source_domain": source_domain,
        "primary_event_code": event_code,
        "primary_event_root": event_code[:2],
        "primary_actor1_type": actor1_type,
        "primary_actor2_type": actor2_type,
        "primary_actor1_name": capped_actor1,
        "primary_adm1_code": str(article_dict.get("ActionGeo_ADM1Code") or "UNKNOWN").strip() or "UNKNOWN",
        "primary_lead_theme": capped_lead_theme,
        "V2Themes": str(article_dict.get("V2Themes") or ""),
        "n_persons_raw": _count_unique_entities(article_dict.get("V2Persons")),
        "n_orgs_raw": _count_unique_entities(article_dict.get("V2Organizations")),
        "n_extracted_events": int(article_dict.get("n_extracted_events") or 1),
        "has_root_event": int(article_dict.get("has_root_event") or 0),
        "primary_quad_class": int(pd.to_numeric(article_dict.get("QuadClass"), errors="coerce") or 1),
        "primary_goldstein": goldstein,
        "abs_goldstein": abs(goldstein),
        "primary_geo_type": int(pd.to_numeric(article_dict.get("ActionGeo_Type"), errors="coerce") or 4),
        "is_cross_actor": int(actor1_type != "NONE" and actor2_type != "NONE" and actor1_type != actor2_type),
        "has_foreign_actor": int((c1 != "" and c1 != "IDN") or (c2 != "" and c2 != "IDN")),
        "gkg_tone": gkg_tone,
        "abs_gkg_tone": abs(gkg_tone),
        "gkg_activity_ref": gkg_act_ref,
        "gkg_self_ref": gkg_self_ref,
        "gkg_word_count": gkg_word_count,
        "has_amounts": 1 if str(article_dict.get("Amounts") or "").strip() else 0,
        "dayofweek_wib": spark_dow,
        "is_weekend": 1 if spark_dow in (1, 7) else 0,
        "eco_vol_prev_6h": eco_vol_6h,
        "actor1_burst_prev_24h": actor_burst_24h,
        "theme_burst_prev_6h": theme_burst_6h,
        "domain_prev_articles": dom_prev,
        "domain_hist_viral_rate": dom_hist_rate,
        "slug_char_len": slug_feats["slug_char_len"],
        "slug_has_number": slug_feats["slug_has_number"],
        "slug_has_quote_cue": slug_feats["slug_has_quote_cue"],
    }

    ctx_meta = {
        "n_context_24h_articles": int(len(ev_ctx)) if ev_frames else 0,
        "eco_vol_prev_6h": eco_vol_6h,
        "actor1_burst_prev_24h": actor_burst_24h,
        "theme_burst_prev_6h": theme_burst_6h,
        "domain_prev_articles": dom_prev,
        "domain_hist_viral_rate": dom_hist_rate,
    }
    return payload, ctx_meta
