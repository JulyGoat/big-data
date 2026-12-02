"""Halaman 5: Cara Kerja Pengolahan Data & Faktor Berita Paling Berpengaruh."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import CB_FEATURE_COLS
from src.glossary import FEATURE_MAP, GDELT_CODEBOOK_REF, GDELT_URL, get_feature_label
from src.inference import load_catboost_model

st.set_page_config(page_title="Cara Kerja & Faktor Penting", page_icon="🛠️", layout="wide")
st.title("🛠️ Cara Kerja Pengolahan Data & Faktor Paling Berpengaruh")
st.caption(
    f"Ringkasan bagaimana data berita mentah dari {GDELT_URL} ({GDELT_CODEBOOK_REF}) disaring hingga menjadi 33 ciri siap prediksi."
)

st.subheader("1. Tiga Tahap Pengolahan Data & Mengapa Batasnya 8 Media")
c1, c2 = st.columns(2)
with c1:
    st.markdown(
        """
        **Bagaimana data berita disiapkan sebelum masuk ke AI?**
        1. **Tahap 1 — Pengambilan Data Mentah (Bronze)**: Mengambil data berita politik berbahasa Indonesia (`srclc:ind`) yang terjadi di Indonesia (`ID`) tahun 2019–2026 dari BigQuery GDELT.
        2. **Tahap 2 — Pembersihan & Penggabungan (Silver)**: Menghapus tautan duplikat dan menghitung berapa banyak situs media berbeda yang ikut memberitakan peristiwa yang sama dalam 1, 3, 6, dan 24 jam. Total terkumpul **929.764 artikel unik** (**7.988** di antaranya viral / **0,86%**).
        3. **Tahap 3 — Pembuatan 33 Ciri Prediksi (Gold v2)**:
           - **Mengelompokkan kategori langka**: Tokoh yang jarang muncul (`<30` kali) disatukan sebagai `RARE_ACTOR`, tema langka (`<50` kali) menjadi `OTHER_THEME` agar AI tidak mudah bingung.
           - **Anti-Bocoran Masa Depan**: Semua hitungan keramaian isu (`6 jam` / `24 jam terakhir`) hanya melihat berita yang terbit *sebelum* artikel ini muncul.
           - **Menghilangkan Bias Jam Reset GDELT**: Sistem GDELT me-reset hitungan hariannya pukul `00:00 UTC` (`07:00 WIB`). Pada versi v2, ciri jam terbit sengaja dihapus agar AI menilai isi dan momentum berita secara adil, bukan menebak dari jam terbit saja.
        4. **Tahap 4 — Visualisasi & Simulasi di Streamlit**: Seluruh grafik tren, peta jejaring media, dan simulasi prediksi disajikan secara interaktif langsung di web **Streamlit** (Plotly & PyVis).
        """
    )

with c2:
    regime_df = pd.DataFrame(
        [
            {"Kelompok Sebaran Berita": "1. Tunggal (1 media saja)", "Jumlah Berita": "759.492", "Porsi (%)": 81.69, "Lama Isu Bertahan (Median)": "0,00 jam", "Bertahan > 6 Jam (%)": 1.23},
            {"Kelompok Sebaran Berita": "2. Sindikasi Kecil (2–3 media)", "Jumlah Berita": "131.220", "Porsi (%)": 14.11, "Lama Isu Bertahan (Median)": "4,75 jam", "Bertahan > 6 Jam (%)": 41.53},
            {"Kelompok Sebaran Berita": "3. Eskalasi Menengah (4–7 media)", "Jumlah Berita": "31.064", "Porsi (%)": 3.34, "Lama Isu Bertahan (Median)": "11,00 jam", "Bertahan > 6 Jam (%)": 83.40},
            {"Kelompok Sebaran Berita": "4. Viral Nasional (>= 8 media)", "Jumlah Berita": "7.988", "Porsi (%)": 0.86, "Lama Isu Bertahan (Median)": "17,50 jam", "Bertahan > 6 Jam (%)": 98.97},
        ]
    )
    st.markdown("**Mengapa Batas Viral Ditetapkan Minimal 8 Media?**")
    st.caption(
        "Tabel di bawah membuktikan perbedaan nyata: ketika sebuah isu mencapai >= 8 media, hampir 99% di antaranya bertahan lebih dari 6 jam (median 17,5 jam) dan benar-benar menjadi perhatian nasional."
    )
    st.dataframe(regime_df, use_container_width=True, hide_index=True)

st.divider()
st.subheader("2. Peringkat Ciri Berita Paling Berpengaruh (Model CatBoost v2)")

cb_model = load_catboost_model()
if cb_model is None:
    st.info("File `data/catboost_viral_substantive_v2.cbm` belum ditemukan sehingga grafik peringkat fitur belum bisa ditampilkan.")
else:
    imp_df = pd.DataFrame(
        {
            "Kode Fitur": CB_FEATURE_COLS,
            "Nama Mudah Dipahami": [get_feature_label(c) for c in CB_FEATURE_COLS],
            "Kelompok": [FEATURE_MAP.get(c, {}).get("kategori", "-") for c in CB_FEATURE_COLS],
            "Tingkat Pengaruh (%)": cb_model.get_feature_importance(),
            "Kegunaan Singkat": [FEATURE_MAP.get(c, {}).get("kegunaan", "-") for c in CB_FEATURE_COLS],
        }
    ).sort_values("Tingkat Pengaruh (%)", ascending=False)

    top20 = imp_df.head(20).sort_values("Tingkat Pengaruh (%)", ascending=True)
    fig_imp = px.bar(
        top20,
        x="Tingkat Pengaruh (%)",
        y="Nama Mudah Dipahami",
        color="Kelompok",
        orientation="h",
        title="20 Ciri Berita yang Paling Diperhatikan AI saat Memprediksi Viralitas",
        labels={"Tingkat Pengaruh (%)": "Kontribusi Penting (%)", "Nama Mudah Dipahami": ""},
        height=560,
    )
    st.plotly_chart(fig_imp, use_container_width=True)

    with st.expander("Lihat Tabel Lengkap Kegunaan Seluruh 33 Fitur & Nilai Pengaruhnya"):
        st.dataframe(imp_df.round(2), use_container_width=True, hide_index=True)
