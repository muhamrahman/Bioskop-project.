"""film.py - Class Film dan validasi data film.
Penanggung jawab: Shandi Rezki Fitra
"""


class Film:
    def __init__(self, judul, genre, durasi_menit, rating_usia):
        self.__judul = ""
        self.__genre = ""
        self.__durasi_menit = 0
        self.__rating_usia = 0
        self.judul = judul
        self.genre = genre
        self.durasi_menit = durasi_menit
        self.rating_usia = rating_usia

    # --- Enkapsulasi: semua atribut divalidasi lewat property ---
    @property
    def judul(self):
        return self.__judul

    @judul.setter
    def judul(self, nilai):
        if not str(nilai).strip():
            raise ValueError("Judul film tidak boleh kosong.")
        self.__judul = str(nilai).strip()

    @property
    def genre(self):
        return self.__genre

    @genre.setter
    def genre(self, nilai):
        if not str(nilai).strip():
            raise ValueError("Genre film tidak boleh kosong.")
        self.__genre = str(nilai).strip()

    @property
    def durasi_menit(self):
        return self.__durasi_menit

    @durasi_menit.setter
    def durasi_menit(self, nilai):
        if not isinstance(nilai, int) or not (1 <= nilai <= 400):
            raise ValueError("Durasi harus bilangan bulat 1-400 menit.")
        self.__durasi_menit = nilai

    @property
    def rating_usia(self):
        return self.__rating_usia

    @rating_usia.setter
    def rating_usia(self, nilai):
        if not isinstance(nilai, int) or not (0 <= nilai <= 21):
            raise ValueError("Rating usia harus bilangan bulat 0-21.")
        self.__rating_usia = nilai

    def boleh_ditonton(self, umur):
        if not isinstance(umur, int) or not (0 < umur < 120):
            raise ValueError("Umur tidak wajar.")
        return umur >= self.__rating_usia

    def info(self):
        rating = f"{self.__rating_usia}+" if self.__rating_usia else "SU"
        return (f"{self.__judul} | {self.__genre} | "
                f"{self.__durasi_menit} menit | Rating {rating}")

    def __str__(self):
        return self.info()
