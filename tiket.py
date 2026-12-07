"""Modul tiket: class abstrak Tiket dan turunannya.

Polimorfisme: hitung_harga() dipanggil sama pada semua jenis tiket,
tetapi tiap turunan menghitung dari tabel harga tipe studionya sendiri.

Jenis tiket ditentukan oleh tipe studio tempat film tayang:
  TiketReguler  -> studio Reguler  : Rp50.000 (hari biasa), Rp65.000 (Sabtu/Minggu)
  TiketPremiere -> studio Premiere : Rp60.000 (hari biasa), Rp100.000 (Sabtu/Minggu)
"""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta

from jadwal import Jadwal
from studio import harga_tiket


def rupiah(nilai):
    """Format angka menjadi 'Rp50.000'."""
    return "Rp" + f"{int(nilai):,}".replace(",", ".")


class Tiket(ABC):
    """Bukti pemesanan satu kursi. Class abstrak: pakai turunannya."""

    AKTIF = "aktif"
    BATAL = "batal"
    BATAS_BATAL = timedelta(hours=1)   # pembatalan minimal 1 jam sebelum tayang
    JENIS = "Tiket"                    # diisi turunan: "Reguler" / "Premiere"

    _penghitung = 0

    def __init__(self, jadwal, kursi, pelanggan):
        if not isinstance(jadwal, Jadwal):
            raise TypeError("jadwal harus berupa objek Jadwal.")
        if pelanggan is None:
            raise ValueError("Pelanggan tidak boleh kosong.")
        if jadwal.studio.tipe != self.JENIS:
            raise ValueError(
                f"Tiket {self.JENIS} hanya untuk studio {self.JENIS}, "
                f"bukan {jadwal.studio.nama} ({jadwal.studio.tipe})."
            )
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

    # method
    @abstractmethod
    def hitung_harga(self):
        """Harga tiket (rupiah, int). Ditentukan oleh turunan."""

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
        hari = "akhir pekan" if j.akhir_pekan() else "hari biasa"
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
            f"  Harga      : {rupiah(self.hitung_harga())} ({hari})",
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
    """Tiket studio Reguler: Rp50.000 hari biasa, Rp65.000 Sabtu/Minggu."""

    JENIS = "Reguler"

    def hitung_harga(self):
        return harga_tiket(self.JENIS, self.jadwal.akhir_pekan())


class TiketPremiere(Tiket):
    """Tiket studio Premiere: Rp60.000 hari biasa, Rp100.000 Sabtu/Minggu."""

    JENIS = "Premiere"

    def hitung_harga(self):
        return harga_tiket(self.JENIS, self.jadwal.akhir_pekan())


# Pemetaan tipe studio -> class tiket, dipakai Pelanggan (tanpa if-else panjang)
JENIS_TIKET = {
    "Reguler": TiketReguler,
    "Premiere": TiketPremiere,
}
