# GDELT 2.0 Political News Virality & Cross-Media Amplification Dashboard

Dashboard web lokal berbasis **Streamlit** untuk memvisualisasikan ekosistem berita politik Indonesia (2019–2026) serta melakukan simulasi *early-warning* probabilitas amplifikasi lintas media ($\ge 8$ domain media dalam 24 jam) menggunakan model **Ensemble CatBoost v2 + Model Multi-Modal MLP (PyTorch)**.

---

## Arsitektur & Fitur Utama

Dashboard ini terdiri dari halaman utama (`app.py`) dan 5 modul halaman di `pages/`:

1. **Ecosystem Overview (`pages/1_Ecosystem_Overview.py`)**
   - Tren bulanan volume berita politik vs. *viral rate* (`datamart_monthly_trends.parquet`).
   - Kecepatan penyebaran lintas media pada jendela `1h`, `3h`, `6h`, dan `24h`.
   - Distribusi artikel viral berdasarkan kode wilayah (`primary_adm1_code`).
2. **Early-Warning Simulator (`pages/2_Early_Warning_Simulator.py`)**
   - Simulasi prediksi probabilitas viral ($t = 0$) secara *real-time* dari sampel data uji 2026 maupun input kustom (*what-if*).
   - Menampilkan skor **CatBoost v2**, **Model Multi-Modal MLP**, **Ensemble Blend (50-50)**, *risk multiplier* terhadap *baseline* ($0.86\%$), status *alert*, serta penjelasan lokal **SHAP** (Top 12 fitur pendorong).
3. **Model Eval & Disagreement (`pages/3_Model_Eval_Disagreement.py`)**
   - Perbandingan metrik out-of-time Test Set 2026 (**PR-AUC**, **ROC-AUC**, **Brier Score**, **LogLoss**).
   - Kurva Precision-Recall, ROC Curve, Reliability Diagram (kalibrasi), dan tabel *decile lift* (`D1–D10`).
   - **Disagreement Explorer** untuk membedah kasus ketika CatBoost v2 dan Model Multi-Modal MLP memiliki selisih prediksi tinggi.
4. **Media Network (`pages/4_Media_Network.py`)**
   - Graf jejaring amplifikasi interaktif (`source_domain` $\rightarrow$ `amplifier_domain`) berbasis **PyVis** dari `datamart_media_network.parquet`.
   - Peringkat Top 12 media pemicu awal dan media pengamplifikasi.
5. **Pipeline Diagnostics (`pages/5_Pipeline_Diagnostics.py`)**
   - Ringkasan alur **Bronze $\rightarrow$ Silver $\rightarrow$ Gold v2**, legitimasi threshold $K \ge 8$ domain, mitigasi bias *daily reset* GDELT (`00:00 UTC` / `07:00 WIB`), dan *Global Feature Importance* CatBoost v2.

---

## Struktur Direktori

```text
c:\Perkuliahan\Big Data\project\
├── app.py                              # Entrypoint Streamlit & monitor status artefak
├── requirements-dashboard.txt          # Daftar dependensi Python
├── .gitignore
├── MonyongBerak77.ipynb                # Notebook pipeline BigQuery, PySpark, CatBoost & ViralNetV2
├── dokumentasi_project_gdelt_virality_pipeline.md
├── rencana_penyusunan_jurnal_sinta.md
├── pages/
│   ├── 1_Ecosystem_Overview.py
│   ├── 2_Early_Warning_Simulator.py
│   ├── 3_Model_Eval_Disagreement.py
│   ├── 4_Media_Network.py
│   └── 5_Pipeline_Diagnostics.py
├── scripts/
│   └── precompute_eval.py              # Pra-komputasi skor Test Set 2026 (1x jalan)
├── src/
│   ├── __init__.py
│   ├── config.py                       # Path artefak, skema 33 fitur, konstanta
│   ├── data_loader.py                  # Loader Parquet dengan @st.cache_data
│   ├── inference.py                    # Inference CatBoost v2, ViralNetV2, Ensemble, & SHAP
│   └── nn_model.py                     # Definisi PyTorch ResTabularBlock & ViralNetV2
└── data/                               # Folder lokal untuk artefak dari Google Drive (diabaikan git)
    └── neural_network/
```

---

## Persiapan Artefak Data & Model

Sebelum menjalankan dashboard secara penuh, salin file hasil training dari Google Drive (`/content/drive/MyDrive/project_monyong/dataset_monyong/`) ke folder `data/` lokal:

```text
data/
├── gold_ml_features_v2.parquet
├── datamart_monthly_trends.parquet
├── datamart_media_network.parquet
├── catboost_viral_substantive_v2.cbm
└── neural_network/
    ├── best_nn_multientity_v2.pt
    ├── nn_vocab_scaler_v2.pkl
    └── nn_preprocessed_v2.pt
```

> **Catatan:** Jika sebagian file belum tersedia di `data/`, halaman utama (`app.py`) tetap bisa dibuka untuk memantau status artefak yang terdeteksi. Anda juga dapat mengarahkan lokasi folder data melalui environment variable `GDELT_DATA_DIR`.

---

## Instalasi & Menjalankan di Localhost

1. **Buat virtual environment (Python 3.12) dan instal dependensi:**
   ```powershell
   uv venv .venv --python 3.12
   uv pip install -r requirements-dashboard.txt --python .venv\Scripts\python.exe
   ```

2. **Jalankan pra-komputasi evaluasi Test Set 2026 (cukup sekali):**
   Script ini menghasilkan `data/test_predictions_2026.parquet` agar halaman *Model Eval & Disagreement* terbuka cepat.
   ```powershell
   .venv\Scripts\python.exe scripts\precompute_eval.py
   ```

3. **Jalankan server Streamlit:**
   ```powershell
   .venv\Scripts\streamlit.exe run app.py
   ```

4. Buka browser dan akses **`http://localhost:8501`**.
