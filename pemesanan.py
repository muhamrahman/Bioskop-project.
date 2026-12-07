"""Modul pemesanan: class Pemesanan (gabungan satu atau lebih tiket)."""

from datetime import datetime

from tiket import Tiket


class Pemesanan:
    """Transaksi pemesanan milik satu pelanggan, berisi 1..6 tiket."""

    AKTIF = "aktif"
    BATAL = "batal"
    MAKS_TIKET = 6

    _penghitung = 0

    def __init__(self, pelanggan):
        if pelanggan is None:
            raise ValueError("Pelanggan tidak boleh kosong.")
        Pemesanan._penghitung += 1
        self.__id_pemesanan = f"PSN-{Pemesanan._penghitung:04d}"
        self.__pelanggan = pelanggan
        self.__daftar_tiket = []
        self.__status = Pemesanan.AKTIF

    # properti
    @property
    def id_pemesanan(self):
        return self.__id_pemesanan

    @property
    def pelanggan(self):
        return self.__pelanggan

    @property
    def daftar_tiket(self):
        return list(self.__daftar_tiket)   # salinan: list asli tidak bisa diubah dari luar

    @property
    def status(self):
        return self.__status

    # method
    def tambah_tiket(self, tiket):
        """Tambah satu tiket. Menolak jika melebihi batas atau beda pemilik."""
        if not isinstance(tiket, Tiket):
            raise TypeError("Yang ditambahkan harus objek Tiket.")
        if tiket.pelanggan is not self.__pelanggan:
            raise ValueError("Tiket milik pelanggan lain.")
        if len(self.__daftar_tiket) >= Pemesanan.MAKS_TIKET:
            raise ValueError(
                f"Satu pemesanan maksimal {Pemesanan.MAKS_TIKET} kursi."
            )
        self.__daftar_tiket.append(tiket)

    def hitung_total(self):
        """Total harga tiket yang masih aktif."""
        return sum(t.hitung_harga() for t in self.__daftar_tiket if t.aktif())

    def cari_tiket(self, id_tiket):
        for t in self.__daftar_tiket:
            if t.id_tiket == id_tiket:
                return t
        return None

    def _perbarui_status(self):
        if self.__daftar_tiket and not any(t.aktif() for t in self.__daftar_tiket):
            self.__status = Pemesanan.BATAL

    def batalkan_tiket(self, id_tiket, sekarang=None):
        """Batalkan satu tiket di dalam pemesanan ini."""
        tiket = self.cari_tiket(id_tiket)
        if tiket is None:
            raise ValueError(f"Tiket {id_tiket} tidak ada di pemesanan {self.__id_pemesanan}.")
        tiket.batalkan(sekarang)
        self._perbarui_status()

    def batalkan(self, sekarang=None):
        """Batalkan semua tiket aktif. Semua-atau-tidak-sama-sekali."""
        sekarang = sekarang or datetime.now()
        aktif = [t for t in self.__daftar_tiket if t.aktif()]
        if not aktif:
            raise ValueError(f"Pemesanan {self.__id_pemesanan} sudah dibatalkan.")
        # cek dulu semuanya, supaya tidak batal sebagian
        for t in aktif:
            if t.jadwal.waktu_mulai - sekarang < Tiket.BATAS_BATAL:
                raise ValueError(
                    f"Pemesanan {self.__id_pemesanan} tidak bisa dibatalkan: "
                    f"tiket {t.id_tiket} kurang dari 1 jam sebelum tayang."
                )
        for t in aktif:
            t.batalkan(sekarang)
        self._perbarui_status()

    def ringkas(self):
        baris = [f"{self.__id_pemesanan} | {self.__status} | "
                 f"Total Rp{self.hitung_total():,}".replace(",", ".")]
        baris += [f"   - {t.ringkas()}" for t in self.__daftar_tiket]
        return "\n".join(baris)

    def __str__(self):
        return self.ringkas()
