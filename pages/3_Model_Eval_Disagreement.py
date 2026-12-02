"""Halaman 3: Uji Akurasi Model pada Data Tahun 2026 & Perbedaan Pendapat Kedua AI."""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    log_loss,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)

from src.data_loader import load_test_predictions

st.set_page_config(page_title="Uji Akurasi & Perbedaan AI", page_icon="📈", layout="wide")
st.title("📈 Uji Akurasi Model (Data Tahun 2026) & Perbedaan Pendapat AI")
st.caption(
    "Menguji seberapa akurat sistem memprediksi berita tahun 2026 yang belum pernah dilihat saat pelatihan, "
    "serta melihat kapan AI CatBoost dan Model Multi-Modal MLP saling melengkapi."
)

df = load_test_predictions()
if df is None:
    st.error("File `data/test_predictions_2026.parquet` belum ditemukan.")
    st.info(
        "Jalankan perintah berikut satu kali untuk membuat file evaluasi:\n\n"
        "```powershell\n.venv\\Scripts\\python.exe scripts\\precompute_eval.py\n```"
    )
    st.stop()

with st.expander("💡 Bagaimana cara membaca nilai evaluasi ini? (Penjelasan Singkat)"):
    st.markdown(
        """
        - **Mengapa tidak memakai 'Persentase Akurasi' biasa?** Karena di dunia nyata berita viral sangat langka (hanya **0,71%** di tahun 2026). Jika AI menebak "semua berita tidak viral", akurasinya langsung 99,29% tetapi gagal total menangkap berita viral!
        - **PR-AUC (Metrik Utama)**: Mengukur seberapa jitu AI menangkap berita viral tanpa kebanyakan alarm palsu. Tebakan acak hanya mendapat **0,0071**; semakin tinggi mendekati 1 semakin bagus.
        - **ROC-AUC**: Kemampuan membedakan berita viral vs. berita biasa (0,50 = acak, 1,00 = sempurna).
        - **Brier Score & LogLoss**: Mengukur kejujuran angka persentase prediksi (semakin kecil semakin akurat/terkalibrasi).
        """
    )

y_true = df["is_viral"].values
models = {
    "AI 1: CatBoost v2": df["prob_cb"].values,
    "AI 2: Model Multi-Modal MLP": df["prob_nn"].values,
    "Gabungan (50-50 Ensemble)": df["prob_blend"].values,
}

# Section A: Comparative Metrics Table
st.subheader("1. Perbandingan Ketepatan Model pada 85.742 Berita Tahun 2026")
rows = [
    {
        "Model": "Tebakan Acak (Baseline)",
        "PR-AUC (Makin Tinggi Makin Baik)": round(float(y_true.mean()), 5),
        "ROC-AUC (Makin Tinggi Makin Baik)": 0.5000,
        "Brier Score (Makin Kecil Makin Baik)": round(float(brier_score_loss(y_true, np.full_like(y_true, y_true.mean(), dtype=float))), 5),
        "LogLoss (Makin Kecil Makin Baik)": round(float(log_loss(y_true, np.full_like(y_true, y_true.mean(), dtype=float))), 5),
    }
]
for name, probs in models.items():
    rows.append(
        {
            "Model": name,
            "PR-AUC (Makin Tinggi Makin Baik)": round(float(average_precision_score(y_true, probs)), 4),
            "ROC-AUC (Makin Tinggi Makin Baik)": round(float(roc_auc_score(y_true, probs)), 4),
            "Brier Score (Makin Kecil Makin Baik)": round(float(brier_score_loss(y_true, probs)), 5),
            "LogLoss (Makin Kecil Makin Baik)": round(float(log_loss(y_true, probs)), 5),
        }
    )
st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

# Section B: Curves
c1, c2 = st.columns(2)
with c1:
    fig_pr = go.Figure()
    for name, probs in models.items():
        prec, rec, _ = precision_recall_curve(y_true, probs)
        ap = average_precision_score(y_true, probs)
        fig_pr.add_trace(go.Scatter(x=rec, y=prec, mode="lines", name=f"{name} (PR-AUC={ap:.4f})"))
    fig_pr.update_layout(
        title="Kurva Ketepatan Menangkap Berita Viral (Precision vs. Recall)",
        xaxis_title="Persentase Berita Viral yang Berhasil Ditemukan (Recall)",
        yaxis_title="Ketepatan Peringatan (Precision)",
        height=400,
    )
    st.plotly_chart(fig_pr, use_container_width=True)

with c2:
    fig_cal = go.Figure()
    max_p = 0.0
    for name, probs in models.items():
        prob_true, prob_pred = calibration_curve(y_true, probs, n_bins=10, strategy="quantile")
        max_p = max(max_p, float(prob_pred.max()))
        fig_cal.add_trace(go.Scatter(x=prob_pred, y=prob_true, mode="lines+markers", name=name))
    fig_cal.add_trace(
        go.Scatter(
            x=[0, max_p],
            y=[0, max_p],
            mode="lines",
            name="Kejujuran Ideal (y = x)",
            line=dict(dash="dash", color="gray"),
        )
    )
    fig_cal.update_layout(
        title="Uji Kejujuran Skor AI (Prediksi vs. Kenyataan Aktual)",
        xaxis_title="Rata-rata Skor Prediksi AI",
        yaxis_title="Kejadian Viral Sebenarnya",
        height=400,
    )
    st.plotly_chart(fig_cal, use_container_width=True)

