"""
Q-POIM — Quality-Oriented Post-Onboarding Investment Mentoring
Prototipe situs web pendamping Galeri Investasi (GI) berbasis Streamlit.

Menjalankan:
    pip install streamlit pandas
    streamlit run app.py

Catatan prototipe:
- Data disimpan di file SQLite lokal (qpoim.db).
- "Login" hanya memakai kode peserta/mentor, tanpa kata sandi. Untuk uji coba
  sungguhan, tambahkan autentikasi dan enkripsi data (UU No. 27/2022 tentang PDP).
- Pertanyaan reflektif dibuat dengan aturan sederhana (rule-based). Fungsi
  `pertanyaan_reflektif` bisa diganti model AI, asalkan tetap HANYA bertanya
  dan tidak pernah merekomendasikan efek tertentu.
- Situs ini tidak terhubung ke rekening sekuritas dan tidak memberi rekomendasi.
"""

import sqlite3
from datetime import date, timedelta

import pandas as pd
import streamlit as st

DB_PATH = "qpoim.db"
DURASI_PROGRAM = 90
HARI_POST_TEST = 85
MENTORS = ["Mentor A", "Mentor B", "Mentor C"]
JENIS_KEPUTUSAN = ["Buy", "Sell", "Hold", "No transaction"]
SUMBER = ["Laporan keuangan", "Keterbukaan informasi BEI", "Riset sekuritas",
          "Berita", "Media sosial", "Grup diskusi", "Teman/keluarga"]
ASPEK_RUBRIK = ["Alasan keputusan", "Identifikasi risiko",
                "Pertimbangan alternatif", "Kualitas sumber informasi"]

# Soal pre-test / post-test (konsep dasar, bukan saran investasi)
SOAL = [
    ("Tujuan utama diversifikasi portofolio adalah…",
     ["Menjamin keuntungan", "Mengurangi risiko spesifik satu efek",
      "Meningkatkan frekuensi transaksi", "Menghindari pajak"], 1),
    ("Secara umum, hubungan risiko dan potensi imbal hasil adalah…",
     ["Berbanding lurus", "Berbanding terbalik", "Tidak berhubungan",
      "Selalu sama"], 0),
    ("Tawaran investasi dengan imbal hasil tetap tinggi dan 'tanpa risiko' sebaiknya…",
     ["Segera diikuti", "Dicek legalitasnya di OJK karena berpotensi ilegal",
      "Dibagikan ke teman", "Diikuti dengan dana kecil saja"], 1),
    ("Reksa dana dikelola oleh…",
     ["Bank kustodian", "Manajer investasi", "Bursa Efek Indonesia",
      "Investor sendiri"], 1),
    ("Di Bursa Efek Indonesia, 1 lot saham setara dengan…",
     ["10 lembar", "100 lembar", "500 lembar", "1.000 lembar"], 1),
]

MATERI = {
    "Risiko dan imbal hasil": "Setiap instrumen memiliki risiko. Potensi imbal hasil "
        "yang lebih tinggi umumnya disertai risiko yang lebih tinggi. Kenali risiko "
        "pasar, risiko likuiditas, dan risiko spesifik emiten sebelum memutuskan.",
    "Diversifikasi": "Menyebar dana ke beberapa efek atau instrumen dapat mengurangi "
        "dampak kerugian dari satu efek. Diversifikasi tidak menghilangkan risiko pasar.",
    "Membaca laporan keuangan": "Mulailah dari laporan laba rugi (pendapatan, laba "
        "bersih), neraca (aset, utang, ekuitas), dan arus kas operasi. Bandingkan "
        "antarperiode, bukan satu angka saja.",
    "Mengenali investasi ilegal": "Waspadai janji imbal hasil tetap yang tinggi, "
        "skema rekrutmen anggota, dan entitas yang tidak terdaftar. Periksa izin "
        "di situs atau kontak resmi OJK.",
    "Menulis jurnal keputusan": "Catat alasan, sumber informasi, risiko, alternatif, "
        "dan rencana evaluasi. Keputusan untuk tidak bertransaksi juga keputusan.",
}


# ---------------------------------------------------------------- database
def db():
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.execute("""CREATE TABLE IF NOT EXISTS peserta(
        kode TEXT PRIMARY KEY, mentor TEXT, mulai TEXT,
        pre REAL, post REAL, setuju INTEGER)""")
    con.execute("""CREATE TABLE IF NOT EXISTS jurnal(
        id INTEGER PRIMARY KEY AUTOINCREMENT, kode TEXT, tanggal TEXT,
        keputusan TEXT, efek TEXT, alasan TEXT, sumber TEXT, risiko TEXT,
        alternatif TEXT, rencana TEXT, kelengkapan REAL, pertanyaan TEXT,
        r1 INTEGER, r2 INTEGER, r3 INTEGER, r4 INTEGER, catatan TEXT,
        ditinjau INTEGER DEFAULT 0)""")
    return con


def q(sql, params=()):
    con = db()
    df = pd.read_sql_query(sql, con, params=params)
    con.close()
    return df


def run(sql, params=()):
    con = db()
    con.execute(sql, params)
    con.commit()
    con.close()


# ---------------------------------------------------------------- logika
def hari_ke(mulai: str) -> int:
    return (date.today() - date.fromisoformat(mulai)).days


def kelengkapan(entri: dict) -> float:
    kolom = ["efek", "alasan", "sumber", "risiko", "alternatif", "rencana"]
    terisi = sum(1 for k in kolom if str(entri.get(k, "")).strip())
    return round(terisi / len(kolom), 2)


def pertanyaan_reflektif(entri: dict) -> str:
    """Hanya mengajukan pertanyaan; tidak menilai dan tidak merekomendasikan."""
    alasan = entri["alasan"].lower()
    sumber = entri["sumber"]
    if not entri["risiko"].strip():
        return "Apa yang bisa membuat keputusan ini merugikan, dan seberapa besar kerugian yang siap Anda tanggung?"
    if not entri["alternatif"].strip():
        return "Pilihan lain apa yang sempat Anda pertimbangkan, dan mengapa tidak dipilih?"
    if not entri["rencana"].strip():
        return "Kapan dan dengan kondisi apa Anda akan meninjau ulang keputusan ini?"
    if any(k in alasan for k in ["grup", "teman", "influencer", "viral", "katanya"]):
        return "Informasi apa yang sudah Anda periksa sendiri, di luar pendapat orang lain?"
    if any(k in alasan for k in ["pasti", "dijamin", "cepat untung"]):
        return "Bukti apa yang mendukung keyakinan itu, dan apa yang bisa membuatnya keliru?"
    if sumber and set(sumber.split(", ")) <= {"Media sosial", "Grup diskusi", "Teman/keluarga"}:
        return "Sumber primer apa (laporan keuangan, keterbukaan informasi) yang bisa Anda cek untuk keputusan ini?"
    if entri["keputusan"] == "No transaction":
        return "Informasi apa yang Anda tunggu sebelum memutuskan ulang?"
    return "Jika kondisi berubah berlawanan dengan perkiraan Anda, apa yang akan Anda lakukan?"


