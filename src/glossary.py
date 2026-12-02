"""Plain-language Indonesian glossary, GDELT 2.0 / CAMEO codebook reference, and feature guide."""

GDELT_URL = "https://gdeltproject.org/"
GDELT_CODEBOOK_REF = "GDELT Event Database Data Format Codebook V2.0 (19 Februari 2015)"

# Mapping kode wilayah ADM1 Indonesia (FIPS 10-4) yang terverifikasi di dataset
ADM1_LABELS: dict[str, str] = {
    "ID": "Indonesia (Tingkat Nasional)",
    "ID00": "Indonesia (Wilayah Umum / Tidak Spesifik)",
    "ID01": "Aceh",
    "ID04": "DKI Jakarta",
    "ID07": "Jawa Tengah",
    "ID08": "Jawa Timur",
    "ID10": "DI Yogyakarta",
    "ID25": "Sumatera Selatan",
    "ID26": "Sumatera Utara",
    "ID30": "Jawa Barat",
    "ID37": "Riau",
    "UNKNOWN": "Wilayah Tidak Diketahui",
}

QUAD_CLASS_LABELS: dict[int, str] = {
    1: "1 — Kerja Sama Lisan (Verbal Cooperation: pernyataan positif, ajakan, pertemuan)",
    2: "2 — Kerja Sama Nyata (Material Cooperation: bantuan, perjanjian resmi, aksi bersama)",
    3: "3 — Konflik Lisan (Verbal Conflict: kritik, protes, tuntutan, penolakan)",
    4: "4 — Konflik Nyata (Material Conflict: unjuk rasa, penangkapan, sanksi, bentrokan)",
}

GEO_TYPE_LABELS: dict[int, str] = {
    1: "1 — Tingkat Negara (COUNTRY)",
    2: "2 — Negara Bagian AS (USSTATE)",
    3: "3 — Kota di AS (USCITY)",
    4: "4 — Kota / Titik Lokasi di Luar AS (WORLDCITY)",
    5: "5 — Provinsi / Wilayah Tingkat-1 di Luar AS (WORLDSTATE)",
}

ACTOR_TYPE_LABELS: dict[str, str] = {
    "NONE": "Tidak Tercatat / Umum",
    "GOV": "GOV — Pemerintah / Pejabat Eksekutif",
    "COP": "COP — Kepolisian / Aparat Keamanan",
    "BUS": "BUS — Pelaku Bisnis / Korporasi",
    "CVL": "CVL — Warga Sipil / Masyarakat",
    "JUD": "JUD — Lembaga Peradilan / Hukum",
    "EDU": "EDU — Pendidikan / Akademisi",
    "ELI": "ELI — Elite Politik / Tokoh Publik",
    "MED": "MED — Media / Jurnalis",
    "LAB": "LAB — Buruh / Serikat Pekerja",
    "MIL": "MIL — Militer / Pertahanan",
    "LEG": "LEG — Legislatif / Parlemen (DPR)",
    "OPP": "OPP — Oposisi Politik",
    "HLH": "HLH — Kesehatan / Tenaga Medis",
    "AGR": "AGR — Pertanian / Petani",
    "NGO": "NGO — Organisasi Non-Pemerintah / LSM",
    "IGO": "IGO — Organisasi Antar-Pemerintah",
    "REL": "REL — Tokoh / Lembaga Keagamaan",
    "SPY": "SPY — Intelijen",
    "REF": "REF — Pengungsi",
}

EVENT_ROOT_LABELS: dict[str, str] = {
    "01": "01 — Membuat Pernyataan Publik",
    "02": "02 — Mengimbau / Meminta (Appeal)",
    "03": "03 — Menyatakan Niat Bekerja Sama",
    "04": "04 — Konsultasi / Pertemuan / Kunjungan",
    "05": "05 — Kerja Sama Diplomatik / Dukungan",
    "06": "06 — Kerja Sama Material / Bantuan",
    "07": "07 — Pemberian Bantuan / Perlindungan",
    "08": "08 — Mengalah / Menghentikan Aksi",
    "09": "09 — Penyelidikan / Investigasi",
    "10": "10 — Menuntut / Mendesak",
    "11": "11 — Tidak Setuju / Mengkritik / Menolak",
    "12": "12 — Menolak Permintaan / Menyangkal",
    "13": "13 — Mengancam",
    "14": "14 — Protes / Demonstrasi",
    "15": "15 — Pamer Kekuatan Militer/Polisi",
    "16": "16 — Mengurangi Hubungan",
    "17": "17 — Tindakan Paksa / Penangkapan / Sanksi",
    "18": "18 — Serangan / Kekerasan",
    "19": "19 — Pertempuran / Bentrokan Bersenjata",
    "20": "20 — Kekerasan Massal Ekstrem",
}

