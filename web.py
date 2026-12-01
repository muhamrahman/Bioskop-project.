"""
Tampilan website sederhana (Flask) yang memakai class yang sudah ada.

Instal   : pip install flask
Jalankan : python web.py   -> buka http://127.0.0.1:5000
"""
from datetime import datetime
from importlib import import_module

try:
    _flask = import_module("flask")
except ModuleNotFoundError as exc:
    if exc.name != "flask":
        raise
    raise SystemExit("Flask is required. Install it with: python -m pip install flask") from exc

Flask = _flask.Flask
flash = _flask.flash
redirect = _flask.redirect
render_template_string = _flask.render_template_string
request = _flask.request
session = _flask.session
url_for = _flask.url_for

from film import Film
from main import data_awal, tambah_jadwal      # data contoh & cek jadwal bentrok
from pelanggan import Pelanggan
from pemesanan import JENIS_TIKET, rupiah
from tiket import Tiket

app = Flask(__name__)
app.secret_key = "bioskop-unja"                # diperlukan untuk session & pesan
data = data_awal()                             # penyimpanan sementara (list/dict)


BASE = """<!doctype html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ judul }} - Bioskop</title>
<style>
 body{font-family:Arial,sans-serif;margin:0;background:#f4f4f6;color:#222}
 nav{background:#1f2540;padding:12px 24px;display:flex;gap:18px;align-items:center}
 nav a{color:#fff;text-decoration:none} nav .kanan{margin-left:auto;color:#cfd3ff}
 main{max-width:860px;margin:24px auto;padding:0 16px}
 .kartu{background:#fff;border-radius:8px;padding:16px;margin-bottom:14px;box-shadow:0 1px 3px #0002}
 .pesan{padding:10px 14px;border-radius:6px;margin-bottom:12px;background:#fde8e8;color:#9b1c1c}
 .ok{background:#e3f6e8;color:#14532d}
 button,.tombol{background:#3b4cca;color:#fff;border:0;padding:8px 14px;border-radius:6px;
   cursor:pointer;text-decoration:none;display:inline-block;font-size:14px}
 button.merah{background:#c0392b} input,select{padding:7px;margin:3px 0}
 table{border-collapse:collapse;width:100%} td,th{padding:6px 8px;border-bottom:1px solid #ddd;text-align:left}
 .layar{background:#ccc;text-align:center;padding:6px;border-radius:4px;margin:10px 0;letter-spacing:6px}
 .baris{display:flex;gap:6px;margin-bottom:6px;justify-content:center}
 .kursi{width:46px;height:36px;border:1px solid #888;border-radius:6px;display:flex;
   align-items:center;justify-content:center;font-size:12px;cursor:pointer;background:#fff}
 .kursi.terisi{background:#999;color:#fff;cursor:not-allowed}
 .kursi input{display:none} .kursi:has(input:checked){background:#3b4cca;color:#fff}
 small{color:#666}
</style></head><body>
<nav><b>🎬 Bioskop</b><a href="{{ url_for('beranda') }}">Jadwal</a>
 <a href="{{ url_for('riwayat') }}">Riwayat</a><a href="{{ url_for('admin') }}">Admin</a>
 <span class="kanan">
 {% if pelanggan %}{{ pelanggan.nama }} ({{ pelanggan.usia }} th) · <a href="{{ url_for('keluar') }}">Keluar</a>
 {% else %}<a href="{{ url_for('masuk') }}">Masuk / Daftar</a>{% endif %}</span></nav>
<main>
{% for kategori, teks in get_flashed_messages(with_categories=true) %}
 <div class="pesan {{ kategori }}">{{ teks }}</div>{% endfor %}
{{ isi|safe }}
</main></body></html>"""


def halaman(judul, isi, **konteks):
    """Render isi halaman ke dalam kerangka BASE."""
    konteks.update(rupiah=rupiah, pelanggan=pelanggan_aktif())
    return render_template_string(BASE, judul=judul, pelanggan=konteks["pelanggan"],
                                  isi=render_template_string(isi, **konteks))