def isi_data_contoh():
    run("DELETE FROM peserta")
    run("DELETE FROM jurnal")
    mulai = (date.today() - timedelta(days=47)).isoformat()
    contoh = [("P-01", "Mentor A", 61), ("P-02", "Mentor A", 44),
              ("P-03", "Mentor B", 38), ("P-04", "Mentor B", 57),
              ("P-05", "Mentor C", 49), ("P-06", "Mentor C", 66)]
    for kode, mentor, pre in contoh:
        run("INSERT INTO peserta VALUES (?,?,?,?,?,1)", (kode, mentor, mulai, pre, None))
    entri = [
        ("P-01", "Buy", "[KODE EFEK]", "Kinerja laba tiga tahun naik stabil", "Laporan keuangan",
         "Harga bisa turun bila pasar melemah", "Menunda dan menabung dulu", "Tinjau saat laporan kuartal terbit", (3, 3, 4, 3)),
        ("P-02", "No transaction", "[KODE EFEK]", "Belum memahami laporan keuangan emiten", "Laporan keuangan, Keterbukaan informasi BEI",
         "Harga bisa naik lebih dulu", "Membeli sebagian kecil", "", None),
        ("P-03", "Buy", "[KODE EFEK]", "Ikut rekomendasi grup", "Grup diskusi", "", "", "", None),
        ("P-04", "Hold", "[KODE EFEK]", "Tujuan jangka panjang belum berubah", "Laporan keuangan, Berita",
         "Penurunan harga berlanjut", "Menjual sebagian", "Tinjau ulang dalam 1 bulan", (3, 3, 2, 3)),
        ("P-06", "Hold", "[KODE EFEK]", "Harga turun 12%, menunggu pulih", "Media sosial", "", "Menjual", "", None),
    ]
    for kode, kep, efek, alasan, sumber, risiko, alt, rencana, skor in entri:
        e = dict(keputusan=kep, efek=efek, alasan=alasan, sumber=sumber,
                 risiko=risiko, alternatif=alt, rencana=rencana)
        r = skor or (None, None, None, None)
        run("""INSERT INTO jurnal(kode,tanggal,keputusan,efek,alasan,sumber,risiko,alternatif,
               rencana,kelengkapan,pertanyaan,r1,r2,r3,r4,catatan,ditinjau)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (kode, date.today().isoformat(), kep, efek, alasan, sumber, risiko, alt, rencana,
             kelengkapan(e), pertanyaan_reflektif(e), *r, "", 1 if skor else 0))


def form_tes(kode: str, jenis: str):
    st.subheader(f"{jenis.capitalize()}-test")
    with st.form(f"tes_{jenis}"):
        jawaban = [st.radio(s, opsi, index=None, key=f"{jenis}_{i}")
                   for i, (s, opsi, _) in enumerate(SOAL)]
        if st.form_submit_button("Kirim jawaban"):
            if None in jawaban:
                st.warning("Jawab semua soal terlebih dahulu.")
                return
            benar = sum(1 for (s, opsi, k), j in zip(SOAL, jawaban) if opsi.index(j) == k)
            skor = round(100 * benar / len(SOAL))
            run(f"UPDATE peserta SET {jenis}=? WHERE kode=?", (skor, kode))
            st.success(f"Skor {jenis}-test: {skor}/100")
            st.rerun()


# ---------------------------------------------------------------- halaman

def halaman_peserta():

    # ==========================================================
    # 1. IDENTITAS PESERTA
    # ==========================================================

    kode = st.sidebar.text_input(
        "Kode peserta",
        placeholder="Contoh: P-07"
    ).strip().upper()

    st.title("Dashboard Peserta")
    st.caption(
        "Perjalanan belajar dan pengembangan kualitas keputusan investasi."
    )

    if not kode:
        st.info(
            "Masukkan kode peserta melalui menu samping "
            "untuk membuka dashboard."
        )
        return

    data = q(
        "SELECT * FROM peserta WHERE kode=?",
        (kode,)
    )

    # ==========================================================
    # 2. REGISTRASI PESERTA
    # ==========================================================

    if data.empty:

        st.subheader("Registrasi Program")

        st.markdown(
            "Selamat datang di **Q-POIM**. "
            "Mulai perjalanan pengembangan literasi dan kualitas "
            "pengambilan keputusan investasi selama 90 hari."
        )

        st.info(
            "Pada tahap awal, peserta akan memilih mentor GI, "
            "menyetujui penggunaan data jurnal, dan mengerjakan pre-test."
        )

        with st.container(border=True):

            st.markdown("### Pendaftaran Peserta")

            mentor = st.selectbox(
                "Pilih Mentor GI",
                MENTORS
            )

            setuju = st.checkbox(
                "Saya menyetujui penggunaan data jurnal untuk "
                "pendampingan dan evaluasi program. "
                "Data disimpan menggunakan kode peserta."
            )

            if st.button(
                "Daftar Program",
                type="primary",
                disabled=not setuju,
                use_container_width=True
            ):

                run(
                    "INSERT INTO peserta VALUES (?,?,?,?,?,1)",
                    (
                        kode,
                        mentor,
                        date.today().isoformat(),
                        None,
                        None
                    )
                )

                st.success("Registrasi berhasil.")
                st.rerun()

        return

    # ==========================================================
    # 3. INFORMASI PROGRAM
    # ==========================================================

    p = data.iloc[0]

    hari = hari_ke(p["mulai"])
    hari_berjalan = max(0, hari)

    progres = min(hari_berjalan, DURASI_PROGRAM)

    sisa_hari = max(
        0,
        DURASI_PROGRAM - hari_berjalan
    )

    if hari_berjalan >= DURASI_PROGRAM:
        status_program = "Program selesai"
    elif hari_berjalan >= HARI_POST_TEST:
        status_program = "Tahap akhir program"
    else:
        status_program = "Program berlangsung"

    st.markdown(f"## Halo, {kode}!")

    st.caption(
        f"Mentor pendamping: {p['mentor']} · "
        f"Mulai program: {p['mulai']}"
    )

    # ==========================================================
    # 4. PROGRES PROGRAM 90 HARI
    # ==========================================================

    with st.container(border=True):

        st.markdown("### Perjalanan Program")

        c1, c2, c3 = st.columns(3)

        with c1:
            st.metric(
                "Hari Program",
                f"{hari_berjalan}/{DURASI_PROGRAM}"
            )

        with c2:
            st.metric(
                "Sisa Hari",
                sisa_hari
            )

        with c3:
            st.metric(
                "Status",
                status_program
            )

        st.progress(
            progres / DURASI_PROGRAM,
            text=f"Progres program: {progres / DURASI_PROGRAM * 100:.0f}%"
        )

        st.caption(
            "Program pendampingan berlangsung selama 90 hari. "
            "Post-test tersedia mulai hari ke-85."
        )

    # ==========================================================
    # 5. PRE-TEST
    # ==========================================================

    if pd.isna(p["pre"]):

        st.subheader("Langkah Pertama: Pre-test")

        st.info(
            "Selesaikan pre-test terlebih dahulu untuk mengetahui "
            "pemahaman awal mengenai konsep dasar investasi."
        )

        form_tes(kode, "pre")

        return

    # ==========================================================
    # 6. PENGAMBILAN DATA JURNAL
    # ==========================================================

    jurnal = q(
        """
        SELECT *
        FROM jurnal
        WHERE kode=?
        ORDER BY id DESC
        """,
        (kode,)
    )

    total_jurnal = len(jurnal)

    if not jurnal.empty:

        sudah_dinilai = jurnal[
            jurnal["ditinjau"] == 1
        ].copy()

        menunggu = jurnal[
            jurnal["ditinjau"] == 0
        ].copy()

        rata_kelengkapan = jurnal[
            "kelengkapan"
        ].mean() * 100

    else:

        sudah_dinilai = jurnal.copy()
        menunggu = jurnal.copy()
        rata_kelengkapan = 0

    jumlah_dinilai = len(sudah_dinilai)
    jumlah_menunggu = len(menunggu)

    # Rata-rata kualitas berdasarkan penilaian mentor
    if not sudah_dinilai.empty:

        sudah_dinilai["kualitas"] = sudah_dinilai[
            ["r1", "r2", "r3", "r4"]
        ].mean(axis=1)

        rata_kualitas = sudah_dinilai[
            "kualitas"
        ].mean()

    else:

        rata_kualitas = None

    # ==========================================================
    # 7. RINGKASAN PERKEMBANGAN PESERTA
    # ==========================================================

    st.subheader("Ringkasan Perkembangan")

    m1, m2, m3, m4 = st.columns(4)

    with m1:

        st.metric(
            "Pre-test",
            f"{p['pre']:.0f}/100"
        )

    with m2:

        if pd.notna(p["post"]):

            perubahan = p["post"] - p["pre"]

            st.metric(
                "Perkembangan Skor",
                f"{perubahan:+.0f} poin"
            )

        else:

            st.metric(
                "Post-test",
                "Belum selesai"
            )

    with m3:

        st.metric(
            "Total Jurnal",
            total_jurnal
        )

    with m4:

        st.metric(
            "Jurnal Dinilai",
            f"{jumlah_dinilai}/{total_jurnal}"
        )

    st.divider()

    # ==========================================================
    # 8. NAVIGASI DASHBOARD
    # ==========================================================

    tab_ringkasan, tab_jurnal, tab_riwayat, tab_materi, tab_tes = (
        st.tabs([
            "Ringkasan",
            "Catat Keputusan",
            "Riwayat & Umpan Balik",
            "Learning Center",
            "Post-test"
        ])
    )

    # ==========================================================
    # TAB 1: RINGKASAN
    # ==========================================================

    with tab_ringkasan:

        st.subheader("Perkembangan Literasi")

        if pd.notna(p["post"]):

            skor_df = pd.DataFrame({
                "Tahapan Tes": [
                    "Pre-test",
                    "Post-test"
                ],
                "Skor": [
                    p["pre"],
                    p["post"]
                ]
            }).set_index("Tahapan Tes")

            st.bar_chart(
                skor_df,
                y="Skor",
                y_label="Skor literasi (0–100)"
            )

            perubahan = p["post"] - p["pre"]

            if perubahan > 0:

                st.success(
                    f"Skor literasi meningkat {perubahan:.0f} poin "
                    "dibandingkan hasil pre-test."
                )

            elif perubahan < 0:

                st.info(
                    f"Skor post-test mengalami perubahan "
                    f"{perubahan:.0f} poin dibandingkan pre-test. "
                    "Gunakan hasil ini untuk mengidentifikasi "
                    "materi yang masih perlu dipelajari."
                )

            else:

                st.info(
                    "Skor pre-test dan post-test sama. "
                    "Lanjutkan penguatan pemahaman melalui materi "
                    "dan refleksi jurnal."
                )

        else:

            st.info(
                "Grafik perkembangan literasi akan tersedia "
                "setelah post-test diselesaikan."
            )

        st.divider()

        # ------------------------------------------------------
        # RINGKASAN AKTIVITAS JURNAL
        # ------------------------------------------------------

        st.subheader("Aktivitas Jurnal")

        a, b = st.columns(2)

        with a:

            st.markdown("**Kelengkapan Pencatatan**")

            st.progress(
                float(rata_kelengkapan) / 100,
                text=f"Rata-rata kelengkapan {rata_kelengkapan:.0f}%"
            )

        with b:

            st.markdown("**Status Evaluasi Mentor**")

            st.metric(
                "Menunggu penilaian",
                jumlah_menunggu
            )

            st.caption(
                f"{jumlah_dinilai} jurnal sudah mendapatkan evaluasi."
            )

        # ------------------------------------------------------
        # DISTRIBUSI KEPUTUSAN
        # ------------------------------------------------------

        if not jurnal.empty:

            st.markdown("**Riwayat Jenis Keputusan**")

            distribusi = (
                jurnal["keputusan"]
                .value_counts()
                .reindex(
                    JENIS_KEPUTUSAN,
                    fill_value=0
                )
            )

            distribusi_df = distribusi.rename(
                "Jumlah"
            ).to_frame()

            st.bar_chart(
                distribusi_df,
                horizontal=True
            )

            st.caption(
                "Grafik menunjukkan jenis keputusan yang dicatat, "
                "bukan ukuran keberhasilan investasi."
            )

        else:

            st.info(
                "Kamu belum memiliki jurnal keputusan. "
                "Mulailah mencatat proses pengambilan keputusan "
                "pada menu Catat Keputusan."
            )

        st.divider()

        # ------------------------------------------------------
        # JURNAL TERBARU
        # ------------------------------------------------------

        st.subheader("Aktivitas Terbaru")

        if jurnal.empty:

            st.caption("Belum ada aktivitas jurnal.")

        else:

            terbaru = jurnal.head(3)

            for _, r in terbaru.iterrows():

                with st.container(border=True):

                    st.markdown(
                        f"**{r['tanggal']} · {r['keputusan']}**"
                    )

                    st.caption(
                        f"Efek: {r['efek'] or 'Belum diisi'}"
                    )

                    if r["ditinjau"] == 1:

                        st.success("Sudah dinilai mentor")

                    else:

                        st.warning("Menunggu penilaian mentor")

    # ==========================================================
    # TAB 2: CATAT KEPUTUSAN
    # ==========================================================

    with tab_jurnal:

        st.subheader("Jurnal Keputusan Investasi")

        st.caption(
            "Dokumentasikan proses berpikir sebelum, selama, "
            "dan setelah mengambil keputusan investasi."
        )

        st.info(
            "Keputusan untuk tidak melakukan transaksi juga "
            "merupakan bagian dari proses pengambilan keputusan "
            "investasi yang perlu direfleksikan."
        )

        with st.form(
            "jurnal",
            clear_on_submit=True
        ):

            st.markdown("### 1. Identifikasi Keputusan")

            kep = st.radio(
                "Jenis keputusan",
                JENIS_KEPUTUSAN,
                horizontal=True
            )

            efek = st.text_input(
                "Efek yang dipertimbangkan",
                placeholder="Contoh: Kode efek yang sedang dianalisis"
            )

            st.markdown("### 2. Alasan dan Informasi")

            alasan = st.text_area(
                "Alasan keputusan",
                placeholder=(
                    "Jelaskan alasan dan pertimbangan "
                    "yang mendasari keputusan..."
                )
            )

            sumber = st.multiselect(
                "Sumber informasi",
                SUMBER
            )

            st.markdown("### 3. Evaluasi Risiko")

            risiko = st.text_area(
                "Risiko yang dipertimbangkan",
                placeholder=(
                    "Apa saja risiko atau kemungkinan "
                    "yang dapat memengaruhi keputusan?"
                )
            )

            alt = st.text_area(
                "Alternatif yang dipertimbangkan",
                placeholder=(
                    "Apakah ada pilihan lain yang "
                    "sempat dipertimbangkan?"
                )
            )

            rencana = st.text_area(
                "Rencana evaluasi",
                placeholder=(
                    "Kapan dan dengan kondisi apa "
                    "keputusan akan ditinjau ulang?"
                )
            )

            st.caption(
                "Alasan keputusan wajib diisi. "
                "Komponen lainnya membantu meningkatkan "
                "kelengkapan jurnal."
            )

            simpan = st.form_submit_button(
                "Simpan Jurnal",
                type="primary",
                use_container_width=True
            )

            if simpan:

                if not alasan.strip():

                    st.warning(
                        "Alasan keputusan wajib diisi."
                    )

                else:

                    e = dict(
                        keputusan=kep,
                        efek=efek,
                        alasan=alasan,
                        sumber=", ".join(sumber),
                        risiko=risiko,
                        alternatif=alt,
                        rencana=rencana
                    )

                    lengkap = kelengkapan(e)

                    tanya = pertanyaan_reflektif(e)

                    run(
                        """
                        INSERT INTO jurnal(
                            kode,
                            tanggal,
                            keputusan,
                            efek,
                            alasan,
                            sumber,
                            risiko,
                            alternatif,
                            rencana,
                            kelengkapan,
                            pertanyaan
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            kode,
                            date.today().isoformat(),
                            kep,
                            efek,
                            alasan,
                            e["sumber"],
                            risiko,
                            alt,
                            rencana,
                            lengkap,
                            tanya
                        )
                    )

                    st.success(
                        "Jurnal berhasil disimpan."
                    )

                    st.info(
                        f"Kelengkapan jurnal: "
                        f"{int(lengkap * 100)}%"
                    )

                    st.rerun()

        st.divider()

        st.caption(
            "Pertanyaan reflektif yang dihasilkan sistem "
            "bertujuan membantu proses berpikir peserta. "
            "Sistem tidak memberikan rekomendasi membeli "
            "atau menjual efek."
        )

    # ==========================================================
    # TAB 3: RIWAYAT DAN UMPAN BALIK
    # ==========================================================

    with tab_riwayat:

        st.subheader("Riwayat Jurnal")

        st.caption(
            "Lihat kembali keputusan yang telah dicatat "
            "dan evaluasi yang diberikan mentor."
        )

        if jurnal.empty:

            st.info(
                "Belum ada jurnal yang tercatat."
            )

        else:

            for _, r in jurnal.iterrows():

                status = (
                    "Sudah dinilai"
                    if r["ditinjau"] == 1
                    else "Menunggu mentor"
                )

                with st.expander(
                    f"{r['tanggal']} · {r['keputusan']} · {status}"
                ):

                    st.markdown("### Detail Keputusan")

                    st.write(
                        f"**Efek:** {r['efek'] or 'Belum diisi'}"
                    )

                    st.write(
                        f"**Alasan:** {r['alasan']}"
                    )

                    st.write(
                        f"**Sumber informasi:** "
                        f"{r['sumber'] or 'Belum diisi'}"
                    )

                    st.write(
                        f"**Risiko:** {r['risiko'] or 'Belum diisi'}"
                    )

                    st.write(
                        f"**Alternatif:** "
                        f"{r['alternatif'] or 'Belum diisi'}"
                    )

                    st.write(
                        f"**Rencana evaluasi:** "
                        f"{r['rencana'] or 'Belum diisi'}"
                    )

                    st.divider()

                    st.markdown("### Kelengkapan Jurnal")

                    nilai_lengkap = int(
                        float(r["kelengkapan"] or 0) * 100
                    )

                    st.progress(
                        nilai_lengkap / 100,
                        text=f"{nilai_lengkap}%"
                    )

                    st.markdown("### Pertanyaan Reflektif")

                    st.info(
                        r["pertanyaan"] or
                        "Tidak tersedia."
                    )

                    st.divider()

                    if r["ditinjau"] == 1:

                        st.markdown("### Evaluasi Mentor")

                        skor_data = [
                            ("Alasan Keputusan", r["r1"]),
                            ("Identifikasi Risiko", r["r2"]),
                            ("Pertimbangan Alternatif", r["r3"]),
                            ("Kualitas Sumber Informasi", r["r4"])
                        ]

                        skor_valid = []

                        for aspek, nilai in skor_data:

                            c1, c2 = st.columns([3, 1])

                            with c1:
                                st.write(aspek)

                            with c2:

                                if pd.notna(nilai):

                                    st.write(
                                        f"**{int(nilai)}/4**"
                                    )

                                    skor_valid.append(float(nilai))

                                else:

                                    st.write("-")

                        if skor_valid:

                            st.metric(
                                "Rata-rata Rubrik",
                                f"{sum(skor_valid) / len(skor_valid):.2f}/4"
                            )

                        st.markdown("**Catatan Mentor**")

                        if r["catatan"]:

                            st.success(r["catatan"])

                        else:

                            st.caption(
                                "Mentor tidak memberikan catatan tambahan."
                            )

                    else:

                        st.warning(
                            "Jurnal ini masih menunggu evaluasi mentor."
                        )

    # ==========================================================
    # TAB 4: LEARNING CENTER
    # ==========================================================

    with tab_materi:

        st.subheader("Learning Center")

        st.caption(
            "Materi pembelajaran untuk memperkuat pemahaman "
            "dan kualitas keputusan investasi."
        )

        st.info(
            "Pelajari materi berikut untuk membantu "
            "mengembangkan kemampuan analisis dan refleksi."
        )

        for judul, isi in MATERI.items():

            with st.expander(judul):

                st.write(isi)

        st.divider()

        st.markdown("### Refleksi Pembelajaran")

        st.write(
            "Setelah mempelajari materi, pertimbangkan beberapa "
            "pertanyaan berikut:"
        )

        st.markdown("""
        - Apakah saya memahami risiko dari keputusan yang diambil?
        - Apakah informasi yang digunakan dapat diverifikasi?
        - Apakah saya sudah mempertimbangkan alternatif?
        - Apakah keputusan saya didasarkan pada analisis sendiri?
        """)

    # ==========================================================
    # TAB 5: POST-TEST
    # ==========================================================

    with tab_tes:

        st.subheader("Evaluasi Akhir Literasi")

        st.caption(
            "Ukur kembali pemahaman konsep investasi "
            "setelah mengikuti proses pendampingan."
        )

        if pd.notna(p["post"]):

            st.success(
                "Post-test telah diselesaikan."
            )

            a, b = st.columns(2)

            with a:

                st.metric(
                    "Skor Pre-test",
                    f"{p['pre']:.0f}/100"
                )

            with b:

                st.metric(
                    "Skor Post-test",
                    f"{p['post']:.0f}/100",
                    delta=f"{p['post'] - p['pre']:+.0f} poin"
                )

            st.info(
                "Hasil ini menggambarkan perubahan skor "
                "antara pengukuran awal dan akhir program."
            )

        elif hari_berjalan >= HARI_POST_TEST:

            st.success(
                "Kamu sudah memasuki tahap evaluasi akhir."
            )

            st.write(
                "Silakan selesaikan post-test untuk mengukur "
                "perkembangan pemahaman literasi investasi."
            )

            form_tes(kode, "post")

        else:

            sisa_post = HARI_POST_TEST - hari_berjalan

            st.info(
                f"Post-test akan tersedia mulai hari ke-"
                f"{HARI_POST_TEST}."
            )

            st.progress(
                min(
                    hari_berjalan / HARI_POST_TEST,
                    1.0
                ),
                text=(
                    f"Perjalanan menuju post-test: "
                    f"{hari_berjalan}/{HARI_POST_TEST} hari"
                )
            )

            st.caption(
                f"Perkiraan waktu pembukaan post-test: "
                f"{sisa_post} hari lagi."
            )

    # ==========================================================
    # 9. FOOTER
    # ==========================================================

    st.divider()

    st.caption(
        "Q-POIM · Quality-Oriented Post-Onboarding Investment Mentoring"
    )

    st.caption(
        "Program ini berfokus pada pengembangan literasi, "
        "kualitas penalaran, dan disiplin pengambilan keputusan. "
        "Tidak memberikan rekomendasi transaksi efek."
    )


