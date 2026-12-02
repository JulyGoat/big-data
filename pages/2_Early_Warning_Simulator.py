"""Halaman 2: Simulasi Prediksi Berita Viral (Real-Time) & Penjelasan Faktor Pendorong."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import BASELINE_RATE_ALL, CB_MODEL_PATH, NN_ART_PATH, NN_MODEL_PATH
from src.data_loader import load_category_options, load_test_sample
from src.glossary import (
    ACTOR_TYPE_LABELS,
    FEATURE_GLOSSARY,
    GEO_TYPE_LABELS,
    QUAD_CLASS_LABELS,
    format_actor_type,
    format_adm1,
    get_feature_help,
    get_feature_label,
)
from src.inference import predict_single_article

st.set_page_config(page_title="Simulasi Prediksi Viral", page_icon="⚡", layout="wide")
st.title("⚡ Simulasi Prediksi Berita Viral (Sesaat Setelah Terbit)")
st.caption(
    "Uji seberapa besar peluang sebuah berita politik akan diliput oleh >= 8 media dalam 24 jam ke depan. "
    "Arahkan kursor ke ikon (?) di setiap kolom input untuk melihat arti dan kegunaannya."
)

if not CB_MODEL_PATH.is_file() and not (NN_MODEL_PATH.is_file() and NN_ART_PATH.is_file()):
    st.error("File model AI belum ditemukan di folder `data/`.")
    st.info(
        "Pastikan file `catboost_viral_substantive_v2.cbm` serta "
        "`neural_network/best_nn_multientity_v2.pt` dan `nn_vocab_scaler_v2.pkl` sudah tersedia di `data/`."
    )
    st.stop()

cat_opts = load_category_options()
sample_df = load_test_sample(limit=400)

with st.sidebar:
    st.header("Pengaturan Batas Peringatan")
    alert_threshold = (
        st.slider(
            "Batas Skor Peringatan Dini (%)",
            1,
            50,
            15,
            1,
            help="Jika skor prediksi melebihi angka ini, sistem akan menyalakan status Peringatan Dini.",
        )
        / 100.0
    )
    st.info(
        f"Rata-rata berita politik biasa yang menjadi viral hanya **{BASELINE_RATE_ALL*100:.2f}%** (kurang dari 1 dari 100 berita). "
        f"Batas **{alert_threshold*100:.0f}%** berarti berita tersebut berpeluang **{alert_threshold/BASELINE_RATE_ALL:.1f} kali lebih tinggi** dari rata-rata normal."
    )

mode = st.radio(
    "Pilih Cara Pengujian:",
    ["Pilih Berita Nyata dari Data Uji 2026", "Buat Skenario Berita Sendiri (Simulasi Bebas)"],
    horizontal=True,
)

payload = {}

if mode == "Pilih Berita Nyata dari Data Uji 2026":
    if sample_df is None or sample_df.empty:
        st.warning("File `data/gold_ml_features_v2.parquet` tidak ditemukan. Beralih ke mode Simulasi Bebas.")
        mode = "Buat Skenario Berita Sendiri (Simulasi Bebas)"
    else:
        filter_lbl = st.selectbox(
            "Saring Berdasarkan Kejadian Nyata",
            ["Semua Sampel", "Hanya yang Benar-Benar Viral (>= 8 media)", "Hanya yang Tidak Viral (< 8 media)"],
        )
        sub_sample = sample_df
        if filter_lbl.startswith("Hanya yang Benar"):
            sub_sample = sample_df[sample_df["is_viral"] == 1]
        elif filter_lbl.startswith("Hanya yang Tidak"):
            sub_sample = sample_df[sample_df["is_viral"] == 0]

        sub_sample = sub_sample.reset_index(drop=True)
        chosen_idx = st.selectbox(
            "Pilih Artikel Berita Tahun 2026:",
            options=sub_sample.index,
            format_func=lambda i: (
                f"[{'VIRAL NYATA' if sub_sample.loc[i, 'is_viral']==1 else 'BIASA'} | "
                f"Diliput {sub_sample.loc[i, 'id_domains_24h']} media] "
                f"{sub_sample.loc[i, 'source_domain']} — {sub_sample.loc[i, 'clean_slug_text'][:65]}"
            ),
        )
        row = sub_sample.loc[chosen_idx]
        payload = row.to_dict()
        if not payload.get("V2Themes"):
            payload["V2Themes"] = str(row.get("primary_lead_theme", ""))

        status_nyata = "VIRAL (>= 8 media)" if row["is_viral"] == 1 else "TIDAK VIRAL (< 8 media)"
        st.info(
            f"**Tautan Berita:** `{row['clean_url']}`  \n"
            f"**Kenyataan di Lapangan:** Diliput oleh **{row['id_domains_24h']} media berbeda** dalam 24 jam → **{status_nyata}**"
        )

if mode == "Buat Skenario Berita Sendiri (Simulasi Bebas)":
    with st.form("custom_article_form"):
        st.markdown("**1. Isi Berita, Media & Aktor**")
        c1, c2 = st.columns(2)
        with c1:
            slug_text = st.text_input(
                "Judul / Kata Kunci Berita",
                value="prabowo minta evaluasi kebijakan subsidi energi nasional",
                help=get_feature_help("clean_slug_text"),
            )
            source_domain = st.selectbox(
                "Media Penerbit Pertama",
                cat_opts["source_domain"],
                help=get_feature_help("source_domain"),
            )
            actor1_name = st.selectbox(
                "Tokoh / Lembaga Utama",
                cat_opts["primary_actor1_name"],
                help=get_feature_help("primary_actor1_name"),
            )
            lead_theme = st.selectbox(
                "Tema Utama Berita",
                cat_opts["primary_lead_theme"],
                help=get_feature_help("primary_lead_theme"),
            )
            v2_themes = st.text_input(
                "Daftar Tema Tambahan (V2Themes, pisahkan dengan `;`)",
                value=f"{lead_theme},100;TAXATION,250;EPU_POLICY_BUDGET,400",
                help=get_feature_help("V2Themes"),
            )
        with c2:
            actor1_type = st.selectbox(
                "Peran Aktor Utama",
                cat_opts["primary_actor1_type"],
                format_func=format_actor_type,
                help=get_feature_help("primary_actor1_type"),
            )
            actor2_type = st.selectbox(
                "Peran Pihak Kedua / Lawan Bicara",
                cat_opts["primary_actor2_type"],
                format_func=format_actor_type,
                help=get_feature_help("primary_actor2_type"),
            )
            event_code = st.selectbox(
                "Kode Jenis Aksi Peristiwa (CAMEO)",
                cat_opts["primary_event_code"],
                help=get_feature_help("primary_event_code"),
            )
            adm1_code = st.selectbox(
                "Lokasi Provinsi / Wilayah",
                cat_opts["primary_adm1_code"],
                format_func=format_adm1,
                help=get_feature_help("primary_adm1_code"),
            )
            gkg_tone = st.slider(
                "Nada Emosi Berita (Negatif = Kritik/Krisis, Positif = Optimis)",
                -10.0,
                10.0,
                -1.2,
                0.1,
                help=get_feature_help("gkg_tone"),
            )

        st.markdown("**2. Situasi Ramai Tidaknya Isu Saat Berita Terbit**")
        c3, c4, c5 = st.columns(3)
        with c3:
            actor_burst = st.number_input(
                "Berita Tentang Tokoh Ini (24 Jam Terakhir)",
                0,
                500,
                18,
                help=get_feature_help("actor1_burst_prev_24h"),
            )
            theme_burst = st.number_input(
                "Berita Bertema Sama (6 Jam Terakhir)",
                0,
                500,
                8,
                help=get_feature_help("theme_burst_prev_6h"),
            )
        with c4:
            eco_vol = st.number_input(
                "Total Berita Politik Nasional (6 Jam Terakhir)",
                0,
                1000,
                85,
                help=get_feature_help("eco_vol_prev_6h"),
            )
            dom_hist_rate = st.number_input(
                "Riwayat Persentase Viral Media Ini (0 s.d. 1)",
                -1.0,
                1.0,
                0.015,
                step=0.005,
                format="%.4f",
                help=get_feature_help("domain_hist_viral_rate"),
            )
        with c5:
            goldstein = st.slider(
                "Skor Dampak Stabilitas Peristiwa (Goldstein)",
                -10.0,
                10.0,
                2.8,
                0.1,
                help=get_feature_help("primary_goldstein"),
            )
            word_count = st.number_input(
                "Perkiraan Jumlah Kata Artikel",
                20,
                5000,
                280,
                help=get_feature_help("gkg_word_count"),
            )

        submitted = st.form_submit_button("Hitung Peluang Viral Sekarang", type="primary")
        if submitted or not payload:
            payload = {
                "clean_slug_text": slug_text.strip().lower() or "none",
                "source_domain": source_domain,
                "primary_event_code": event_code,
                "primary_event_root": str(event_code)[:2],
                "primary_actor1_type": actor1_type,
                "primary_actor2_type": actor2_type,
                "primary_actor1_name": actor1_name,
                "primary_adm1_code": adm1_code,
                "primary_lead_theme": lead_theme,
                "V2Themes": v2_themes,
                "n_extracted_events": 1,
                "has_root_event": 1,
                "primary_quad_class": 1,
                "primary_goldstein": goldstein,
                "abs_goldstein": abs(goldstein),
                "primary_geo_type": 4,
                "is_cross_actor": int(actor1_type != "NONE" and actor2_type != "NONE" and actor1_type != actor2_type),
                "has_foreign_actor": 0,
                "gkg_tone": gkg_tone,
                "abs_gkg_tone": abs(gkg_tone),
                "gkg_activity_ref": 26.5,
                "gkg_self_ref": 0.4,
                "gkg_word_count": word_count,
                "has_amounts": 1,
                "dayofweek_wib": 3,
                "is_weekend": 0,
                "eco_vol_prev_6h": eco_vol,
                "actor1_burst_prev_24h": actor_burst,
                "theme_burst_prev_6h": theme_burst,
                "domain_prev_articles": 15000,
                "domain_hist_viral_rate": dom_hist_rate,
                "slug_char_len": len(slug_text),
                "slug_has_number": int(any(ch.isdigit() for ch in slug_text)),
                "slug_has_quote_cue": int(any(w in slug_text.lower() for w in ["kata", "ujar", "sebut", "tegas", "ungkap"])),
            }

if payload:
    res = predict_single_article(payload)
    p_cb = res["prob_cb"]
    p_nn = res["prob_nn"]
    p_blend = res["prob_blend"]
    mult = res["risk_multiplier"]

    st.subheader("🎯 Hasil Prediksi Peluang Viral")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric(
        "AI 1: CatBoost (Analisis Tabel & Judul)",
        f"{p_cb*100:.2f}%" if p_cb is not None else "N/A",
        help="Prediksi dari model CatBoost yang menilai kombinasi media, tokoh, momentum, dan kata kunci judul.",
    )
    m2.metric(
        "AI 2: Model Multi-Modal MLP",
        f"{p_nn*100:.2f}%" if p_nn is not None else "N/A",
        help="Menggunakan IDF-weighted bag-of-embedding untuk judul/tema berkardinalitas tinggi, entity embedding untuk aktor, dan linear projection untuk numerik (yang di-scaling), lalu ketiganya diproses oleh MLP.",
    )
    m3.metric(
        "Prediksi Gabungan (Rata-rata 50-50)",
        f"{p_blend*100:.2f}%" if p_blend is not None else "N/A",
        help="Skor akhir yang menggabungkan kedua AI secara seimbang.",
    )
    m4.metric(
        "Kelipatan Peluang vs. Berita Biasa",
        f"{mult:.1f}x" if mult is not None else "N/A",
        help="Perbandingan skor gabungan ini terhadap rata-rata berita biasa (0,86%).",
    )

    if p_blend is not None:
        if p_blend >= alert_threshold:
            st.error(
                f"🚨 **PERINGATAN DINI AKTIF** — Peluang viral berita ini (**{p_blend*100:.2f}%**, atau **{mult:.1f}x** di atas normal) "
                f"melewati batas peringatan **{alert_threshold*100:.0f}%**. Isu ini berpotensi kuat diikuti banyak media nasional."
            )
        else:
            st.success(
                f"✅ **BERITA NORMAL** — Peluang viral berita ini (**{p_blend*100:.2f}%**) masih di bawah batas peringatan **{alert_threshold*100:.0f}%**."
            )

    if res["shap_df"] is not None:
        st.subheader("🔍 Mengapa Skornya Segini? (12 Faktor Terbesar Menurut AI)")
        st.caption(
            "Batang merah ke kanan (+) berarti faktor tersebut **menaikkan** peluang berita menjadi viral; "
            "batang biru ke kiri (-) berarti faktor tersebut **menahan/menurunkan** peluang viral."
        )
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
            labels={"shap_value": "Besar Pengaruh terhadap Skor (SHAP)", "Nama Faktor": ""},
            height=460,
        )
        st.plotly_chart(fig_shap, use_container_width=True)

with st.expander("📖 Penjelasan Singkat Seluruh Fitur & Kode GDELT/CAMEO (Sumber: gdeltproject.org)"):
    st.markdown(
        "**QuadClass:** " + " | ".join(QUAD_CLASS_LABELS.values()) + "  \n"
        "**Geo Type:** " + " | ".join(GEO_TYPE_LABELS.values()) + "  \n"
        "**Contoh Kode Aktor:** " + " | ".join(list(ACTOR_TYPE_LABELS.values())[:8])
    )
    df_help = pd.DataFrame(FEATURE_GLOSSARY)[["fitur", "nama_ramah", "arti", "kegunaan"]].rename(
        columns={
            "fitur": "Kode Fitur",
            "nama_ramah": "Nama Mudah Dipahami",
            "arti": "Arti",
            "kegunaan": "Kegunaannya",
        }
    )
    st.dataframe(df_help, use_container_width=True, hide_index=True, height=320)