def pelanggan_aktif():
    for p in data["pelanggan"]:
        if p.id_pelanggan == session.get("pid"):
            return p
    return None


def cari_jadwal(kode):
    return next((j for j in data["jadwal"] if j.kode == kode), None)


# ---------------------------------------------------------------- pelanggan
@app.route("/")
def beranda():
    return halaman("Jadwal", """
<h2>Jadwal Tayang</h2>
{% for j in data.jadwal %}
<div class="kartu">
 <b>{{ j.film.judul }}</b> <small>{{ j.film.info() }}</small><br>
 {{ j.studio.nama }} ({{ j.studio.tipe }}) ·
 {{ j.waktu_mulai.strftime('%d-%m-%Y %H:%M') }}-{{ j.waktu_selesai().strftime('%H:%M') }}<br>
 Harga dasar {{ rupiah(j.harga_dasar) }} · sisa {{ j.kursi_tersedia()|length }}/{{ j.studio.total_kursi() }} kursi<br><br>
 <a class="tombol" href="{{ url_for('detail_jadwal', kode=j.kode) }}">Pilih kursi</a>
</div>{% else %}<p>Belum ada jadwal.</p>{% endfor %}""", data=data)


@app.route("/masuk", methods=["GET", "POST"])
def masuk():
    if request.method == "POST":
        try:
            p = Pelanggan(request.form["nama"], int(request.form["usia"]))
        except ValueError as e:
            flash(str(e), "")
            return redirect(url_for("masuk"))
        data["pelanggan"].append(p)
        session["pid"] = p.id_pelanggan
        return redirect(url_for("beranda"))
    return halaman("Masuk", """
<div class="kartu"><h2>Daftar Pelanggan</h2>
<form method="post">Nama<br><input name="nama" required><br>
Usia<br><input name="usia" type="number" required><br><br><button>Masuk</button></form></div>
{% if data.pelanggan %}<div class="kartu"><h3>Pelanggan yang sudah ada</h3>
{% for p in data.pelanggan %}<a href="{{ url_for('pilih_pelanggan', pid=p.id_pelanggan) }}">{{ p }}</a><br>{% endfor %}
</div>{% endif %}""", data=data)


@app.route("/pelanggan/<pid>")
def pilih_pelanggan(pid):
    session["pid"] = pid
    return redirect(url_for("beranda"))


@app.route("/keluar")
def keluar():
    session.clear()
    return redirect(url_for("beranda"))


@app.route("/jadwal/<kode>")
def detail_jadwal(kode):
    j = cari_jadwal(kode)
    if j is None:
        return redirect(url_for("beranda"))
    s = j.studio
    denah = [[j.cari_kursi(f"{chr(65 + b)}{n}") for n in range(1, s.jumlah_kolom + 1)]
             for b in range(s.jumlah_baris)]
    return halaman(j.film.judul, """
<h2>{{ j.film.judul }}</h2>
<p>{{ j.studio.nama }} · {{ j.waktu_mulai.strftime('%d-%m-%Y %H:%M') }} · {{ rupiah(j.harga_dasar) }}</p>
{% if not pelanggan %}<div class="pesan">Silakan <a href="{{ url_for('masuk') }}">masuk</a> dulu untuk memesan.</div>{% endif %}
<form method="post" action="{{ url_for('rincian', kode=j.kode) }}" class="kartu">
 <div class="layar">LAYAR</div>
 {% for baris in denah %}<div class="baris">
  {% for k in baris %}<label class="kursi {{ '' if k.tersedia() else 'terisi' }}">
   <input type="checkbox" name="kursi" value="{{ k.kode }}" {{ '' if k.tersedia() else 'disabled' }}>{{ k.kode }}</label>
  {% endfor %}</div>{% endfor %}
 <p><small>Putih = kosong · Biru = dipilih · Abu-abu = terisi · maksimal 6 kursi</small></p>
 Jenis tiket:
 <select name="jenis">{% for jt in jenis %}<option>{{ jt }}</option>{% endfor %}</select>
 <button {{ '' if pelanggan else 'disabled' }}>Lihat rincian</button>
</form>""", j=j, denah=denah, jenis=list(JENIS_TIKET))


