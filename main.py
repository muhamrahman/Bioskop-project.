"""Sistem Pemesanan Tiket Bioskop (CLI) - titik masuk program."""

import sys
from datetime import datetime, timedelta

from film import Film
from studio import Studio
from jadwal import Jadwal
from pelanggan import Pelanggan
from pemesanan import Pemesanan
from tiket import JENIS_TIKET, TiketPremier, TiketWeekend, rupiah


# Harga dasar tetap untuk semua jadwal/jam tayang.
# Hasil polimorfisme hitung_harga():
#   Reguler = 50.000, Premier = 50.000 + 15.000 = 65.000, Weekend = 50.000 + 20% = 60.000
HARGA_DASAR = 50000


# penyimpan data (di memori)
class Bioskop:
    """Menyimpan film, studio, jadwal, dan pelanggan."""

    def __init__(self):
        self.daftar_film = []
        self.daftar_studio = []
        self.daftar_jadwal = []
        self.daftar_pelanggan = {}
        self._no_jadwal = 0
        self._no_pelanggan = 0

    def tambah_film(self, judul, genre, durasi, rating_usia):
        film = Film(judul, genre, durasi, rating_usia)
        self.daftar_film.append(film)
        return film

    def tambah_studio(self, nama, tipe, baris, kolom):
        studio = Studio(nama, tipe, baris, kolom)
        self.daftar_studio.append(studio)
        return studio

    def tambah_jadwal(self, film, studio, waktu_mulai, harga_dasar=HARGA_DASAR):
        """Buat jadwal baru. Ditolak jika bentrok dengan jadwal lain di studio sama."""
        baru = Jadwal(f"J{self._no_jadwal + 1:02d}", film, studio, waktu_mulai, harga_dasar)
        for lama in self.daftar_jadwal:
            if baru.bentrok_dengan(lama):
                raise ValueError(
                    f"Jadwal bentrok dengan {lama.kode} ({lama.film.judul}, "
                    f"{lama.waktu_mulai:%d-%m-%Y %H:%M}-{lama.waktu_selesai():%H:%M}) "
                    f"di {lama.studio.nama}."
                )
        self._no_jadwal += 1
        self.daftar_jadwal.append(baru)
        return baru

    def cari_jadwal(self, kode):
        kode = kode.strip().upper()
        return next((j for j in self.daftar_jadwal if j.kode == kode), None)

    def jadwal_mendatang(self, sekarang=None):
        sekarang = sekarang or datetime.now()
        return sorted((j for j in self.daftar_jadwal if j.waktu_mulai > sekarang),
                      key=lambda j: j.waktu_mulai)

    def daftar_pelanggan_baru(self, nama, telepon, usia):
        p = Pelanggan(f"P{self._no_pelanggan + 1:03d}", nama, telepon, usia)
        self._no_pelanggan += 1
        self.daftar_pelanggan[p.id_pelanggan] = p
        return p