# Penjelasan 33 fitur model + V2Themes + target untuk khalayak umum
FEATURE_GLOSSARY: list[dict[str, str]] = [
    # Target
    {
        "fitur": "id_domains_24h",
        "nama_ramah": "Jumlah Media Peliput dalam 24 Jam",
        "kategori": "Target Prediksi",
        "arti": "Banyaknya situs/domain berita berbeda yang ikut memberitakan peristiwa yang sama dalam waktu 24 jam sejak berita pertama terbit.",
        "kegunaan": "Menjadi ukuran utama apakah suatu isu berhasil menyebar luas ke banyak redaksi media atau hanya berhenti di satu media.",
        "sumber": "GDELT Mentions Table (agregasi MentionSourceName unik <= 24 jam)",
    },
    {
        "fitur": "is_viral",
        "nama_ramah": "Status Berita Viral (Target: Ya/Tidak)",
        "kategori": "Target Prediksi",
        "arti": "Bernilai 1 (Viral) jika berita diliput oleh minimal 8 domain media berbeda dalam 24 jam, dan 0 jika kurang dari 8.",
        "kegunaan": "Menjadi label target yang diprediksi oleh model AI sesaat setelah artikel terbit.",
        "sumber": "Definisi riset (threshold >= 8 domain di GDELT Mentions)",
    },
    # Teks & Judul URL
    {
        "fitur": "clean_slug_text",
        "nama_ramah": "Kata Kunci Judul (dari Slug URL)",
        "kategori": "Isi & Judul Berita",
        "arti": "Potongan kata-kata inti di bagian akhir tautan berita (contoh: 'prabowo minta evaluasi subsidi energi') yang berfungsi sebagai pengganti judul.",
        "kegunaan": "Membantu AI mengenali topik spesifik, nama kebijakan, atau kata pemicu yang sering menarik perhatian media lain.",
        "sumber": "GDELT Events (SOURCEURL) — diekstrak saat pembersihan teks",
    },
    {
        "fitur": "slug_char_len",
        "nama_ramah": "Panjang Karakter Judul URL",
        "kategori": "Isi & Judul Berita",
        "arti": "Jumlah huruf/karakter pada bagian slug tautan berita.",
        "kegunaan": "Judul yang terlalu pendek atau terlalu panjang sering menggambarkan jenis artikel yang berbeda (berita singkat vs. liputan mendalam).",
        "sumber": "Turunan dari SOURCEURL",
    },
    {
        "fitur": "slug_has_number",
        "nama_ramah": "Apakah Judul Mengandung Angka",
        "kategori": "Isi & Judul Berita",
        "arti": "Penanda Ya (1) atau Tidak (0) apakah ada angka di dalam tautan judul (misalnya nominal anggaran, tanggal, atau nomor undang-undang).",
        "kegunaan": "Berita berbasis angka atau pasal aturan tertentu kerap menjadi rujukan media lain.",
        "sumber": "Turunan dari SOURCEURL",
    },
    {
        "fitur": "slug_has_quote_cue",
        "nama_ramah": "Apakah Judul Berisi Kutipan Pernyataan",
        "kategori": "Isi & Judul Berita",
        "arti": "Penanda apakah judul mengandung kata kutipan seperti 'kata', 'ujar', 'sebut', 'tegas', 'ungkap', 'klaim', 'kritik', atau 'bantah'.",
        "kegunaan": "Pernyataan langsung tokoh publik sering memicu berita lanjutan atau tanggapan dari pihak lain.",
        "sumber": "Turunan dari SOURCEURL",
    },
    # Aktor & Sumber
    {
        "fitur": "source_domain",
        "nama_ramah": "Situs Media Penerbit Awal",
        "kategori": "Aktor & Sumber Media",
        "arti": "Nama domain media daring yang pertama kali memublikasikan artikel tersebut (misalnya kompas.com, antaranews.com, detik.com).",
        "kegunaan": "Media besar atau kantor berita nasional cenderung lebih sering dijadikan acuan liputan oleh media lain.",
        "sumber": "GDELT Events (SOURCEURL)",
    },
    {
        "fitur": "primary_actor1_name",
        "nama_ramah": "Nama Aktor Utama",
        "kategori": "Aktor & Sumber Media",
        "arti": "Nama tokoh, negara, atau lembaga utama yang melakukan aksi dalam berita. Aktor yang jarang muncul (<30 kali) dikelompokkan menjadi RARE_ACTOR.",
        "kegunaan": "Tokoh kunci (seperti presiden, menteri, atau lembaga negara) memiliki daya tarik berita jauh lebih tinggi.",
        "sumber": "GDELT Events (Actor1Name — kamus CAMEO/TABARI)",
    },
    {
        "fitur": "primary_actor1_type",
        "nama_ramah": "Peran / Kategori Aktor Utama",
        "kategori": "Aktor & Sumber Media",
        "arti": "Kategori peran aktor utama menurut kode CAMEO 3 huruf (misalnya GOV=Pemerintah, COP=Polisi, BUS=Bisnis, LEG=Parlemen).",
        "kegunaan": "Berita yang melibatkan aktor pemerintah (GOV) terbukti memiliki peluang viral 1,63x lebih tinggi dari rata-rata.",
        "sumber": "GDELT Events (Actor1Type1Code, Codebook V2.0 hal. 3)",
    },
    {
        "fitur": "primary_actor2_type",
        "nama_ramah": "Peran / Kategori Aktor Kedua",
        "kategori": "Aktor & Sumber Media",
        "arti": "Kategori peran pihak kedua yang menjadi sasaran atau lawan interaksi Aktor 1 dalam berita.",
        "kegunaan": "Menunjukkan konteks interaksi antar-pihak (misalnya pemerintah berhadapan dengan parlemen, bisnis, atau warga).",
        "sumber": "GDELT Events (Actor2Type1Code, Codebook V2.0 hal. 4)",
    },
    {
        "fitur": "is_cross_actor",
        "nama_ramah": "Interaksi Lintas Peran Aktor",
        "kategori": "Aktor & Sumber Media",
        "arti": "Bernilai 1 jika Aktor 1 dan Aktor 2 memiliki jenis peran yang berbeda dan keduanya teridentifikasi.",
        "kegunaan": "Membedakan berita pernyataan tunggal dari berita interaksi antar-pihak yang berbeda peran.",
        "sumber": "Turunan dari Actor1Type1Code & Actor2Type1Code",
    },
    {
        "fitur": "has_foreign_actor",
        "nama_ramah": "Melibatkan Pihak Asing",
        "kategori": "Aktor & Sumber Media",
        "arti": "Bernilai 1 jika salah satu aktor memiliki afiliasi negara selain Indonesia (bukan IDN).",
        "kegunaan": "Membantu membedakan isu diplomasi/internasional dari isu politik murni dalam negeri.",
        "sumber": "GDELT Events (Actor1CountryCode & Actor2CountryCode)",
    },
    # Jenis Peristiwa, Lokasi & Emosi GKG
    {
        "fitur": "primary_event_code",
        "nama_ramah": "Kode Aksi Peristiwa (CAMEO)",
        "kategori": "Peristiwa & Lokasi",
        "arti": "Kode tindakan spesifik menurut taksonomi CAMEO (misalnya 010=Pernyataan publik, 043=Kunjungan/pertemuan, 173=Penangkapan).",
        "kegunaan": "Menjelaskan jenis kejadian nyata apa yang diberitakan (apakah sekadar komentar, pertemuan resmi, atau tindakan hukum).",
        "sumber": "GDELT Events (EventCode, Codebook V2.0 hal. 4)",
    },
    {
        "fitur": "primary_event_root",
        "nama_ramah": "Kelompok Besar Jenis Peristiwa",
        "kategori": "Peristiwa & Lokasi",
        "arti": "2 digit awal dari kode CAMEO yang mengelompokkan peristiwa ke 20 kategori besar (misalnya 01=Pernyataan, 14=Protes).",
        "kegunaan": "Memberikan gambaran kategori peristiwa yang lebih umum agar model tetap akurat meski kode spesifik jarang muncul.",
        "sumber": "GDELT Events (EventRootCode, Codebook V2.0 hal. 4)",
    },
    {
        "fitur": "primary_quad_class",
        "nama_ramah": "Klasifikasi Utama Interaksi (QuadClass)",
        "kategori": "Peristiwa & Lokasi",
        "arti": "Pengelompokan tertinggi CAMEO menjadi 4 kelas: 1=Kerja Sama Lisan, 2=Kerja Sama Nyata, 3=Konflik Lisan, 4=Konflik Nyata.",
        "kegunaan": "Di data politik Indonesia, berita kelas 1 (Kerja Sama Lisan/kebijakan) paling banyak memicu liputan luas dibanding konflik lokal.",
        "sumber": "GDELT Events (QuadClass, Codebook V2.0 hal. 4–5)",
    },
    {
        "fitur": "primary_goldstein",
        "nama_ramah": "Skor Dampak Stabilitas (Goldstein)",
        "kategori": "Peristiwa & Lokasi",
        "arti": "Skor teoretis dari -10 (sangat mengganggu stabilitas, seperti bentrokan) hingga +10 (sangat menstabilkan, seperti kerja sama).",
        "kegunaan": "Mengukur bobot dampak politik suatu jenis peristiwa berdasarkan teori hubungan internasional.",
        "sumber": "GDELT Events (GoldsteinScale, Codebook V2.0 hal. 5)",
    },
    {
        "fitur": "abs_goldstein",
        "nama_ramah": "Besar Intensitas Peristiwa (|Goldstein|)",
        "kategori": "Peristiwa & Lokasi",
        "arti": "Nilai mutlak (positif) dari skor Goldstein untuk melihat seberapa ekstrem peristiwanya tanpa membedakan positif atau negatif.",
        "kegunaan": "Membantu model melihat tingkat kehebohan/intensitas aksi politik.",
        "sumber": "Turunan dari GoldsteinScale",
    },
    {
        "fitur": "n_extracted_events",
        "nama_ramah": "Jumlah Peristiwa dalam Satu Artikel",
        "kategori": "Peristiwa & Lokasi",
        "arti": "Berapa banyak kejadian terpisah yang berhasil diekstrak GDELT dari satu halaman berita yang sama.",
        "kegunaan": "Artikel rekap/rangkuman biasanya punya banyak event dan cenderung kurang viral dibanding berita fokus pada satu isu tajam.",
        "sumber": "Agregasi GDELT Events per clean_url",
    },
    {
        "fitur": "has_root_event",
        "nama_ramah": "Muncul di Paragraf Pembuka",
        "kategori": "Peristiwa & Lokasi",
        "arti": "Bernilai 1 jika peristiwa utama ditemukan di paragraf awal artikel (lead paragraph).",
        "kegunaan": "Peristiwa di paragraf pembuka menandakan topik inti berita, bukan sekadar informasi pelengkap di akhir tulisan.",
        "sumber": "GDELT Events (IsRootEvent, Codebook V2.0 hal. 4)",
    },
    {
        "fitur": "primary_adm1_code",
        "nama_ramah": "Kode Provinsi / Wilayah (ADM1)",
        "kategori": "Peristiwa & Lokasi",
        "arti": "Kode wilayah tingkat provinsi tempat kejadian berlangsung menurut standar FIPS 10-4 (misalnya ID04=DKI Jakarta, ID30=Jawa Barat).",
        "kegunaan": "Isu yang terjadi di pusat pemerintahan (Jakarta/nasional) lebih sering diangkat serentak secara nasional dibanding isu lokal daerah.",
        "sumber": "GDELT Events (ActionGeo_ADM1Code, Codebook V2.0 hal. 7)",
    },
    {
        "fitur": "primary_geo_type",
        "nama_ramah": "Tingkat Ketajaman Lokasi",
        "kategori": "Peristiwa & Lokasi",
        "arti": "Menunjukkan seberapa spesifik lokasi terdeteksi: 1=Tingkat Negara, 4=Kota/Titik Lokasi, 5=Tingkat Provinsi.",
        "kegunaan": "Membedakan berita kebijakan berskala nasional vs. kejadian yang spesifik terjadi di kota tertentu.",
        "sumber": "GDELT Events (ActionGeo_Type, Codebook V2.0 hal. 7)",
    },
    # Tema & Emosi GKG
    {
        "fitur": "primary_lead_theme",
        "nama_ramah": "Tema Utama Pembuka Berita",
        "kategori": "Tema & Emosi Artikel",
        "arti": "Tema utama dari GDELT Global Knowledge Graph (GKG) yang muncul pada 600 karakter awal artikel. Tema langka (<50) menjadi OTHER_THEME.",
        "kegunaan": "Mengklasifikasikan pokok bahasan berita (misalnya pemilu, korupsi, pajak, legislasi) secara terstruktur.",
        "sumber": "GDELT GKG (V2Themes, offset <= 600 karakter)",
    },
    {
        "fitur": "V2Themes",
        "nama_ramah": "Daftar Lengkap Tema Artikel (untuk Neural Network)",
        "kategori": "Tema & Emosi Artikel",
        "arti": "Rangkaian seluruh label tema dari GDELT GKG (hingga 45 tema) yang dibaca khusus oleh Model Multi-Modal MLP menggunakan IDF-weighted bag-of-embedding.",
        "kegunaan": "Membuat Neural Network tetap bisa menangkap sinyal isu meski aktor utamanya baru atau jarang muncul (RARE_ACTOR).",
        "sumber": "GDELT GKG (V2Themes)",
    },
    {
        "fitur": "gkg_tone",
        "nama_ramah": "Nada Sentimen Artikel (Tone)",
        "kategori": "Tema & Emosi Artikel",
        "arti": "Skor sentimen keseluruhan teks berita (negatif berarti bernada kritik/konflik/bencana, positif berarti bernada optimis/dukungan, 0=netral).",
        "kegunaan": "Membantu membedakan nada pemberitaan (berita kebijakan netral/positif vs. konflik/krisis bernada sangat negatif).",
        "sumber": "GDELT GKG (V2Tone komponen ke-1)",
    },
    {
        "fitur": "abs_gkg_tone",
        "nama_ramah": "Kekuatan Emosi Artikel (|Tone|)",
        "kategori": "Tema & Emosi Artikel",
        "arti": "Nilai mutlak dari skor sentimen, menunjukkan seberapa kuat muatan emosi tulisan (positif maupun negatif).",
        "kegunaan": "Mengukur apakah gaya penulisan berita cenderung datar/faktual atau sangat emosional.",
        "sumber": "Turunan dari GDELT GKG (V2Tone)",
    },
    {
        "fitur": "gkg_activity_ref",
        "nama_ramah": "Kepadatan Kata Kerja/Aksi (Activity Density)",
        "kategori": "Tema & Emosi Artikel",
        "arti": "Persentase kata-kata yang menggambarkan aktivitas/tindakan nyata dalam teks artikel (GCAM Activity Reference Density).",
        "kegunaan": "Menggambarkan gaya berita apakah berupa liputan aksi cepat di lapangan atau artikel opini/analisis.",
        "sumber": "GDELT GKG (V2Tone komponen ke-5)",
    },
    {
        "fitur": "gkg_self_ref",
        "nama_ramah": "Kepadatan Referensi Diri/Grup",
        "kategori": "Tema & Emosi Artikel",
        "arti": "Persentase kata ganti atau rujukan kelompok/diri (seperti 'kami', 'kita', 'mereka') di dalam artikel.",
        "kegunaan": "Membedakan berita pernyataan langsung/pidato dari berita laporan objektif biasa.",
        "sumber": "GDELT GKG (V2Tone komponen ke-6)",
    },
    {
        "fitur": "gkg_word_count",
        "nama_ramah": "Jumlah Kata Artikel",
        "kategori": "Tema & Emosi Artikel",
        "arti": "Perkiraan total kata di dalam badan artikel berita.",
        "kegunaan": "Berita pendek cepat (breaking news) memiliki pola penyebaran berbeda dengan artikel ulasan panjang.",
        "sumber": "GDELT GKG (V2Tone komponen ke-7)",
    },
    {
        "fitur": "has_amounts",
        "nama_ramah": "Memuat Angka / Nominal Kuantitatif",
        "kategori": "Tema & Emosi Artikel",
        "arti": "Penanda apakah di dalam isi berita tercatat angka jumlah, anggaran, atau metrik kuantitatif oleh GDELT.",
        "kegunaan": "Berita kebijakan anggaran, subsidi, atau survei biasanya memuat angka konkret.",
        "sumber": "GDELT GKG (V2Amounts)",
    },
    # Momentum Ekosistem & Rekam Jejak
    {
        "fitur": "dayofweek_wib",
        "nama_ramah": "Hari Terbit (WIB)",
        "kategori": "Momentum & Waktu",
        "arti": "Angka hari terbit artikel (1=Minggu hingga 7=Sabtu dalam zona waktu WIB).",
        "kegunaan": "Menangkap siklus kerja redaksi media antara hari kerja (Senin–Jumat) dan akhir pekan.",
        "sumber": "GDELT Events (DATEADDED dikonversi ke Asia/Jakarta)",
    },
    {
        "fitur": "is_weekend",
        "nama_ramah": "Terbit di Akhir Pekan",
        "kategori": "Momentum & Waktu",
        "arti": "Bernilai 1 jika berita terbit pada hari Sabtu atau Minggu, dan 0 pada hari kerja.",
        "kegunaan": "Aktivitas politik formal dan laju liputan serentak media cenderung lebih rendah di akhir pekan.",
        "sumber": "Turunan dari DATEADDED (Asia/Jakarta)",
    },
    {
        "fitur": "eco_vol_prev_6h",
        "nama_ramah": "Kepadatan Berita Nasional (6 Jam Terakhir)",
        "kategori": "Momentum & Waktu",
        "arti": "Total berita politik Indonesia yang terbit dari seluruh media dalam 6 jam sebelum artikel ini muncul.",
        "kegunaan": "Mengukur tingkat persaingan informasi: saat arus berita sangat padat, satu berita baru lebih sulit mendominasi perhatian redaksi.",
        "sumber": "Rolling window (t - 6 jam s.d. t - 1 detik), bebas data leakage",
    },
    {
        "fitur": "actor1_burst_prev_24h",
        "nama_ramah": "Lonjakan Pemberitaan Aktor (24 Jam Terakhir)",
        "kategori": "Momentum & Waktu",
        "arti": "Berapa banyak berita lain yang sudah membahas aktor utama yang sama dalam 24 jam sebelum artikel ini terbit.",
        "kegunaan": "Salah satu sinyal terkuat! Jika seorang tokoh sedang ramai dibahas dalam 24 jam terakhir, berita baru tentangnya lebih mudah ikut viral.",
        "sumber": "Rolling window per aktor (t - 24 jam s.d. t - 1 detik)",
    },
    {
        "fitur": "theme_burst_prev_6h",
        "nama_ramah": "Lonjakan Tema Serupa (6 Jam Terakhir)",
        "kategori": "Momentum & Waktu",
        "arti": "Berapa banyak berita lain dengan tema utama yang sama dalam 6 jam terakhir.",
        "kegunaan": "Menunjukkan apakah topik ini sedang menjadi gelombang pembahasan hangat lintas redaksi.",
        "sumber": "Rolling window per tema (t - 6 jam s.d. t - 1 detik)",
    },
    {
        "fitur": "domain_prev_articles",
        "nama_ramah": "Total Arsip Historis Media Ini",
        "kategori": "Rekam Jejak Media",
        "arti": "Jumlah seluruh berita politik yang pernah diterbitkan oleh domain media ini sebelum artikel ini muncul.",
        "kegunaan": "Membedakan media besar yang rutin terbit ribuan kali vs. portal kecil/baru.",
        "sumber": "Akumulasi historis per source_domain (sebelum waktu t)",
    },
    {
        "fitur": "domain_hist_viral_rate",
        "nama_ramah": "Tingkat Viral Historis Media",
        "kategori": "Rekam Jejak Media",
        "arti": "Persentase berita dari media ini di masa lalu yang berhasil menjadi viral (>=8 media). Bernilai -1 jika media masih baru (<10 artikel).",
        "kegunaan": "Mengukur seberapa kuat 'pengaruh' atau reputasi historis media pengunggah pertama dalam memicu media lain ikut meliput.",
        "sumber": "Rata-rata kumulatif historis per source_domain (sebelum waktu t)",
    },
]