@app.route("/jadwal/<kode>/rincian", methods=["POST"])
def rincian(kode):
    j, p = cari_jadwal(kode), pelanggan_aktif()
    if j is None or p is None:
        return redirect(url_for("masuk"))
    kursi, jenis = " ".join(request.form.getlist("kursi")), request.form["jenis"]
    hasil, nomor_awal = [], Tiket._jumlah
    try:     # konfirmasi=False -> hanya validasi & hitung harga, kursi belum terisi
        p.pesan_tiket(j, kursi, jenis, lambda pemesanan: hasil.append(pemesanan) or False)
    except ValueError as e:
        flash(str(e), "")
        return redirect(url_for("detail_jadwal", kode=kode))
    finally:
        Tiket._jumlah = nomor_awal     # pratinjau tidak memakai nomor tiket
    return halaman("Konfirmasi", """
<div class="kartu"><h2>Konfirmasi Pesanan</h2>
<p>{{ j.film.judul }} · {{ j.waktu_mulai.strftime('%d-%m-%Y %H:%M') }}</p>
<table><tr><th>Kursi</th><th>Jenis</th><th>Harga</th></tr>
{% for t in pemesanan.daftar_tiket %}<tr><td>{{ t.kursi.kode }}</td><td>{{ t.JENIS }}</td><td>{{ rupiah(t.harga) }}</td></tr>{% endfor %}
<tr><th colspan="2">Total</th><th>{{ rupiah(pemesanan.hitung_total()) }}</th></tr></table><br>
<form method="post" action="{{ url_for('pesan', kode=j.kode) }}">
 <input type="hidden" name="kursi" value="{{ kursi }}"><input type="hidden" name="jenis" value="{{ jenis }}">
 <button>Konfirmasi pesanan</button> <a class="tombol" style="background:#777" href="{{ url_for('detail_jadwal', kode=j.kode) }}">Batal</a>
</form></div>""", j=j, pemesanan=hasil[0], kursi=kursi, jenis=jenis)


@app.route("/jadwal/<kode>/pesan", methods=["POST"])
def pesan(kode):
    j, p = cari_jadwal(kode), pelanggan_aktif()
    if j is None or p is None:
        return redirect(url_for("masuk"))
    try:
        hasil = p.pesan_tiket(j, request.form["kursi"], request.form["jenis"])
    except ValueError as e:
        flash(str(e), "")
        return redirect(url_for("detail_jadwal", kode=kode))
    flash(f"Pemesanan {hasil.id_pemesanan} berhasil! Total {rupiah(hasil.hitung_total())}", "ok")
    return redirect(url_for("riwayat"))


@app.route("/riwayat")
def riwayat():
    p = pelanggan_aktif()
    if p is None:
        return redirect(url_for("masuk"))
    return halaman("Riwayat", """
<h2>Riwayat Pemesanan</h2>
{% for ps in pelanggan.riwayat|reverse %}<div class="kartu">
 <b>{{ ps.id_pemesanan }}</b> · {{ ps.status }} · Total {{ rupiah(ps.hitung_total()) }}
 <table>{% for t in ps.daftar_tiket %}<tr>
  <td>{{ t.kode_tiket }}</td><td>{{ t.jadwal.film.judul }}</td>
  <td>{{ t.jadwal.waktu_mulai.strftime('%d-%m-%Y %H:%M') }}</td><td>Kursi {{ t.kursi.kode }}</td>
  <td>{{ rupiah(t.harga) }}</td><td>{{ t.status }}</td>
  <td>{% if t.status == 'aktif' %}<form method="post" action="{{ url_for('batal', kode=t.kode_tiket) }}">
   <button class="merah">Batalkan</button></form>{% endif %}</td></tr>{% endfor %}</table>
</div>{% else %}<p>Belum ada pemesanan.</p>{% endfor %}""")


