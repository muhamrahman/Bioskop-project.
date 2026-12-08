"""Tampilan web (Flask) untuk Sistem Pemesanan Tiket Bioskop.
Buka         : http://127.0.0.1:5000
Peran:
  - Pelanggan : daftar / masuk dengan ID, lalu memesan dan membatalkan tiket.
  - Admin     : masuk dengan kata sandi, lalu mengelola film dan jadwal.
Kata sandi admin bawaan: admin123 (ganti lewat variabel lingkungan ADMIN_PASSWORD).
Harga tiket per kursi (sama untuk semua jam tayang):
  Studio Reguler  : Rp50.000 hari biasa, Rp65.000 Sabtu/Minggu
  Studio Premiere : Rp60.000 hari biasa, Rp100.000 Sabtu/Minggu
"""

import hmac
import os
from datetime import datetime
from functools import wraps

from flask import (Flask, flash, redirect, render_template, request,
                   session, url_for)
from jinja2 import DictLoader

from main import Bioskop, isi_data_awal
from studio import HARGA_TIKET
from tiket import rupiah

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "bioskop-kunci-rahasia-ganti-ini")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

# ---------------------------------------------------------------- data
bioskop = Bioskop()
isi_data_awal(bioskop)

HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]


# ---------------------------------------------------------------- filter tampilan
@app.template_filter("tgl_panjang")
def tgl_panjang(d):
    return f"{HARI[d.weekday()]}, {d.day} {BULAN[d.month - 1]} {d.year}"


@app.template_filter("tgl_pendek")
def tgl_pendek(d):
    return f"{d.day} {BULAN[d.month - 1][:3]} {d.year}"


@app.template_filter("jam")
def jam(d):
    return d.strftime("%H:%M")


@app.template_filter("durasi_fmt")
def durasi_fmt(menit):
    jam_, sisa = divmod(menit, 60)
    if jam_ and sisa:
        return f"{jam_} jam {sisa} menit"
    return f"{jam_} jam" if jam_ else f"{sisa} menit"


@app.template_filter("rating_fmt")
def rating_fmt(r):
    return "SU" if r == 0 else f"{r}+"


app.add_template_filter(rupiah, "rupiah")


# ---------------------------------------------------------------- bantu
def pelanggan_aktif():
    return bioskop.daftar_pelanggan.get(session.get("id_pelanggan"))


@app.context_processor
def sisipkan_umum():
    return {"pelanggan": pelanggan_aktif(), "admin": bool(session.get("admin")),
            "sekarang": datetime.now(), "harga_tiket": HARGA_TIKET}


def ke_int(nilai, nama):
    try:
        return int(str(nilai).strip())
    except ValueError:
        raise ValueError(f"{nama} harus berupa bilangan bulat.")


def tujuan_aman(url):
    """Hanya terima alamat internal (mencegah open redirect)."""
    if url and url.startswith("/") and not url.startswith("//"):
        return url
    return url_for("index")


def wajib_masuk():
    """Dipakai halaman khusus pelanggan."""
    if session.get("admin"):
        flash("Akun admin tidak dapat melakukan pemesanan tiket. Silakan keluar dan masuk menggunakan akun pelanggan.", "error")
        return redirect(url_for("index"))
    flash("Silakan masuk atau daftar terlebih dahulu untuk melakukan pemesanan.", "error")
    return redirect(url_for("masuk", lanjut=request.path))


def hanya_admin(fungsi):
    """Dekorator: halaman hanya untuk admin yang sudah masuk."""
    @wraps(fungsi)
    def bungkus(*args, **kwargs):
        if not session.get("admin"):
            flash("Halaman ini hanya dapat diakses oleh admin. Silakan masuk terlebih dahulu.", "error")
            return redirect(url_for("masuk", peran="admin", lanjut=request.path))
        return fungsi(*args, **kwargs)
    return bungkus


# ---------------------------------------------------------------- halaman umum
@app.route("/")
def index():
    mendatang = bioskop.jadwal_mendatang()
    per_hari = []
    for j in mendatang:
        tgl = j.waktu_mulai.date()
        if not per_hari or per_hari[-1][0] != tgl:
            per_hari.append((tgl, []))
        per_hari[-1][1].append(j)
    film_tayang = []
    for j in mendatang:
        if j.film not in film_tayang:
            film_tayang.append(j.film)
    return render_template("beranda.html", per_hari=per_hari, film_tayang=film_tayang)


