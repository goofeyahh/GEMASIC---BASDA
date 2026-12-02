"""
GEMASIC - Sistem Informasi Pengelolaan Beasiswa Cinta Bergema (CLI)
Pemerintah Kabupaten Jember
Butuh: pip install psycopg2-binary
"""
import psycopg2  # library untuk konek ke PostgreSQL
from datetime import datetime  # untuk mengecek format tanggal

# =====================================================
# 1. KONFIGURASI KONEKSI (ubah hanya di sini)
# =====================================================
KONFIGURASI_DB = {
    "host": "localhost",        # alamat server database
    "port": 5432,               # port PostgreSQL
    "dbname": "GEMASIC",        # nama database
    "user": "postgres",         # username database
    "password": "anjaybasda",   # password database (hardcode untuk demo)
}

PINK = "\033[38;5;213m"  # kode warna pink untuk judul
RESET = "\033[0m"        # kode untuk mengembalikan warna normal

BANNER = r"""
  ____ _____ __  __    _    ____ ___ ____
 / ___| ____|  \/  |  / \  / ___|_ _/ ___|
| |  _|  _| | |\/| | / _ \ \___ \| | |
| |_| | |___| |  | |/ ___ \ ___) | | |___
 \____|_____|_|  |_/_/   \_\____/___\____|
   Beasiswa Cinta Bergema - Kabupaten Jember
"""

koneksi = None  # diisi oleh buka_koneksi(), dipakai semua fungsi


# =====================================================
# 2. FUNGSI BANTU DATABASE
# =====================================================
def buka_koneksi():
    # membuka koneksi sekali di awal program
    global koneksi  # supaya variabel di atas ikut terisi
    try:
        koneksi = psycopg2.connect(**KONFIGURASI_DB)  # konek memakai konfigurasi
        return True
    except psycopg2.Error as galat:  # kalau gagal konek
        print("Gagal konek ke database:", galat)
        return False


def pesan_galat(galat):
    # ambil baris pertama pesan error agar tampilan rapi
    return str(galat).split("\n")[0]


def ambil_data(sql, parameter=()):
    # menjalankan SELECT, mengembalikan semua baris (list)
    kursor = None
    try:
        kursor = koneksi.cursor()  # buat cursor
        kursor.execute(sql, parameter)  # jalankan query dengan parameter (%s)
        hasil = kursor.fetchall()  # ambil semua baris
        koneksi.commit()  # akhiri transaksi baca
        return hasil
    except psycopg2.Error as galat:
        koneksi.rollback()  # batalkan kalau error
        print("[ERROR]", pesan_galat(galat))
        return []
    finally:
        if kursor is not None:  # tutup cursor
            kursor.close()


def ambil_satu(sql, parameter=()):
    # menjalankan SELECT, mengembalikan 1 baris atau None kalau kosong
    hasil = ambil_data(sql, parameter)
    if len(hasil) == 0:
        return None
    return hasil[0]


def ubah_data(sql, parameter=()):
    # menjalankan INSERT/UPDATE/DELETE, mengembalikan True kalau berhasil
    kursor = None
    try:
        kursor = koneksi.cursor()
        kursor.execute(sql, parameter)
        koneksi.commit()  # simpan permanen
        return True
    except psycopg2.Error as galat:
        koneksi.rollback()  # batalkan perubahan
        print("[ERROR]", pesan_galat(galat))
        return False
    finally:
        if kursor is not None:
            kursor.close()


def simpan_dapat_id(sql, parameter=()):
    # menjalankan INSERT ... RETURNING id, mengembalikan id baru (0 kalau gagal)
    kursor = None
    try:
        kursor = koneksi.cursor()
        kursor.execute(sql, parameter)
        id_baru = kursor.fetchone()[0]  # id yang baru dibuat
        koneksi.commit()
        return id_baru
    except psycopg2.Error as galat:
        koneksi.rollback()
        print("[ERROR]", pesan_galat(galat))
        return 0
    finally:
        if kursor is not None:
            kursor.close()


# =====================================================
# 3. FUNGSI BANTU TAMPILAN & INPUT
# =====================================================
def tampilkan_banner():
    print(PINK + BANNER + RESET)


def judul(teks):
    print(PINK + "\n=== " + teks + " ===" + RESET)


def tunggu():
    input("\nTekan ENTER untuk lanjut...")


def rupiah(angka):
    # contoh: 3500000 -> Rp 3.500.000
    return "Rp " + f"{int(angka):,}".replace(",", ".")


def tampil_tabel(nama_kolom, daftar_baris):
    # mencetak hasil query dalam bentuk tabel sederhana
    if len(daftar_baris) == 0:
        print("(kosong)")
        return
    print(" | ".join(nama_kolom))
    print("-" * 70)
    for baris in daftar_baris:
        teks = []
        for isi in baris:
            teks.append(str(isi))
        print(" | ".join(teks))


def menu(nama, daftar_pilihan):
    # menampilkan menu bernomor, mengembalikan teks pilihan yang dipilih
    judul(nama)
    nomor = 1
    for pilihan in daftar_pilihan:
        print(str(nomor) + ". " + pilihan)
        nomor = nomor + 1
    while True:
        isian = input("Pilih (angka): ").strip()
        if isian.isdigit() and 1 <= int(isian) <= len(daftar_pilihan):
            return daftar_pilihan[int(isian) - 1]
        print("Pilihan tidak valid.")


def tanya(label, maksimal=100):
    # input teks wajib diisi, dibatasi panjang sesuai kolom database
    while True:
        isian = input(label + ": ").strip()
        if isian == "":
            print("Tidak boleh kosong.")
        elif len(isian) > maksimal:
            print(f"Maksimal {maksimal} karakter.")
        else:
            return isian


def tanya_opsional(label, maksimal):
    # input teks boleh kosong (hasilnya None, cocok untuk kolom NULL)
    while True:
        isian = input(label + " (boleh kosong): ").strip()
        if len(isian) > maksimal:
            print(f"Maksimal {maksimal} karakter.")
        elif isian == "":
            return None
        else:
            return isian


def tanya_password(label):
    # input password memakai input() biasa (getpass sering tidak bisa dipakai
    # di terminal editor seperti VS Code/PyCharm/IDLE sehingga tidak bisa mengetik)
    while True:
        isian = input(label + ": ").strip()
        if isian != "" and len(isian) <= 100:
            return isian
        print("Password wajib diisi (maksimal 100 karakter).")


def tanya_angka(label, minimal=0, maksimal=999999999):
    # input angka bulat dalam rentang tertentu
    while True:
        isian = input(label + ": ").strip()
        if isian.isdigit() and minimal <= int(isian) <= maksimal:
            return int(isian)
        print(f"Harus angka antara {minimal} dan {maksimal}.")


def tanya_digit(label, panjang_min, panjang_maks):
    # input yang hanya boleh angka dengan panjang tertentu (NIM, NIK, no HP)
    while True:
        isian = input(label + ": ").strip()
        if isian.isdigit() and panjang_min <= len(isian) <= panjang_maks:
            return isian
        print(f"Harus angka {panjang_min}-{panjang_maks} digit.")


