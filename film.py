"""Modul film: berisi class Film."""


class Film:
    """Mewakili film yang ditayangkan di bioskop."""

    def __init__(self, judul, genre, durasi, rating_usia):
        self.judul = judul
        self.genre = genre
        self.durasi = durasi
        self.rating_usia = rating_usia

    # enkapsulasi: atribut private + validasi
    @property
    def judul(self):
        return self.__judul

    @judul.setter
    def judul(self, nilai):
        if not isinstance(nilai, str) or not nilai.strip():
            raise ValueError("Judul film tidak boleh kosong.")
        self.__judul = nilai.strip()

    @property
    def genre(self):
        return self.__genre

    @genre.setter
    def genre(self, nilai):
        if not isinstance(nilai, str) or not nilai.strip():
            raise ValueError("Genre film tidak boleh kosong.")
        self.__genre = nilai.strip()

    @property
    def durasi(self):
        """Durasi film dalam menit."""
        return self.__durasi

    @durasi.setter
    def durasi(self, nilai):
        if not isinstance(nilai, int) or nilai <= 0:
            raise ValueError("Durasi harus bilangan bulat positif (menit).")
        self.__durasi = nilai

    @property
    def rating_usia(self):
        """Batas usia minimum penonton, misalnya 0, 13, 17."""
        return self.__rating_usia

    @rating_usia.setter
    def rating_usia(self, nilai):
        if not isinstance(nilai, int) or nilai < 0:
            raise ValueError("Rating usia harus bilangan bulat >= 0.")
        self.__rating_usia = nilai

    # method
    def boleh_ditonton(self, usia):
        """True jika penonton berusia usia boleh menonton film ini."""
        return usia >= self.__rating_usia

    def info(self):
        """Ringkasan film dalam satu baris."""
        label = f"{self.__rating_usia}+" if self.__rating_usia > 0 else "SU"
        return (f"{self.__judul} | {self.__genre} | "
                f"{self.__durasi} menit | {label}")

    def __str__(self):
        return self.info()
