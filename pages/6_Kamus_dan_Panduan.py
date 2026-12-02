"""Page 6: Kamus Istilah, Kegunaan Seluruh Fitur & Referensi Resmi GDELT 2.0."""

import pandas as pd
import streamlit as st

from src.glossary import (
    ACTOR_TYPE_LABELS,
    EVENT_ROOT_LABELS,
    FEATURE_GLOSSARY,
    GDELT_CODEBOOK_REF,
    GDELT_CORE_TABLES,
    GDELT_URL,
    GEO_TYPE_LABELS,
    ML_TERMS_GLOSSARY,
    QUAD_CLASS_LABELS,
)

st.set_page_config(page_title="Kamus Istilah & Panduan Fitur", page_icon="📖", layout="wide")
st.title("📖 Kamus Istilah, Kegunaan Fitur & Referensi GDELT 2.0")
st.markdown(
    f"Halaman ini menjelaskan arti dan kegunaan setiap fitur, kode data, serta istilah evaluasi AI "
    f"dengan bahasa yang mudah dipahami. Seluruh definisi data mengacu pada situs resmi "
    f"[{GDELT_URL}]({GDELT_URL}) dan **{GDELT_CODEBOOK_REF}** (`GDELT-Event_Codebook-V2.0.pdf`)."
)

tab1, tab2, tab3, tab4 = st.tabs(
    [
        "🧩 Kegunaan 33+ Fitur Model",
        "🌐 Konsep Dasar GDELT 2.0",
        "🏷️ Arti Kode CAMEO (Aktor, Aksi & Lokasi)",
        "🤖 Istilah AI & Cara Membaca Skor",
    ]
)

with tab1:
    st.subheader("Penjelasan Lengkap Seluruh Fitur yang Dipakai Dashboard & Model")
    st.caption("Gunakan kotak pencarian atau filter kategori untuk mencari arti dan fungsi suatu fitur.")

    c1, c2 = st.columns([1.2, 1])
    with c1:
        q = st.text_input("Cari nama fitur atau kata kunci (contoh: goldstein, burst, tone, domain)", "")
    with c2:
        cats = ["Semua Kategori"] + sorted(list(dict.fromkeys(x["kategori"] for x in FEATURE_GLOSSARY)))
        sel_cat = st.selectbox("Filter Kelompok Fitur", cats)

    rows = FEATURE_GLOSSARY
    if sel_cat != "Semua Kategori":
        rows = [r for r in rows if r["kategori"] == sel_cat]
    if q.strip():
        ql = q.strip().lower()
        rows = [
            r
            for r in rows
            if ql in r["fitur"].lower()
            or ql in r["nama_ramah"].lower()
            or ql in r["arti"].lower()
            or ql in r["kegunaan"].lower()
        ]

    if not rows:
        st.warning("Tidak ada fitur yang cocok dengan pencarian Anda.")
    else:
        df_feat = pd.DataFrame(rows).rename(
            columns={
                "fitur": "Kode Fitur",
                "nama_ramah": "Nama Mudah Dipahami",
                "kategori": "Kelompok",
                "arti": "Arti Sederhana",
                "kegunaan": "Kegunaan untuk Prediksi Viral",
                "sumber": "Sumber di GDELT",
            }
        )
        st.dataframe(df_feat, use_container_width=True, hide_index=True, height=560)

with tab2:
    st.subheader("Apa itu GDELT 2.0? (Sumber: gdeltproject.org & Codebook V2.0)")
    for item in GDELT_CORE_TABLES:
        with st.container(border=True):
            st.markdown(f"**{item['istilah']}**")
            st.write(item["arti"])
            st.caption(f"Peran di dashboard ini: {item['peran_di_proyek']}")

with tab3:
    st.subheader("Daftar Kode Standar CAMEO di GDELT Event Codebook V2.0")
    st.markdown(
        "GDELT menggunakan standar **CAMEO (Conflict and Mediation Event Observations)** untuk mengubah kalimat berita "
        "menjadi kode terstruktur tentang *siapa melakukan apa terhadap siapa, dan di mana*."
    )

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("**1. QuadClass (4 Kelompok Utama Interaksi — Hal. 4–5)**")
        qc_df = pd.DataFrame(
            [{"Kode": k, "Penjelasan": v} for k, v in QUAD_CLASS_LABELS.items()]
        )
        st.dataframe(qc_df, use_container_width=True, hide_index=True)

        st.markdown("**2. Geo_Type (Ketajaman Lokasi Kejadian — Hal. 7)**")
        geo_df = pd.DataFrame(
            [{"Kode": k, "Penjelasan": v} for k, v in GEO_TYPE_LABELS.items()]
        )
        st.dataframe(geo_df, use_container_width=True, hide_index=True)

    with col_b:
        st.markdown("**3. ActorType (Kode Peran Aktor 3 Huruf — Hal. 3–4)**")
        act_df = pd.DataFrame(
            [{"Kode": k, "Penjelasan": v} for k, v in ACTOR_TYPE_LABELS.items()]
        )
        st.dataframe(act_df, use_container_width=True, hide_index=True, height=340)

    st.markdown("**4. EventRootCode (20 Kategori Besar Tindakan Berita — Hal. 4)**")
    ev_df = pd.DataFrame(
        [{"Kode Awal (2 Digit)": k, "Kategori Tindakan": v} for k, v in EVENT_ROOT_LABELS.items()]
    )
    st.dataframe(ev_df, use_container_width=True, hide_index=True, height=340)

with tab4:
    st.subheader("Cara Membaca Model AI & Skor Evaluasi")
    for item in ML_TERMS_GLOSSARY:
        with st.container(border=True):
            st.markdown(f"**{item['istilah']}**")
            st.write(item["arti"])
            st.info(f"Cara membacanya: {item['cara_baca']}")