def tanya_email():
    while True:
        isian = input("Email: ").strip()
        if "@" in isian and "." in isian and len(isian) <= 100:
            return isian
        print("Format email tidak valid.")


def tanya_tanggal(label):
    # input tanggal format YYYY-MM-DD, tanggal yang tidak ada akan ditolak
    while True:
        isian = input(label + " (YYYY-MM-DD): ").strip()
        try:
            datetime.strptime(isian, "%Y-%m-%d")  # cek valid atau tidak
            return isian
        except ValueError:
            print("Tanggal tidak valid.")


def tanya_ya(label):
    # pertanyaan ya/tidak, True kalau menjawab y
    return input(label + " (y/n): ").strip().lower() == "y"


def pilih_id(sql, parameter, nama_kolom, label):
    # tampilkan hasil query (kolom pertama = id), minta user memilih id
    # mengembalikan 0 kalau batal atau datanya kosong
    daftar_baris = ambil_data(sql, parameter)
    tampil_tabel(nama_kolom, daftar_baris)
    if len(daftar_baris) == 0:
        return 0
    while True:
        id_pilihan = tanya_angka(label + " (0 = batal)")
        if id_pilihan == 0:
            return 0
        for baris in daftar_baris:
            if baris[0] == id_pilihan:
                return id_pilihan
        print("ID tidak ada di daftar.")


def pilih_universitas():
    # pilih universitas dari daftar; kalau tidak ada, bisa menambah universitas baru
    # mengembalikan id universitas, atau 0 kalau dibatalkan
    while True:
        daftar_baris = ambil_data("SELECT id_universitas, nama_universitas FROM universitas ORDER BY 1")
        tampil_tabel(["ID", "Universitas"], daftar_baris)
        id_pilihan = tanya_angka("ID universitas (0 = universitas saya tidak ada / tambah baru)")
        if id_pilihan != 0:
            for baris in daftar_baris:
                if baris[0] == id_pilihan:
                    return id_pilihan
            print("ID tidak ada di daftar.")
        else:
            nama_baru = input("Nama universitas baru (kosongkan untuk batal): ").strip()
            if nama_baru == "":
                return 0
            if len(nama_baru) > 100:
                print("Maksimal 100 karakter.")
            elif ambil_satu("SELECT 1 FROM universitas WHERE lower(nama_universitas) = lower(%s)", (nama_baru,)):
                print("Universitas itu sudah ada di daftar, pilih dari daftar.")  # cegah duplikat
            else:
                id_baru = simpan_dapat_id(
                    "INSERT INTO universitas (nama_universitas) VALUES (%s) RETURNING id_universitas",
                    (nama_baru,),
                )
                if id_baru != 0:
                    print("Universitas baru ditambahkan.")
                    return id_baru


def pilih_prodi(id_universitas):
    # pilih program studi milik universitas tertentu; kalau tidak ada, bisa menambah baru
    # mengembalikan id program studi, atau 0 kalau dibatalkan
    while True:
        daftar_baris = ambil_data(
            "SELECT id_program_studi, nama_program_studi FROM program_studi "
            "WHERE id_universitas = %s ORDER BY 1",
            (id_universitas,),
        )
        tampil_tabel(["ID", "Program studi"], daftar_baris)
        id_pilihan = tanya_angka("ID program studi (0 = prodi saya tidak ada / tambah baru)")
        if id_pilihan != 0:
            for baris in daftar_baris:
                if baris[0] == id_pilihan:
                    return id_pilihan
            print("ID tidak ada di daftar.")
        else:
            nama_baru = input("Nama program studi baru (kosongkan untuk batal): ").strip()
            if nama_baru == "":
                return 0
            if len(nama_baru) > 100:
                print("Maksimal 100 karakter.")
            elif ambil_satu(
                "SELECT 1 FROM program_studi WHERE id_universitas = %s AND lower(nama_program_studi) = lower(%s)",
                (id_universitas, nama_baru),
            ):
                print("Program studi itu sudah ada di daftar, pilih dari daftar.")
            else:
                id_baru = simpan_dapat_id(
                    "INSERT INTO program_studi (nama_program_studi, id_universitas) "
                    "VALUES (%s, %s) RETURNING id_program_studi",
                    (nama_baru, id_universitas),
                )
                if id_baru != 0:
                    print("Program studi baru ditambahkan.")
                    return id_baru


def sisa_kuota(id_jalur):
    # sisa kuota = kuota - jumlah penetapan 'Diterima' pada jalur tersebut
    data = ambil_satu(
        "SELECT j.kuota - COUNT(t.id_penetapan) "
        "FROM jalur_beasiswa j "
        "LEFT JOIN pendaftaran pd ON pd.id_jalur = j.id_jalur "
        "LEFT JOIN penetapan t ON t.id_pendaftaran = pd.id_pendaftaran "
        "AND t.status_keputusan = 'Diterima' "
        "WHERE j.id_jalur = %s GROUP BY j.kuota",
        (id_jalur,),
    )
    if data is None:
        return 0
    return data[0]


def sinkron_status(id_pendaftaran):
    # status 'Diverifikasi' jika SEMUA persyaratan jalur sudah ada dokumennya,
    # dan SEMUA dokumen sudah diperiksa tanpa hasil 'Tidak Valid'. Selain itu 'Menunggu'.
    belum_beres = ambil_satu(
        "SELECT 1 WHERE "
        "EXISTS (SELECT 1 FROM pendaftaran pd "
        "        JOIN persyaratan s ON s.id_jalur = pd.id_jalur "
        "        WHERE pd.id_pendaftaran = %s "
        "        AND NOT EXISTS (SELECT 1 FROM dokumen_persyaratan d "
        "                        WHERE d.id_pendaftaran = pd.id_pendaftaran "
        "                        AND d.id_persyaratan = s.id_persyaratan)) "
        "OR EXISTS (SELECT 1 FROM dokumen_persyaratan d WHERE d.id_pendaftaran = %s "
        "           AND (NOT EXISTS (SELECT 1 FROM verifikasi v WHERE v.id_dokumen = d.id_dokumen) "
        "                OR EXISTS (SELECT 1 FROM verifikasi v WHERE v.id_dokumen = d.id_dokumen "
        "                           AND v.status_verifikasi = 'Tidak Valid')))",
        (id_pendaftaran, id_pendaftaran),
    )
    if belum_beres is None:  # semuanya beres
        ubah_data(
            "UPDATE pendaftaran SET status_pendaftaran = 'Diverifikasi' "
            "WHERE id_pendaftaran = %s AND status_pendaftaran = 'Menunggu'",
            (id_pendaftaran,),
        )
    else:  # masih ada yang kurang / tidak valid
        ubah_data(
            "UPDATE pendaftaran SET status_pendaftaran = 'Menunggu' "
            "WHERE id_pendaftaran = %s AND status_pendaftaran = 'Diverifikasi'",
            (id_pendaftaran,),
        )