with st.expander("Lihat Kurva ROC & Pengelompokan 10 Tingkat Risiko (D1–D10)"):
    r_col, d_col = st.columns(2)
    with r_col:
        fig_roc = go.Figure()
        for name, probs in models.items():
            fpr, tpr, _ = roc_curve(y_true, probs)
            auc_val = roc_auc_score(y_true, probs)
            fig_roc.add_trace(go.Scatter(x=fpr, y=tpr, mode="lines", name=f"{name} (AUC={auc_val:.4f})"))
        fig_roc.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="Tebakan Acak", line=dict(dash="dash", color="gray")))
        fig_roc.update_layout(
            title="Kurva ROC (Pemisahan Viral vs. Biasa)",
            xaxis_title="Tingkat Alarm Palsu (FPR)",
            yaxis_title="Tingkat Temuan Viral (TPR)",
            height=360,
        )
        st.plotly_chart(fig_roc, use_container_width=True)

    with d_col:
        decile_tbl = (
            df.groupby("risk_decile", observed=False)
            .agg(
                Jumlah_Berita=("is_viral", "count"),
                Rata2_Skor_AI_pct=("prob_blend", lambda x: round(x.mean() * 100, 3)),
                Viral_Aktual_pct=("is_viral", lambda x: round(x.mean() * 100, 3)),
                Viral_Tertangkap=("is_viral", "sum"),
            )
            .reindex([f"D{i}" for i in range(1, 11)])
        )
        decile_tbl.index.name = "Kelompok Risiko"
        st.markdown("**Sebaran Berita Viral pada 10 Kelompok Skor (D1 Terendah → D10 Tertinggi)**")
        st.dataframe(decile_tbl, use_container_width=True)

# Section C: Disagreement Explorer (RQ3)
st.divider()
st.subheader("2. Kapan Kedua AI Berbeda Pendapat? (Analisis Saling Melengkapi)")
st.caption(
    "Setiap titik di bawah ini adalah sebuah berita tahun 2026. Titik yang jauh dari garis putus-putus "
    "menunjukkan CatBoost dan Model Multi-Modal MLP memberikan penilaian peluang viral yang berbeda."
)

f1, f2, f3 = st.columns(3)
with f1:
    min_diff = st.slider("Minimal Selisih Skor Kedua AI (%)", 0, 50, 10, 1) / 100.0
with f2:
    dis_type = st.selectbox(
        "Jenis Perbedaan Pendapat",
        [
            "Semua Perbedaan",
            "Model Multi-Modal MLP Lebih Yakin (Menangkap Isu yang Terlewat CatBoost)",
            "CatBoost Lebih Tinggi (Model Multi-Modal MLP Meredam Alarm Palsu)",
        ],
    )
with f3:
    only_viral = st.checkbox("Tampilkan hanya yang Benar-Benar Viral", value=False)

dis_df = df[df["abs_diff"] >= min_diff].copy()
if dis_type.startswith("Model Multi-Modal MLP"):
    dis_df = dis_df[dis_df["prob_nn"] > dis_df["prob_cb"]]
elif dis_type.startswith("CatBoost"):
    dis_df = dis_df[dis_df["prob_cb"] > dis_df["prob_nn"]]
if only_viral:
    dis_df = dis_df[dis_df["is_viral"] == 1]

plot_sample = dis_df.sort_values("abs_diff", ascending=False).head(2500)
if not plot_sample.empty:
    plot_sample["Status Nyata"] = np.where(plot_sample["is_viral"] == 1, "Viral (>=8 media)", "Biasa (<8 media)")
    fig_dis = px.scatter(
        plot_sample,
        x="prob_cb",
        y="prob_nn",
        color="Status Nyata",
        hover_data=["source_domain", "primary_actor1_name", "primary_lead_theme", "id_domains_24h", "clean_slug_text"],
        color_discrete_map={"Viral (>=8 media)": "#d62728", "Biasa (<8 media)": "#6baed6"},
        title=f"Peta Perbedaan Skor (Menampilkan {len(plot_sample):,} dari {len(dis_df):,} berita dengan selisih >= {min_diff*100:.0f}%)",
        labels={"prob_cb": "Skor CatBoost v2", "prob_nn": "Skor Model Multi-Modal MLP"},
        height=440,
    )
    fig_dis.add_shape(type="line", x0=0, y0=0, x1=1, y1=1, line=dict(dash="dash", color="gray"))
    st.plotly_chart(fig_dis, use_container_width=True)

st.markdown("**Daftar Contoh Berita dengan Perbedaan Pendapat Terbesar**")
show_df = dis_df.sort_values("abs_diff", ascending=False).head(50).copy()
show_df["Status"] = np.where(show_df["is_viral"] == 1, "Viral", "Biasa")
display_cols = {
    "source_domain": "Media Awal",
    "primary_actor1_name": "Tokoh/Aktor Utama",
    "primary_lead_theme": "Tema Utama",
    "clean_slug_text": "Judul / Slug",
    "Status": "Kenyataan",
    "id_domains_24h": "Media Peliput (24j)",
    "prob_cb": "Skor CatBoost",
    "prob_nn": "Skor Model Multi-Modal MLP",
    "prob_blend": "Skor Gabungan",
    "abs_diff": "Selisih",
}
st.dataframe(
    show_df[list(display_cols.keys())].rename(columns=display_cols),
    use_container_width=True,
    hide_index=True,
)