def halaman_mentor():
    # ==========================================================
    # 1. HEADER DAN IDENTITAS MENTOR
    # ==========================================================

    mentor = st.sidebar.selectbox(
        "Mentor",
        MENTORS,
        key="mentor_dashboard"
    )

    st.title("Dashboard Mentor")
    st.caption(
        "Pusat pendampingan dan evaluasi kualitas penalaran investasi peserta."
    )

    # ==========================================================
    # 2. PENGAMBILAN DATA
    # ==========================================================

    peserta = q(
        "SELECT * FROM peserta WHERE mentor=?",
        (mentor,)
    )

    jurnal = q("""
        SELECT j.*, p.mulai
        FROM jurnal j
        JOIN peserta p ON j.kode = p.kode
        WHERE p.mentor = ?
        ORDER BY j.id DESC
    """, (mentor,))

    total_peserta = len(peserta)

    if jurnal.empty:
        antre = jurnal.copy()
        dinilai = jurnal.copy()
    else:
        antre = jurnal[jurnal["ditinjau"] == 0].copy()
        dinilai = jurnal[jurnal["ditinjau"] == 1].copy()

    jumlah_antre = len(antre)
    jumlah_dinilai = len(dinilai)
    total_jurnal = len(jurnal)

    # Rata-rata kualitas hanya dari jurnal yang sudah dinilai
    if not dinilai.empty:
        dinilai["kualitas"] = dinilai[
            ["r1", "r2", "r3", "r4"]
        ].mean(axis=1)

        rata_kualitas = dinilai["kualitas"].mean()
    else:
        rata_kualitas = None

    # ==========================================================
    # 3. RINGKASAN PENDAMPINGAN
    # ==========================================================

    st.subheader("Ringkasan Pendampingan")

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric(
            "Peserta Binaan",
            total_peserta
        )

    with c2:
        st.metric(
            "Total Jurnal Masuk",
            total_jurnal
        )

    with c3:
        st.metric(
            "Menunggu Evaluasi",
            jumlah_antre,
            delta=(
                f"{jumlah_antre} perlu ditinjau"
                if jumlah_antre > 0 else "Semua sudah ditinjau"
            ),
            delta_color="inverse"
        )

    with c4:
        st.metric(
            "Rata-rata Kualitas",
            (
                f"{rata_kualitas:.2f}/4"
                if rata_kualitas is not None else "-"
            )
        )

    st.divider()

    # ==========================================================
    # 4. RINGKASAN KINERJA EVALUASI
    # ==========================================================

    st.subheader("Monitoring Evaluasi")

    kiri, kanan = st.columns(2)

    with kiri:
        st.markdown("**Status Penilaian Jurnal**")

        status_df = pd.DataFrame({
            "Status": ["Sudah Dinilai", "Menunggu Evaluasi"],
            "Jumlah": [jumlah_dinilai, jumlah_antre]
        }).set_index("Status")

        st.bar_chart(
            status_df,
            horizontal=True
        )

    with kanan:
        st.markdown("**Kualitas Penilaian Mentor**")

        if not dinilai.empty:
            nama_aspek = [
                "Alasan Keputusan",
                "Identifikasi Risiko",
                "Pertimbangan Alternatif",
                "Kualitas Sumber Informasi"
            ]

            rata_aspek = dinilai[
                ["r1", "r2", "r3", "r4"]
            ].mean()

            kualitas_df = pd.DataFrame({
                "Aspek": nama_aspek,
                "Skor": rata_aspek.values
            }).set_index("Aspek")

            st.bar_chart(
                kualitas_df,
                x_label="Aspek Rubrik",
                y_label="Rata-rata skor (1–4)"
            )
        else:
            st.info(
                "Grafik kualitas akan tersedia setelah mentor "
                "menyelesaikan penilaian jurnal."
            )

    st.divider()

    # ==========================================================
    # 5. TAB UTAMA
    # ==========================================================

    tab_antre, tab_riwayat, tab_peserta = st.tabs([
        "Antrean Evaluasi",
        "Riwayat Penilaian",
        "Peserta Binaan"
    ])

    # ==========================================================
    # TAB 1: ANTREAN EVALUASI
    # ==========================================================

    with tab_antre:

        st.subheader("Antrean Evaluasi Jurnal")

        st.caption(
            "Tinjau proses berpikir peserta berdasarkan empat "
            "aspek rubrik kualitas jurnal."
        )

        if antre.empty:
            st.success(
                "Tidak ada jurnal yang menunggu evaluasi. "
                "Seluruh jurnal peserta binaan sudah ditinjau."
            )

        else:
            # Filter berdasarkan peserta
            pilihan_peserta = st.selectbox(
                "Filter peserta",
                ["Semua Peserta"] + sorted(
                    antre["kode"].unique().tolist()
                ),
                key="filter_antre_mentor"
            )

            antre_tampil = antre.copy()

            if pilihan_peserta != "Semua Peserta":
                antre_tampil = antre_tampil[
                    antre_tampil["kode"] == pilihan_peserta
                ]

            st.caption(
                f"{len(antre_tampil)} jurnal menunggu evaluasi."
            )

            # Urutkan dari jurnal paling lama
            antre_tampil = antre_tampil.sort_values("id")

            for _, r in antre_tampil.iterrows():

                with st.expander(
                    f"📋 {r['kode']} | {r['keputusan']} | {r['tanggal']}",
                    expanded=False
                ):

                    # ------------------------------------------
                    # Informasi jurnal
                    # ------------------------------------------

                    st.markdown("### Detail Jurnal Peserta")

                    a, b = st.columns(2)

                    with a:
                        st.markdown("**Informasi keputusan**")
                        st.write(f"Jenis keputusan: {r['keputusan']}")
                        st.write(f"Efek: {r['efek'] or 'Belum diisi'}")
                        st.write(f"Tanggal: {r['tanggal']}")

                    with b:
                        st.markdown("**Kelengkapan jurnal**")

                        persentase = int(
                            float(r["kelengkapan"] or 0) * 100
                        )

                        st.progress(
                            persentase / 100,
                            text=f"{persentase}% lengkap"
                        )

                        st.caption(
                            "Kelengkapan diukur dari enam komponen "
                            "pencatatan jurnal."
                        )

                    st.divider()

                    # ------------------------------------------
                    # Isi refleksi peserta
                    # ------------------------------------------

                    st.markdown("**Alasan Keputusan**")
                    st.write(r["alasan"] or "Belum diisi.")

                    st.markdown("**Sumber Informasi**")
                    st.write(r["sumber"] or "Belum diisi.")

                    st.markdown("**Risiko yang Dipertimbangkan**")
                    st.write(r["risiko"] or "Belum diisi.")

                    st.markdown("**Alternatif yang Dipertimbangkan**")
                    st.write(r["alternatif"] or "Belum diisi.")

                    st.markdown("**Rencana Evaluasi**")
                    st.write(r["rencana"] or "Belum diisi.")

                    # ------------------------------------------
                    # Pertanyaan reflektif
                    # ------------------------------------------

                    st.info(
                        f"Pertanyaan reflektif untuk peserta:\n\n"
                        f"{r['pertanyaan'] or 'Tidak tersedia.'}"
                    )

                    st.divider()

                    # ------------------------------------------
                    # Form penilaian mentor
                    # ------------------------------------------

                    st.markdown("### Form Penilaian Mentor")

                    st.caption(
                        "Berikan skor berdasarkan kualitas penalaran "
                        "yang ditunjukkan dalam jurnal."
                    )

                    with st.form(
                        f"form_penilaian_{int(r['id'])}"
                    ):

                        skor = []

                        for i, aspek in enumerate(ASPEK_RUBRIK):

                            skor.append(
                                st.slider(
                                    aspek,
                                    min_value=1,
                                    max_value=4,
                                    value=2,
                                    key=f"skor_{int(r['id'])}_{i}",
                                    help=(
                                        "1 = Perlu bimbingan, "
                                        "2 = Mulai berkembang, "
                                        "3 = Baik, "
                                        "4 = Sangat baik."
                                    )
                                )
                            )

                        catatan = st.text_area(
                            "Catatan dan umpan balik mentor",
                            placeholder=(
                                "Tuliskan kekuatan penalaran peserta "
                                "dan aspek yang masih perlu diperbaiki..."
                            ),
                            key=f"catatan_{int(r['id'])}"
                        )

                        simpan = st.form_submit_button(
                            "Simpan Penilaian",
                            type="primary",
                            use_container_width=True
                        )

                        if simpan:

                            run("""
                                UPDATE jurnal
                                SET r1=?, r2=?, r3=?, r4=?,
                                    catatan=?, ditinjau=1
                                WHERE id=?
                            """, (
                                *skor,
                                catatan,
                                int(r["id"])
                            ))

                            st.success(
                                f"Penilaian jurnal {r['kode']} berhasil disimpan."
                            )

                            st.rerun()

    # ==========================================================
    # TAB 2: RIWAYAT PENILAIAN
    # ==========================================================

    with tab_riwayat:

        st.subheader("Riwayat Penilaian")

        st.caption(
            "Dokumentasi hasil evaluasi jurnal yang telah "
            "diselesaikan oleh mentor."
        )

        if dinilai.empty:

            st.info(
                "Belum ada jurnal yang selesai dinilai."
            )

        else:

            # Filter riwayat
            filter_riwayat = st.selectbox(
                "Filter peserta",
                ["Semua Peserta"] + sorted(
                    dinilai["kode"].unique().tolist()
                ),
                key="filter_riwayat_mentor"
            )

            riwayat_tampil = dinilai.copy()

            if filter_riwayat != "Semua Peserta":
                riwayat_tampil = riwayat_tampil[
                    riwayat_tampil["kode"] == filter_riwayat
                ]

            # Ringkasan tabel riwayat
            tabel_riwayat = riwayat_tampil[
                [
                    "kode",
                    "tanggal",
                    "keputusan",
                    "r1",
                    "r2",
                    "r3",
                    "r4",
                    "kualitas"
                ]
            ].copy()

            tabel_riwayat.columns = [
                "Kode Peserta",
                "Tanggal",
                "Keputusan",
                "Alasan",
                "Risiko",
                "Alternatif",
                "Sumber",
                "Rata-rata"
            ]

            st.dataframe(
                tabel_riwayat,
                hide_index=True,
                width="stretch"
            )

            st.divider()

            st.markdown("### Detail Hasil Evaluasi")

            for _, r in riwayat_tampil.sort_values(
                "id",
                ascending=False
            ).iterrows():

                with st.expander(
                    f"{r['kode']} | {r['keputusan']} | {r['tanggal']}"
                ):

                    st.markdown("**Skor Rubrik Mentor**")

                    skor_data = {
                        "Alasan Keputusan": r["r1"],
                        "Identifikasi Risiko": r["r2"],
                        "Pertimbangan Alternatif": r["r3"],
                        "Kualitas Sumber Informasi": r["r4"]
                    }

                    for aspek, nilai in skor_data.items():

                        c1, c2 = st.columns([3, 1])

                        with c1:
                            st.write(aspek)

                        with c2:
                            st.write(
                                f"**{int(nilai) if pd.notna(nilai) else '-'} / 4**"
                            )

                    st.metric(
                        "Rata-rata Kualitas Jurnal",
                        f"{r['kualitas']:.2f}/4"
                    )

                    st.markdown("**Catatan Mentor**")

                    st.write(
                        r["catatan"]
                        if r["catatan"]
                        else "Tidak ada catatan tambahan."
                    )

    # ==========================================================
    # TAB 3: PESERTA BINAAN
    # ==========================================================

    with tab_peserta:

        st.subheader("Monitoring Peserta Binaan")

        if peserta.empty:

            st.info(
                "Belum ada peserta yang terdaftar pada mentor ini."
            )

        else:

            ringkas_peserta = peserta[
                ["kode", "mulai", "pre", "post"]
            ].copy()

            ringkas_peserta["mulai"] = pd.to_datetime(
                ringkas_peserta["mulai"],
                errors="coerce"
            )

            ringkas_peserta["hari_program"] = (
                pd.Timestamp(date.today())
                - ringkas_peserta["mulai"]
            ).dt.days.clip(lower=0).fillna(0).astype(int)

            ringkas_peserta["perubahan_skor"] = (
                ringkas_peserta["post"]
                - ringkas_peserta["pre"]
            )

            if not jurnal.empty:

                agregasi = jurnal.groupby("kode").agg(
                    jumlah_jurnal=("id", "count"),
                    jurnal_dinilai=("ditinjau", "sum")
                )

                ringkas_peserta = ringkas_peserta.merge(
                    agregasi,
                    left_on="kode",
                    right_index=True,
                    how="left"
                )

            for kolom in ["jumlah_jurnal", "jurnal_dinilai"]:
                if kolom not in ringkas_peserta.columns:
                    ringkas_peserta[kolom] = 0

                ringkas_peserta[kolom] = (
                    ringkas_peserta[kolom].fillna(0).astype(int)
                )

            ringkas_peserta["perubahan_skor"] = (
                ringkas_peserta["perubahan_skor"].round(1)
            )

            ringkas_peserta = ringkas_peserta.rename(
                columns={
                    "kode": "Kode Peserta",
                    "hari_program": "Hari Program",
                    "pre": "Pre-test",
                    "post": "Post-test",
                    "perubahan_skor": "Perubahan Skor",
                    "jumlah_jurnal": "Jumlah Jurnal",
                    "jurnal_dinilai": "Jurnal Dinilai"
                }
            )

            st.dataframe(
                ringkas_peserta[
                    [
                        "Kode Peserta",
                        "Hari Program",
                        "Pre-test",
                        "Post-test",
                        "Perubahan Skor",
                        "Jumlah Jurnal",
                        "Jurnal Dinilai"
                    ]
                ],
                hide_index=True,
                width="stretch"
            )

            st.caption(
                "Data digunakan untuk memantau progres peserta, "
                "bukan untuk memberikan rekomendasi transaksi."
            )

    # ==========================================================
    # 6. CATATAN METODOLOGIS
    # ==========================================================

    st.divider()

    st.caption(
        "Q-POIM menggunakan evaluasi berbasis proses pengambilan "
        "keputusan. Skor jurnal bukan penilaian atas keuntungan, "
        "kerugian, atau keberhasilan transaksi investasi."
    )