def tampilkan_jalur():
    # menampilkan semua jalur beserta kuota, sisa kuota, dan persyaratannya
    daftar_jalur = ambil_data(
        "SELECT id_jalur, nama_jalur, deskripsi, kuota FROM jalur_beasiswa ORDER BY id_jalur"
    )
    if len(daftar_jalur) == 0:
        print("Belum ada jalur beasiswa.")
        return
    for id_jalur, nama_jalur, deskripsi, kuota in daftar_jalur:
        print(f"\n[{id_jalur}] {nama_jalur} (kuota {kuota}, sisa {sisa_kuota(id_jalur)})")
        print("    " + str(deskripsi))
        daftar_syarat = ambil_data(
            "SELECT nama_persyaratan FROM persyaratan WHERE id_jalur = %s ORDER BY id_persyaratan",
            (id_jalur,),
        )
        for syarat in daftar_syarat:
            print("    - " + syarat[0])


def tampilkan_anggaran():
    # menampilkan total, terpakai, dan sisa anggaran per tahun
    judul("ANGGARAN BEASISWA")
    data = ambil_data(
        "SELECT id_anggaran, nama_anggaran, tahun_anggaran, total_anggaran, sisa_anggaran "
        "FROM anggaran_beasiswa ORDER BY tahun_anggaran DESC, id_anggaran"
    )
    hasil = []
    for baris in data:
        terpakai = baris[3] - baris[4]  # total dikurangi sisa
        hasil.append((baris[0], baris[1], baris[2], rupiah(baris[3]), rupiah(terpakai), rupiah(baris[4])))
    tampil_tabel(["ID", "Nama", "Tahun", "Total", "Terpakai", "Sisa"], hasil)


# =====================================================
# 4. LOGIN & REGISTRASI
# =====================================================
def login():
    # mengembalikan (id_pengguna, nama, peran) atau None
    # peran: mahasiswa / verifikator / pencairan (dari jenis_pengguna dan jabatan petugas)
    judul("LOGIN")
    email = tanya("Email")
    kata_sandi = tanya_password("Password")
    data = ambil_satu(
        "SELECT p.id_pengguna, p.nama_pengguna, p.status_akun, p.jenis_pengguna, pt.jabatan "
        "FROM pengguna p LEFT JOIN petugas pt ON pt.id_pengguna = p.id_pengguna "
        "WHERE lower(p.email) = lower(%s) AND p.password = %s",
        (email, kata_sandi),
    )
    if data is None:
        print("Email atau password salah.")
        return None
    id_pengguna, nama, status_akun, jenis, jabatan = data
    if status_akun != "Aktif":
        print("Akun nonaktif.")
        return None
    if jenis == "Mahasiswa":
        return (id_pengguna, nama, "mahasiswa")
    if jabatan == "Verifikator":
        return (id_pengguna, nama, "verifikator")
    if jabatan == "Petugas Pencairan":
        return (id_pengguna, nama, "pencairan")
    print("Data petugas belum lengkap.")
    return None


def registrasi_mahasiswa():
    judul("REGISTRASI MAHASISWA")
    nama = tanya("Nama lengkap")
    email = tanya_email()
    kata_sandi = tanya_password("Password")
    nik = tanya_digit("NIK (16 digit)", 16, 16)
    nim = tanya_digit("NIM", 5, 20)
    tanggal_lahir = tanya_tanggal("Tanggal lahir")
    no_hp = tanya_digit("No. HP", 10, 15)
    kelurahan = tanya("Kelurahan")
    kecamatan = tanya("Kecamatan")
    kabupaten = tanya("Kabupaten")

    # universitas & program studi dipilih dari data yang ada, atau ditambah baru kalau tidak ada
    id_universitas = pilih_universitas()
    if id_universitas == 0:
        return
    id_prodi = pilih_prodi(id_universitas)
    if id_prodi == 0:
        return

    # cek duplikat dulu supaya pesan errornya jelas
    if ambil_satu("SELECT 1 FROM pengguna WHERE lower(email) = lower(%s) OR nik = %s", (email, nik)):
        print("Email atau NIK sudah terdaftar.")
        return
    if ambil_satu("SELECT 1 FROM mahasiswa WHERE nim = %s OR no_hp = %s", (nim, no_hp)):
        print("NIM atau No. HP sudah terdaftar.")
        return

    # dua INSERT dalam satu transaksi: pengguna (supertype) lalu mahasiswa (subtype)
    kursor = None
    try:
        kursor = koneksi.cursor()
        kursor.execute(
            "INSERT INTO pengguna (nik, nama_pengguna, email, password, status_akun, jenis_pengguna) "
            "VALUES (%s, %s, %s, %s, 'Aktif', 'Mahasiswa') RETURNING id_pengguna",
            (nik, nama, email, kata_sandi),
        )
        id_pengguna = kursor.fetchone()[0]  # id yang baru dibuat
        kursor.execute(
            "INSERT INTO mahasiswa (id_pengguna, nim, tanggal_lahir, no_hp, kelurahan, "
            "kecamatan, kabupaten, id_program_studi) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (id_pengguna, nim, tanggal_lahir, no_hp, kelurahan, kecamatan, kabupaten, id_prodi),
        )
        koneksi.commit()
        print("Registrasi berhasil. Silakan login.")
    except psycopg2.Error as galat:
        koneksi.rollback()  # kalau salah satu gagal, dua-duanya dibatalkan
        print("[ERROR] Registrasi gagal:", pesan_galat(galat))
    finally:
        if kursor is not None:
            kursor.close()


# =====================================================
# 5. FITUR MAHASISWA
# =====================================================
def mahasiswa_daftar(id_mahasiswa):
    judul("DAFTAR BEASISWA")
    id_jalur = pilih_id(
        "SELECT id_jalur, nama_jalur, kuota FROM jalur_beasiswa ORDER BY 1",
        (), ["ID", "Jalur", "Kuota"], "ID jalur")
    if id_jalur == 0:
        return
    daftar_syarat = ambil_data(
        "SELECT nama_persyaratan, deskripsi_persyaratan FROM persyaratan "
        "WHERE id_jalur = %s ORDER BY id_persyaratan",
        (id_jalur,),
    )
    tampil_tabel(["Persyaratan", "Keterangan"], daftar_syarat)
    if not tanya_ya("Daftar ke jalur ini?"):
        return
    if ambil_satu("SELECT 1 FROM pendaftaran WHERE id_jalur = %s AND id_pengguna = %s",
                  (id_jalur, id_mahasiswa)):
        print("Kamu sudah terdaftar di jalur ini.")
        return
    if ubah_data(
        "INSERT INTO pendaftaran (tanggal_daftar, status_pendaftaran, id_jalur, id_pengguna) "
        "VALUES (CURRENT_DATE, 'Menunggu', %s, %s)",
        (id_jalur, id_mahasiswa),
    ):
        print("Pendaftaran berhasil. Lengkapi dokumen lewat menu Upload dokumen.")