@app.route("/batal/<kode>", methods=["POST"])
def batal(kode):
    p = pelanggan_aktif()
    try:
        tiket = p.batalkan_tiket(kode)
        flash(f"Tiket {tiket.kode_tiket} dibatalkan, kursi {tiket.kursi.kode} tersedia kembali.", "ok")
    except ValueError as e:
        flash(str(e), "")
    return redirect(url_for("riwayat"))


# ---------------------------------------------------------------- admin
@app.route("/admin")
def admin():
    return halaman("Admin", """
<h2>Admin</h2>
<div class="kartu"><h3>Tambah Film</h3>
<form method="post" action="{{ url_for('admin_film') }}">
 <input name="judul" placeholder="Judul" required> <input name="genre" placeholder="Genre" required>
 <input name="durasi" type="number" placeholder="Durasi (menit)" required>
 <input name="rating" type="number" placeholder="Rating usia (0 = SU)" required> <button>Tambah</button></form></div>

<div class="kartu"><h3>Daftar Film (bisa diubah)</h3>
{% for f in data.film %}
<form method="post" action="{{ url_for('admin_ubah_film', i=loop.index0) }}">
 <input name="judul" value="{{ f.judul }}"> <input name="genre" value="{{ f.genre }}">
 <input name="durasi" type="number" value="{{ f.durasi }}" style="width:70px">
 <input name="rating" type="number" value="{{ f.rating_usia }}" style="width:60px"> <button>Simpan</button></form>
{% endfor %}</div>

<div class="kartu"><h3>Buat Jadwal Tayang</h3>
<form method="post" action="{{ url_for('admin_jadwal') }}">
 <select name="film">{% for f in data.film %}<option value="{{ loop.index0 }}">{{ f.judul }}</option>{% endfor %}</select>
 <select name="studio">{% for s in data.studio %}<option value="{{ loop.index0 }}">{{ s }}</option>{% endfor %}</select>
 <input name="waktu" type="datetime-local" required>
 <input name="harga" type="number" placeholder="Harga dasar" required> <button>Buat</button></form></div>

<div class="kartu"><h3>Jadwal</h3>
{% for j in data.jadwal %}{{ j }}<br>{% endfor %}</div>""", data=data)


@app.route("/admin/film", methods=["POST"])
def admin_film():
    f = request.form
    try:
        data["film"].append(Film(f["judul"], f["genre"], int(f["durasi"]), int(f["rating"])))
        flash("Film ditambahkan.", "ok")
    except ValueError as e:
        flash(str(e), "")
    return redirect(url_for("admin"))


@app.route("/admin/film/<int:i>", methods=["POST"])
def admin_ubah_film(i):
    f, film = request.form, data["film"][i]
    try:
        film.judul, film.genre = f["judul"], f["genre"]
        film.durasi, film.rating_usia = int(f["durasi"]), int(f["rating"])
        flash("Film diperbarui.", "ok")
    except ValueError as e:
        flash(str(e), "")
    return redirect(url_for("admin"))


@app.route("/admin/jadwal", methods=["POST"])
def admin_jadwal():
    f = request.form
    try:
        waktu = datetime.strptime(f["waktu"], "%Y-%m-%dT%H:%M")
        tambah_jadwal(data, data["film"][int(f["film"])], data["studio"][int(f["studio"])],
                      waktu, int(f["harga"]))
        flash("Jadwal dibuat.", "ok")
    except (ValueError, IndexError) as e:
        flash(f"Jadwal ditolak: {e}", "")
    return redirect(url_for("admin"))


if __name__ == "__main__":
    app.run(debug=True)
