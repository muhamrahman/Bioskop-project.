"""Modul tiket: class abstrak Tiket dan turunannya.

Polimorfisme: hitung_harga() dipanggil sama pada semua jenis tiket,
tetapi rumusnya berbeda di tiap turunan.
"""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta

from jadwal import Jadwal


def rupiah(nilai):
    """Format angka menjadi 'Rp50.000'."""
    return "Rp" + f"{int(nilai):,}".replace(",", ".")


class Tiket(ABC):
    """Bukti pemesanan satu kursi. Class abstrak: pakai turunannya."""

    AKTIF = "aktif"
    BATAL = "batal"
    BATAS_BATAL = timedelta(hours=1)   # pembatalan minimal 1 jam sebelum tayang
    JENIS = "Tiket"

    _penghitung = 0

    def __init__(self, jadwal, kursi, pelanggan):
        if not isinstance(jadwal, Jadwal):
            raise TypeError("jadwal harus berupa objek Jadwal.")
        if pelanggan is None:
            raise ValueError("Pelanggan tidak boleh kosong.")
        if jadwal.cari_kursi(kursi.kode) is not kursi:
            raise ValueError(f"Kursi {kursi.kode} bukan milik jadwal {jadwal.kode}.")
        Tiket._penghitung += 1
        self.__id_tiket = f"TKT-{Tiket._penghitung:04d}"
        self.__jadwal = jadwal
        self.__kursi = kursi
        self.__pelanggan = pelanggan
        self.__status = Tiket.AKTIF

    # properti (read-only)
    @property
    def id_tiket(self):
        return self.__id_tiket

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
    def status(self):
        return self.__status

    @property
    def harga_dasar(self):
        return self.__jadwal.harga_dasar

    # method
    @abstractmethod
    def hitung_harga(self):
        """Harga tiket (rupiah, int). Rumus ditentukan oleh turunan."""

    def aktif(self):
        return self.__status == Tiket.AKTIF

    def batalkan(self, sekarang=None):
        """Batalkan tiket dan lepaskan kursi.

        Ditolak jika sudah batal atau waktu tayang kurang dari 1 jam lagi.
        """
        sekarang = sekarang or datetime.now()
        if not self.aktif():
            raise ValueError(f"Tiket {self.__id_tiket} sudah dibatalkan.")
        if self.__jadwal.waktu_mulai - sekarang < Tiket.BATAS_BATAL:
            raise ValueError(
                f"Tiket {self.__id_tiket} tidak bisa dibatalkan: kurang dari "
                f"1 jam sebelum tayang (atau film sudah mulai)."
            )
        self.__kursi.lepas()
        self.__status = Tiket.BATAL

    def cetak_tiket(self):
        """Cetak tiket ke layar dan kembalikan teksnya."""
        j = self.__jadwal
        garis = "=" * 40
        teks = "\n".join([
            garis,
            f"  TIKET BIOSKOP - {self.JENIS.upper()}",
            garis,
            f"  Kode tiket : {self.__id_tiket}",
            f"  Pelanggan  : {self.__pelanggan.nama}",
            f"  Film       : {j.film.judul}",
            f"  Studio     : {j.studio.nama} ({j.studio.tipe})",
            f"  Tayang     : {j.waktu_mulai:%d-%m-%Y %H:%M} - "
            f"{j.waktu_selesai():%H:%M}",
            f"  Kursi      : {self.__kursi.kode}",
            f"  Harga      : {rupiah(self.hitung_harga())}",
            f"  Status     : {self.__status}",
            garis,
        ])
        print(teks)
        return teks

    def ringkas(self):
        """Satu baris ringkasan tiket (untuk riwayat)."""
        j = self.__jadwal
        return (f"{self.__id_tiket} | {self.JENIS} | {j.film.judul} | "
                f"{j.waktu_mulai:%d-%m-%Y %H:%M} | Kursi {self.__kursi.kode} | "
                f"{rupiah(self.hitung_harga())} | {self.__status}")

    def __str__(self):
        return self.ringkas()


class TiketReguler(Tiket):
    """Harga = harga_dasar x pengali (default 1.0)."""

    JENIS = "Reguler"

    def __init__(self, jadwal, kursi, pelanggan, pengali=1.0):
        super().__init__(jadwal, kursi, pelanggan)
        if not isinstance(pengali, (int, float)) or pengali <= 0:
            raise ValueError("Pengali harus angka lebih dari 0.")
        self.__pengali = float(pengali)

    @property
    def pengali(self):
        return self.__pengali

    def hitung_harga(self):
        return int(round(self.harga_dasar * self.__pengali))


class TiketPremier(Tiket):
    """Harga = harga_dasar + biaya_tambahan (default Rp15.000)."""

    JENIS = "Premier"
    BIAYA_DEFAULT = 15000

    def __init__(self, jadwal, kursi, pelanggan, biaya_tambahan=BIAYA_DEFAULT):
        super().__init__(jadwal, kursi, pelanggan)
        if not isinstance(biaya_tambahan, int) or biaya_tambahan < 0:
            raise ValueError("Biaya tambahan harus bilangan bulat >= 0.")
        self.__biaya_tambahan = biaya_tambahan

    @property
    def biaya_tambahan(self):
        return self.__biaya_tambahan

    def hitung_harga(self):
        return self.harga_dasar + self.__biaya_tambahan


class TiketWeekend(Tiket):
    """Harga = harga_dasar x (1 + persen_kenaikan/100). Hanya Sabtu/Minggu."""

    JENIS = "Weekend"
    PERSEN_DEFAULT = 20

    def __init__(self, jadwal, kursi, pelanggan, persen_kenaikan=PERSEN_DEFAULT):
        if jadwal.waktu_mulai.weekday() < 5:   # 0=Senin ... 5=Sabtu, 6=Minggu
            raise ValueError("Tiket Weekend hanya berlaku untuk jadwal Sabtu atau Minggu.")
        super().__init__(jadwal, kursi, pelanggan)
        if not isinstance(persen_kenaikan, int) or persen_kenaikan < 0:
            raise ValueError("Persen kenaikan harus bilangan bulat >= 0.")
        self.__persen_kenaikan = persen_kenaikan

    @property
    def persen_kenaikan(self):
        return self.__persen_kenaikan

    def hitung_harga(self):
        return (self.harga_dasar * (100 + self.__persen_kenaikan) + 50) // 100


# Pemetaan nama jenis -> class, dipakai Pelanggan/menu (tanpa if-else panjang)
JENIS_TIKET = {
    "reguler": TiketReguler,
    "premier": TiketPremier,
    "weekend": TiketWeekend,
}