def mahasiswa_upload(id_mahasiswa):
    judul("UPLOAD DOKUMEN")
    # dokumen menempel pada satu pendaftaran yang masih dalam tahap pemeriksaan berkas
    id_pendaftaran = pilih_id(
        "SELECT pd.id_pendaftaran, j.nama_jalur, pd.tanggal_daftar, pd.status_pendaftaran "
        "FROM pendaftaran pd JOIN jalur_beasiswa j ON j.id_jalur = pd.id_jalur "
        "WHERE pd.id_pengguna = %s AND pd.status_pendaftaran IN ('Menunggu', 'Diverifikasi') "
        "ORDER BY 1",
        (id_mahasiswa,), ["ID", "Jalur", "Tanggal daftar", "Status"], "ID pendaftaran")
    if id_pendaftaran == 0:
        return
    jalur = ambil_satu("SELECT id_jalur FROM pendaftaran WHERE id_pendaftaran = %s", (id_pendaftaran,))
    # setiap dokumen harus terkait satu persyaratan milik jalur tersebut
    id_persyaratan = pilih_id(
        "SELECT id_persyaratan, nama_persyaratan FROM persyaratan WHERE id_jalur = %s ORDER BY 1",
        (jalur[0],), ["ID", "Persyaratan"], "ID persyaratan")
    if id_persyaratan == 0:
        return
    id_jenis = pilih_id(
        "SELECT id_jenis_dokumen, nama_jenis_dokumen FROM jenis_dokumen ORDER BY 1",
        (), ["ID", "Jenis dokumen"], "ID jenis dokumen")
    if id_jenis == 0:
        return
    nama_file = tanya("Nama file (contoh: ktp_saya.pdf)")  # sistem CLI: yang disimpan hanya nama file
    if ubah_data(
        "INSERT INTO dokumen_persyaratan (nama_file, tanggal_upload, id_jenis_dokumen, "
        "id_pendaftaran, id_persyaratan) VALUES (%s, CURRENT_DATE, %s, %s, %s)",
        (nama_file, id_jenis, id_pendaftaran, id_persyaratan),
    ):
        sinkron_status(id_pendaftaran)  # hitung ulang status pendaftaran
        print("Dokumen tersimpan, menunggu verifikasi.")


def mahasiswa_perbaiki(id_mahasiswa):
    judul("LENGKAPI BERKAS PERBAIKAN")
    # dokumen yang perlu diperbaiki = punya hasil verifikasi 'Tidak Valid'
    id_dokumen = pilih_id(
        "SELECT d.id_dokumen, jd.nama_jenis_dokumen, d.nama_file, "
        "COALESCE((SELECT v.catatan_verifikasi FROM verifikasi v WHERE v.id_dokumen = d.id_dokumen "
        "          AND v.status_verifikasi = 'Tidak Valid' ORDER BY v.id_verifikasi DESC LIMIT 1), '-') "
        "FROM dokumen_persyaratan d "
        "JOIN pendaftaran pd ON pd.id_pendaftaran = d.id_pendaftaran "
        "JOIN jenis_dokumen jd ON jd.id_jenis_dokumen = d.id_jenis_dokumen "
        "WHERE pd.id_pengguna = %s AND pd.status_pendaftaran IN ('Menunggu', 'Diverifikasi') "
        "AND EXISTS (SELECT 1 FROM verifikasi v WHERE v.id_dokumen = d.id_dokumen "
        "            AND v.status_verifikasi = 'Tidak Valid') "
        "ORDER BY d.id_dokumen",
        (id_mahasiswa,), ["ID", "Jenis", "File lama", "Catatan verifikator"], "ID dokumen")
    if id_dokumen == 0:
        return
    nama_file_baru = tanya("Nama file baru")
    pemilik = ambil_satu("SELECT id_pendaftaran FROM dokumen_persyaratan WHERE id_dokumen = %s", (id_dokumen,))

    kursor = None
    try:
        kursor = koneksi.cursor()
        kursor.execute(
            "UPDATE dokumen_persyaratan SET nama_file = %s, tanggal_upload = CURRENT_DATE "
            "WHERE id_dokumen = %s",
            (nama_file_baru, id_dokumen),
        )
        # hasil verifikasi lama dihapus agar dokumen baru diperiksa ulang dari awal
        # (DDL tidak punya kolom revisi untuk menandai versi dokumen)
        kursor.execute("DELETE FROM verifikasi WHERE id_dokumen = %s", (id_dokumen,))
        koneksi.commit()
        print("Berkas perbaikan terkirim, menunggu verifikasi ulang.")
    except psycopg2.Error as galat:
        koneksi.rollback()
        print("[ERROR]", pesan_galat(galat))
        return
    finally:
        if kursor is not None:
            kursor.close()
    sinkron_status(pemilik[0])  # status pendaftaran kembali ke 'Menunggu'


def mahasiswa_status(id_mahasiswa):
    judul("STATUS PENDAFTARAN")
    data = ambil_data(
        "SELECT pd.id_pendaftaran, j.nama_jalur, pd.tanggal_daftar, pd.status_pendaftaran::text, "
        "COALESCE(pt.status_keputusan::text, '-'), COALESCE(c.status_pencairan::text, '-') "
        "FROM pendaftaran pd "
        "JOIN jalur_beasiswa j ON j.id_jalur = pd.id_jalur "
        "LEFT JOIN penetapan pt ON pt.id_pendaftaran = pd.id_pendaftaran "
        "LEFT JOIN pencairan c ON c.id_penetapan = pt.id_penetapan "
        "WHERE pd.id_pengguna = %s ORDER BY pd.id_pendaftaran",
        (id_mahasiswa,),
    )
    tampil_tabel(["ID", "Jalur", "Tanggal daftar", "Status", "Keputusan", "Pencairan"], data)

    judul("STATUS DOKUMEN")
    data = ambil_data(
        "SELECT d.id_dokumen, d.id_pendaftaran, jd.nama_jenis_dokumen, d.nama_file, "
        "CASE WHEN EXISTS (SELECT 1 FROM verifikasi v WHERE v.id_dokumen = d.id_dokumen "
        "                  AND v.status_verifikasi = 'Tidak Valid') THEN 'Perlu perbaikan' "
        "     WHEN EXISTS (SELECT 1 FROM verifikasi v WHERE v.id_dokumen = d.id_dokumen) "
        "                  THEN 'Terverifikasi' ELSE 'Menunggu' END, "
        "COALESCE((SELECT v.catatan_verifikasi FROM verifikasi v WHERE v.id_dokumen = d.id_dokumen "
        "          ORDER BY v.id_verifikasi DESC LIMIT 1), '-') "
        "FROM dokumen_persyaratan d "
        "JOIN pendaftaran pd ON pd.id_pendaftaran = d.id_pendaftaran "
        "JOIN jenis_dokumen jd ON jd.id_jenis_dokumen = d.id_jenis_dokumen "
        "WHERE pd.id_pengguna = %s ORDER BY d.id_dokumen",
        (id_mahasiswa,),
    )
    tampil_tabel(["ID", "ID Daftar", "Jenis", "File", "Status", "Catatan terakhir"], data)


def mahasiswa_pengumuman(id_mahasiswa):
    judul("PENGUMUMAN")
    id_pengumuman = pilih_id(
        "SELECT id_pengumuman, tanggal_publikasi, judul FROM pengumuman "
        "WHERE status_pengumuman = 'Dipublikasikan' "
        "ORDER BY tanggal_publikasi DESC, id_pengumuman DESC",
        (), ["ID", "Tanggal", "Judul"], "ID pengumuman yang mau dibaca")
    if id_pengumuman == 0:
        return
    data = ambil_satu("SELECT judul, isi_pengumuman FROM pengumuman WHERE id_pengumuman = %s", (id_pengumuman,))
    print("\n" + data[0])
    print(data[1])
    # setiap pengumuman dibuka, dicatat tanggal pengecekannya
    ubah_data(
        "INSERT INTO cek_pengumuman (tanggal_cek, id_pengumuman, id_mahasiswa) "
        "VALUES (CURRENT_DATE, %s, %s)",
        (id_pengumuman, id_mahasiswa),
    )