def halaman_pengelola():
    # ==========================================================
    # 1. PENGAMBILAN DATA
    # ==========================================================
    peserta = q("SELECT * FROM peserta")
    jurnal = q("SELECT * FROM jurnal")

    st.markdown("""
        <style>
        .dashboard-subtitle {
            color: #64748b;
            font-size: 14px;
            margin-top: -12px;
            margin-bottom: 24px;
        }
        .section-note {
            color: #64748b;
            font-size: 13px;
            margin-top: -10px;
        }
        </style>
    """, unsafe_allow_html=True)

    st.title("Dashboard Pengelola GI")
    st.markdown(
        '<div class="dashboard-subtitle">'
        'Quality-Oriented Post-Onboarding Investment Mentoring'
        '</div>',
        unsafe_allow_html=True
    )

    if peserta.empty:
        st.info(
            "Belum ada peserta terdaftar. "
            "Tambahkan peserta atau gunakan data demo untuk mencoba dashboard."
        )
        return

    # ==========================================================
    # 2. PENGOLAHAN DATA DAN INDIKATOR
    # ==========================================================

    hari_ini = date.today()
    batas_aktif = (hari_ini - timedelta(days=14)).isoformat()

    total_peserta = len(peserta)

    # Peserta aktif berdasarkan aktivitas jurnal 14 hari terakhir
    jurnal_aktif = jurnal[
        jurnal["tanggal"] >= batas_aktif
    ] if not jurnal.empty else pd.DataFrame()

    jumlah_aktif = (
        jurnal_aktif["kode"].nunique()
        if not jurnal_aktif.empty else 0
    )

    persentase_aktif = (
        jumlah_aktif / total_peserta * 100
        if total_peserta else 0
    )

    # Peningkatan literasi: hanya peserta yang memiliki
    # pasangan skor pre-test dan post-test
    pasangan_tes = peserta.dropna(subset=["pre", "post"]).copy()

    if not pasangan_tes.empty:
        pasangan_tes["perubahan"] = (
            pasangan_tes["post"] - pasangan_tes["pre"]
        )
        peningkatan_literasi = pasangan_tes["perubahan"].mean()
    else:
        peningkatan_literasi = None

    # Jurnal menunggu evaluasi
    menunggu = (
        int((jurnal["ditinjau"] == 0).sum())
        if not jurnal.empty else 0
    )

    # ==========================================================
    # 3. HEADER METRIK UTAMA
    # ==========================================================

    st.subheader("Ringkasan Program")
    st.caption(
        "Indikator utama untuk memantau partisipasi dan perkembangan "
        "literasi peserta."
    )

    m1, m2, m3, m4 = st.columns(4)

    with m1:
        st.metric(
            label="Total Peserta",
            value=f"{total_peserta}",
            help="Seluruh peserta yang telah terdaftar dalam program."
        )

    with m2:
        st.metric(
            label="Peserta Aktif",
            value=f"{persentase_aktif:.0f}%",
            delta=f"{jumlah_aktif} dari {total_peserta} peserta",
            help="Peserta yang memiliki minimal satu jurnal "
                 "dalam 14 hari terakhir."
        )

    with m3:
        if peningkatan_literasi is not None:
            st.metric(
                label="Peningkatan Literasi",
                value=f"{peningkatan_literasi:+.1f} poin",
                help="Rata-rata selisih post-test dan pre-test "
                     "pada peserta yang telah menyelesaikan kedua tes."
            )
        else:
            st.metric(
                label="Peningkatan Literasi",
                value="-",
                help="Belum tersedia pasangan data pre-test dan post-test."
            )

    with m4:
        st.metric(
            label="Jurnal Menunggu Evaluasi",
            value=f"{menunggu}",
            help="Jumlah jurnal yang belum mendapatkan penilaian mentor."
        )

    st.divider()

    # ==========================================================
    # 4. DISTRIBUSI KEPUTUSAN INVESTASI
    # ==========================================================

    st.subheader("Analisis Aktivitas Investasi")
    st.caption(
        "Memahami pola keputusan yang dicatat peserta selama program. "
        "Frekuensi keputusan bukan indikator langsung kualitas investor."
    )

    if jurnal.empty:
        st.info("Belum terdapat jurnal untuk dianalisis.")
    else:
        kiri, kanan = st.columns(2)

        with kiri:
            st.markdown("**Distribusi Keputusan Investasi**")

            distribusi = (
                jurnal["keputusan"]
                .value_counts()
                .reindex(JENIS_KEPUTUSAN, fill_value=0)
            )

            distribusi_df = distribusi.rename(
                "Jumlah Jurnal"
            ).to_frame()

            st.bar_chart(
                distribusi_df,
                horizontal=True
            )

            st.caption(
                "Distribusi berdasarkan kategori Buy, Sell, Hold, "
                "dan No transaction."
            )

        # ======================================================
        # 5. PERKEMBANGAN SKOR LITERASI
        # ======================================================

        with kanan:
            st.markdown("**Perkembangan Skor Literasi**")

            if not pasangan_tes.empty:
                skor_literasi = pd.DataFrame({
                    "Tahapan Tes": ["Pre-test", "Post-test"],
                    "Rata-rata Skor": [
                        pasangan_tes["pre"].mean(),
                        pasangan_tes["post"].mean()
                    ]
                }).set_index("Tahapan Tes")

                st.bar_chart(
                    skor_literasi,
                    y="Rata-rata Skor",
                    y_label="Skor (0–100)"
                )

                st.caption(
                    f"Berdasarkan {len(pasangan_tes)} peserta "
                    "yang telah menyelesaikan kedua tes."
                )
            else:
                st.info(
                    "Grafik akan tersedia setelah terdapat peserta "
                    "yang menyelesaikan pre-test dan post-test."
                )

    st.divider()

    # ==========================================================
    # 6. KUALITAS JURNAL BERDASARKAN RUBRIK MENTOR
    # ==========================================================

    st.subheader("Evaluasi Kualitas Jurnal")
    st.caption(
        "Mengidentifikasi kekuatan dan aspek penalaran investasi "
        "yang masih membutuhkan pendampingan."
    )

    if not jurnal.empty:
        dinilai = jurnal[jurnal["ditinjau"] == 1].copy()

        if not dinilai.empty:
            aspek_kolom = ["r1", "r2", "r3", "r4"]

            rata_rubrik = (
                dinilai[aspek_kolom]
                .mean()
                .fillna(0)
            )

            nama_aspek = [
                "Alasan Keputusan",
                "Identifikasi Risiko",
                "Pertimbangan Alternatif",
                "Kualitas Sumber Informasi"
            ]

            rubrik_df = pd.DataFrame({
                "Aspek Penilaian": nama_aspek,
                "Rata-rata Skor": rata_rubrik.values
            }).set_index("Aspek Penilaian")

            st.bar_chart(
                rubrik_df,
                x_label="Aspek Penilaian",
                y_label="Skor rata-rata (1–4)"
            )

            st.caption(
                f"Berdasarkan {len(dinilai)} jurnal yang telah "
                "dinilai mentor."
            )
        else:
            st.info(
                "Belum terdapat jurnal yang dinilai mentor. "
                "Evaluasi kualitas akan muncul setelah penilaian dilakukan."
            )

    else:
        st.info("Belum terdapat data jurnal.")

    st.divider()

    # ==========================================================
    # 7. TREN PENGIRIMAN JURNAL SELAMA 90 HARI
    # ==========================================================

    st.subheader("Tren Aktivitas Jurnal")
    st.caption(
        "Jumlah jurnal yang dikirim peserta berdasarkan minggu "
        "selama periode 90 hari terakhir."
    )

    if not jurnal.empty:
        data_tren = jurnal.copy()

        data_tren["tanggal"] = pd.to_datetime(
            data_tren["tanggal"],
            errors="coerce"
        )

        data_tren = data_tren.dropna(subset=["tanggal"])

        tanggal_awal = pd.Timestamp(
            hari_ini - timedelta(days=89)
        )

        tanggal_akhir = pd.Timestamp(hari_ini)

        data_tren = data_tren[
            (data_tren["tanggal"] >= tanggal_awal) &
            (data_tren["tanggal"] <= tanggal_akhir)
        ].copy()

        if not data_tren.empty:
            data_tren["Minggu"] = (
                data_tren["tanggal"]
                - pd.to_timedelta(
                    data_tren["tanggal"].dt.weekday,
                    unit="D"
                )
            ).dt.normalize()

            tren = data_tren.groupby("Minggu").size()

            awal_minggu = tanggal_awal - pd.to_timedelta(
                tanggal_awal.weekday(),
                unit="D"
            )

            akhir_minggu = tanggal_akhir - pd.to_timedelta(
                tanggal_akhir.weekday(),
                unit="D"
            )

            semua_minggu = pd.date_range(
                awal_minggu,
                akhir_minggu,
                freq="7D"
            )

            tren = tren.reindex(
                semua_minggu,
                fill_value=0
            )

            tren_df = tren.rename(
                "Jumlah Jurnal"
            ).to_frame()

            st.line_chart(
                tren_df,
                y="Jumlah Jurnal",
                y_label="Jumlah jurnal"
            )

            st.caption(
                "Setiap titik menunjukkan jumlah jurnal yang "
                "tercatat pada minggu tersebut."
            )
        else:
            st.info(
                "Belum terdapat pengiriman jurnal dalam periode "
                "90 hari terakhir."
            )
    else:
        st.info("Belum terdapat aktivitas jurnal.")

    st.divider()

    # ==========================================================
    # 8. PENGOLAHAN STATUS DAN PERKEMBANGAN PESERTA
    # ==========================================================

    st.subheader("Monitoring Perkembangan Peserta")
    st.caption(
        "Memantau progres program, perkembangan literasi, "
        "aktivitas jurnal, dan kualitas penalaran peserta."
    )

    ringkas = peserta[
        ["kode", "mentor", "mulai", "pre", "post"]
    ].copy()

    ringkas["mulai"] = pd.to_datetime(
        ringkas["mulai"],
        errors="coerce"
    )

    # Hari program
    ringkas["hari_program"] = (
        pd.Timestamp(hari_ini) - ringkas["mulai"]
    ).dt.days.clip(lower=0)

    ringkas["hari_program"] = (
        ringkas["hari_program"].fillna(0).astype(int)
    )

    # Perubahan skor
    ringkas["perubahan_skor"] = (
        ringkas["post"] - ringkas["pre"]
    )

    # Agregasi jurnal
    if not jurnal.empty:
        jurnal_agg = jurnal.groupby("kode").agg(
            jumlah_jurnal=("id", "count"),
            kelengkapan=("kelengkapan", "mean")
        )

        # Hanya jurnal yang sudah dinilai mentor
        jurnal_dinilai = jurnal[
            jurnal["ditinjau"] == 1
        ].copy()

        if not jurnal_dinilai.empty:
            jurnal_dinilai["kualitas"] = jurnal_dinilai[
                ["r1", "r2", "r3", "r4"]
            ].mean(axis=1)

            kualitas_agg = jurnal_dinilai.groupby(
                "kode"
            )["kualitas"].mean()

            jurnal_agg["kualitas_jurnal"] = kualitas_agg

        ringkas = ringkas.merge(
            jurnal_agg,
            left_on="kode",
            right_index=True,
            how="left"
        )

    # Kolom default jika belum ada jurnal
    for kolom in [
        "jumlah_jurnal",
        "kelengkapan",
        "kualitas_jurnal"
    ]:
        if kolom not in ringkas.columns:
            ringkas[kolom] = None

    ringkas["jumlah_jurnal"] = (
        ringkas["jumlah_jurnal"].fillna(0).astype(int)
    )

    ringkas["kelengkapan"] = (
        ringkas["kelengkapan"] * 100
    ).round(0)

    ringkas["kualitas_jurnal"] = (
        ringkas["kualitas_jurnal"].round(2)
    )

    ringkas["perubahan_skor"] = (
        ringkas["perubahan_skor"].round(1)
    )

    # ==========================================================
    # 9. LOGIKA STATUS PESERTA
    # ==========================================================

    if not jurnal.empty:
        aktivitas_terakhir = (
            jurnal.groupby("kode")["tanggal"].max()
        )
    else:
        aktivitas_terakhir = pd.Series(dtype="object")

    def tentukan_status(baris):
        if baris["hari_program"] >= DURASI_PROGRAM:
            return "Selesai"

        tanggal_aktivitas = aktivitas_terakhir.get(
            baris["kode"]
        )

        if pd.notna(tanggal_aktivitas):
            if tanggal_aktivitas >= batas_aktif:
                return "Aktif"

        return "Belum aktif"

    ringkas["status"] = ringkas.apply(
        tentukan_status,
        axis=1
    )

    # ==========================================================
    # 10. FILTER PESERTA
    # ==========================================================

    f1, f2 = st.columns(2)

    with f1:
        pilihan_mentor = st.selectbox(
            "Filter berdasarkan mentor",
            ["Semua Mentor"] + MENTORS,
            key="filter_mentor_pengelola"
        )

    with f2:
        pilihan_status = st.selectbox(
            "Filter berdasarkan status",
            ["Semua Status", "Aktif", "Belum aktif", "Selesai"],
            key="filter_status_pengelola"
        )

    hasil = ringkas.copy()

    if pilihan_mentor != "Semua Mentor":
        hasil = hasil[
            hasil["mentor"] == pilihan_mentor
        ]

    if pilihan_status != "Semua Status":
        hasil = hasil[
            hasil["status"] == pilihan_status
        ]

    # ==========================================================
    # 11. TABEL PERKEMBANGAN PESERTA
    # ==========================================================

    kolom_tampil = [
        "kode",
        "mentor",
        "hari_program",
        "pre",
        "post",
        "perubahan_skor",
        "jumlah_jurnal",
        "kelengkapan",
        "kualitas_jurnal",
        "status"
    ]

    tabel = hasil[kolom_tampil].copy()

    tabel.columns = [
        "Kode Peserta",
        "Mentor",
        "Hari Program",
        "Pre-test",
        "Post-test",
        "Perubahan Skor",
        "Jumlah Jurnal",
        "Kelengkapan (%)",
        "Kualitas Jurnal (1–4)",
        "Status"
    ]

    st.caption(
        f"Menampilkan {len(tabel)} dari {total_peserta} peserta."
    )

    st.dataframe(
        tabel,
        hide_index=True,
        width="stretch",
        column_config={
            "Hari Program": st.column_config.NumberColumn(
                format="%d"
            ),
            "Pre-test": st.column_config.NumberColumn(
                format="%.0f"
            ),
            "Post-test": st.column_config.NumberColumn(
                format="%.0f"
            ),
            "Perubahan Skor": st.column_config.NumberColumn(
                format="%+.1f"
            ),
            "Kelengkapan (%)": st.column_config.NumberColumn(
                format="%.0f%%"
            ),
            "Kualitas Jurnal (1–4)": st.column_config.NumberColumn(
                format="%.2f"
            )
        }
    )

    # ==========================================================
    # 12. UNDUH LAPORAN
    # ==========================================================

    st.divider()

    st.subheader("Ekspor Laporan Program")

    st.caption(
        "Unduh data perkembangan peserta berdasarkan filter "
        "yang sedang diterapkan."
    )

    csv = tabel.to_csv(index=False).encode("utf-8-sig")

    st.download_button(
        label="Unduh Laporan Peserta (CSV)",
        data=csv,
        file_name="laporan_qpoim.csv",
        mime="text/csv",
        use_container_width=True
    )

    st.caption(
        "Catatan metodologis: perubahan skor pre-test dan post-test "
        "merupakan perubahan yang teramati, bukan bukti hubungan kausal "
        "antara program dan peningkatan literasi. "
        "Skor kualitas jurnal hanya menghitung jurnal yang sudah dinilai mentor."
    )

