"""Halaman 1: Tren Pemberitaan Politik & Kecepatan Penyebaran Media (2019–2026)."""

import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from src.data_loader import load_monthly_trends
from src.glossary import format_adm1

st.set_page_config(page_title="Tren Pemberitaan Politik", page_icon="📊", layout="wide")
st.title("📊 Tren Pemberitaan Politik Indonesia (2019–2026)")
st.caption(
    "Menampilkan dinamika jumlah berita politik setiap bulan, seberapa besar porsi berita yang viral (>= 8 media), serta sebaran wilayah kejadian."
)

df = load_monthly_trends()
if df is None:
    st.error("File `data/datamart_monthly_trends.parquet` belum ditemukan.")
    st.info("Salin folder `datamart_monthly_trends.parquet` ke folder `data/` lalu muat ulang halaman ini.")
    st.stop()

# Sidebar Filters
with st.sidebar:
    st.header("Saring Data")
    min_yr, max_yr = int(df["year"].min()), int(df["year"].max())
    year_range = st.slider("Pilih Rentang Tahun", min_yr, max_yr, (min_yr, max_yr))

    adm_list = sorted(df["primary_adm1_code"].dropna().astype(str).unique().tolist())
    selected_adms = st.multiselect(
        "Pilih Wilayah / Provinsi (Kode ADM1)",
        options=adm_list,
        default=[],
        format_func=format_adm1,
        help="Kode wilayah berasal dari standar FIPS 10-4 di GDELT (Codebook V2.0 hal. 7). Kosongkan untuk menampilkan seluruh Indonesia.",
    )

filtered = df[(df["year"] >= year_range[0]) & (df["year"] <= year_range[1])].copy()
if selected_adms:
    filtered = filtered[filtered["primary_adm1_code"].isin(selected_adms)]

if filtered.empty:
    st.warning("Tidak ada data untuk kombinasi tahun dan wilayah yang Anda pilih.")
    st.stop()

total_articles = int(filtered["total_articles"].sum())
viral_articles = int(filtered["viral_articles"].sum())
viral_rate = (viral_articles / total_articles * 100) if total_articles else 0.0
weighted_24h = (
    (filtered["avg_domains_24h"] * filtered["total_articles"]).sum() / total_articles
    if total_articles
    else 0.0
)

k1, k2, k3, k4 = st.columns(4)
k1.metric(
    "Total Artikel Politik",
    f"{total_articles:,}",
    help="Jumlah total berita politik unik yang terbit pada rentang tahun dan wilayah terpilih.",
)
k2.metric(
    "Berita Menjadi Viral",
    f"{viral_articles:,}",
    help="Berita yang berhasil memicu liputan dari minimal 8 situs media berbeda dalam 24 jam.",
)
k3.metric(
    "Persentase Viral",
    f"{viral_rate:.2f}%",
    help="Proporsi berita yang menjadi viral dibanding seluruh berita yang terbit.",
)
k4.metric(
    "Rata-rata Media Peliput (24 Jam)",
    f"{weighted_24h:.2f}",
    help="Rata-rata jumlah situs media berbeda yang mengangkat satu isu yang sama dalam 24 jam.",
)

# Weighted monthly aggregation
filtered["_w_1h"] = filtered["avg_domains_1h"] * filtered["total_articles"]
filtered["_w_3h"] = filtered["avg_domains_3h"] * filtered["total_articles"]
filtered["_w_6h"] = filtered["avg_domains_6h"] * filtered["total_articles"]
filtered["_w_24h"] = filtered["avg_domains_24h"] * filtered["total_articles"]
filtered["_w_tone"] = filtered["avg_tone"] * filtered["total_articles"]