def mahasiswa_rekening(id_mahasiswa):
    judul("REKENING BANK")
    data = ambil_data(
        "SELECT id_rekening, nama_bank, nomor_rekening, nama_pemilik_rekening, status_validasi "
        "FROM rekening_bank WHERE id_mahasiswa = %s ORDER BY 1",
        (id_mahasiswa,),
    )
    tampil_tabel(["ID", "Bank", "No. Rekening", "Atas nama", "Status"], data)
    if not tanya_ya("Ajukan rekening baru?"):
        return
    nama_bank = tanya("Nama bank")
    nomor = tanya_digit("Nomor rekening", 5, 30)
    atas_nama = tanya("Atas nama")
    if ambil_satu("SELECT 1 FROM rekening_bank WHERE nomor_rekening = %s", (nomor,)):
        print("Nomor rekening sudah terdaftar.")
        return
    # status awal 'Belum Valid', petugas pencairan yang akan memvalidasi
    if ubah_data(
        "INSERT INTO rekening_bank (nama_bank, nomor_rekening, nama_pemilik_rekening, "
        "status_validasi, saldo_rekening, id_mahasiswa) VALUES (%s, %s, %s, 'Belum Valid', 0, %s)",
        (nama_bank, nomor, atas_nama, id_mahasiswa),
    ):
        print("Rekening diajukan, menunggu validasi petugas pencairan.")


def dashboard_mahasiswa(id_mahasiswa, nama):
    while True:
        tampilkan_banner()
        print("Halo, " + nama + "!")
        pilihan = menu("MENU MAHASISWA", [
            "Lihat jalur beasiswa", "Daftar beasiswa", "Upload dokumen",
            "Lengkapi berkas perbaikan", "Status pendaftaran", "Pengumuman",
            "Rekening bank", "Logout"])
        if pilihan == "Lihat jalur beasiswa":
            judul("JALUR BEASISWA")
            tampilkan_jalur()
        elif pilihan == "Daftar beasiswa":
            mahasiswa_daftar(id_mahasiswa)
        elif pilihan == "Upload dokumen":
            mahasiswa_upload(id_mahasiswa)
        elif pilihan == "Lengkapi berkas perbaikan":
            mahasiswa_perbaiki(id_mahasiswa)
        elif pilihan == "Status pendaftaran":
            mahasiswa_status(id_mahasiswa)
        elif pilihan == "Pengumuman":
            mahasiswa_pengumuman(id_mahasiswa)
        elif pilihan == "Rekening bank":
            mahasiswa_rekening(id_mahasiswa)
        else:
            return  # logout
        tunggu()


# =====================================================
# 6. FITUR VERIFIKATOR (petugas dengan jabatan 'Verifikator')
# =====================================================
def verifikator_data_pendaftaran():
    judul("DATA PENDAFTARAN")
    data = ambil_data(
        "SELECT pd.id_pendaftaran, pg.nama_pengguna, u.nama_universitas, j.nama_jalur, "
        "pd.tanggal_daftar, pd.status_pendaftaran "
        "FROM pendaftaran pd "
        "JOIN pengguna pg ON pg.id_pengguna = pd.id_pengguna "
        "JOIN mahasiswa m ON m.id_pengguna = pd.id_pengguna "
        "JOIN program_studi ps ON ps.id_program_studi = m.id_program_studi "
        "JOIN universitas u ON u.id_universitas = ps.id_universitas "
        "JOIN jalur_beasiswa j ON j.id_jalur = pd.id_jalur "
        "ORDER BY pd.id_pendaftaran"
    )
    tampil_tabel(["ID", "Mahasiswa", "Universitas", "Jalur", "Tanggal", "Status"], data)


def verifikator_verifikasi(id_petugas):
    judul("VERIFIKASI DOKUMEN")
    # dokumen yang belum pernah diperiksa (belum punya baris di tabel verifikasi)
    id_dokumen = pilih_id(
        "SELECT d.id_dokumen, pg.nama_pengguna, j.nama_jalur, s.nama_persyaratan, "
        "jd.nama_jenis_dokumen, d.nama_file "
        "FROM dokumen_persyaratan d "
        "JOIN persyaratan s ON s.id_persyaratan = d.id_persyaratan "
        "JOIN jenis_dokumen jd ON jd.id_jenis_dokumen = d.id_jenis_dokumen "
        "JOIN pendaftaran pd ON pd.id_pendaftaran = d.id_pendaftaran "
        "JOIN jalur_beasiswa j ON j.id_jalur = pd.id_jalur "
        "JOIN pengguna pg ON pg.id_pengguna = pd.id_pengguna "
        "WHERE NOT EXISTS (SELECT 1 FROM verifikasi v WHERE v.id_dokumen = d.id_dokumen) "
        "ORDER BY d.id_dokumen",
        (), ["ID", "Mahasiswa", "Jalur", "Persyaratan", "Jenis", "File"], "ID dokumen")
    if id_dokumen == 0:
        return
    hasil = menu("HASIL PEMERIKSAAN", ["Valid", "Tidak Valid"])
    if hasil == "Tidak Valid":
        catatan = tanya("Alasan (berkas perlu diperbaiki)", 500)  # wajib agar mahasiswa tahu
    else:
        catatan = tanya_opsional("Catatan verifikasi", 500)
    if ubah_data(
        "INSERT INTO verifikasi (tanggal_verifikasi, catatan_verifikasi, status_verifikasi, "
        "id_petugas, id_dokumen) VALUES (CURRENT_DATE, %s, %s, %s, %s)",
        (catatan, hasil, id_petugas, id_dokumen),
    ):
        pemilik = ambil_satu("SELECT id_pendaftaran FROM dokumen_persyaratan WHERE id_dokumen = %s",
                             (id_dokumen,))
        sinkron_status(pemilik[0])  # perbarui status pendaftaran
        print("Hasil verifikasi disimpan.")


def verifikator_nilai(id_petugas):
    judul("PENILAIAN KELAYAKAN")
    print("(hanya pendaftar berstatus Diverifikasi)")
    id_pendaftaran = pilih_id(
        "SELECT pd.id_pendaftaran, pg.nama_pengguna, j.nama_jalur "
        "FROM pendaftaran pd "
        "JOIN pengguna pg ON pg.id_pengguna = pd.id_pengguna "
        "JOIN jalur_beasiswa j ON j.id_jalur = pd.id_jalur "
        "WHERE pd.status_pendaftaran = 'Diverifikasi' ORDER BY 1",
        (), ["ID", "Mahasiswa", "Jalur"], "ID pendaftaran")
    if id_pendaftaran == 0:
        return
    nilai = tanya_angka("Nilai (0-100)", 0, 100)
    catatan = tanya_opsional("Catatan penilaian", 100)  # kolom varchar(100)

    kursor = None
    try:
        kursor = koneksi.cursor()
        kursor.execute(
            "INSERT INTO penilaian (nilai, catatan_penilaian, tanggal_penilaian, id_pendaftaran, id_petugas) "
            "VALUES (%s, %s, CURRENT_DATE, %s, %s)",
            (nilai, catatan, id_pendaftaran, id_petugas),
        )
        kursor.execute(
            "UPDATE pendaftaran SET status_pendaftaran = 'Dinilai' WHERE id_pendaftaran = %s",
            (id_pendaftaran,),
        )
        koneksi.commit()
        print("Penilaian tersimpan.")
    except psycopg2.Error as galat:
        koneksi.rollback()
        print("[ERROR]", pesan_galat(galat))
    finally:
        if kursor is not None:
            kursor.close()