FEATURE_MAP: dict[str, dict[str, str]] = {item["fitur"]: item for item in FEATURE_GLOSSARY}

GDELT_CORE_TABLES: list[dict[str, str]] = [
    {
        "istilah": "GDELT Project (gdeltproject.org)",
        "arti": "Basis data terbuka global yang memantau berita cetak, siaran, dan media daring dari seluruh dunia dalam lebih dari 100 bahasa dan diperbarui setiap 15 menit.",
        "peran_di_proyek": "Menjadi sumber data mentah berita politik Indonesia periode 2019–2026 (total 929.764 artikel unik).",
    },
    {
        "istilah": "GDELT Event Database (Tabel Events)",
        "arti": "Tabel terstruktur yang mencatat 'siapa melakukan apa terhadap siapa, di mana, dan kapan' menggunakan taksonomi CAMEO (Codebook V2.0 hal. 2–8).",
        "peran_di_proyek": "Menyediakan data aktor (Actor1/Actor2), jenis aksi (EventCode, QuadClass, GoldsteinScale), lokasi (ADM1, Geo_Type), dan waktu terbit (DATEADDED).",
    },
    {
        "istilah": "GDELT Mentions Table (Tabel Mentions)",
        "arti": "Fitur baru di GDELT 2.0 yang mencatat setiap kali sebuah peristiwa disebut ulang oleh media mana pun beserta waktu dan nama medianya (Codebook V2.0 hal. 8–11).",
        "peran_di_proyek": "Digunakan untuk menghitung berapa banyak media unik yang ikut meliput isu yang sama dalam 1, 3, 6, dan 24 jam (membentuk target viral >= 8 media).",
    },
    {
        "istilah": "GDELT Global Knowledge Graph (Tabel GKG)",
        "arti": "Tabel analisis teks mendalam yang mengekstrak tema pembicaraan (V2Themes), nama orang, organisasi, angka, serta skor nada emosi/sentimen (V2Tone).",
        "peran_di_proyek": "Memberikan konteks isi tulisan artikel agar model tidak hanya tahu 'siapa dan di mana', tetapi juga 'topik dan nada beritanya'.",
    },
    {
        "istilah": "DATEADDED vs. SQLDATE",
        "arti": "SQLDATE mencatat tanggal harian kejadian, sedangkan DATEADDED mencatat waktu persis (per 15 menit dalam zona UTC) saat GDELT pertama kali mendeteksi berita (Codebook V2.0 hal. 2 & 8).",
        "peran_di_proyek": "Seluruh fitur momentum dihitung berdasarkan DATEADDED yang dikonversi ke WIB (UTC+7) agar urutan waktu akurat dan bebas kebocoran masa depan.",
    },
    {
        "istilah": "TranslationInfo (srclc:ind)",
        "arti": "Penanda bahasa sumber asli artikel (ISO 639-2) sebelum diterjemahkan mesin GDELT Translingual (Codebook V2.0 hal. 11).",
        "peran_di_proyek": "Memastikan hanya artikel berbahasa asli Indonesia (srclc:ind) yang masuk ke riset ini.",
    },
]

