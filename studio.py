class Kursi:
    TERSEDIA = "tersedia"
    TERISI = "terisi"

    def __init__(self, baris, nomor):
        self.__baris = baris
        self.__nomor = nomor
        self.__status = Kursi.TERSEDIA  # private: hanya diubah lewat pesan()/lepas()

    @property
    def baris(self):
        return self.__baris

    @property
    def nomor(self):
        return self.__nomor

    @property
    def kode(self):
        return f"{self.__baris}{self.__nomor}"

    @property
    def status(self):
        return self.__status

    def tersedia(self):
        return self.__status == Kursi.TERSEDIA

    def pesan(self):
        if not self.tersedia():
            raise ValueError(f"Kursi {self.kode} sudah terisi.")
        self.__status = Kursi.TERISI

    def lepas(self):
        self.__status = Kursi.TERSEDIA

    def __str__(self):
        return f"Kursi {self.kode} ({self.__status})"


class Studio:

    TIPE_VALID = ("Reguler", "VIP", "IMAX")

    def __init__(self, nama, tipe, jumlah_baris, jumlah_kolom):
        self.nama = nama
        self.tipe = tipe
        self.jumlah_baris = jumlah_baris
        self.jumlah_kolom = jumlah_kolom

    # enkapsulasi: atribut private + validasi
    @property
    def nama(self):
        return self.__nama

    @nama.setter
    def nama(self, nilai):
        if not isinstance(nilai, str) or not nilai.strip():
            raise ValueError("Nama studio tidak boleh kosong.")
        self.__nama = nilai.strip()

    @property
    def tipe(self):
        return self.__tipe

    @tipe.setter
    def tipe(self, nilai):
        if nilai not in Studio.TIPE_VALID:
            raise ValueError(f"Tipe studio harus salah satu dari {Studio.TIPE_VALID}.")
        self.__tipe = nilai

    @property
    def jumlah_baris(self):
        return self.__jumlah_baris

    @jumlah_baris.setter
    def jumlah_baris(self, nilai):
        if not isinstance(nilai, int) or not 1 <= nilai <= 26:
            raise ValueError("Jumlah baris harus bilangan bulat 1-26 (A-Z).")
        self.__jumlah_baris = nilai

    @property
    def jumlah_kolom(self):
        return self.__jumlah_kolom

    @jumlah_kolom.setter
    def jumlah_kolom(self, nilai):
        if not isinstance(nilai, int) or nilai < 1:
            raise ValueError("Jumlah kolom harus bilangan bulat positif.")
        self.__jumlah_kolom = nilai

    # method
    def total_kursi(self):
        """Kapasitas studio."""
        return self.__jumlah_baris * self.__jumlah_kolom

    def buat_kursi(self):
        daftar = {}
        for i in range(self.__jumlah_baris):
            baris = chr(ord("A") + i)
            for nomor in range(1, self.__jumlah_kolom + 1):
                kursi = Kursi(baris, nomor)
                daftar[kursi.kode] = kursi
        return daftar

    def __str__(self):
        return (f"{self.__nama} ({self.__tipe}) - "
                f"{self.total_kursi()} kursi")