def styling_qpoim():

    st.markdown("""
    <style>

    /* SIDEBAR BACKGROUND */
    [data-testid="stSidebar"] {
        background-color: #142B49;
        border-right: 1px solid #243D59;
    }

    /* SIDEBAR TEXT */
    [data-testid="stSidebar"] * {
        color: #E8EFF7;
    }

    /* SIDEBAR TITLE */
    [data-testid="stSidebar"] h1 {
        color: #FFFFFF;
        font-size: 27px;
        font-weight: 800;
        letter-spacing: 1px;
    }

    /* SIDEBAR CAPTION */
    [data-testid="stSidebar"] .stCaption {
        color: #A9BCD0;
    }

    /* SIDEBAR DIVIDER */
    [data-testid="stSidebar"] hr {
        border-color: #38516C;
    }

    /* RADIO OPTIONS */
    [data-testid="stSidebar"] .stRadio label {
        color: #E8EFF7;
        font-weight: 500;
    }

    /* INPUT */
    [data-testid="stSidebar"] input {
        background-color: #203D5B;
        color: white;
        border: 1px solid #49627D;
        border-radius: 8px;
    }

    /* SELECTBOX */
    [data-testid="stSidebar"] [data-baseweb="select"] {
        background-color: #203D5B;
        border-radius: 8px;
    }

    /* BUTTON */
    [data-testid="stSidebar"] .stButton button {
        background-color: #1EAD79;
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        transition: 0.2s;
    }

    [data-testid="stSidebar"] .stButton button:hover {
        background-color: #168C62;
        color: white;
    }

    /* MAIN CONTENT */
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    </style>
    """, unsafe_allow_html=True)