@app.route("/masuk", methods=["GET", "POST"])
def masuk():
    lanjut = request.args.get("lanjut", "")
    peran = request.args.get("peran", "")
    if request.method == "POST":
        aksi = request.form.get("aksi")
        try:
            if aksi == "daftar":
                usia = ke_int(request.form.get("usia", ""), "Usia")
                p = bioskop.daftar_pelanggan_baru(
                    request.form.get("nama", ""), request.form.get("telepon", ""), usia)
                session.pop("admin", None)
                session["id_pelanggan"] = p.id_pelanggan
                flash(f"Pendaftaran berhasil. Selamat datang, {p.nama}. ID pelanggan Anda adalah "
                      f"{p.id_pelanggan}, harap simpan ID ini untuk masuk kembali.", "ok")
                return redirect(tujuan_aman(lanjut))
            if aksi == "masuk":
                id_p = request.form.get("id_pelanggan", "").strip().upper()
                p = bioskop.daftar_pelanggan.get(id_p)
                if p is None:
                    raise ValueError(f"ID pelanggan {id_p or '(kosong)'} tidak ditemukan. "
                                     f"Periksa kembali ID Anda atau lakukan pendaftaran.")
                session.pop("admin", None)
                session["id_pelanggan"] = p.id_pelanggan
                flash(f"Selamat datang kembali, {p.nama}.", "ok")
                return redirect(tujuan_aman(lanjut))
            if aksi == "admin":
                sandi = request.form.get("sandi", "")
                if not hmac.compare_digest(sandi.encode(), ADMIN_PASSWORD.encode()):
                    raise ValueError("Kata sandi admin salah.")
                session.pop("id_pelanggan", None)
                session["admin"] = True
                flash("Berhasil masuk sebagai admin.", "ok")
                tujuan = lanjut if lanjut.startswith("/admin") else url_for("admin")
                return redirect(tujuan)
        except (ValueError, TypeError) as e:
            flash(str(e), "error")
    return render_template("masuk.html", lanjut=lanjut, peran=peran)


@app.route("/keluar", methods=["POST"])
def keluar():
    session.pop("id_pelanggan", None)
    session.pop("admin", None)
    flash("Anda telah keluar dari akun.", "ok")
    return redirect(url_for("index"))


# ---------------------------------------------------------------- pemesanan
@app.route("/jadwal/<kode>")
def pilih_kursi(kode):
    p = pelanggan_aktif()
    if p is None:
        return wajib_masuk()
    j = bioskop.cari_jadwal(kode)
    if j is None or j not in bioskop.jadwal_mendatang():
        flash("Jadwal tidak ditemukan atau film sudah dimulai.", "error")
        return redirect(url_for("index"))
    if not j.film.boleh_ditonton(p.usia):
        flash(f"Film '{j.film.judul}' untuk usia {j.film.rating_usia}+ "
              f"(usia Anda {p.usia}).", "error")
        return redirect(url_for("index"))

    baris = []
    for i in range(j.studio.jumlah_baris):
        huruf = chr(ord("A") + i)
        baris.append((huruf, [j.cari_kursi(f"{huruf}{n}")
                              for n in range(1, j.studio.jumlah_kolom + 1)]))
    return render_template("kursi.html", j=j, baris=baris, harga=j.harga_tiket(), maks=6)


@app.route("/jadwal/<kode>/pesan", methods=["POST"])
def pesan(kode):
    p = pelanggan_aktif()
    if p is None:
        return wajib_masuk()
    j = bioskop.cari_jadwal(kode)
    if j is None:
        flash("Jadwal tidak ditemukan.", "error")
        return redirect(url_for("index"))
    try:
        pm = p.pesan_tiket(j, request.form.getlist("kursi"))
    except (ValueError, TypeError) as e:
        flash(str(e), "error")
        return redirect(url_for("pilih_kursi", kode=kode))
    flash(f"Pemesanan {pm.id_pemesanan} berhasil dibuat.", "ok")
    return redirect(url_for("detail_pemesanan", id_pemesanan=pm.id_pemesanan))


@app.route("/pemesanan/<id_pemesanan>")
def detail_pemesanan(id_pemesanan):
    p = pelanggan_aktif()
    if p is None:
        return wajib_masuk()
    pm = next((x for x in p.riwayat if x.id_pemesanan == id_pemesanan), None)
    if pm is None:
        flash("Data pemesanan tidak ditemukan pada akun Anda.", "error")
        return redirect(url_for("riwayat"))
    return render_template("pemesanan.html", pm=pm)


@app.route("/riwayat")
def riwayat():
    p = pelanggan_aktif()
    if p is None:
        return wajib_masuk()
    return render_template("riwayat.html", daftar=list(reversed(p.riwayat)))


@app.route("/batal/<id_tiket>", methods=["POST"])
def batal(id_tiket):
    p = pelanggan_aktif()
    if p is None:
        return wajib_masuk()
    try:
        t = p.batalkan_tiket(id_tiket)
        flash(f"Tiket {t.id_tiket} berhasil dibatalkan. Kursi {t.kursi.kode} kini tersedia kembali.", "ok")
    except (ValueError, TypeError) as e:
        flash(str(e), "error")
    return redirect(url_for("riwayat"))


# ---------------------------------------------------------------- admin
@app.route("/admin")
@hanya_admin
def admin():
    semua = sorted(bioskop.daftar_jadwal, key=lambda j: j.waktu_mulai)
    return render_template("admin.html", semua=semua)


@app.route("/admin/film", methods=["POST"])
@hanya_admin
def admin_film():
    try:
        f = bioskop.tambah_film(
            request.form.get("judul", ""), request.form.get("genre", ""),
            ke_int(request.form.get("durasi", ""), "Durasi"),
            ke_int(request.form.get("rating", "0"), "Rating usia"))
        flash(f"Film \"{f.judul}\" berhasil ditambahkan.", "ok")
    except (ValueError, TypeError) as e:
        flash(str(e), "error")
    return redirect(url_for("admin"))


