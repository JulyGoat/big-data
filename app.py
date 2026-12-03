"""Halaman Utama Dashboard Peringatan Dini Berita Politik Viral (GDELT 2.0)."""

import streamlit as st

from src.config import DATA_DIR, get_artifact_status
from src.data_loader import ensure_kaggle_data, resolve_data_path
from src.glossary import GDELT_CODEBOOK_REF, GDELT_URL

st.set_page_config(
    page_title="Peringatan Dini Berita Politik Viral",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
    div[data-testid="stMetric"] {
        background-color: rgba(28, 131, 225, 0.06);
        border: 1px solid rgba(28, 131, 225, 0.2);
        padding: 0.9rem 1rem;
        border-radius: 0.6rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("📡 Sistem Peringatan Dini Berita Politik Viral")
st.caption(
    "Memprediksi dalam hitungan menit apakah sebuah berita politik Indonesia akan ramai diangkat oleh banyak media nasional (minimal 8 situs media dalam 24 jam)."
)

st.info(
    "**Apa tujuan dashboard ini?** Setiap hari ada ratusan berita politik terbit, tetapi kurang dari **1 dari 100 berita** yang benar-benar memicu perhatian nasional dan diikuti oleh banyak redaksi lain secara serentak. "
    "Sistem ini menggabungkan dua model kecerdasan buatan (**CatBoost** + **Model Multi-Modal MLP**) untuk mendeteksi berita berpotensi viral sejak baru terbit."
)

col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Total Berita Dianalisis",
    "929.764",
    "Berita Politik RI (2019–2026)",
    help="Jumlah artikel berita berbahasa Indonesia tentang peristiwa politik di Indonesia dari basis data global GDELT 2.0.",
)
col2.metric(
    "Batasan Berita Viral",
    ">= 8 Media",
    "Meliput isu yang sama dalam 24 jam",
    help="Sebuah berita disebut 'viral' jika dalam 24 jam ada minimal 8 domain media berbeda yang ikut mengangkat peristiwa yang sama.",
)
col3.metric(
    "Rata-rata Kejadian Viral",
    "0,86%",
    "Data Uji 2026: 0,71%",
    help="Dari 100 berita politik yang terbit, rata-rata kurang dari 1 berita yang menyebar hingga >= 8 media.",
)
col4.metric(
    "Kemampuan Deteksi AI (Test 2026)",
    "0,3794 PR-AUC",
    "54x lebih tajam dari tebak acak",
    help="PR-AUC mengukur ketepatan AI menemukan berita langka (viral). Tebakan acak hanya mendapat 0,0071, sedangkan gabungan dua AI ini mencapai 0,3794 (ROC-AUC 0,9549).",
)

st.divider()

left, right = st.columns([1.25, 1])

with left:
    st.subheader("🧭 Menu Halaman Dashboard")
    st.markdown(
        """
        Pilih menu di panel sebelah kiri sesuai kebutuhan Anda:

        1. **Tren Pemberitaan (`1_Ecosystem_Overview`)** — Melihat naik-turunnya jumlah berita politik dari tahun 2019–2026, seberapa cepat berita menyebar dalam 1–24 jam, serta wilayah provinsi yang paling ramai diberitakan.
        2. **Simulasi Prediksi Viral (`2_Early_Warning_Simulator`)** — Menguji langsung sebuah berita (pilih dari sampel nyata 2026 atau ketik judul/skenario sendiri) dan melihat faktor apa saja yang menaikkan atau menurunkan peluang viralnya.
        3. **Uji Akurasi & Perbedaan AI (`3_Model_Eval_Disagreement`)** — Membandingkan ketepatan kedua model AI pada data tahun 2026, melihat seberapa jujur skor persentasenya, dan menelusuri kasus ketika kedua AI berbeda pendapat.
        4. **Peta Hubungan Media (`4_Media_Network`)** — Melihat jaringan media mana yang sering menjadi pemicu awal dan media mana yang paling sering ikut meliput isu viral yang sama.
        5. **Cara Kerja & Faktor Penting (`5_Pipeline_Diagnostics`)** — Penjelasan sederhana bagaimana data mentah diolah hingga siap diprediksi, serta peringkat ciri berita yang paling memengaruhi keputusan AI.
        6. **Live Radar GDELT 2.0 (`6_Live_GDELT_Radar`)** — Menarik berita politik terbaru langsung dari *feed* 15-menitan GDELT 2.0 beserta konteks 24 jam sebelumnya untuk prediksi *real-time*.
        7. **Kamus Istilah & Panduan Fitur (`7_Kamus_dan_Panduan`)** — Kamus lengkap arti seluruh 33 fitur, kode GDELT/CAMEO, dan istilah evaluasi AI yang dirujuk dari [gdeltproject.org](https://gdeltproject.org/).
        """
    )

    with st.expander("🌐 Dari mana data berita ini berasal? (Sumber Resmi GDELT 2.0)"):
        st.markdown(
            f"""
            Seluruh data berita berasal dari proyek terbuka **GDELT 2.0 (Global Database of Events, Language, and Tone)** yang tersedia di [{GDELT_URL}]({GDELT_URL}) dan didokumentasikan dalam **{GDELT_CODEBOOK_REF}**:
            - **Tabel Events**: Mencatat *siapa* melakukan *apa* kepada *siapa*, serta di *mana* kejadian berlangsung (menggunakan standar kode internasional **CAMEO**).
            - **Tabel Mentions**: Mencatat setiap kali sebuah peristiwa ikut diberitakan oleh media lain beserta waktu dan nama situs medianya (dipakai menghitung sebaran media dalam 24 jam).
            - **Tabel Global Knowledge Graph (GKG)**: Membaca isi artikel untuk mengekstrak tema pembicaraan (`V2Themes`), tokoh, organisasi, dan nada emosi/sentimen (`V2Tone`).
            """
        )

with right:
    st.subheader("📦 Kesiapan File Data & Model")
    try:
        ensure_kaggle_data()
    except Exception as e:
        st.error(f"Gagal mengunduh dataset dari Kaggle: {e}")
    status_map = get_artifact_status(resolver=resolve_data_path)
    ready_count = sum(1 for v in status_map.values() if v["exists"])
    total_count = len(status_map)

    if ready_count == total_count:
        st.success(f"Siap digunakan! Seluruh {total_count}/{total_count} file data & model AI sudah tersedia di `{DATA_DIR}`.")
    else:
        st.warning(
            f"Tersedia {ready_count}/{total_count} file di `{DATA_DIR}`. "
            "Pastikan seluruh file hasil pelatihan telah disalin ke folder `data/`."
        )

    for label, info in status_map.items():
        icon = "✅" if info["exists"] else "❌"
        size_txt = f"({info['size_mb']} MB)" if info["exists"] else "(belum ada)"
        st.markdown(f"- {icon} **{label}** `{size_txt}`")
