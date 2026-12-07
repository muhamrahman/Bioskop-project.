"""Modul pelanggan: class Pelanggan (pemesan tiket)."""

from datetime import datetime

from jadwal import Jadwal
from pemesanan import Pemesanan
from tiket import JENIS_TIKET


class Pelanggan:
    """Pelanggan bioskop: dapat memesan dan membatalkan tiket."""

    def __init__(self, id_pelanggan, nama, telepon, usia):
        self.__id_pelanggan = id_pelanggan
        self.nama = nama
        self.telepon = telepon
        self.usia = usia
        self.__riwayat = []   # list Pemesanan

    # enkapsulasi: atribut private + validasi
    @property
    def id_pelanggan(self):
        return self.__id_pelanggan

    @property
    def nama(self):
        return self.__nama

    @nama.setter
    def nama(self, nilai):
        if not isinstance(nilai, str) or not nilai.strip():
            raise ValueError("Nama pelanggan tidak boleh kosong.")
        self.__nama = nilai.strip()

    @property
    def telepon(self):
        return self.__telepon

    @telepon.setter
    def telepon(self, nilai):
        nilai = str(nilai).strip()
        if not nilai.isdigit() or not 8 <= len(nilai) <= 15:
            raise ValueError("Telepon harus 8-15 digit angka.")
        self.__telepon = nilai

    @property
    def usia(self):
        return self.__usia

    @usia.setter
    def usia(self, nilai):
        if not isinstance(nilai, int) or not 1 <= nilai <= 120:
            raise ValueError("Usia harus bilangan bulat 1-120.")
        self.__usia = nilai

    @property
    def riwayat(self):
        return list(self.__riwayat)

    # ---------- method ----------
    def pesan_tiket(self, jadwal, daftar_kode, jenis="reguler", sekarang=None):
        """Pesan satu atau beberapa kursi pada sebuah jadwal."""
        sekarang = sekarang or datetime.now()
        if not isinstance(jadwal, Jadwal):
            raise TypeError("jadwal harus berupa objek Jadwal.")
        if isinstance(daftar_kode, str):
            daftar_kode = [daftar_kode]
        kode_bersih = [str(k).strip().upper() for k in daftar_kode if str(k).strip()]

        # validasi
        if jadwal.waktu_mulai <= sekarang:
            raise ValueError("Film sudah mulai atau sudah selesai tayang.")
        if not jadwal.film.boleh_ditonton(self.__usia):
            raise ValueError(
                f"Film '{jadwal.film.judul}' untuk usia {jadwal.film.rating_usia}+ "
                f"(usia Anda {self.__usia})."
            )
        if not kode_bersih:
            raise ValueError("Pilih minimal 1 kursi.")
        if len(kode_bersih) > Pemesanan.MAKS_TIKET:
            raise ValueError(f"Maksimal {Pemesanan.MAKS_TIKET} kursi per pemesanan.")
        if len(set(kode_bersih)) != len(kode_bersih):
            raise ValueError("Ada kode kursi yang dipilih dua kali.")
        kelas = JENIS_TIKET.get(str(jenis).strip().lower())
        if kelas is None:
            raise ValueError(
                f"Jenis tiket '{jenis}' tidak dikenal. Pilihan: {', '.join(JENIS_TIKET)}."
            )
        kursi_dipilih = []
        for kode in kode_bersih:
            kursi = jadwal.cari_kursi(kode)
            if kursi is None:
                raise ValueError(f"Kursi {kode} tidak ada di {jadwal.studio.nama}.")
            if not kursi.tersedia():
                raise ValueError(f"Kursi {kode} sudah terisi.")
            kursi_dipilih.append(kursi)

        # buat tiket dulu (bisa gagal, mis. TiketWeekend di hari biasa)
        daftar_tiket = [kelas(jadwal, kursi, self) for kursi in kursi_dipilih]

        # semua valid: baru buat pemesanan dan ubah status kursi
        pemesanan = Pemesanan(self)
        for kursi, tiket in zip(kursi_dipilih, daftar_tiket):
            kursi.pesan()
            pemesanan.tambah_tiket(tiket)
        self.__riwayat.append(pemesanan)
        return pemesanan

    def cari_tiket(self, id_tiket):
        """Kembalikan (pemesanan, tiket) untuk kode tiket, atau (None, None)."""
        id_tiket = str(id_tiket).strip().upper()
        for pemesanan in self.__riwayat:
            tiket = pemesanan.cari_tiket(id_tiket)
            if tiket is not None:
                return pemesanan, tiket
        return None, None

    def batalkan_tiket(self, id_tiket, sekarang=None):
        """Batalkan satu tiket milik pelanggan ini."""
        pemesanan, tiket = self.cari_tiket(id_tiket)
        if tiket is None:
            raise ValueError(f"Tiket {id_tiket} tidak ditemukan di riwayat Anda.")
        pemesanan.batalkan_tiket(tiket.id_tiket, sekarang)
        return tiket

    def lihat_riwayat(self):
        """Cetak riwayat pemesanan dan kembalikan daftar teksnya."""
        if not self.__riwayat:
            teks = ["Belum ada riwayat pemesanan."]
        else:
            teks = [p.ringkas() for p in self.__riwayat]
        for baris in teks:
            print(baris)
        return teks

    def __str__(self):
        return f"{self.__id_pelanggan} - {self.__nama} (usia {self.__usia})"