def verifikator_tetapkan(id_petugas):
    judul("PENETAPAN PENERIMA")
    print("(hanya pendaftar berstatus Dinilai)")
    id_pendaftaran = pilih_id(
        "SELECT pd.id_pendaftaran, pg.nama_pengguna, j.nama_jalur, ROUND(AVG(n.nilai), 1) "
        "FROM pendaftaran pd "
        "JOIN pengguna pg ON pg.id_pengguna = pd.id_pengguna "
        "JOIN jalur_beasiswa j ON j.id_jalur = pd.id_jalur "
        "JOIN penilaian n ON n.id_pendaftaran = pd.id_pendaftaran "
        "WHERE pd.status_pendaftaran = 'Dinilai' "
        "GROUP BY pd.id_pendaftaran, pg.nama_pengguna, j.nama_jalur ORDER BY 1",
        (), ["ID", "Mahasiswa", "Jalur", "Rata-rata nilai"], "ID pendaftaran")
    if id_pendaftaran == 0:
        return
    info = ambil_satu(
        "SELECT pg.nama_pengguna, j.id_jalur, j.nama_jalur FROM pendaftaran pd "
        "JOIN pengguna pg ON pg.id_pengguna = pd.id_pengguna "
        "JOIN jalur_beasiswa j ON j.id_jalur = pd.id_jalur WHERE pd.id_pendaftaran = %s",
        (id_pendaftaran,),
    )
    if info is None:
        return
    nama_mahasiswa, id_jalur, nama_jalur = info
    keputusan = menu("KEPUTUSAN", ["Diterima", "Ditolak"])
    if keputusan == "Diterima" and sisa_kuota(id_jalur) <= 0:
        print("Kuota jalur ini sudah penuh.")
        return
    catatan = tanya_opsional("Catatan keputusan", 500)

    # penetapan wajib punya pengumuman (id_pengumuman NOT NULL) -> dibuat dulu berstatus Draft
    judul_pengumuman = "Hasil Seleksi " + nama_jalur + " atas nama " + nama_mahasiswa
    if keputusan == "Diterima":
        isi = "Selamat, " + nama_mahasiswa + " dinyatakan DITERIMA sebagai penerima " + nama_jalur + "."
    else:
        isi = "Mohon maaf, " + nama_mahasiswa + " dinyatakan DITOLAK pada " + nama_jalur + "."
        if catatan is not None:
            isi = isi + " Alasan: " + catatan

    kursor = None
    try:
        kursor = koneksi.cursor()
        kursor.execute(
            "INSERT INTO pengumuman (judul, isi_pengumuman, tanggal_publikasi, status_pengumuman, id_petugas) "
            "VALUES (%s, %s, CURRENT_DATE, 'Draft', %s) RETURNING id_pengumuman",
            (judul_pengumuman[:100], isi, id_petugas),
        )
        id_pengumuman = kursor.fetchone()[0]
        # id_pengguna dan id_petugas pada penetapan sama-sama diisi petugas yang menetapkan
        kursor.execute(
            "INSERT INTO penetapan (tanggal_penetapan, status_keputusan, catatan_keputusan, "
            "id_pengguna, id_petugas, id_pendaftaran, id_pengumuman) "
            "VALUES (CURRENT_DATE, %s, %s, %s, %s, %s, %s)",
            (keputusan, catatan, id_petugas, id_petugas, id_pendaftaran, id_pengumuman),
        )
        kursor.execute(
            "UPDATE pendaftaran SET status_pendaftaran = 'Ditetapkan' WHERE id_pendaftaran = %s",
            (id_pendaftaran,),
        )
        koneksi.commit()  # tiga langkah di atas disimpan bersamaan
        print("Keputusan " + keputusan + " tersimpan.")
        print("Pengumuman hasil berstatus Draft. Terbitkan lewat menu Pengumuman.")
    except psycopg2.Error as galat:
        koneksi.rollback()
        print("[ERROR]", pesan_galat(galat))
    finally:
        if kursor is not None:
            kursor.close()


def verifikator_pengumuman(id_petugas):
    pilihan = menu("PENGUMUMAN", ["Lihat semua", "Buat pengumuman umum", "Terbitkan draft", "Kembali"])
    if pilihan == "Lihat semua":
        data = ambil_data(
            "SELECT id_pengumuman, judul, tanggal_publikasi, status_pengumuman "
            "FROM pengumuman ORDER BY id_pengumuman"
        )
        tampil_tabel(["ID", "Judul", "Tanggal", "Status"], data)
    elif pilihan == "Buat pengumuman umum":
        status = menu("STATUS", ["Draft", "Dipublikasikan"])
        judul_baru = tanya("Judul")
        isi = tanya("Isi", 1000)
        if ubah_data(
            "INSERT INTO pengumuman (judul, isi_pengumuman, tanggal_publikasi, status_pengumuman, id_petugas) "
            "VALUES (%s, %s, CURRENT_DATE, %s, %s)",
            (judul_baru, isi, status, id_petugas),
        ):
            print("Pengumuman disimpan.")
    elif pilihan == "Terbitkan draft":
        id_pengumuman = pilih_id(
            "SELECT id_pengumuman, judul FROM pengumuman WHERE status_pengumuman = 'Draft' ORDER BY 1",
            (), ["ID", "Judul"], "ID pengumuman")
        if id_pengumuman != 0 and ubah_data(
            "UPDATE pengumuman SET status_pengumuman = 'Dipublikasikan', tanggal_publikasi = CURRENT_DATE "
            "WHERE id_pengumuman = %s",
            (id_pengumuman,),
        ):
            print("Pengumuman diterbitkan.")