@app.route("/admin/jadwal", methods=["POST"])
@hanya_admin
def admin_jadwal():
    try:
        film = bioskop.daftar_film[ke_int(request.form.get("film", ""), "Film")]
        studio = bioskop.daftar_studio[ke_int(request.form.get("studio", ""), "Studio")]
        try:
            waktu = datetime.strptime(request.form.get("waktu", ""), "%Y-%m-%dT%H:%M")
        except ValueError:
            raise ValueError("Tanggal dan jam mulai wajib diisi dengan lengkap.")
        j = bioskop.tambah_jadwal(film, studio, waktu)
        flash(f"Jadwal {j.kode} untuk film {film.judul} berhasil ditambahkan.", "ok")
    except IndexError:
        flash("Film atau studio yang dipilih tidak valid.", "error")
    except (ValueError, TypeError) as e:
        flash(str(e), "error")
    return redirect(url_for("admin"))




# ================================================================ TAMPILAN
CSS = r"""
:root{
  --latar:#1c0b11; --panel:#2a1019; --panel-2:#35141f; --emas:#f0b44c;
  --tinta:#2d1b14; --teks:#f4eadf; --redup:#c4a5ac; --garis:#ffffff1f; --bahaya:#ff9a8a;
}
*{box-sizing:border-box}
body{margin:0;background:var(--latar);color:var(--teks);
  font-family:"DM Sans",system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.55}
a{color:var(--emas)}
:focus-visible{outline:2px solid var(--emas);outline-offset:2px}
h1,h2,h3{line-height:1.25;margin:0}

/* navigasi */
.nav{display:flex;align-items:center;gap:24px;padding:14px 5vw;background:var(--panel);
  border-bottom:1px solid var(--garis);flex-wrap:wrap}
.merek{font-size:1.35rem;font-weight:700;color:var(--emas);text-decoration:none;margin-right:auto;letter-spacing:.3px}
.nav a.tautan{color:var(--teks);text-decoration:none;padding:4px 0;border-bottom:2px solid transparent}
.nav a.tautan:hover{border-color:var(--emas)}
.akun{display:flex;align-items:center;gap:12px;font-size:.93rem}
.akun small{color:var(--redup)}
.akun form{margin:0}
.lencana{background:var(--emas);color:var(--tinta);font-weight:700;font-size:.78rem;padding:2px 10px;border-radius:99px}

.wadah{max-width:1100px;margin:0 auto;padding:28px 5vw 56px}
.kaki{border-top:1px solid var(--garis);text-align:center;color:var(--redup);font-size:.85rem;padding:18px 0}

/* tombol */
.tombol{display:inline-block;background:var(--emas);color:var(--tinta);border:2px solid var(--emas);
  padding:9px 18px;border-radius:8px;font:inherit;font-weight:700;text-decoration:none;cursor:pointer}
.tombol:hover{background:#ffc75f;border-color:#ffc75f}
.tombol:disabled,.tombol.mati{opacity:.45;cursor:not-allowed;pointer-events:none}
.tombol.garis{background:transparent;color:var(--emas)}
.tombol.garis:hover{background:#f0b44c1f}
.tombol.bahaya{background:transparent;color:var(--bahaya);border-color:var(--bahaya)}
.tombol.bahaya:hover{background:#ff9a8a1f}
.tombol.kecil{padding:5px 12px;font-size:.86rem}
.tombol.penuh{width:100%;text-align:center;padding:12px}

/* pesan */
.pesan{margin-bottom:18px;padding:12px 16px;border-radius:8px;border-left:4px solid}
.pesan.ok{background:#f0b44c1f;border-color:var(--emas)}
.pesan.error{background:#ff9a8a1f;border-color:var(--bahaya)}

/* judul halaman */
.judul-hal{font-size:1.6rem;margin-bottom:6px}
.sub{color:var(--redup);margin:0 0 22px}

/* banner film */
.banner{background:linear-gradient(135deg,var(--panel-2),var(--panel));border:1px solid var(--garis);
  border-radius:14px;padding:30px;margin-bottom:36px}
.banner .label-kecil{color:var(--emas);font-size:.82rem;font-weight:700;text-transform:uppercase;letter-spacing:1px;margin:0 0 12px}
.banner .film+.film{margin-top:18px;padding-top:18px;border-top:1px solid var(--garis)}
.banner h1{font-size:clamp(1.5rem,4vw,2.2rem);color:var(--teks)}
.banner .info{margin:6px 0 0;color:var(--redup)}
.banner .tombol{margin-top:22px}

/* jadwal */
.hari{margin:30px 0 12px;display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.hari h3{font-size:1.1rem}
.label{background:#f0b44c26;color:var(--emas);font-size:.78rem;font-weight:700;padding:2px 10px;border-radius:99px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,250px),1fr));gap:16px}
.kartu-jadwal{display:flex;flex-direction:column;background:var(--panel);border:1px solid var(--garis);
  border-radius:12px;padding:18px}
.kartu-jadwal:hover{border-color:#f0b44c66}
.kartu-jadwal .waktu{font-size:1.4rem;font-weight:700;color:var(--emas)}
.kartu-jadwal .waktu small{font-size:.85rem;font-weight:400;color:var(--redup)}
.kartu-jadwal h3{font-size:1rem;margin:8px 0 2px}
.kartu-jadwal p{margin:0;font-size:.9rem;color:var(--redup)}
.kartu-jadwal .sisa{margin-bottom:14px}
.kartu-jadwal .sisa.menipis{color:var(--bahaya);font-weight:700}
.kartu-jadwal .bawah{display:flex;justify-content:space-between;align-items:center;gap:10px;
  margin-top:auto;padding-top:12px;border-top:1px solid var(--garis)}
.kartu-jadwal .harga{font-weight:700}
.kosong{border:1px dashed var(--garis);border-radius:12px;padding:30px;text-align:center;color:var(--redup)}
.kosong p{margin:0 0 14px}

/* kartu & formulir */
.kartu{background:var(--panel);border:1px solid var(--garis);border-radius:12px;padding:24px}
.kartu h2{font-size:1.2rem;margin-bottom:6px}
.kartu .sub{margin-bottom:18px;font-size:.93rem}
label.f{display:block;margin:0 0 14px;font-weight:500;font-size:.93rem}
label.f small{display:block;color:var(--redup);font-weight:400;margin-top:3px}
input[type=text],input[type=number],input[type=tel],input[type=password],input[type=datetime-local],select{
  display:block;width:100%;margin-top:6px;padding:10px 12px;border-radius:8px;
  border:1px solid var(--garis);background:#00000040;color:var(--teks);font:inherit}
input::placeholder{color:#c4a5ac88}
select option{color:#222}
.dua{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr));gap:22px;align-items:start}
.baris-form{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media (max-width:520px){.baris-form{grid-template-columns:1fr}}
.tautan-bawah{margin:22px 0 0;font-size:.92rem;color:var(--redup)}

/* tiket pelanggan */
.tiket{display:flex;align-items:center;gap:18px;flex-wrap:wrap;background:var(--panel);border:1px solid var(--garis);
  border-left:4px solid var(--emas);border-radius:10px;padding:14px 18px}
.tiket.batal{border-left-color:#777;opacity:.65}
.tiket-kursi{min-width:56px;text-align:center}
.tiket-kursi strong{display:block;font-size:1.35rem;color:var(--emas)}
.tiket-kursi span{font-size:.75rem;color:var(--redup)}
.tiket-isi{flex:1;min-width:220px}
.tiket-isi h3{font-size:1rem;margin-bottom:2px}
.tiket-isi p{margin:0;font-size:.9rem;color:var(--redup)}
.tiket-aksi{display:flex;align-items:center;gap:12px}
.tiket-aksi form{margin:0}
.tiket .harga{font-weight:700}
.status{font-size:.8rem;font-weight:700;padding:3px 10px;border-radius:99px}
.status.ok{background:#4caf7a26;color:#8fd9ab}
.status.batal{background:#ffffff14;color:var(--redup)}
.tumpuk{display:grid;gap:12px}
.pesanan{margin-bottom:30px}
.pesanan-kepala{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap;margin-bottom:10px}
.pesanan-kepala h3{font-size:1.05rem}
.pesanan-kepala span{color:var(--redup);font-size:.92rem}

/* pilih kursi */
.pilih{display:grid;grid-template-columns:minmax(0,1fr) 330px;gap:28px;align-items:start}
@media (max-width:920px){.pilih{grid-template-columns:1fr}}
.peta{overflow-x:auto;padding:4px 0 8px}
.peta-isi{width:max-content;margin:0 auto;padding:0 8px}
.layar{height:8px;width:80%;margin:0 auto 6px;background:var(--emas);border-radius:4px;opacity:.8}
.label-layar{text-align:center;color:var(--redup);font-size:.82rem;margin-bottom:24px}
.baris{display:flex;gap:7px;justify-content:center;align-items:center;margin-bottom:7px}
.huruf{width:22px;text-align:center;font-weight:700;color:var(--redup)}
.kursi{position:relative;display:block}
.kursi.sela{margin-right:20px}
.kursi input{position:absolute;inset:0;width:100%;height:100%;margin:0;opacity:0;cursor:pointer}
.kursi span{display:grid;place-items:center;width:38px;height:34px;font-size:.72rem;font-weight:700;
  border:1.5px solid #f2e7d299;border-radius:6px;color:var(--teks);background:#f2e7d210}
.kursi:hover span{background:#f2e7d230}
.kursi input:checked+span{background:var(--emas);border-color:var(--emas);color:var(--tinta)}
.kursi input:focus-visible+span{outline:2px solid #fff;outline-offset:2px}
.kursi.terisi span{background:#ffffff0d;border-color:#ffffff1a;color:#ffffff40}
.kursi.terisi input{cursor:not-allowed}
.legenda{display:flex;gap:20px;justify-content:center;flex-wrap:wrap;margin-top:20px;font-size:.86rem;color:var(--redup)}
.legenda i{display:inline-block;width:16px;height:14px;border-radius:4px;vertical-align:-2px;margin-right:6px;border:1.5px solid #f2e7d299}
.legenda i.p{background:var(--emas);border-color:var(--emas)}
.legenda i.t{background:#ffffff0d;border-color:#ffffff1a}
.panel{position:sticky;top:18px}
@media (max-width:920px){.panel{position:static}}
.ringkas .baris-r{display:flex;justify-content:space-between;gap:12px;margin-bottom:8px}
.ringkas .baris-r span:first-child{color:var(--redup)}
.ringkas .total-r{border-top:1px solid var(--garis);padding-top:12px;margin-top:12px}
.ringkas .total{font-size:1.35rem;font-weight:700;color:var(--emas)}
#catatan{color:var(--bahaya);font-size:.88rem;min-height:1.3em;margin:6px 0 10px}

/* tabel */
.gulung{overflow-x:auto}
.kartu.tabel{padding:6px 8px}
table{width:100%;border-collapse:collapse;font-size:.92rem}
th{text-align:left;color:var(--redup);font-weight:500;padding:10px 12px;border-bottom:1px solid var(--garis);white-space:nowrap}
td{padding:10px 12px;border-bottom:1px solid #ffffff10;vertical-align:top}
tr:last-child td{border-bottom:0}
td.angka,th.angka{text-align:right}
td small{color:var(--redup)}
.judul-bagian{font-size:1.25rem;margin:40px 0 14px}

@media print{.nav,.pesan,.tombol,.kaki{display:none!important}body{background:#fff;color:#000}}
"""

