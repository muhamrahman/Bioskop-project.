from abc import ABC, abstractmethod
from datetime import datetime, timedelta


class Tiket(ABC):
    """Induk (abstrak) semua jenis tiket."""

    BATAS_BATAL = timedelta(hours=1)   # batal paling lambat 1 jam sebelum tayang
    JENIS = "Umum"                     # di-override oleh turunan
    _jumlah = 0                        # penghitung kode tiket otomatis

    def __init__(self, jadwal, kursi, pelanggan, kode_tiket=None):
        if jadwal.cari_kursi(kursi.kode) is not kursi:
            raise ValueError(f"Kursi {kursi.kode} bukan bagian dari jadwal ini.")
        if kode_tiket is None:
            Tiket._jumlah += 1
            kode_tiket = f"TKT-{Tiket._jumlah:04d}"
        self.__kode_tiket = kode_tiket
        self.__jadwal = jadwal
        self.__kursi = kursi
        self.__pelanggan = pelanggan
        self.__status = "aktif"
        self.__harga = self.hitung_harga()   # harga dikunci saat tiket terbit

    # properti (hanya baca)
    @property
    def kode_tiket(self):
        return self.__kode_tiket

    @property
    def jadwal(self):
        return self.__jadwal

    @property
    def kursi(self):
        return self.__kursi

    @property
    def pelanggan(self):
        return self.__pelanggan

    @property
    def harga(self):
        return self.__harga

    @property
    def status(self):
        return self.__status

    # method
    @abstractmethod
    def hitung_harga(self):
        """Hitung harga satu tiket. Wajib di-override."""

    def batalkan(self, sekarang=None):
        if self.__status == "batal":
            raise ValueError("Tiket sudah dibatalkan.")
        sekarang = sekarang or datetime.now()
        if self.__jadwal.waktu_mulai - sekarang < Tiket.BATAS_BATAL:
            raise ValueError("Pembatalan ditolak: paling lambat 1 jam sebelum tayang.")
        self.__status = "batal"
        self.__kursi.lepas()

    def info(self):
        harga = f"{self.__harga:,}".replace(",", ".")
        return (f"{self.__kode_tiket} | {self.JENIS} | {self.__jadwal.film.judul} | "
                f"{self.__jadwal.waktu_mulai:%d-%m-%Y %H:%M} | "
                f"Kursi {self.__kursi.kode} | Rp{harga} | {self.__status}")

    def cetak_tiket(self):
        print(self.info())

    def __str__(self):
        return self.info()


class TiketReguler(Tiket):
    """Harga = harga dasar jadwal."""
    JENIS = "Reguler"

    def __init__(self, jadwal, kursi, pelanggan, kode_tiket=None, pengali=1.0):
        self.__pengali = pengali
        super().__init__(jadwal, kursi, pelanggan, kode_tiket)

    def hitung_harga(self):
        return int(self.jadwal.harga_dasar * self.__pengali)


class TiketPremier(Tiket):
    """Harga = harga dasar + biaya tambahan."""
    JENIS = "Premier"

    def __init__(self, jadwal, kursi, pelanggan, kode_tiket=None, biaya_tambahan=15000):
        self.__biaya_tambahan = biaya_tambahan
        super().__init__(jadwal, kursi, pelanggan, kode_tiket)

    def hitung_harga(self):
        return self.jadwal.harga_dasar + self.__biaya_tambahan


class TiketWeekend(Tiket):
    """Harga = harga dasar + kenaikan persen."""
    JENIS = "Weekend"

    def __init__(self, jadwal, kursi, pelanggan, kode_tiket=None, persen_kenaikan=20):
        self.__persen_kenaikan = persen_kenaikan
        super().__init__(jadwal, kursi, pelanggan, kode_tiket)

    def hitung_harga(self):
        return int(self.jadwal.harga_dasar * (100 + self.__persen_kenaikan) / 100)


# Pengujian singkat: python tiket.py
if __name__ == "__main__":
    from film import Film
    from jadwal import Jadwal
    from studio import Studio

    film = Film("Laskar Pelangi", "Drama", 120, 13)
    studio = Studio("Studio 1", "Reguler", 5, 10)
    jauh = Jadwal("J01", film, studio, datetime.now() + timedelta(hours=3), 50000)
    dekat = Jadwal("J02", film, studio, datetime.now() + timedelta(minutes=30), 50000)

    print("--- Polimorfisme harga ---")
    for kelas, kode in ((TiketReguler, "A1"), (TiketPremier, "A2"), (TiketWeekend, "A3")):
        print(kelas(jauh, jauh.cari_kursi(kode), "Rahman").info())

    print("--- Batal > 1 jam ---")
    t = TiketReguler(jauh, jauh.cari_kursi("B1"), "Rahman")
    t.kursi.pesan()
    t.batalkan()
    print(t.status, "| kursi tersedia:", t.kursi.tersedia())

    print("--- Batal < 1 jam ---")
    t2 = TiketReguler(dekat, dekat.cari_kursi("B2"), "Rahman")
    t2.kursi.pesan()
    try:
        t2.batalkan()
    except ValueError as e:
        print("Ditolak:", e)
