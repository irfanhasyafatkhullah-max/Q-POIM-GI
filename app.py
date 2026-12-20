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
    kode = st.sidebar.text_input("Kode peserta", placeholder="contoh: P-07").strip().upper()
    if not kode:
        st.info("Masukkan kode peserta di menu samping.")
        return
    data = q("SELECT * FROM peserta WHERE kode=?", (kode,))

    if data.empty:  # Hari ke-0: registrasi
        st.header("Registrasi program (Hari ke-0)")
        mentor = st.selectbox("Mentor GI", MENTORS)
        setuju = st.checkbox("Saya menyetujui penggunaan data jurnal untuk pendampingan dan "
                             "evaluasi program. Data disimpan dengan kode, tanpa nama.")
        if st.button("Daftar", disabled=not setuju):
            run("INSERT INTO peserta VALUES (?,?,?,?,?,1)",
                (kode, mentor, date.today().isoformat(), None, None))
            st.rerun()
        return

    p = data.iloc[0]
    hari = hari_ke(p["mulai"])
    st.header(f"Halo, {kode}")
    st.progress(min(hari, DURASI_PROGRAM) / DURASI_PROGRAM,
                text=f"Hari ke-{hari} dari {DURASI_PROGRAM} · {p['mentor']}")

    if pd.isna(p["pre"]):
        form_tes(kode, "pre")
        return

    tab_jurnal, tab_riwayat, tab_materi, tab_tes = st.tabs(
        ["Catat keputusan", "Riwayat & umpan balik", "Learning Center", "Post-test"])

    with tab_jurnal:
        with st.form("jurnal", clear_on_submit=True):
            kep = st.radio("Jenis keputusan", JENIS_KEPUTUSAN, horizontal=True)
            efek = st.text_input("Efek yang dipertimbangkan")
            alasan = st.text_area("Alasan keputusan")
            sumber = st.multiselect("Sumber informasi", SUMBER)
            risiko = st.text_area("Risiko yang dipertimbangkan")
            alt = st.text_area("Alternatif yang dipertimbangkan")
            rencana = st.text_area("Rencana evaluasi (kapan dan dengan kondisi apa ditinjau ulang)")
            if st.form_submit_button("Simpan entri"):
                if not alasan.strip():
                    st.warning("Alasan keputusan wajib diisi.")
                else:
                    e = dict(keputusan=kep, efek=efek, alasan=alasan, sumber=", ".join(sumber),
                             risiko=risiko, alternatif=alt, rencana=rencana)
                    lengkap, tanya = kelengkapan(e), pertanyaan_reflektif(e)
                    run("""INSERT INTO jurnal(kode,tanggal,keputusan,efek,alasan,sumber,risiko,
                           alternatif,rencana,kelengkapan,pertanyaan) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                        (kode, date.today().isoformat(), kep, efek, alasan, e["sumber"],
                         risiko, alt, rencana, lengkap, tanya))
                    st.success(f"Entri tersimpan. Kelengkapan: {int(lengkap * 100)}%")
                    st.info(f"Pertanyaan reflektif: {tanya}")
        st.caption("Pertanyaan reflektif bukan rekomendasi membeli atau menjual. "
                   "Skor kualitas diberikan oleh mentor.")

    with tab_riwayat:
        riwayat = q("SELECT * FROM jurnal WHERE kode=? ORDER BY id DESC", (kode,))
        if riwayat.empty:
            st.write("Belum ada entri.")
        for _, r in riwayat.iterrows():
            with st.expander(f"{r['tanggal']} · {r['keputusan']} · {r['efek'] or '-'}"):
                st.write(f"**Alasan:** {r['alasan']}")
                st.write(f"**Kelengkapan:** {int(r['kelengkapan'] * 100)}%")
                st.write(f"**Pertanyaan reflektif:** {r['pertanyaan']}")
                if r["ditinjau"]:
                    skor = [r["r1"], r["r2"], r["r3"], r["r4"]]
                    st.write("**Rubrik mentor:** " + ", ".join(
                        f"{a} {int(s)}" for a, s in zip(ASPEK_RUBRIK, skor)))
                    if r["catatan"]:
                        st.write(f"**Catatan mentor:** {r['catatan']}")
                else:
                    st.caption("Menunggu tinjauan mentor.")

    with tab_materi:
        for judul, isi in MATERI.items():
            with st.expander(judul):
                st.write(isi)

    with tab_tes:
        if not pd.isna(p["post"]):
            st.success(f"Post-test selesai. Skor pre-test {int(p['pre'])} → post-test {int(p['post'])}.")
        elif hari >= HARI_POST_TEST:
            form_tes(kode, "post")
        else:
            st.info(f"Post-test dibuka pada hari ke-{HARI_POST_TEST}.")


def halaman_mentor():
    mentor = st.sidebar.selectbox("Mentor", MENTORS)
    st.header(f"Tinjauan jurnal · {mentor}")
    antre = q("""SELECT j.* FROM jurnal j JOIN peserta p ON j.kode=p.kode
                 WHERE p.mentor=? AND j.ditinjau=0 ORDER BY j.id""", (mentor,))
    if antre.empty:
        st.success("Tidak ada entri yang menunggu tinjauan.")
        return
    st.caption(f"{len(antre)} entri menunggu. Skala rubrik: 1 = perlu bimbingan, 4 = sangat baik.")
    for _, r in antre.iterrows():
        with st.expander(f"{r['kode']} · {r['keputusan']} · {r['tanggal']}"):
            for label, kolom in [("Efek", "efek"), ("Alasan", "alasan"), ("Sumber", "sumber"),
                                 ("Risiko", "risiko"), ("Alternatif", "alternatif"),
                                 ("Rencana evaluasi", "rencana")]:
                st.write(f"**{label}:** {r[kolom] or '— (kosong)'}")
            st.caption(f"Kelengkapan otomatis: {int(r['kelengkapan'] * 100)}% · "
                       f"Pertanyaan reflektif: {r['pertanyaan']}")
            with st.form(f"rubrik_{r['id']}"):
                skor = [st.slider(a, 1, 4, 2, key=f"{r['id']}_{i}") for i, a in enumerate(ASPEK_RUBRIK)]
                catatan = st.text_area("Catatan untuk peserta", key=f"cat_{r['id']}")
                if st.form_submit_button("Simpan penilaian"):
                    run("UPDATE jurnal SET r1=?,r2=?,r3=?,r4=?,catatan=?,ditinjau=1 WHERE id=?",
                        (*skor, catatan, int(r["id"])))
                    st.rerun()


def halaman_pengelola():
    st.header("Dasbor pemantauan Galeri Investasi")
    peserta = q("SELECT * FROM peserta")
    jurnal = q("SELECT * FROM jurnal")
    if peserta.empty:
        st.info("Belum ada peserta. Gunakan tombol data contoh di menu samping untuk mencoba.")
        return

    batas = (date.today() - timedelta(days=14)).isoformat()
    aktif = jurnal[jurnal["tanggal"] >= batas]["kode"].nunique()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Peserta aktif (14 hari)", f"{aktif} / {len(peserta)}")
    c2.metric("Rata-rata pre-test", f"{peserta['pre'].mean():.0f}" if peserta["pre"].notna().any() else "-")
    c3.metric("Kelengkapan jurnal", f"{jurnal['kelengkapan'].mean() * 100:.0f}%" if not jurnal.empty else "-")
    c4.metric("Menunggu tinjauan", int((jurnal["ditinjau"] == 0).sum()))

    if not jurnal.empty:
        kiri, kanan = st.columns(2)
        with kiri:
            st.subheader("Jenis keputusan tercatat")
            st.bar_chart(jurnal["keputusan"].value_counts().reindex(JENIS_KEPUTUSAN, fill_value=0))
        with kanan:
            st.subheader("Rata-rata rubrik mentor (1–4)")
            dinilai = jurnal[jurnal["ditinjau"] == 1]
            if dinilai.empty:
                st.write("Belum ada entri yang dinilai.")
            else:
                st.bar_chart(pd.Series(dinilai[["r1", "r2", "r3", "r4"]].mean().values, index=ASPEK_RUBRIK))

    st.subheader("Perkembangan peserta")
    ringkas = peserta[["kode", "mentor", "pre", "post"]].copy()
    if not jurnal.empty:
        agg = jurnal.groupby("kode").agg(entri=("id", "count"), kelengkapan=("kelengkapan", "mean"))
        ringkas = ringkas.merge(agg, left_on="kode", right_index=True, how="left")
        ringkas["kelengkapan"] = (ringkas["kelengkapan"] * 100).round(0)
    st.dataframe(ringkas, hide_index=True, width="stretch")
    st.download_button("Unduh laporan (CSV)", ringkas.to_csv(index=False), "laporan_qpoim.csv", "text/csv")
    st.caption("Kenaikan skor pre/post-test adalah perubahan yang teramati, bukan bukti kausal. "
               "Gunakan kelompok pembanding pada uji coba.")


# ---------------------------------------------------------------- utama
def main():
    st.set_page_config(page_title="Q-POIM", layout="wide")
    st.sidebar.title("Q-POIM")
    st.sidebar.caption("Pendamping Galeri Investasi · prototipe")
    peran = st.sidebar.radio("Masuk sebagai", ["Peserta", "Mentor", "Pengelola GI"])
    if st.sidebar.button("Isi data contoh (demo)"):
        isi_data_contoh()
        st.sidebar.success("Data contoh dimuat.")
    st.sidebar.divider()
    st.sidebar.caption("Tidak terhubung ke rekening sekuritas. Tidak memberi rekomendasi efek.")

    {"Peserta": halaman_peserta, "Mentor": halaman_mentor,
     "Pengelola GI": halaman_pengelola}[peran]()


if __name__ == "__main__":
    main()