BASE = r"""<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{% block judul %}Cahaya Sinema{% endblock %}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&display=swap" rel="stylesheet">
<style>__CSS__</style>
</head>
<body>
<header class="nav">
  <a class="merek" href="{{ url_for('index') }}">Cahaya Sinema</a>
  <a class="tautan" href="{{ url_for('index') }}">Jadwal Tayang</a>
  {% if admin %}
    <a class="tautan" href="{{ url_for('admin') }}">Kelola Film &amp; Jadwal</a>
  {% elif pelanggan %}
    <a class="tautan" href="{{ url_for('riwayat') }}">Tiket Saya</a>
  {% endif %}
  <div class="akun">
    {% if admin %}
      <span class="lencana">Admin</span>
      <form method="post" action="{{ url_for('keluar') }}"><button class="tombol garis kecil">Keluar</button></form>
    {% elif pelanggan %}
      <span>{{ pelanggan.nama }} <small>({{ pelanggan.id_pelanggan }})</small></span>
      <form method="post" action="{{ url_for('keluar') }}"><button class="tombol garis kecil">Keluar</button></form>
    {% else %}
      <a class="tombol kecil" href="{{ url_for('masuk') }}">Masuk</a>
    {% endif %}
  </div>
</header>
<main class="wadah">
{% with pesan_semua = get_flashed_messages(with_categories=true) %}
  {% for kategori, isi in pesan_semua %}
    <div class="pesan {{ kategori }}" role="status">{{ isi }}</div>
  {% endfor %}
{% endwith %}
{% block isi %}{% endblock %}
</main>
<footer class="kaki">&copy; {{ sekarang.year }} Cahaya Sinema. Sistem Pemesanan Tiket Bioskop.</footer>
</body>
</html>"""