def verifikator_kelola_jalur(id_petugas):
    pilihan = menu("KELOLA JALUR & PERSYARATAN", [
        "Lihat jalur", "Tambah jalur baru", "Ubah kuota jalur", "Tambah persyaratan jalur", "Kembali"])
    if pilihan == "Lihat jalur":
        tampilkan_jalur()
    elif pilihan == "Tambah jalur baru":
        nama_jalur = tanya("Nama jalur")
        deskripsi = tanya_opsional("Deskripsi", 500)
        kuota = tanya_angka("Kuota", 1)
        if ubah_data(
            "INSERT INTO jalur_beasiswa (nama_jalur, deskripsi, kuota, id_petugas) VALUES (%s, %s, %s, %s)",
            (nama_jalur, deskripsi, kuota, id_petugas),
        ):
            print("Jalur beasiswa ditambahkan.")
    elif pilihan == "Ubah kuota jalur":
        id_jalur = pilih_id("SELECT id_jalur, nama_jalur, kuota FROM jalur_beasiswa ORDER BY 1",
                            (), ["ID", "Jalur", "Kuota"], "ID jalur")
        if id_jalur != 0:
            kuota_baru = tanya_angka("Kuota baru", 1)
            if ubah_data("UPDATE jalur_beasiswa SET kuota = %s WHERE id_jalur = %s", (kuota_baru, id_jalur)):
                print("Kuota diperbarui.")
    elif pilihan == "Tambah persyaratan jalur":
        id_jalur = pilih_id("SELECT id_jalur, nama_jalur FROM jalur_beasiswa ORDER BY 1",
                            (), ["ID", "Jalur"], "ID jalur")
        if id_jalur != 0:
            nama_syarat = tanya("Nama persyaratan")
            deskripsi = tanya_opsional("Deskripsi persyaratan", 500)
            if ubah_data(
                "INSERT INTO persyaratan (nama_persyaratan, deskripsi_persyaratan, id_jalur) VALUES (%s, %s, %s)",
                (nama_syarat, deskripsi, id_jalur),
            ):
                print("Persyaratan ditambahkan.")


def verifikator_kelola_akun(id_petugas):
    judul("KELOLA AKUN")
    id_akun = pilih_id(  # akun sendiri tidak ditampilkan agar tidak menonaktifkan diri
        "SELECT id_pengguna, nama_pengguna, email, jenis_pengguna, status_akun "
        "FROM pengguna WHERE id_pengguna <> %s ORDER BY 1",
        (id_petugas,), ["ID", "Nama", "Email", "Jenis", "Status"], "ID akun")
    if id_akun == 0:
        return
    status_baru = menu("STATUS BARU", ["Aktif", "Nonaktif"])
    if ubah_data("UPDATE pengguna SET status_akun = %s WHERE id_pengguna = %s", (status_baru, id_akun)):
        print("Status akun diperbarui.")


def verifikator_laporan():
    judul("REKAP PER JALUR")
    data = ambil_data(
        "SELECT j.nama_jalur, j.kuota, COUNT(pd.id_pendaftaran), "
        "COUNT(CASE WHEN t.status_keputusan = 'Diterima' THEN 1 END), "
        "COUNT(CASE WHEN t.status_keputusan = 'Ditolak' THEN 1 END) "
        "FROM jalur_beasiswa j "
        "LEFT JOIN pendaftaran pd ON pd.id_jalur = j.id_jalur "
        "LEFT JOIN penetapan t ON t.id_pendaftaran = pd.id_pendaftaran "
        "GROUP BY j.id_jalur, j.nama_jalur, j.kuota ORDER BY j.id_jalur"
    )
    tampil_tabel(["Jalur", "Kuota", "Pendaftar", "Diterima", "Ditolak"], data)

    judul("REKAP STATUS PENDAFTARAN")
    data = ambil_data(
        "SELECT status_pendaftaran, COUNT(*) FROM pendaftaran GROUP BY status_pendaftaran ORDER BY 1"
    )
    tampil_tabel(["Status", "Jumlah"], data)

    judul("REKAP PENCAIRAN BERHASIL")
    data = ambil_satu(
        "SELECT COUNT(*), COALESCE(SUM(nominal), 0) FROM pencairan WHERE status_pencairan = 'Berhasil'"
    )
    if data is not None:
        print(f"Jumlah transaksi : {data[0]}")
        print(f"Total dicairkan  : {rupiah(data[1])}")
    tampilkan_anggaran()


def dashboard_verifikator(id_petugas, nama):
    while True:
        tampilkan_banner()
        print("Halo, " + nama + "! (Verifikator)")
        pilihan = menu("MENU VERIFIKATOR", [
            "Data pendaftaran", "Verifikasi dokumen", "Nilai pendaftar", "Tetapkan penerima",
            "Pengumuman", "Kelola jalur & persyaratan", "Kelola akun", "Laporan sistem", "Logout"])
        if pilihan == "Data pendaftaran":
            verifikator_data_pendaftaran()
        elif pilihan == "Verifikasi dokumen":
            verifikator_verifikasi(id_petugas)
        elif pilihan == "Nilai pendaftar":
            verifikator_nilai(id_petugas)
        elif pilihan == "Tetapkan penerima":
            verifikator_tetapkan(id_petugas)
        elif pilihan == "Pengumuman":
            verifikator_pengumuman(id_petugas)
        elif pilihan == "Kelola jalur & persyaratan":
            verifikator_kelola_jalur(id_petugas)
        elif pilihan == "Kelola akun":
            verifikator_kelola_akun(id_petugas)
        elif pilihan == "Laporan sistem":
            verifikator_laporan()
        else:
            return  # logout
        tunggu()


# =====================================================
# 7. FITUR PETUGAS PENCAIRAN (jabatan 'Petugas Pencairan')
# =====================================================
def pencairan_penerima():
    judul("PENERIMA BEASISWA")
    data = ambil_data(
        "SELECT t.id_penetapan, pg.nama_pengguna, j.nama_jalur, "
        "COALESCE((SELECT string_agg(r.nama_bank || ' (' || r.status_validasi::text || ')', ', ') "
        "          FROM rekening_bank r WHERE r.id_mahasiswa = pd.id_pengguna), 'Belum ada rekening'), "
        "COALESCE(c.status_pencairan::text, 'Belum dicairkan') "
        "FROM penetapan t "
        "JOIN pendaftaran pd ON pd.id_pendaftaran = t.id_pendaftaran "
        "JOIN pengguna pg ON pg.id_pengguna = pd.id_pengguna "
        "JOIN jalur_beasiswa j ON j.id_jalur = pd.id_jalur "
        "LEFT JOIN pencairan c ON c.id_penetapan = t.id_penetapan "
        "WHERE t.status_keputusan = 'Diterima' ORDER BY 1"
    )
    tampil_tabel(["ID Penetapan", "Mahasiswa", "Jalur", "Rekening", "Pencairan"], data)


def pencairan_validasi(id_petugas):
    judul("VALIDASI REKENING")
    id_rekening = pilih_id(
        "SELECT r.id_rekening, pg.nama_pengguna, r.nama_bank, r.nomor_rekening, r.nama_pemilik_rekening "
        "FROM rekening_bank r JOIN pengguna pg ON pg.id_pengguna = r.id_mahasiswa "
        "WHERE r.status_validasi = 'Belum Valid' ORDER BY 1",
        (), ["ID", "Mahasiswa", "Bank", "No. Rekening", "Atas nama"], "ID rekening")
    if id_rekening == 0:
        return
    if tanya_ya("Nama pemilik sesuai dan rekening aktif. Validasi?"):
        # id_petugas dicatat sebagai petugas yang memvalidasi
        if ubah_data(
            "UPDATE rekening_bank SET status_validasi = 'Valid', id_petugas = %s WHERE id_rekening = %s",
            (id_petugas, id_rekening),
        ):
            print("Rekening divalidasi.")


