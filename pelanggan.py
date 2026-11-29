from pemesanan import Pemesanan, JENIS_TIKET


class Pelanggan:
    _jumlah = 0

    def __init__(self, nama, usia):
        Pelanggan._jumlah += 1
        self.__id_pelanggan = f"PLG-{Pelanggan._jumlah:03d}"
        self.nama = nama
        self.usia = usia
        self.__riwayat = []

    @property
    def id_pelanggan(self):
        return self.__id_pelanggan

    @property
    def nama(self):
        return self.__nama

    @nama.setter
    def nama(self, nilai):
        if not isinstance(nilai, str) or not nilai.strip():
            raise ValueError("Nama tidak boleh kosong.")
        self.__nama = nilai.strip()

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

    def pesan_tiket(self, jadwal, kode_kursi, jenis="Reguler", konfirmasi=None):
        """Pesan kursi, mis. "A5 A6". konfirmasi(pemesanan) -> True/False (opsional)."""
        if jenis not in JENIS_TIKET:
            raise ValueError("Jenis tiket: Reguler, Premier, atau Weekend.")
        daftar_kode = kode_kursi.replace(",", " ").split()
        if not daftar_kode:
            raise ValueError("Pilih minimal satu kursi.")
        pemesanan = Pemesanan(self)
        for kode in daftar_kode:
            kursi = jadwal.cari_kursi(kode)
            if kursi is None:
                raise ValueError(f"Kursi {kode.upper()} tidak ada.")
            pemesanan.tambah_tiket(JENIS_TIKET[jenis](jadwal, kursi, self))
        if konfirmasi and not konfirmasi(pemesanan):
            pemesanan.batalkan()
            return None
        pemesanan.proses()
        self.__riwayat.append(pemesanan)
        return pemesanan

    def batalkan_tiket(self, kode_tiket):
        for pemesanan in self.__riwayat:
            if pemesanan.cari_tiket(kode_tiket):
                return pemesanan.batalkan_tiket(kode_tiket)
        raise ValueError(f"Tiket {kode_tiket} tidak ada di riwayat.")

    def lihat_riwayat(self):
        if not self.__riwayat:
            print("Belum ada riwayat pemesanan.")
        for pemesanan in self.__riwayat:
            print(pemesanan.info())

    def __str__(self):
        return f"{self.__id_pelanggan} | {self.__nama} ({self.__usia} th)"