MAKRO = r"""
{% macro tiket_stub(t, bisa_batal=False) %}
<div class="tiket {{ 'batal' if not t.aktif() }}">
  <div class="tiket-kursi"><strong>{{ t.kursi.kode }}</strong><span>Kursi</span></div>
  <div class="tiket-isi">
    <h3>{{ t.jadwal.film.judul }}</h3>
    <p>{{ t.jadwal.studio.nama }} ({{ t.jadwal.studio.tipe }}) &middot; {{ t.jadwal.waktu_mulai|tgl_pendek }}, {{ t.jadwal.waktu_mulai|jam }} - {{ t.jadwal.waktu_selesai()|jam }} WIB</p>
    <p>Kode tiket: {{ t.id_tiket }} &middot; Tiket {{ t.JENIS }}</p>
  </div>
  <div class="tiket-aksi">
    <span class="harga">{{ t.hitung_harga()|rupiah }}</span>
    {% if not t.aktif() %}
      <span class="status batal">Dibatalkan</span>
    {% elif bisa_batal %}
      <span class="status ok">Aktif</span>
      <form method="post" action="{{ url_for('batal', id_tiket=t.id_tiket) }}"
            onsubmit="return confirm('Apakah Anda yakin ingin membatalkan tiket {{ t.id_tiket }}?')">
        <button class="tombol bahaya kecil">Batalkan</button>
      </form>
    {% else %}
      <span class="status ok">Aktif</span>
    {% endif %}
  </div>
</div>
{% endmacro %}
"""