def pencairan_proses(id_petugas):
    judul("PROSES PENCAIRAN")
    # penerima yang belum dicairkan, atau pencairannya masih Tertunda / Gagal
    id_penetapan = pilih_id(
        "SELECT t.id_penetapan, pg.nama_pengguna, j.nama_jalur, "
        "COALESCE(c.status_pencairan::text, 'Belum dicairkan') "
        "FROM penetapan t "
        "JOIN pendaftaran pd ON pd.id_pendaftaran = t.id_pendaftaran "
        "JOIN pengguna pg ON pg.id_pengguna = pd.id_pengguna "
        "JOIN jalur_beasiswa j ON j.id_jalur = pd.id_jalur "
        "LEFT JOIN pencairan c ON c.id_penetapan = t.id_penetapan "
        "WHERE t.status_keputusan = 'Diterima' "
        "AND (c.id_pencairan IS NULL OR c.status_pencairan IN ('Tertunda', 'Gagal')) ORDER BY 1",
        (), ["ID Penetapan", "Mahasiswa", "Jalur", "Status"], "ID penetapan")
    if id_penetapan == 0:
        return
    # dana hanya boleh masuk ke rekening yang sudah berstatus Valid
    rekening = ambil_satu(
        "SELECT r.id_rekening, r.nama_bank, r.nomor_rekening FROM rekening_bank r "
        "JOIN pendaftaran pd ON pd.id_pengguna = r.id_mahasiswa "
        "JOIN penetapan t ON t.id_pendaftaran = pd.id_pendaftaran "
        "WHERE t.id_penetapan = %s AND r.status_validasi = 'Valid' ORDER BY r.id_rekening LIMIT 1",
        (id_penetapan,),
    )
    if rekening is None:
        print("Penerima belum punya rekening berstatus Valid. Validasi rekening dulu.")
        return
    print("Rekening tujuan: " + str(rekening[1]) + " " + str(rekening[2]))
    nominal = tanya_angka("Nominal (Rp)", 1)

    # anggaran terbaru yang sisanya cukup
    anggaran = ambil_satu(
        "SELECT id_anggaran FROM anggaran_beasiswa WHERE sisa_anggaran >= %s "
        "ORDER BY tahun_anggaran DESC, id_anggaran LIMIT 1",
        (nominal,),
    )
    if anggaran is None:
        print("Tidak ada anggaran dengan sisa yang cukup.")
        return
    # nomor referensi dibuat di database, lalu dikirim sebagai parameter (bukan digabung ke SQL)
    data_referensi = ambil_satu(
        "SELECT 'TRX-' || to_char(CURRENT_DATE, 'YYYYMMDD') || '-' || "
        "LPAD((COALESCE(MAX(id_pencairan), 0) + 1)::text, 3, '0') FROM pencairan"
    )
    if data_referensi is None:
        return
    referensi = data_referensi[0]
    sudah_ada = ambil_satu("SELECT id_pencairan FROM pencairan WHERE id_penetapan = %s", (id_penetapan,))

    kursor = None
    try:
        kursor = koneksi.cursor()
        if sudah_ada is None:  # belum pernah dicatat -> INSERT
            kursor.execute(
                "INSERT INTO pencairan (tanggal_pencairan, nominal, status_pencairan, referensi_transaksi, "
                "id_penetapan, id_rekening, id_pengguna, id_anggaran, id_petugas) "
                "VALUES (CURRENT_DATE, %s, 'Berhasil', %s, %s, %s, %s, %s, %s)",
                (nominal, referensi, id_penetapan, rekening[0], id_petugas, anggaran[0], id_petugas),
            )
        else:  # sebelumnya Tertunda / Gagal -> UPDATE jadi Berhasil
            kursor.execute(
                "UPDATE pencairan SET tanggal_pencairan = CURRENT_DATE, nominal = %s, "
                "status_pencairan = 'Berhasil', referensi_transaksi = %s, id_rekening = %s, "
                "id_pengguna = %s, id_petugas = %s, id_anggaran = %s WHERE id_penetapan = %s",
                (nominal, referensi, rekening[0], id_petugas, id_petugas, anggaran[0], id_penetapan),
            )
        # sisa anggaran berkurang, saldo rekening penerima bertambah
        kursor.execute(
            "UPDATE anggaran_beasiswa SET sisa_anggaran = sisa_anggaran - %s WHERE id_anggaran = %s",
            (nominal, anggaran[0]),
        )
        kursor.execute(
            "UPDATE rekening_bank SET saldo_rekening = saldo_rekening + %s WHERE id_rekening = %s",
            (nominal, rekening[0]),
        )
        koneksi.commit()
        print("Pencairan berhasil. Referensi: " + referensi)
    except psycopg2.Error as galat:
        koneksi.rollback()
        print("[ERROR]", pesan_galat(galat))
    finally:
        if kursor is not None:
            kursor.close()


def pencairan_riwayat():
    judul("RIWAYAT PENCAIRAN")
    data = ambil_data(
        "SELECT c.id_pencairan, c.tanggal_pencairan, pg.nama_pengguna, c.nominal, "
        "c.status_pencairan, COALESCE(c.referensi_transaksi, '-') "
        "FROM pencairan c "
        "JOIN penetapan t ON t.id_penetapan = c.id_penetapan "
        "JOIN pendaftaran pd ON pd.id_pendaftaran = t.id_pendaftaran "
        "JOIN pengguna pg ON pg.id_pengguna = pd.id_pengguna "
        "ORDER BY c.id_pencairan"
    )
    tampil_tabel(["ID", "Tanggal", "Mahasiswa", "Nominal", "Status", "Referensi"], data)


def dashboard_pencairan(id_petugas, nama):
    while True:
        tampilkan_banner()
        print("Halo, " + nama + "! (Petugas Pencairan)")
        pilihan = menu("MENU PETUGAS PENCAIRAN", [
            "Daftar penerima beasiswa", "Validasi rekening", "Proses pencairan",
            "Riwayat pencairan", "Lihat anggaran", "Logout"])
        if pilihan == "Daftar penerima beasiswa":
            pencairan_penerima()
        elif pilihan == "Validasi rekening":
            pencairan_validasi(id_petugas)
        elif pilihan == "Proses pencairan":
            pencairan_proses(id_petugas)
        elif pilihan == "Riwayat pencairan":
            pencairan_riwayat()
        elif pilihan == "Lihat anggaran":
            tampilkan_anggaran()
        else:
            return  # logout
        tunggu()


# =====================================================
# 8. MENU UTAMA
# =====================================================
def main():
    if not buka_koneksi():  # kalau gagal konek, program berhenti
        return
    try:
        while True:  # loop menu utama
            tampilkan_banner()
            pilihan = menu("MENU UTAMA", ["Login", "Registrasi (Mahasiswa)", "Keluar"])
            if pilihan == "Login":
                data = login()
                if data is None:
                    tunggu()
                elif data[2] == "mahasiswa":
                    dashboard_mahasiswa(data[0], data[1])
                elif data[2] == "verifikator":
                    dashboard_verifikator(data[0], data[1])
                else:
                    dashboard_pencairan(data[0], data[1])
            elif pilihan == "Registrasi (Mahasiswa)":
                registrasi_mahasiswa()
                tunggu()
            else:
                print("Sampai jumpa!")
                break  # keluar dari loop
    finally:
        koneksi.close()  # koneksi selalu ditutup


main()