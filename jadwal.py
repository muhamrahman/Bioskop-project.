"""Modul jadwal: berisi class Jadwal."""

from datetime import datetime, timedelta

from film import Film
from studio import Studio


class Jadwal:
    """Penayangan sebuah film di sebuah studio pada waktu tertentu."""

    def __init__(self, kode, film, studio, waktu_mulai):
        if not isinstance(film, Film):
            raise TypeError("film harus berupa objek Film.")
        if not isinstance(studio, Studio):
            raise TypeError("studio harus berupa objek Studio.")
        self.__kode = kode
        self.__film = film
        self.__studio = studio
        self.waktu_mulai = waktu_mulai
        # Komposisi: setiap jadwal punya kursi sendiri (status terpisah)
        self.__daftar_kursi = studio.buat_kursi()

    # properti
    @property
    def kode(self):
        return self.__kode

    @property
    def film(self):
        return self.__film

    @property
    def studio(self):
        return self.__studio

    @property
    def daftar_kursi(self):
        return self.__daftar_kursi

    @property
    def waktu_mulai(self):
        return self.__waktu_mulai

    @waktu_mulai.setter
    def waktu_mulai(self, nilai):
        if not isinstance(nilai, datetime):
            raise TypeError("waktu_mulai harus bertipe datetime.")
        self.__waktu_mulai = nilai

    # method
    def waktu_selesai(self):
        """Waktu mulai ditambah durasi film."""
        return self.__waktu_mulai + timedelta(minutes=self.__film.durasi)

    def akhir_pekan(self):
        """True jika jadwal jatuh pada Sabtu atau Minggu."""
        return self.__waktu_mulai.weekday() >= 5   # 0=Senin ... 5=Sabtu, 6=Minggu

    def harga_tiket(self):
        """Harga satu kursi untuk jadwal ini (tipe studio + hari tayang)."""
        return self.__studio.harga(self.akhir_pekan())

    def bentrok_dengan(self, jadwal_lain):
        """True jika studio sama dan rentang waktu tayang beririsan."""
        if self.__studio.nama != jadwal_lain.studio.nama:
            return False
        return (self.__waktu_mulai < jadwal_lain.waktu_selesai()
                and jadwal_lain.waktu_mulai < self.waktu_selesai())

    def cari_kursi(self, kode):
        """Kembalikan objek Kursi dengan kode tersebut, atau None."""
        return self.__daftar_kursi.get(str(kode).strip().upper())

    def kursi_tersedia(self):
        """Daftar kode kursi yang masih kosong."""
        return [k for k, kursi in self.__daftar_kursi.items() if kursi.tersedia()]

    def tampilkan_denah(self):
        """Cetak denah kursi: [A1] = kosong, [XX] = terisi."""
        print(f"\n=== {self.__film.judul} | {self.__studio.nama} ({self.__studio.tipe}) | "
              f"{self.__waktu_mulai:%d-%m-%Y %H:%M} ===")
        print(f"{'LAYAR':^{self.__studio.jumlah_kolom * 5}}")
        for i in range(self.__studio.jumlah_baris):
            baris = chr(ord("A") + i)
            sel = []
            for nomor in range(1, self.__studio.jumlah_kolom + 1):
                kursi = self.__daftar_kursi[f"{baris}{nomor}"]
                sel.append(f"[{kursi.kode:>3}]" if kursi.tersedia() else "[ XX]")
            print("".join(sel))
        print("Keterangan: [A1] = kosong, [ XX] = terisi")

    def __str__(self):
        return (f"Jadwal {self.__kode}: {self.__film.judul} di "
                f"{self.__studio.nama} ({self.__studio.tipe}), "
                f"{self.__waktu_mulai:%d-%m-%Y %H:%M}-{self.waktu_selesai():%H:%M}")