BERANDA = r"""{% extends 'base.html' %}
{% block judul %}Jadwal Tayang | Cahaya Sinema{% endblock %}
{% block isi %}
<section class="banner">
  {% if film_tayang %}
    <p class="label-kecil">Sedang Tayang</p>
    {% for f in film_tayang %}
      <div class="film">
        <h1>{{ f.judul }}</h1>
        <p class="info">{{ f.genre }} &middot; {{ f.durasi|durasi_fmt }} &middot; Rating usia {{ f.rating_usia|rating_fmt }}</p>
      </div>
    {% endfor %}
  {% else %}
    <h1>Belum ada film yang sedang tayang</h1>
    <p class="info">Jadwal penayangan akan segera diperbarui.</p>
    {% if admin %}<a class="tombol" href="{{ url_for('admin') }}">Tambah Film &amp; Jadwal</a>{% endif %}
  {% endif %}
</section>

<section id="jadwal">
  <h2 class="judul-hal">Jadwal Tayang</h2>
  <p class="sub">{% if admin %}Pemesanan tiket hanya dapat dilakukan melalui akun pelanggan.{% else %}Silakan pilih jadwal penayangan untuk melanjutkan ke pemilihan kursi.{% endif %}
    Harga tiket berlaku per kursi sesuai tipe studio dan hari penayangan.</p>
  {% for tgl, daftar in per_hari %}
    <div class="hari">
      <h3>{{ tgl|tgl_panjang }}</h3>
      {% if tgl.weekday() >= 5 %}<span class="label">Akhir Pekan</span>{% endif %}
    </div>
    <div class="grid">
      {% for j in daftar %}
        {% set sisa = j.kursi_tersedia()|length %}
        <article class="kartu-jadwal">
          <div class="waktu">{{ j.waktu_mulai|jam }} <small>- {{ j.waktu_selesai()|jam }} WIB</small></div>
          <h3>{{ j.film.judul }}</h3>
          <p>{{ j.studio.nama }} &middot; {{ j.studio.tipe }}</p>
          <p class="sisa {{ 'menipis' if sisa <= 5 }}">
            {% if sisa == 0 %}Kursi penuh{% else %}Tersedia {{ sisa }} dari {{ j.studio.total_kursi() }} kursi{% endif %}
          </p>
          <div class="bawah">
            <div><span class="harga">{{ j.harga_tiket()|rupiah }}</span></div>
            {% if not admin %}<div><a class="tombol kecil {{ 'mati' if sisa == 0 }}" href="{{ url_for('pilih_kursi', kode=j.kode) }}">Pilih Kursi</a></div>{% endif %}
          </div>
        </article>
      {% endfor %}
    </div>
  {% else %}
    <div class="kosong"><p>Belum ada jadwal penayangan yang tersedia.</p>
      {% if admin %}<a class="tombol" href="{{ url_for('admin') }}">Tambah Jadwal</a>{% endif %}</div>
  {% endfor %}
</section>
{% endblock %}"""

MASUK = r"""{% extends 'base.html' %}
{% block judul %}Masuk | Cahaya Sinema{% endblock %}
{% block isi %}
{% if peran == 'admin' %}
  <h1 class="judul-hal">Masuk Admin</h1>
  <p class="sub">Masukkan kata sandi admin untuk mengakses halaman pengelolaan.</p>
  <div class="dua">
    <form class="kartu" method="post">
      <input type="hidden" name="aksi" value="admin">
      <label class="f">Kata Sandi
        <input type="password" name="sandi" autocomplete="current-password" required></label>
      <button class="tombol penuh">Masuk</button>
    </form>
  </div>
  <p class="tautan-bawah"><a href="{{ url_for('masuk', lanjut=lanjut or None) }}">Kembali ke halaman masuk pelanggan</a></p>
{% else %}
  <h1 class="judul-hal">Masuk</h1>
  <p class="sub">Masuk dengan ID pelanggan Anda atau buat akun baru.</p>
  <div class="dua">
    <form class="kartu" method="post">
      <input type="hidden" name="aksi" value="masuk">
      <h2>Masuk</h2>
      <p class="sub">Gunakan ID pelanggan yang diberikan saat pendaftaran.</p>
      <label class="f">ID Pelanggan
        <input type="text" name="id_pelanggan" placeholder="Contoh: P001" required></label>
      <button class="tombol penuh">Masuk</button>
    </form>
    <form class="kartu" method="post">
      <input type="hidden" name="aksi" value="daftar">
      <h2>Daftar Akun Baru</h2>
      <p class="sub">Lengkapi data berikut untuk membuat akun.</p>
      <label class="f">Nama Lengkap
        <input type="text" name="nama" required></label>
      <label class="f">Nomor Telepon
        <input type="tel" name="telepon" placeholder="081234567890" inputmode="numeric" required>
        <small>Terdiri dari 8 sampai 15 digit angka.</small></label>
      <label class="f">Usia
        <input type="number" name="usia" min="1" max="120" required>
        <small>Digunakan untuk menyesuaikan batas usia penonton.</small></label>
      <button class="tombol garis penuh">Daftar</button>
    </form>
  </div>
  <p class="tautan-bawah">Petugas bioskop? <a href="{{ url_for('masuk', peran='admin', lanjut=lanjut or None) }}">Masuk sebagai admin</a></p>
{% endif %}
{% endblock %}"""

