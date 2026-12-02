"""Halaman 7: Live Radar GDELT 2.0 — Ambil 1 Berita Terbaru & Konteks 24 Jam Sebelumnya."""

import plotly.express as px
import streamlit as st

from src.config import BASELINE_RATE_ALL, CB_MODEL_PATH, NN_ART_PATH, NN_MODEL_PATH
from src.gdelt_live import fetch_24h_context_and_build_payload, fetch_latest_id_articles
from src.glossary import format_adm1, get_feature_label
from src.inference import predict_single_article

st.set_page_config(page_title="Live Radar GDELT 2.0", page_icon="🛰️", layout="wide")
st.title("🛰️ Live Radar Berita Politik Terbaru (GDELT 2.0)")
st.caption(
    "Ambil berita politik Indonesia terbaru langsung dari feed 15-menitan GDELT 2.0, lalu tarik seluruh berita 24 jam sebelumnya "
    "untuk menghitung momentum nyata sebelum diprediksi oleh AI."
)

if not CB_MODEL_PATH.is_file() and not (NN_MODEL_PATH.is_file() and NN_ART_PATH.is_file()):
    st.error("File model AI belum ditemukan di folder `data/`.")
    st.stop()

with st.sidebar:
    st.header("Pengaturan Live Radar")
    lookback_batches = st.slider(
        "Rentang Daftar Berita Terbaru (Jam)",
        min_value=1,
        max_value=6,
        value=2,
        help="Berapa jam ke belakang daftar berita terbaru diambil untuk Anda pilih (1 jam = 4 batch GDELT).",
    )
    alert_threshold = st.slider("Batas Skor Peringatan Dini (%)", 1, 50, 15, 1) / 100.0
    if st.button("🔄 Muat Ulang Feed GDELT"):
        fetch_latest_id_articles.clear()

try:
    latest_df, latest_ts = fetch_latest_id_articles(lookback_batches=lookback_batches * 4)
except Exception as e:
    st.error(f"Gagal menghubungi server GDELT 2.0: {e}")
    st.stop()

if latest_df.empty:
    st.warning(
        f"Belum ada berita politik Indonesia (`ID` & `srclc:ind`) pada {lookback_batches} jam terakhir (batch GDELT: `{latest_ts}` UTC). "
        "Coba perbesar rentang jam di panel sebelah kiri."
    )
    st.stop()

st.success(f"Ditemukan **{len(latest_df)} berita Indonesia terbaru** dari feed GDELT (update terakhir: `{latest_ts}` UTC).")

chosen_idx = st.selectbox(
    "Pilih 1 Berita untuk Diprediksi:",
    options=latest_df.index,
    format_func=lambda i: (
        f"[{latest_df.loc[i, 'ts_wib_str']}] {latest_df.loc[i, 'source_domain']} — "
        f"{latest_df.loc[i, 'slug_preview'][:75]}"
    ),
)

selected_row = latest_df.loc[chosen_idx]
st.info(
    f"**Media:** `{selected_row['source_domain']}` | "
    f"**Waktu Terbit:** `{selected_row['ts_wib_str']}` | "
    f"**Wilayah:** `{format_adm1(selected_row.get('ActionGeo_ADM1Code', 'UNKNOWN'))}`  \n"
    f"**URL:** `{selected_row['SOURCEURL']}`"
)

if st.button("🚀 Tarik Konteks 24 Jam Sebelumnya & Prediksi", type="primary"):
    payload, ctx_meta = fetch_24h_context_and_build_payload(selected_row.to_dict())
    res = predict_single_article(payload)

    st.subheader("📊 Konteks Ekosistem 24 Jam Sebelum Berita Terbit")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Berita RI (24 Jam Sebelumnya)", f"{ctx_meta['n_context_24h_articles']:,}")
    c2.metric("Kepadatan 6 Jam (`eco_vol_prev_6h`)", f"{ctx_meta['eco_vol_prev_6h']:,}")
    c3.metric("Berita Tokoh Sama (24 Jam)", f"{ctx_meta['actor1_burst_prev_24h']:,}")
    c4.metric("Berita Tema Sama (6 Jam)", f"{ctx_meta['theme_burst_prev_6h']:,}")

    p_cb = res["prob_cb"]
    p_nn = res["prob_nn"]
    p_blend = res["prob_blend"]
    mult = res["risk_multiplier"]

    st.subheader("🎯 Hasil Prediksi Peluang Viral")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("AI 1: CatBoost v2", f"{p_cb*100:.2f}%" if p_cb is not None else "N/A")
    m2.metric(
        "AI 2: Model Multi-Modal MLP",
        f"{p_nn*100:.2f}%" if p_nn is not None else "N/A",
        help="Menggunakan IDF-weighted bag-of-embedding untuk judul/tema berkardinalitas tinggi, entity embedding untuk aktor, dan linear projection untuk numerik (yang di-scaling), lalu ketiganya diproses oleh MLP.",
    )
    m3.metric("Prediksi Gabungan (50-50)", f"{p_blend*100:.2f}%" if p_blend is not None else "N/A")
    m4.metric("Kelipatan vs. Berita Biasa", f"{mult:.1f}x" if mult is not None else "N/A")

    if p_blend is not None:
        if p_blend >= alert_threshold:
            st.error(
                f"🚨 **PERINGATAN DINI AKTIF** — Peluang viral (**{p_blend*100:.2f}%**) melewati batas **{alert_threshold*100:.0f}%**!"
            )
        else:
            st.success(
                f"✅ **BERITA NORMAL** — Peluang viral (**{p_blend*100:.2f}%**) di bawah batas **{alert_threshold*100:.0f}%**."
            )

    if res["shap_df"] is not None:
        st.subheader("🔍 12 Faktor Pendorong Terbesar (SHAP — CatBoost v2)")
        top_shap = res["shap_df"].head(12).iloc[::-1].copy()
        top_shap["Nama Faktor"] = top_shap["feature"].apply(get_feature_label)
        top_shap["Pengaruh"] = top_shap["shap_value"].apply(
            lambda x: "Mendorong Viral (+)" if x > 0 else "Menahan Viral (-)"
        )
        fig_shap = px.bar(
            top_shap,
            x="shap_value",
            y="Nama Faktor",
            color="Pengaruh",
            orientation="h",
            color_discrete_map={"Mendorong Viral (+)": "#d62728", "Menahan Viral (-)": "#1f77b4"},
            labels={"shap_value": "Besar Pengaruh (SHAP)", "Nama Faktor": ""},
            height=450,
        )
        st.plotly_chart(fig_shap, use_container_width=True)
