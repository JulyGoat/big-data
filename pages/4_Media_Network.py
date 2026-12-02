"""Halaman 4: Peta Hubungan Media (Siapa Mengikuti Berita Siapa)."""

import networkx as nx
import plotly.express as px
from pyvis.network import Network
import streamlit as st
import streamlit.components.v1 as components

from src.data_loader import load_media_network

st.set_page_config(page_title="Peta Hubungan Media", page_icon="🕸️", layout="wide")
st.title("🕸️ Peta Hubungan Media (Siapa Mengikuti Berita Siapa)")
st.caption(
    "Menampilkan jaringan media saat terjadi berita viral (>= 8 media). "
    "Tanda panah menunjukkan dari media yang pertama kali menerbitkan berita menuju media lain yang ikut meliput isu yang sama dalam 24 jam."
)

df = load_media_network()
if df is None:
    st.error("File `data/datamart_media_network.parquet` belum ditemukan.")
    st.info("Salin folder `datamart_media_network.parquet` ke folder `data/` lalu muat ulang halaman ini.")
    st.stop()

with st.sidebar:
    st.header("Pengaturan Peta Jejaring")
    years = ["Semua Tahun"] + sorted(df["year"].unique().tolist(), reverse=True)
    selected_year = st.selectbox("Pilih Tahun", years)

    min_co = st.slider(
        "Minimal Kali Meliput Isu Viral Bersama",
        5,
        100,
        15,
        5,
        help="Saring agar hanya menampilkan hubungan media yang sering terjadi.",
    )
    max_edges = st.slider(
        "Maksimal Garis Hubungan di Layar",
        20,
        200,
        80,
        10,
        help="Batasi jumlah garis agar grafik tetap rapi dan ringan di browser.",
    )

sub = df if selected_year == "Semua Tahun" else df[df["year"] == selected_year]
agg = (
    sub.groupby(["source_domain", "amplifier_domain"], as_index=False)["co_coverage_count"]
    .sum()
    .query("co_coverage_count >= @min_co")
    .sort_values("co_coverage_count", ascending=False)
)

if agg.empty:
    st.warning("Tidak ada pasangan media yang memenuhi filter saat ini. Turunkan angka minimal di panel kiri.")
    st.stop()

top_edges = agg.head(max_edges)

k1, k2, k3 = st.columns(3)
k1.metric(
    "Jumlah Pasangan Media Terhubung",
    f"{len(agg):,}",
    help="Banyaknya pasangan (media pemula -> media pengikut) yang memenuhi batas minimal.",
)
k2.metric(
    "Media yang Tampil di Grafik",
    f"{len(set(top_edges['source_domain']).union(top_edges['amplifier_domain'])):,}",
)
k3.metric(
    "Kerja Sama Liputan Terbanyak",
    f"{int(top_edges['co_coverage_count'].max()):,} kali",
)

# Build PyVis Graph
G = nx.DiGraph()
for _, r in top_edges.iterrows():
    G.add_edge(
        r["source_domain"],
        r["amplifier_domain"],
        value=int(r["co_coverage_count"]),
        title=f"{r['source_domain']} → {r['amplifier_domain']}: {int(r['co_coverage_count'])} berita viral bersama",
    )

net = Network(height="540px", width="100%", directed=True, bgcolor="#0e1117", font_color="white")
net.from_nx(G)
net.barnes_hut(gravity=-4000, central_gravity=0.3, spring_length=140)
html_graph = net.generate_html()
components.html(html_graph, height=560, scrolling=False)
st.caption("Tips: Anda dapat menggeser titik media, memperbesar/memperkecil (scroll), atau mengarahkan kursor ke garis panah untuk melihat detail jumlah berita.")

c1, c2 = st.columns(2)
with c1:
    top_orig = (
        agg.groupby("source_domain", as_index=False)["co_coverage_count"]
        .sum()
        .sort_values("co_coverage_count", ascending=False)
        .head(12)
    )
    fig_orig = px.bar(
        top_orig.sort_values("co_coverage_count"),
        x="co_coverage_count",
        y="source_domain",
        orientation="h",
        title="12 Media yang Paling Sering Menjadi Pemicu Awal Isu Viral",
        labels={"co_coverage_count": "Total Keterlibatan Viral", "source_domain": "Media Pemula"},
        color_discrete_sequence=["#d62728"],
        height=380,
    )
    st.plotly_chart(fig_orig, use_container_width=True)

with c2:
    top_amp = (
        agg.groupby("amplifier_domain", as_index=False)["co_coverage_count"]
        .sum()
        .sort_values("co_coverage_count", ascending=False)
        .head(12)
    )
    fig_amp = px.bar(
        top_amp.sort_values("co_coverage_count"),
        x="co_coverage_count",
        y="amplifier_domain",
        orientation="h",
        title="12 Media yang Paling Aktif Ikut Meliput Isu Viral",
        labels={"co_coverage_count": "Total Liputan Lanjutan", "amplifier_domain": "Media Pengikut"},
        color_discrete_sequence=["#1f77b4"],
        height=380,
    )
    st.plotly_chart(fig_amp, use_container_width=True)