monthly = (
    filtered.groupby("year_month", as_index=False)
    .agg(
        total_articles=("total_articles", "sum"),
        viral_articles=("viral_articles", "sum"),
        _w_1h=("_w_1h", "sum"),
        _w_3h=("_w_3h", "sum"),
        _w_6h=("_w_6h", "sum"),
        _w_24h=("_w_24h", "sum"),
        _w_tone=("_w_tone", "sum"),
    )
    .sort_values("year_month")
)
monthly["viral_rate_pct"] = monthly["viral_articles"] / monthly["total_articles"] * 100
for h in ["1h", "3h", "6h", "24h"]:
    monthly[f"avg_domains_{h}"] = monthly[f"_w_{h}"] / monthly["total_articles"]
monthly["avg_tone"] = monthly["_w_tone"] / monthly["total_articles"]

# Chart 1: Volume vs Viral Rate
fig_vol = make_subplots(specs=[[{"secondary_y": True}]])
fig_vol.add_trace(
    go.Bar(
        x=monthly["year_month"],
        y=monthly["total_articles"],
        name="Jumlah Berita Terbit",
        marker_color="#6baed6",
        opacity=0.65,
    ),
    secondary_y=False,
)
fig_vol.add_trace(
    go.Scatter(
        x=monthly["year_month"],
        y=monthly["viral_rate_pct"],
        name="Persentase Berita Viral (%)",
        mode="lines+markers",
        line=dict(color="#d62728", width=2.5),
    ),
    secondary_y=True,
)
fig_vol.update_layout(
    title="Perbandingan Jumlah Berita Politik Bulanan vs. Persentase yang Viral",
    hovermode="x unified",
    height=420,
)
fig_vol.update_yaxes(title_text="Jumlah Artikel per Bulan", secondary_y=False)
fig_vol.update_yaxes(title_text="Persentase Viral (%)", secondary_y=True)
st.plotly_chart(fig_vol, use_container_width=True)

st.caption(
    "Catatan: Batang biru menunjukkan banyaknya berita yang terbit setiap bulan, sedangkan garis merah menunjukkan persentase berita yang berhasil menyebar ke >= 8 media."
)

c_left, c_right = st.columns(2)

with c_left:
    vel_melt = monthly.melt(
        id_vars="year_month",
        value_vars=["avg_domains_1h", "avg_domains_3h", "avg_domains_6h", "avg_domains_24h"],
        var_name="Jendela Waktu",
        value_name="Rata-rata Jumlah Media",
    )
    vel_melt["Jendela Waktu"] = vel_melt["Jendela Waktu"].replace(
        {
            "avg_domains_1h": "1 Jam Pertama",
            "avg_domains_3h": "3 Jam Pertama",
            "avg_domains_6h": "6 Jam Pertama",
            "avg_domains_24h": "24 Jam Penuh",
        }
    )
    fig_vel = px.line(
        vel_melt,
        x="year_month",
        y="Rata-rata Jumlah Media",
        color="Jendela Waktu",
        title="Seberapa Cepat Isu Menyebar ke Media Lain?",
        labels={"year_month": "Bulan"},
        height=390,
    )
    st.plotly_chart(fig_vel, use_container_width=True)

with c_right:
    adm_summary = (
        filtered.groupby("primary_adm1_code", as_index=False)
        .agg(
            total_articles=("total_articles", "sum"),
            viral_articles=("viral_articles", "sum"),
        )
        .sort_values("viral_articles", ascending=False)
        .head(12)
    )
    adm_summary["viral_rate_pct"] = adm_summary["viral_articles"] / adm_summary["total_articles"] * 100
    adm_summary["wilayah_label"] = adm_summary["primary_adm1_code"].apply(format_adm1)
    fig_adm = px.bar(
        adm_summary.sort_values("viral_articles", ascending=True),
        x="viral_articles",
        y="wilayah_label",
        orientation="h",
        color="viral_rate_pct",
        color_continuous_scale="Reds",
        title="12 Wilayah dengan Jumlah Berita Viral Terbanyak",
        labels={
            "viral_articles": "Jumlah Artikel Viral",
            "wilayah_label": "Wilayah Kejadian",
            "viral_rate_pct": "Persentase Viral (%)",
        },
        height=390,
    )
    st.plotly_chart(fig_adm, use_container_width=True)