KURSI = r"""{% extends 'base.html' %}
{% block judul %}Pilih Kursi | {{ j.film.judul }}{% endblock %}
{% block isi %}
<h1 class="judul-hal">{{ j.film.judul }}</h1>
<p class="sub">{{ j.studio.nama }} ({{ j.studio.tipe }}) &middot; {{ j.waktu_mulai|tgl_panjang }}, {{ j.waktu_mulai|jam }} - {{ j.waktu_selesai()|jam }} WIB</p>

<form id="form-pesan" method="post" action="{{ url_for('pesan', kode=j.kode) }}" class="pilih">
  <div class="kartu">
    <div class="peta">
      <div class="peta-isi">
        <div class="layar"></div>
        <div class="label-layar">Layar</div>
        {% for huruf, deret in baris %}
          <div class="baris">
            <span class="huruf">{{ huruf }}</span>
            {% for k in deret %}
              <label class="kursi {{ 'terisi' if not k.tersedia() }} {{ 'sela' if loop.index == (deret|length // 2) and deret|length >= 4 }}">
                <input type="checkbox" name="kursi" value="{{ k.kode }}" aria-label="Kursi {{ k.kode }}" {{ 'disabled' if not k.tersedia() }}>
                <span>{{ k.kode }}</span>
              </label>
            {% endfor %}
          </div>
        {% endfor %}
      </div>
    </div>
    <div class="legenda">
      <span><i></i>Tersedia</span><span><i class="p"></i>Dipilih</span><span><i class="t"></i>Terisi</span>
    </div>
  </div>

  <aside class="kartu panel">
    <h2>Ringkasan Pemesanan</h2>
    <div class="ringkas" style="margin-top:14px">
      <div class="baris-r"><span>Tipe tiket</span><span>{{ j.studio.tipe }}</span></div>
      <div class="baris-r"><span>Tarif</span><span>{{ 'Akhir pekan' if j.akhir_pekan() else 'Hari biasa' }}</span></div>
      <div class="baris-r"><span>Harga per kursi</span><span>{{ harga|rupiah }}</span></div>
      <div class="baris-r"><span>Kursi dipilih</span><span id="daftar-dipilih">-</span></div>
      <div class="baris-r total-r"><span>Total</span><span class="total" id="total">Rp0</span></div>
    </div>
    <div id="catatan" role="alert"></div>
    <button class="tombol penuh" id="kirim" disabled>Pesan Tiket</button>
  </aside>
</form>
<script>
(function(){
  var harga = {{ harga }}, maks = {{ maks }};
  var form = document.getElementById('form-pesan');
  var kursi = form.querySelectorAll('input[name=kursi]');
  var daftar = document.getElementById('daftar-dipilih');
  var total = document.getElementById('total');
  var tombol = document.getElementById('kirim');
  var catatan = document.getElementById('catatan');
  function rp(n){ return 'Rp' + String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.'); }
  function dipilih(){ return Array.prototype.filter.call(kursi, function(k){ return k.checked; }); }
  function perbarui(){
    var pilih = dipilih().map(function(k){ return k.value; });
    daftar.textContent = pilih.length ? pilih.join(', ') : '-';
    total.textContent = rp(harga * pilih.length);
    tombol.disabled = pilih.length === 0;
  }
  Array.prototype.forEach.call(kursi, function(k){
    k.addEventListener('change', function(){
      if (dipilih().length > maks) {
        k.checked = false;
        catatan.textContent = 'Maksimal ' + maks + ' kursi per pemesanan.';
      } else { catatan.textContent = ''; }
      perbarui();
    });
  });
  perbarui();
})();
</script>
{% endblock %}"""

PEMESANAN = r"""{% extends 'base.html' %}
{% from 'makro.html' import tiket_stub %}
{% block judul %}Pemesanan {{ pm.id_pemesanan }} | Cahaya Sinema{% endblock %}
{% block isi %}
<h1 class="judul-hal">Detail Pemesanan</h1>
<p class="sub">Kode pemesanan {{ pm.id_pemesanan }} &middot; Total pembayaran {{ pm.hitung_total()|rupiah }}. Harap tunjukkan kode tiket kepada petugas saat memasuki studio.</p>
<div class="tumpuk">
  {% for t in pm.daftar_tiket %}{{ tiket_stub(t) }}{% endfor %}
</div>
<p style="margin-top:24px;display:flex;gap:12px;flex-wrap:wrap">
  <a class="tombol" href="{{ url_for('riwayat') }}">Lihat Tiket Saya</a>
  <a class="tombol garis" href="{{ url_for('index') }}">Kembali ke Jadwal</a>
</p>
{% endblock %}"""

RIWAYAT = r"""{% extends 'base.html' %}
{% from 'makro.html' import tiket_stub %}
{% block judul %}Tiket Saya | Cahaya Sinema{% endblock %}
{% block isi %}
<h1 class="judul-hal">Tiket Saya</h1>
<p class="sub">Pembatalan tiket dapat dilakukan paling lambat 1 jam sebelum film dimulai.</p>
{% for pm in daftar %}
  <div class="pesanan">
    <div class="pesanan-kepala">
      <h3>{{ pm.id_pemesanan }}</h3>
      <span>Status: {{ 'Aktif' if pm.status == 'aktif' else 'Dibatalkan' }} &middot; Total {{ pm.hitung_total()|rupiah }}</span>
    </div>
    <div class="tumpuk">
      {% for t in pm.daftar_tiket %}{{ tiket_stub(t, bisa_batal=True) }}{% endfor %}
    </div>
  </div>
{% else %}
  <div class="kosong"><p>Anda belum memiliki riwayat pemesanan.</p>
    <a class="tombol" href="{{ url_for('index') }}">Lihat Jadwal Tayang</a></div>
{% endfor %}
{% endblock %}"""

