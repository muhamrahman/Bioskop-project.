from datetime import datetime, timedelta

from film import Film
from jadwal import Jadwal
from pelanggan import Pelanggan
from pemesanan import rupiah
from studio import Studio

JENIS = ("Reguler", "Premier", "Weekend")


# ---------- utilitas ----------
def angka(prompt):
    try:
        return int(input(prompt))
    except ValueError:
        raise ValueError("Harus berupa bilangan bulat.") from None


def pilih(judul, daftar):
    """Tampilkan daftar bernomor, kembalikan item pilihan (None jika batal)."""
    if not daftar:
        print(f"[!] Belum ada {judul}.")
        return None
    for i, item in enumerate(daftar, 1):
        print(f"  {i}. {item}")
    try:
        nomor = angka(f"Pilih {judul} (0 = batal): ")
    except ValueError as e:
        print(f"[!] {e}")
        return None
    return daftar[nomor - 1] if 1 <= nomor <= len(daftar) else None


def tambah_jadwal(data, film, studio, waktu, harga):
    jadwal = Jadwal(f"J{len(data['jadwal']) + 1:02d}", film, studio, waktu, harga)
    for lain in data["jadwal"]:
        if jadwal.bentrok_dengan(lain):
            raise ValueError(f"Jadwal bentrok dengan {lain.kode}.")
    data["jadwal"].append(jadwal)
    return jadwal


def data_awal():
    besok = (datetime.now() + timedelta(days=1)).replace(hour=13, minute=0, second=0, microsecond=0)
    data = {"film": [Film("Laskar Pelangi", "Drama", 120, 13),
                     Film("Petualangan Sherina", "Musikal", 105, 0),
                     Film("Pengabdi Setan", "Horor", 107, 17)],
            "studio": [Studio("Studio 1", "Reguler", 5, 8), Studio("Studio 2", "VIP", 4, 6)],
            "jadwal": [], "pelanggan": []}
    tambah_jadwal(data, data["film"][0], data["studio"][0], besok, 50000)
    tambah_jadwal(data, data["film"][2], data["studio"][1], besok, 75000)
    return data


# ---------- admin ----------
def tambah_film(data):
    try:
        film = Film(input("Judul: "), input("Genre: "), angka("Durasi (menit): "),
                    angka("Rating usia (0 = SU): "))
    except ValueError as e:
        print(f"[!] {e}")
        return
    data["film"].append(film)
    print("Tersimpan:", film)


def ubah_film(data):
    film = pilih("film", data["film"])
    if film is None:
        return
    print("Kosongkan (Enter) jika tidak diubah.")
    try:
        judul, genre = input("Judul baru: "), input("Genre baru: ")
        durasi, rating = input("Durasi baru: "), input("Rating usia baru: ")
        if judul.strip():
            film.judul = judul
        if genre.strip():
            film.genre = genre
        if durasi.strip():
            film.durasi = int(durasi)
        if rating.strip():
            film.rating_usia = int(rating)
    except ValueError as e:
        print(f"[!] {e}")
        return
    print("Diperbarui:", film)


def buat_jadwal(data):
    film = pilih("film", data["film"])
    studio = film and pilih("studio", data["studio"])
    if not studio:
        return
    try:
        waktu = datetime.strptime(input("Waktu mulai (DD-MM-YYYY HH:MM): "), "%d-%m-%Y %H:%M")
        jadwal = tambah_jadwal(data, film, studio, waktu, angka("Harga dasar (Rp): "))
    except ValueError as e:
        print(f"[!] Ditolak: {e}")
        return
    print("Jadwal tersimpan:", jadwal)


def tampil(daftar):
    for item in daftar:
        print(" ", item)
    if not daftar:
        print("  (kosong)")


def menu_admin(data):
    while True:
        print("\n=== MENU ADMIN ===\n1. Tambah film\n2. Ubah film\n3. Lihat film"
              "\n4. Buat jadwal\n5. Lihat jadwal\n0. Kembali")
        p = input("Pilih: ").strip()
        if p == "1":
            tambah_film(data)
        elif p == "2":
            ubah_film(data)
        elif p == "3":
            tampil(data["film"])
        elif p == "4":
            buat_jadwal(data)
        elif p == "5":
            tampil(data["jadwal"])
        elif p == "0":
            return


# ---------- pelanggan ----------
def konfirmasi(pemesanan):
    for t in pemesanan.daftar_tiket:
        print(f"  {t.JENIS} | Kursi {t.kursi.kode} | {rupiah(t.harga)}")
    print("  Total:", rupiah(pemesanan.hitung_total()))
    return input("Konfirmasi pesanan? (y/n): ").strip().lower() == "y"


def pesan(data, pelanggan):
    jadwal = pilih("jadwal", data["jadwal"])
    if jadwal is None:
        return
    jadwal.tampilkan_denah()
    kode = input("Kode kursi (maks. 6, mis. A5 A6): ")
    jenis = pilih("jenis tiket", list(JENIS))
    if jenis is None:
        return
    try:
        hasil = pelanggan.pesan_tiket(jadwal, kode, jenis, konfirmasi)
    except ValueError as e:
        print(f"[!] Ditolak: {e}")
        return
    print(hasil.info() if hasil else "Pesanan dibatalkan.")


def batalkan(pelanggan):
    pelanggan.lihat_riwayat()
    try:
        tiket = pelanggan.batalkan_tiket(input("Kode tiket yang dibatalkan: ").strip().upper())
        print(f"Tiket {tiket.kode_tiket} dibatalkan, kursi {tiket.kursi.kode} kembali tersedia.")
    except ValueError as e:
        print(f"[!] Ditolak: {e}")


def menu_pelanggan(data):
    print("\n1. Daftar baru\n2. Pilih pelanggan\n0. Kembali")
    p = input("Pilih: ").strip()
    if p == "1":
        try:
            pelanggan = Pelanggan(input("Nama: "), angka("Usia: "))
        except ValueError as e:
            print(f"[!] {e}")
            return
        data["pelanggan"].append(pelanggan)
    elif p == "2":
        pelanggan = pilih("pelanggan", data["pelanggan"])
    else:
        return
    if pelanggan is None:
        return
    while True:
        print(f"\n=== MENU PELANGGAN ({pelanggan.nama}) ===\n1. Lihat jadwal\n2. Lihat denah kursi"
              "\n3. Pesan tiket\n4. Batalkan tiket\n5. Riwayat\n0. Keluar")
        p = input("Pilih: ").strip()
        if p == "1":
            tampil(data["jadwal"])
        elif p == "2":
            jadwal = pilih("jadwal", data["jadwal"])
            if jadwal:
                jadwal.tampilkan_denah()
        elif p == "3":
            pesan(data, pelanggan)
        elif p == "4":
            batalkan(pelanggan)
        elif p == "5":
            pelanggan.lihat_riwayat()
        elif p == "0":
            return


def main():
    data = data_awal()
    while True:
        print("\n=== PEMESANAN TIKET BIOSKOP ===\n1. Admin\n2. Pelanggan\n0. Keluar")
        p = input("Pilih: ").strip()
        if p == "1":
            menu_admin(data)
        elif p == "2":
            menu_pelanggan(data)
        elif p == "0":
            print("Terima kasih.")
            return


if __name__ == "__main__":
    main()