ML_TERMS_GLOSSARY: list[dict[str, str]] = [
    {
        "istilah": "CatBoost v2 (Model Tabel & Teks)",
        "arti": "Model AI berbasis pohon keputusan (Gradient Boosted Decision Trees) yang sangat kuat mengolah data tabel (kategori media, aktor, angka momentum) serta teks pendek judul.",
        "cara_baca": "Menghasilkan skor peluang 0%–100% dan dapat dijelaskan per faktor lewat grafik SHAP.",
    },
    {
        "istilah": "Model Multi-Modal MLP (PyTorch)",
        "arti": "Model jaringan saraf tiruan multi-modal yang menggabungkan tiga jalur input: (1) IDF-weighted bag-of-embedding untuk judul dan tema yang memiliki banyak variasi/kardinalitas tinggi, (2) entity embedding untuk aktor dan kategori, serta (3) linear projection untuk fitur numerik yang sudah di-scaling. Hasil ketiganya lalu diproses menggunakan MLP.",
        "cara_baca": "Unggul menangkap pola dari topik, judul, atau aktor langka (RARE_ACTOR) yang sering terlewat oleh model pohon keputusan.",
    },
    {
        "istilah": "Ensemble Blend (Gabungan 50-50)",
        "arti": "Rata-rata tertimbang (50% CatBoost + 50% Model Multi-Modal MLP) untuk menggabungkan kekuatan pembacaan tabel/aktor dan pembacaan pola embedding.",
        "cara_baca": "Terbukti memiliki akurasi peringkat dan kalibrasi terbaik dibanding memakai satu model saja.",
    },
    {
        "istilah": "PR-AUC (Precision-Recall Area Under Curve)",
        "arti": "Metrik utama untuk kasus langka (berita viral hanya ~0,7%–0,86%). Mengukur seberapa tepat AI menemukan berita viral tanpa terlalu banyak alarm palsu.",
        "cara_baca": "Makin tinggi makin baik. Skor acak/tebak-tebakan hanya 0,00707; sistem gabungan kita mencapai ~0,38 (lebih dari 50x lipat tebakan acak).",
    },
    {
        "istilah": "ROC-AUC",
        "arti": "Mengukur kemampuan model membedakan berita viral vs. tidak viral secara umum (0,50 = tebakan acak, 1,00 = sempurna).",
        "cara_baca": "Skor ~0,95 berarti dalam 95% pasangan berita acak, berita viral mendapat skor lebih tinggi dari yang tidak viral.",
    },
    {
        "istilah": "Brier Score & Kalibrasi Probabilitas",
        "arti": "Mengukur seberapa jujur angka persentase prediksi model terhadap kenyataan (misalnya jika model memprediksi 10%, apakah memang sekitar 10% yang benar-benar viral?).",
        "cara_baca": "Makin kecil Brier Score makin baik (artinya angka probabilitas model bisa langsung dipercaya tanpa perlu dikali/dibagi ulang).",
    },
    {
        "istilah": "Risk Multiplier (Kelipatan Risiko)",
        "arti": "Perbandingan skor prediksi sebuah berita terhadap rata-rata peluang viral berita biasa (0,86%).",
        "cara_baca": "Contoh: skor 15% berarti 17,4x lipat lebih berpotensi viral dibanding berita politik biasa.",
    },
    {
        "istilah": "SHAP (Penjelasan Faktor Pendorong)",
        "arti": "Metode untuk melihat alasan di balik prediksi AI pada satu berita tertentu: faktor mana yang menaikkan skor dan faktor mana yang menahannya.",
        "cara_baca": "Batang merah (+) berarti mendorong berita jadi viral; batang biru (-) berarti menahan peluang viral.",
    },
    {
        "istilah": "Decile (Kelompok Risiko D1–D10)",
        "arti": "Membagi seluruh artikel menjadi 10 kelompok sama banyak dari skor terendah (D1) sampai 10% skor tertinggi (D10).",
        "cara_baca": "Model yang baik akan mengumpulkan hampir semua berita viral aktual di kelompok D10.",
    },
]


def get_feature_label(col: str) -> str:
    """Return friendly Indonesian label alongside raw feature name."""
    info = FEATURE_MAP.get(col)
    if info:
        return f"{info['nama_ramah']} ({col})"
    return col


def get_feature_help(col: str) -> str:
    """Return concise tooltip text explaining what the feature is and why it matters."""
    info = FEATURE_MAP.get(col)
    if not info:
        return ""
    return f"{info['arti']} — Kegunaan: {info['kegunaan']}"


def format_adm1(code: str) -> str:
    """Format ADM1 code with human-readable region name when known."""
    code_str = str(code).strip()
    name = ADM1_LABELS.get(code_str)
    if name:
        return f"{name} [{code_str}]"
    return f"Wilayah {code_str}"


def format_actor_type(code: str) -> str:
    """Format 3-letter CAMEO ActorType code into plain Indonesian."""
    c = str(code).strip()
    return ACTOR_TYPE_LABELS.get(c, c)