ADMIN = r"""{% extends 'base.html' %}
{% block judul %}Kelola Film &amp; Jadwal | Cahaya Sinema{% endblock %}
{% block isi %}
<h1 class="judul-hal">Kelola Film &amp; Jadwal</h1>
<p class="sub">Jadwal yang bentrok dengan jadwal lain pada studio yang sama akan ditolak secara otomatis.</p>
<div class="dua">
  <form class="kartu" method="post" action="{{ url_for('admin_film') }}">
    <h2>Tambah Film</h2>
    <p class="sub">Film yang ditambahkan dapat langsung digunakan untuk membuat jadwal.</p>
    <label class="f">Judul Film <input type="text" name="judul" required></label>
    <div class="baris-form">
      <label class="f">Genre <input type="text" name="genre" required></label>
      <label class="f">Durasi (menit) <input type="number" name="durasi" min="1" required></label>
    </div>
    <label class="f">Rating Usia
      <select name="rating">
        <option value="0">SU (Semua Umur)</option><option value="13">13+</option>
        <option value="17">17+</option><option value="21">21+</option>
      </select></label>
    <button class="tombol penuh">Simpan Film</button>
  </form>

  <form class="kartu" method="post" action="{{ url_for('admin_jadwal') }}">
    <h2>Tambah Jadwal</h2>
    <p class="sub">Harga tiket ditentukan otomatis berdasarkan tipe studio dan hari penayangan.</p>
    <label class="f">Film
      <select name="film" required>
        {% for f in bioskop_film %}<option value="{{ loop.index0 }}">{{ f.judul }} ({{ f.durasi }} menit)</option>{% endfor %}
      </select></label>
    <label class="f">Studio
      <select name="studio" required>
        {% for s in bioskop_studio %}<option value="{{ loop.index0 }}">{{ s.nama }} - {{ s.tipe }} ({{ s.total_kursi() }} kursi)</option>{% endfor %}
      </select></label>
    <label class="f">Waktu Mulai <input type="datetime-local" name="waktu" required></label>
    <button class="tombol penuh">Simpan Jadwal</button>
  </form>
</div>

<h2 class="judul-bagian">Daftar Harga Tiket</h2>
<div class="kartu tabel gulung">
  <table>
    <thead><tr><th>Tipe Studio</th><th class="angka">Senin - Jumat</th><th class="angka">Sabtu - Minggu</th></tr></thead>
    <tbody>
      {% for tipe, h in harga_tiket.items() %}
        <tr><td>{{ tipe }}</td><td class="angka">{{ h['biasa']|rupiah }}</td><td class="angka">{{ h['weekend']|rupiah }}</td></tr>
      {% endfor %}
    </tbody>
  </table>
</div>

<h2 class="judul-bagian">Daftar Jadwal</h2>
<div class="kartu tabel gulung">
  <table>
    <thead><tr><th>Kode</th><th>Film</th><th>Studio</th><th>Waktu Tayang</th><th class="angka">Harga</th><th class="angka">Kursi Tersedia</th><th>Status</th></tr></thead>
    <tbody>
      {% for j in semua %}
        <tr>
          <td>{{ j.kode }}</td>
          <td>{{ j.film.judul }}</td>
          <td>{{ j.studio.nama }} ({{ j.studio.tipe }})</td>
          <td>{{ j.waktu_mulai|tgl_pendek }}, {{ j.waktu_mulai|jam }} - {{ j.waktu_selesai()|jam }}</td>
          <td class="angka">{{ j.harga_tiket()|rupiah }}<br><small>{{ 'Akhir pekan' if j.akhir_pekan() else 'Hari biasa' }}</small></td>
          <td class="angka">{{ j.kursi_tersedia()|length }} / {{ j.studio.total_kursi() }}</td>
          <td>{{ 'Akan tayang' if j.waktu_mulai > sekarang else 'Sudah tayang' }}</td>
        </tr>
      {% else %}
        <tr><td colspan="7">Belum ada jadwal.</td></tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% endblock %}"""

# daftar film & studio untuk halaman admin
@app.context_processor
def sisipkan_admin():
    return {"bioskop_film": bioskop.daftar_film, "bioskop_studio": bioskop.daftar_studio}


app.jinja_loader = DictLoader({
    "base.html": BASE.replace("__CSS__", CSS),
    "makro.html": MAKRO,
    "beranda.html": BERANDA,
    "masuk.html": MASUK,
    "kursi.html": KURSI,
    "pemesanan.html": PEMESANAN,
    "riwayat.html": RIWAYAT,
    "admin.html": ADMIN,
})


if __name__ == "__main__":
    app.run(debug=True)
