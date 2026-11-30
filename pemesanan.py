from tiket import TiketReguler, TiketPremier, TiketWeekend

JENIS_TIKET = {"Reguler": TiketReguler, "Premier": TiketPremier, "Weekend": TiketWeekend}
MAKS_KURSI = 6


def rupiah(nilai):
    return "Rp" + f"{nilai:,}".replace(",", ".")


class Pemesanan:
    """Transaksi berisi satu atau lebih tiket pada satu jadwal."""

    _jumlah = 0

    def __init__(self, pelanggan):
        Pemesanan._jumlah += 1
        self.__id_pemesanan = f"PSN-{Pemesanan._jumlah:04d}"
        self.__pelanggan = pelanggan
        self.__daftar_tiket = []
        self.__status = "draft"          # draft -> selesai / batal

    @property
    def id_pemesanan(self):
        return self.__id_pemesanan

    @property
    def pelanggan(self):
        return self.__pelanggan

    @property
    def daftar_tiket(self):
        return list(self.__daftar_tiket)

    @property
    def status(self):
        return self.__status

    def tambah_tiket(self, tiket):
        """Validasi sesuai flowchart: kursi kosong, batas kursi, usia."""
        if any(t.kursi is tiket.kursi for t in self.__daftar_tiket) or not tiket.kursi.tersedia():
            raise ValueError(f"Kursi {tiket.kursi.kode} tidak tersedia.")
        if len(self.__daftar_tiket) >= MAKS_KURSI:
            raise ValueError(f"Maksimal {MAKS_KURSI} kursi per pemesanan.")
        film = tiket.jadwal.film
        if not film.boleh_ditonton(self.__pelanggan.usia):
            raise ValueError(f"Film '{film.judul}' untuk usia {film.rating_usia}+, "
                             f"usia pelanggan {self.__pelanggan.usia} tahun.")
        self.__daftar_tiket.append(tiket)

    def hitung_total(self):
        return sum(t.harga for t in self.__daftar_tiket if t.status == "aktif")

    def proses(self):
        """Konfirmasi: kursi menjadi terisi."""
        if self.__status != "draft" or not self.__daftar_tiket:
            raise ValueError("Pemesanan tidak bisa diproses.")
        for tiket in self.__daftar_tiket:
            tiket.kursi.pesan()
        self.__status = "selesai"

    def batalkan(self):
        """Batalkan pesanan yang belum diproses."""
        self.__status = "batal"

    def cari_tiket(self, kode_tiket):
        for tiket in self.__daftar_tiket:
            if tiket.kode_tiket == str(kode_tiket).strip().upper():
                return tiket
        return None

    def batalkan_tiket(self, kode_tiket):
        tiket = self.cari_tiket(kode_tiket)
        if tiket is None:
            raise ValueError(f"Tiket {kode_tiket} tidak ditemukan.")
        tiket.batalkan()                 # aturan 1 jam ada di Tiket
        return tiket

    def info(self):
        baris = [f"{self.__id_pemesanan} | {self.__pelanggan.nama} | {self.__status}"]
        baris += [f"  {t.info()}" for t in self.__daftar_tiket]
        baris.append(f"  Total: {rupiah(self.hitung_total())}")
        return "\n".join(baris)

    def __str__(self):
        return self.info()