def main():

    st.set_page_config(
        page_title="Q-POIM | Investment Mentoring",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state=320
    )

    styling_qpoim()

    # ==========================================
    # SIDEBAR BRANDING
    # ==========================================

    with st.sidebar:

        st.title("Q-POIM")

        st.caption(
            "QUALITY-ORIENTED INVESTMENT MENTORING"
        )

        st.divider()

        st.markdown("##### NAVIGASI UTAMA")

        peran = st.radio(
            "Pilih ruang kerja",
            [
                "Peserta",
                "Mentor",
                "Pengelola GI"
            ],
            label_visibility="collapsed"
        )

        st.divider()

        st.markdown("##### INFORMASI PLATFORM")

        st.caption(
            "Platform pendampingan dan evaluasi "
            "kualitas pengambilan keputusan investasi."
        )

        st.divider()

        with st.expander("Tentang Q-POIM"):

            st.write(
                "Q-POIM merupakan platform pendampingan "
                "investasi yang berorientasi pada literasi, "
                "refleksi, dan kualitas proses pengambilan "
                "keputusan."
            )

            st.caption(
                "Versi prototipe"
            )

        st.divider()

        # ======================================
        # DEMO MODE
        # ======================================

        with st.expander("Mode Demonstrasi"):

            st.warning(
                "Gunakan fitur ini hanya untuk database demo."
            )

            if st.button(
                "Muat Data Contoh",
                use_container_width=True
            ):

                isi_data_contoh()

                st.success(
                    "Data contoh berhasil dimuat."
                )

                st.rerun()

        st.divider()

        st.caption(
            "Q-POIM © 2026"
        )

        st.caption(
            "Tidak terhubung ke rekening sekuritas "
            "dan tidak memberikan rekomendasi efek."
        )

    # ==========================================
    # ROUTING DASHBOARD
    # ==========================================

    if peran == "Peserta":

        halaman_peserta()

    elif peran == "Mentor":

        halaman_mentor()

    elif peran == "Pengelola GI":

        halaman_pengelola()


if __name__ == "__main__":
    main()