def isi_data_awal(bioskop, sekarang=None):
    """Data contoh supaya program langsung bisa dicoba (film HAMKA)."""
    sekarang = sekarang or datetime.now()
    besok = (sekarang + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    sabtu = besok + timedelta(days=(5 - besok.weekday()) % 7)

    # Durasi 1 jam 56 menit = 116 menit, rating usia SU = 0
    hamka = bioskop.tambah_film("HAMKA: AWAL MULA (VOL 3)", "Drama", 116, 0)

    s1 = bioskop.tambah_studio("Studio 1", "Reguler", 5, 8)
    s2 = bioskop.tambah_studio("Studio 2", "VIP", 4, 6)
    s3 = bioskop.tambah_studio("Studio 3", "IMAX", 6, 10)

    bioskop.tambah_jadwal(hamka, s1, besok.replace(hour=13))
    bioskop.tambah_jadwal(hamka, s1, besok.replace(hour=16))
    bioskop.tambah_jadwal(hamka, s2, besok.replace(hour=19))
    bioskop.tambah_jadwal(hamka, s3, sabtu.replace(hour=15))
    bioskop.tambah_jadwal(hamka, s3, sabtu.replace(hour=19))


# ====================== fungsi bantu tampilan & input ======================
def tanya(teks):
    return input(teks).strip()


def tanya_int(teks):
    nilai = tanya(teks)
    try:
        return int(nilai)
    except ValueError:
        raise ValueError(f"'{nilai}' bukan bilangan bulat.")


def garis(judul):
    print(f"\n{'=' * 8} {judul} {'=' * 8}")


def pilih_dari_daftar(daftar, nomor, nama):
    """Ambil elemen daftar dari nomor 1..n, dengan pesan error jelas."""
    if not 1 <= nomor <= len(daftar):
        raise ValueError(f"Nomor {nama} harus antara 1 dan {len(daftar)}.")
    return daftar[nomor - 1]


def tampil_film(bioskop):
    garis("DAFTAR FILM")
    if not bioskop.daftar_film:
        print("Belum ada film.")
    for i, f in enumerate(bioskop.daftar_film, 1):
        print(f"{i}. {f.info()}")


def tampil_studio(bioskop):
    garis("DAFTAR STUDIO")
    for i, s in enumerate(bioskop.daftar_studio, 1):
        print(f"{i}. {s}")


def tampil_jadwal(daftar_jadwal):
    if not daftar_jadwal:
        print("Belum ada jadwal.")
    for j in daftar_jadwal:
        print(f"{j.kode} | {j.film.judul:<25} | {j.studio.nama} ({j.studio.tipe}) | "
              f"{j.waktu_mulai:%a %d-%m-%Y %H:%M}-{j.waktu_selesai():%H:%M} | "
              f"{rupiah(j.harga_dasar)} | sisa {len(j.kursi_tersedia())}/"
              f"{j.studio.total_kursi()} kursi")


# menu admin
def tambah_film_interaktif(bioskop):
    judul = tanya("Judul              : ")
    genre = tanya("Genre              : ")
    durasi = tanya_int("Durasi (menit)     : ")
    rating = tanya_int("Rating usia (0/13/17): ")
    film = bioskop.tambah_film(judul, genre, durasi, rating)
    print(f"Film ditambahkan: {film.info()}")


def tambah_jadwal_interaktif(bioskop):
    if not bioskop.daftar_film or not bioskop.daftar_studio:
        raise ValueError("Film dan studio harus ada terlebih dahulu.")
    tampil_film(bioskop)
    film = pilih_dari_daftar(bioskop.daftar_film, tanya_int("Nomor film  : "), "film")
    tampil_studio(bioskop)
    studio = pilih_dari_daftar(bioskop.daftar_studio, tanya_int("Nomor studio: "), "studio")
    teks = tanya("Waktu mulai (DD-MM-YYYY HH:MM): ")
    try:
        waktu = datetime.strptime(teks, "%d-%m-%Y %H:%M")
    except ValueError:
        raise ValueError("Format waktu salah. Contoh: 05-12-2026 19:30")
    teks_harga = tanya(f"Harga dasar (Rp) [{HARGA_DASAR}]: ")
    harga = int(teks_harga) if teks_harga else HARGA_DASAR
    jadwal = bioskop.tambah_jadwal(film, studio, waktu, harga)
    print(f"Jadwal ditambahkan: {jadwal}")


def menu_admin(bioskop):
    while True:
        garis("MENU ADMIN")
        print("1. Lihat film\n2. Tambah film\n3. Lihat jadwal\n4. Tambah jadwal\n0. Kembali")
        pilih = tanya("Pilih: ")
        try:
            if pilih == "1":
                tampil_film(bioskop)
            elif pilih == "2":
                tambah_film_interaktif(bioskop)
            elif pilih == "3":
                garis("DAFTAR JADWAL")
                tampil_jadwal(sorted(bioskop.daftar_jadwal, key=lambda j: j.waktu_mulai))
            elif pilih == "4":
                tambah_jadwal_interaktif(bioskop)
            elif pilih == "0":
                return
            else:
                print("Pilihan tidak dikenal.")
        except ValueError as e:
            print(f"[GAGAL] {e}")


# menu pelanggan
def pilih_pelanggan(bioskop):
    print("\n1. Daftar pelanggan baru\n2. Masuk dengan ID pelanggan\n0. Kembali")
    pilih = tanya("Pilih: ")
    if pilih == "1":
        nama = tanya("Nama   : ")
        telepon = tanya("Telepon: ")
        usia = tanya_int("Usia   : ")
        p = bioskop.daftar_pelanggan_baru(nama, telepon, usia)
        print(f"Terdaftar. ID Anda: {p.id_pelanggan}")
        return p
    if pilih == "2":
        id_p = tanya("ID pelanggan: ").upper()
        p = bioskop.daftar_pelanggan.get(id_p)
        if p is None:
            raise ValueError(f"ID {id_p} tidak ditemukan.")
        return p
    return None


def pesan_interaktif(bioskop, pelanggan):
    mendatang = bioskop.jadwal_mendatang()
    garis("JADWAL TERSEDIA")
    tampil_jadwal(mendatang)
    if not mendatang:
        return
    jadwal = bioskop.cari_jadwal(tanya("Kode jadwal (mis. J01): "))
    if jadwal is None or jadwal not in mendatang:
        raise ValueError("Kode jadwal tidak valid atau film sudah mulai.")
    if not jadwal.film.boleh_ditonton(pelanggan.usia):
        raise ValueError(
            f"Film '{jadwal.film.judul}' untuk usia {jadwal.film.rating_usia}+ "
            f"(usia Anda {pelanggan.usia})."
        )
    jadwal.tampilkan_denah()
    kode_kursi = [k for k in tanya("Kursi (pisahkan koma, mis. A1,A2): ").replace(" ", "").split(",") if k]
    print("\nJenis tiket:")
    print(f"  reguler : {rupiah(_pratinjau_harga(jadwal, ['x'], 'reguler'))}")
    print(f"  premier : {rupiah(_pratinjau_harga(jadwal, ['x'], 'premier'))}")
    print(f"  weekend : {rupiah(_pratinjau_harga(jadwal, ['x'], 'weekend'))} (hanya Sabtu/Minggu)")
    jenis = tanya("Jenis tiket [reguler]: ").lower() or "reguler"
    if jenis not in JENIS_TIKET:
        raise ValueError(f"Jenis tiket harus salah satu dari: {', '.join(JENIS_TIKET)}.")

    # periksa dulu supaya kesalahan muncul sebelum konfirmasi (belum menyimpan apa pun)
    if not kode_kursi:
        raise ValueError("Pilih minimal 1 kursi.")
    for kode in kode_kursi:
        kursi = jadwal.cari_kursi(kode)
        if kursi is None:
            raise ValueError(f"Kursi {kode.upper()} tidak ada di {jadwal.studio.nama}.")
        if not kursi.tersedia():
            raise ValueError(f"Kursi {kode.upper()} sudah terisi.")
    if jenis == "weekend" and jadwal.waktu_mulai.weekday() < 5:
        raise ValueError("Tiket Weekend hanya berlaku untuk jadwal Sabtu atau Minggu.")

    # tampilkan rincian, lalu konfirmasi
    pesanan_uji = _pratinjau_harga(jadwal, kode_kursi, jenis)
    print(f"\nTotal {len(kode_kursi)} kursi ({jenis}): {rupiah(pesanan_uji)}")
    if tanya("Konfirmasi pesanan? (y/n): ").lower() != "y":
        print("Pemesanan dibatalkan.")
        return
    pemesanan = pelanggan.pesan_tiket(jadwal, kode_kursi, jenis)
    print(f"\nBerhasil! Pemesanan {pemesanan.id_pemesanan}, total {rupiah(pemesanan.hitung_total())}")
    for tiket in pemesanan.daftar_tiket:
        tiket.cetak_tiket()


def _pratinjau_harga(jadwal, kode_kursi, jenis):
    """Hitung estimasi total tanpa mengubah kursi (mengikuti rumus tiap jenis)."""
    dasar = jadwal.harga_dasar
    per_tiket = {
        "reguler": dasar,
        "premier": dasar + TiketPremier.BIAYA_DEFAULT,
        "weekend": (dasar * (100 + TiketWeekend.PERSEN_DEFAULT) + 50) // 100,
    }[jenis]
    return per_tiket * len(kode_kursi)


def batalkan_interaktif(pelanggan):
    garis("RIWAYAT ANDA")
    pelanggan.lihat_riwayat()
    if not pelanggan.riwayat:
        return
    id_tiket = tanya("Kode tiket yang dibatalkan (mis. TKT-0001): ").upper()
    tiket = pelanggan.batalkan_tiket(id_tiket)
    print(f"Tiket {tiket.id_tiket} dibatalkan, kursi {tiket.kursi.kode} tersedia kembali.")


def menu_pelanggan(bioskop):
    try:
        pelanggan = pilih_pelanggan(bioskop)
    except ValueError as e:
        print(f"[GAGAL] {e}")
        return
    if pelanggan is None:
        return
    while True:
        garis(f"MENU PELANGGAN - {pelanggan.nama}")
        print("1. Lihat film\n2. Lihat jadwal\n3. Lihat denah kursi\n"
              "4. Pesan tiket\n5. Batalkan tiket\n6. Riwayat pemesanan\n0. Kembali")
        pilih = tanya("Pilih: ")
        try:
            if pilih == "1":
                tampil_film(bioskop)
            elif pilih == "2":
                garis("JADWAL TERSEDIA")
                tampil_jadwal(bioskop.jadwal_mendatang())
            elif pilih == "3":
                jadwal = bioskop.cari_jadwal(tanya("Kode jadwal: "))
                if jadwal is None:
                    raise ValueError("Kode jadwal tidak ditemukan.")
                jadwal.tampilkan_denah()
            elif pilih == "4":
                pesan_interaktif(bioskop, pelanggan)
            elif pilih == "5":
                batalkan_interaktif(pelanggan)
            elif pilih == "6":
                garis("RIWAYAT PEMESANAN")
                pelanggan.lihat_riwayat()
            elif pilih == "0":
                return
            else:
                print("Pilihan tidak dikenal.")
        except ValueError as e:
            print(f"[GAGAL] {e}")


# mode demo otomatis
def jalankan_demo():
    """Menjalankan skenario Bagian 8.3 otomatis, lengkap dengan hasilnya."""
    bioskop = Bioskop()
    isi_data_awal(bioskop)
    j1, j2, j3, j4, j5 = bioskop.daftar_jadwal
    film1 = bioskop.daftar_film[0]          # HAMKA: AWAL MULA (VOL 3)
    studio1 = bioskop.daftar_studio[0]
    studio2 = bioskop.daftar_studio[1]

    def coba(judul, fungsi):
        print(f"\n--- {judul}")
        try:
            hasil = fungsi()
            print(f"    [OK] {hasil if hasil is not None else ''}".rstrip())
            return hasil
        except (ValueError, TypeError) as e:
            print(f"    [DITOLAK] {e}")

    garis("DEMO SKENARIO PENGGUNAAN")
    print("Jadwal awal:")
    tampil_jadwal(bioskop.daftar_jadwal)

    budi = bioskop.daftar_pelanggan_baru("Budi", "081234567890", 20)
    dina = bioskop.daftar_pelanggan_baru("Dina", "081298765432", 15)

    # Film 17+ khusus untuk menguji batas usia (hanya ada di mode demo)
    film_dewasa = bioskop.tambah_film("Malam Mencekam", "Horor", 105, 17)
    j_dewasa = bioskop.tambah_jadwal(film_dewasa, studio2,
                                     j3.waktu_mulai.replace(hour=22))

    coba("Admin: tambah jadwal bentrok (Studio 1, jam 14:00, film durasi 116m)",
         lambda: bioskop.tambah_jadwal(film1, studio1, j1.waktu_mulai + timedelta(hours=1)))
    coba("Admin: tambah jadwal studio sama, jam kosong (22:00)",
         lambda: bioskop.tambah_jadwal(film1, studio1, j1.waktu_mulai.replace(hour=22)))

    j1.tampilkan_denah()
    pm = coba("Pelanggan: pesan A5 dan A6 tiket reguler",
              lambda: budi.pesan_tiket(j1, ["A5", "A6"], "reguler"))
    if pm:
        for t in pm.daftar_tiket:
            t.cetak_tiket()
        print(f"    Total: {rupiah(pm.hitung_total())}")

    coba("Pelanggan: pesan kursi A5 yang sudah terisi",
         lambda: budi.pesan_tiket(j1, ["A5"]))
    coba("Pelanggan usia 15: pesan film rating 17+",
         lambda: dina.pesan_tiket(j_dewasa, ["A1"]))
    coba("Pelanggan: pesan 7 kursi sekaligus",
         lambda: budi.pesan_tiket(j2, [f"B{n}" for n in range(1, 8)]))
    coba("Pelanggan: tiket weekend untuk hari biasa",
         lambda: budi.pesan_tiket(j1, ["C1"], "weekend"))
    coba("Pelanggan: tiket premier",
         lambda: budi.pesan_tiket(j2, ["C1"], "premier").hitung_total())
    coba("Pelanggan: tiket weekend untuk jadwal Sabtu",
         lambda: budi.pesan_tiket(j4, ["A1"], "weekend").hitung_total())

    coba("Pelanggan: batalkan tiket lebih dari 1 jam sebelum tayang",
         lambda: budi.batalkan_tiket(pm.daftar_tiket[0].id_tiket).ringkas())
    coba("Pelanggan: batalkan tiket kurang dari 1 jam sebelum tayang",
         lambda: budi.batalkan_tiket(pm.daftar_tiket[1].id_tiket,
                                     sekarang=j1.waktu_mulai - timedelta(minutes=30)))

    print("\n--- Riwayat pemesanan Budi:")
    budi.lihat_riwayat()
    j1.tampilkan_denah()


# menu utama
def main():
    if "--demo" in sys.argv:
        jalankan_demo()
        return

    bioskop = Bioskop()
    isi_data_awal(bioskop)
    print("Selamat datang di Sistem Pemesanan Tiket Bioskop")
    try:
        while True:
            garis("MENU UTAMA")
            print("1. Admin\n2. Pelanggan\n3. Jalankan demo otomatis\n0. Keluar")
            pilih = tanya("Pilih: ")
            if pilih == "1":
                menu_admin(bioskop)
            elif pilih == "2":
                menu_pelanggan(bioskop)
            elif pilih == "3":
                jalankan_demo()
            elif pilih == "0":
                break
            else:
                print("Pilihan tidak dikenal.")
    except (EOFError, KeyboardInterrupt):
        print()
    print("Terima kasih.")


if __name__ == "__main__":
    main()
