"""Tampilan web (Flask) untuk Sistem Pemesanan Tiket Bioskop.
Buka         : http://127.0.0.1:5000
Peran:
  - Pelanggan : daftar / masuk dengan ID, lalu memesan dan membatalkan tiket.
  - Admin     : masuk dengan kata sandi, lalu mengelola film dan jadwal.
Kata sandi admin bawaan: admin123 (ganti lewat variabel lingkungan ADMIN_PASSWORD).
"""

import hmac
import os
from datetime import datetime
from functools import wraps

from flask import (Flask, flash, redirect, render_template, request,
                   session, url_for)
from jinja2 import DictLoader

from main import Bioskop, isi_data_awal
from tiket import TiketPremier, TiketWeekend, rupiah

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
            "sekarang": datetime.now()}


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
        flash("Akun admin tidak bisa memesan tiket. Keluar, lalu masuk sebagai pelanggan.", "error")
        return redirect(url_for("index"))
    flash("Masuk atau daftar sebagai pelanggan dulu untuk memesan tiket.", "error")
    return redirect(url_for("masuk", peran="pelanggan", lanjut=request.path))


def hanya_admin(fungsi):
    """Dekorator: halaman hanya untuk admin yang sudah masuk."""
    @wraps(fungsi)
    def bungkus(*args, **kwargs):
        if not session.get("admin"):
            flash("Halaman ini khusus admin. Masuk sebagai admin untuk melanjutkan.", "error")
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
                flash(f"Selamat datang, {p.nama}. ID Anda {p.id_pelanggan}. "
                      f"Simpan ID ini untuk masuk kembali.", "ok")
                return redirect(tujuan_aman(lanjut))
            if aksi == "masuk":
                id_p = request.form.get("id_pelanggan", "").strip().upper()
                p = bioskop.daftar_pelanggan.get(id_p)
                if p is None:
                    raise ValueError(f"ID {id_p or '(kosong)'} tidak ditemukan. "
                                     f"Periksa lagi atau daftar sebagai pelanggan baru.")
                session.pop("admin", None)
                session["id_pelanggan"] = p.id_pelanggan
                flash(f"Halo lagi, {p.nama}.", "ok")
                return redirect(tujuan_aman(lanjut))
            if aksi == "admin":
                sandi = request.form.get("sandi", "")
                if not hmac.compare_digest(sandi.encode(), ADMIN_PASSWORD.encode()):
                    raise ValueError("Kata sandi admin salah.")
                session.pop("id_pelanggan", None)
                session["admin"] = True
                flash("Anda masuk sebagai admin.", "ok")
                tujuan = lanjut if lanjut.startswith("/admin") else url_for("admin")
                return redirect(tujuan)
        except (ValueError, TypeError) as e:
            flash(str(e), "error")
    return render_template("masuk.html", lanjut=lanjut, peran=peran)


@app.route("/keluar", methods=["POST"])
def keluar():
    session.pop("id_pelanggan", None)
    session.pop("admin", None)
    flash("Anda sudah keluar.", "ok")
    return redirect(url_for("index"))


# ---------------------------------------------------------------- pemesanan
@app.route("/jadwal/<kode>")
def pilih_kursi(kode):
    p = pelanggan_aktif()
    if p is None:
        return wajib_masuk()
    j = bioskop.cari_jadwal(kode)
    if j is None or j not in bioskop.jadwal_mendatang():
        flash("Jadwal tidak ditemukan atau film sudah mulai.", "error")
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
    dasar = j.harga_dasar
    harga = {
        "reguler": dasar,
        "premier": dasar + TiketPremier.BIAYA_DEFAULT,
        "weekend": (dasar * (100 + TiketWeekend.PERSEN_DEFAULT) + 50) // 100,
    }
    jenis_info = [
        ("reguler", "Reguler", "Harga dasar"),
        ("premier", "Premier", f"Harga dasar + {rupiah(TiketPremier.BIAYA_DEFAULT)}"),
        ("weekend", "Weekend",
         f"Harga dasar + {TiketWeekend.PERSEN_DEFAULT}%, khusus Sabtu dan Minggu"),
    ]
    return render_template(
        "kursi.html", j=j, baris=baris, harga=harga, jenis_info=jenis_info,
        weekend_ok=j.waktu_mulai.weekday() >= 5, maks=6)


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
        pm = p.pesan_tiket(j, request.form.getlist("kursi"),
                           request.form.get("jenis", "reguler"))
    except (ValueError, TypeError) as e:
        flash(str(e), "error")
        return redirect(url_for("pilih_kursi", kode=kode))
    flash(f"Pemesanan {pm.id_pemesanan} berhasil. Tunjukkan tiket di bawah saat masuk studio.", "ok")
    return redirect(url_for("detail_pemesanan", id_pemesanan=pm.id_pemesanan))


@app.route("/pemesanan/<id_pemesanan>")
def detail_pemesanan(id_pemesanan):
    p = pelanggan_aktif()
    if p is None:
        return wajib_masuk()
    pm = next((x for x in p.riwayat if x.id_pemesanan == id_pemesanan), None)
    if pm is None:
        flash("Pemesanan tidak ditemukan di akun Anda.", "error")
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
        flash(f"Tiket {t.id_tiket} dibatalkan. Kursi {t.kursi.kode} tersedia kembali.", "ok")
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
        flash(f"Film ditambahkan: {f.judul}.", "ok")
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
            raise ValueError("Isi tanggal dan jam mulai dengan lengkap.")
        harga = ke_int(request.form.get("harga", ""), "Harga dasar")
        j = bioskop.tambah_jadwal(film, studio, waktu, harga)
        flash(f"Jadwal {j.kode} ditambahkan untuk {film.judul}.", "ok")
    except IndexError:
        flash("Film atau studio tidak valid.", "error")
    except (ValueError, TypeError) as e:
        flash(str(e), "error")
    return redirect(url_for("admin"))


# ================================================================ TAMPILAN
CSS = r"""
:root{
  --beludru:#1c0b11; --tirai:#3b1321; --tirai-2:#4c1a2c; --emas:#f0b44c;
  --emas-redup:#a97a2c; --kertas:#f2e7d2; --tinta:#2d1b14; --teks:#f4eadf;
  --redup:#c4a5ac; --garis:#ffffff22; --bahaya:#ff9a8a;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--beludru);color:var(--teks);
  font-family:"DM Sans",system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.55}
a{color:var(--emas)}
:focus-visible{outline:2px solid var(--emas);outline-offset:2px}
h1,h2,h3{line-height:1.2;margin:0}
.bungkus{padding:0 5vw}

/* navigasi */
.nav{display:flex;align-items:center;gap:28px;padding:16px 5vw;border-bottom:1px solid var(--garis);flex-wrap:wrap}
.merek{font-family:"Limelight",Georgia,serif;font-size:1.6rem;color:var(--emas);text-decoration:none;margin-right:auto}
.nav a.tautan{color:var(--teks);text-decoration:none;padding:4px 0;border-bottom:2px solid transparent}
.nav a.tautan:hover{border-color:var(--emas)}
.akun{display:flex;align-items:center;gap:12px;font-size:.95rem}
.akun small{color:var(--redup)}

/* tombol */
.tombol{display:inline-block;background:var(--emas);color:var(--tinta);border:2px solid var(--emas);
  padding:10px 18px;border-radius:8px;font:inherit;font-weight:700;text-decoration:none;cursor:pointer}
.tombol:hover{background:#ffc75f;border-color:#ffc75f}
.tombol:disabled,.tombol.mati{opacity:.45;cursor:not-allowed;pointer-events:none}
.tombol.garis{background:transparent;color:var(--emas)}
.tombol.garis:hover{background:#f0b44c1f}
.tombol.bahaya{background:transparent;color:var(--bahaya);border-color:var(--bahaya)}
.tombol.bahaya:hover{background:#ff9a8a1f}
.tombol.kecil{padding:6px 12px;font-size:.88rem}
.tombol.penuh{width:100%;text-align:center;padding:13px}

/* pesan */
.pesan{margin:16px 5vw 0;padding:12px 16px;border-radius:8px;border-left:4px solid}
.pesan.ok{background:#f0b44c1f;border-color:var(--emas)}
.pesan.error{background:#ff9a8a1f;border-color:var(--bahaya)}

/* hero */
.tirai{padding:56px 5vw 72px;
  background:
    linear-gradient(180deg,transparent 55%,var(--beludru)),
    repeating-linear-gradient(90deg,var(--tirai) 0 40px,var(--tirai-2) 40px 80px)}
.papan{position:relative;max-width:900px;margin:0 auto;text-align:center;background:#12060b;
  border:10px dotted var(--emas);border-radius:14px;padding:38px 28px 40px;
  box-shadow:0 0 0 4px #12060b,0 0 60px #f0b44c40}
.papan .kecil{color:var(--redup);margin:0 0 10px}
.papan h1{font-family:"Limelight",Georgia,serif;font-weight:400;font-size:clamp(2rem,6vw,4.1rem);
  color:var(--emas);text-shadow:0 0 22px #f0b44c66}
.papan .info{margin:14px 0 0;font-size:1.05rem}
.papan .tombol{margin-top:26px}
.papan .film+.film{margin-top:30px;padding-top:30px;border-top:1px dashed var(--garis)}
@media (prefers-reduced-motion:no-preference){
  .papan{animation:nyala 2.6s steps(1) infinite}
  @keyframes nyala{0%{border-color:var(--emas)}50%{border-color:#c98f33}}
}

/* bagian */
.bagian{padding:48px 5vw 20px}
.bagian>h2.judul{font-size:1.7rem;margin-bottom:6px}
.sub{color:var(--redup);margin:0 0 26px}
.hari{margin:34px 0 14px;display:flex;align-items:baseline;gap:14px;flex-wrap:wrap}
.hari h3{font-size:1.15rem}
.hari span{color:var(--emas);font-size:.9rem}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,430px),1fr));gap:18px}

/* tiket (stub) */
.stub{display:grid;grid-template-columns:104px 1fr auto;background:var(--kertas);color:var(--tinta);
  border-radius:10px;
  -webkit-mask:radial-gradient(circle 11px at 0 50%,#0000 97%,#000) left/51% 100% no-repeat,
               radial-gradient(circle 11px at 100% 50%,#0000 97%,#000) right/51% 100% no-repeat;
          mask:radial-gradient(circle 11px at 0 50%,#0000 97%,#000) left/51% 100% no-repeat,
               radial-gradient(circle 11px at 100% 50%,#0000 97%,#000) right/51% 100% no-repeat}
.stub-jam{display:flex;flex-direction:column;justify-content:center;align-items:center;padding:16px 8px 16px 18px;
  border-right:2px dashed #2d1b1440;text-align:center}
.stub-jam strong{font-size:1.55rem;line-height:1}
.stub-jam span{font-size:.78rem;color:#6b4a3c;margin-top:6px}
.stub-isi{padding:16px 18px;min-width:0}
.stub-isi h3{font-size:1.05rem;margin-bottom:4px}
.stub-isi p{margin:2px 0;font-size:.92rem}
.stub-isi .kecil{font-size:.8rem;color:#6b4a3c}
.stub-aksi{display:flex;flex-direction:column;justify-content:center;align-items:flex-end;gap:10px;
  padding:16px 22px 16px 14px;border-left:2px dashed #2d1b1440}
.stub .harga{font-weight:700;font-size:1.05rem;white-space:nowrap}
.stub .tombol{background:var(--tinta);color:var(--kertas);border-color:var(--tinta)}
.stub .tombol:hover{background:#4a2c20;border-color:#4a2c20}
.stub .tombol.bahaya{background:transparent;color:#a3281a;border-color:#a3281a}
.stub .tombol.bahaya:hover{background:#a3281a14}
.stub.batal{filter:grayscale(.85);opacity:.7}
.status{font-size:.82rem;font-weight:700;padding:3px 10px;border-radius:99px}
.status.ok{background:#2f7d4f22;color:#1f6a3e}
.status.batal{background:#a3281a22;color:#a3281a}
.sisa{font-size:.85rem;color:#6b4a3c}
.sisa.menipis{color:#a3281a;font-weight:700}
@media (max-width:560px){
  .stub{grid-template-columns:78px 1fr}
  .stub-aksi{grid-column:1 / -1;flex-direction:row;justify-content:space-between;align-items:center;
    border-left:0;border-top:2px dashed #2d1b1440;padding:12px 18px}
}

/* pilih peran */
.pilih-peran{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:22px}
a.peran{display:block;text-decoration:none;color:var(--teks);background:var(--tirai);
  border:1.5px solid var(--garis);border-radius:14px;padding:30px}
a.peran:hover{border-color:var(--emas);background:var(--tirai-2)}
a.peran h2{font-family:"Limelight",Georgia,serif;font-weight:400;font-size:1.5rem;color:var(--emas);margin-bottom:8px}
a.peran p{margin:0;color:var(--redup)}
.ganti{margin:20px 0 0;font-size:.93rem}
.lencana{background:var(--emas);color:var(--tinta);font-weight:700;font-size:.8rem;padding:2px 10px;border-radius:99px}

/* kosong */
.kosong{border:1px dashed var(--garis);border-radius:12px;padding:34px;text-align:center;color:var(--redup)}
.kosong p{margin:0 0 14px}

/* kartu & formulir */
.kartu{background:var(--tirai);border:1px solid var(--garis);border-radius:14px;padding:24px}
.kartu h2{font-size:1.25rem;margin-bottom:6px}
.kartu .sub{margin-bottom:18px;font-size:.95rem}
label.f{display:block;margin:0 0 14px;font-weight:500;font-size:.93rem}
label.f small{display:block;color:var(--redup);font-weight:400;margin-top:3px}
input[type=text],input[type=number],input[type=tel],input[type=datetime-local],select{
  display:block;width:100%;margin-top:6px;padding:11px 12px;border-radius:8px;
  border:1px solid var(--garis);background:#00000040;color:var(--teks);font:inherit}
input::placeholder{color:#c4a5ac88}
select option{color:#222}
.dua{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr));gap:22px;align-items:start}
.baris-form{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media (max-width:520px){.baris-form{grid-template-columns:1fr}}

/* pilih kursi */
.pilih{display:grid;grid-template-columns:minmax(0,1fr) 350px;gap:32px;padding:34px 5vw 60px;align-items:start}
@media (max-width:920px){.pilih{grid-template-columns:1fr}}
.kepala-film h1{font-size:1.8rem}
.kepala-film p{margin:6px 0 24px;color:var(--redup)}
.peta{overflow-x:auto;padding:6px 0 10px}
.peta-isi{width:max-content;margin:0 auto;padding:0 12px}
.layar{height:44px;margin:0 auto 6px;width:80%;border-top:6px solid var(--emas);
  border-radius:50% 50% 0 0 / 100% 100% 0 0;background:linear-gradient(#f0b44c40,transparent)}
.label-layar{text-align:center;color:var(--redup);font-size:.85rem;margin-bottom:26px}
.baris{display:flex;gap:8px;justify-content:center;align-items:center;margin-bottom:8px}
.huruf{width:24px;text-align:center;font-weight:700;color:var(--redup)}
.kursi{position:relative;display:block}
.kursi.sela{margin-right:22px}
.kursi input{position:absolute;inset:0;width:100%;height:100%;margin:0;opacity:0;cursor:pointer}
.kursi span{display:grid;place-items:center;width:40px;height:38px;font-size:.74rem;font-weight:700;
  border:1.5px solid #f2e7d2aa;border-radius:12px 12px 5px 5px;color:var(--kertas);background:#f2e7d210}
.kursi:hover span{background:#f2e7d230}
.kursi input:checked+span{background:var(--emas);border-color:var(--emas);color:var(--tinta)}
.kursi input:focus-visible+span{outline:2px solid #fff;outline-offset:2px}
.kursi.terisi span{background:repeating-linear-gradient(135deg,#ffffff10 0 5px,transparent 5px 10px);
  border-color:#ffffff22;color:#ffffff44}
.kursi.terisi input{cursor:not-allowed}
.legenda{display:flex;gap:22px;justify-content:center;flex-wrap:wrap;margin-top:22px;font-size:.88rem;color:var(--redup)}
.legenda i{display:inline-block;width:18px;height:16px;border-radius:6px 6px 3px 3px;vertical-align:-3px;margin-right:7px;border:1.5px solid #f2e7d2aa}
.legenda i.p{background:var(--emas);border-color:var(--emas)}
.legenda i.t{background:repeating-linear-gradient(135deg,#ffffff18 0 4px,transparent 4px 8px);border-color:#ffffff22}
.panel{position:sticky;top:18px;background:var(--tirai);border:1px solid var(--garis);border-radius:14px;padding:22px}
@media (max-width:920px){.panel{position:static}}
.panel h2{font-size:1.2rem;margin-bottom:14px}
.opsi{display:block;position:relative;margin-bottom:10px}
.opsi input{position:absolute;opacity:0}
.opsi div{border:1.5px solid var(--garis);border-radius:10px;padding:10px 14px;cursor:pointer}
.opsi b{display:flex;justify-content:space-between;gap:10px}
.opsi small{color:var(--redup)}
.opsi input:checked+div{border-color:var(--emas);background:#f0b44c1a}
.opsi input:focus-visible+div{outline:2px solid var(--emas);outline-offset:2px}
.opsi input:disabled+div{opacity:.4;cursor:not-allowed}
.ringkas{border-top:1px dashed var(--garis);margin-top:16px;padding-top:14px}
.ringkas .baris-r{display:flex;justify-content:space-between;gap:12px;margin-bottom:8px}
.ringkas .baris-r span:first-child{color:var(--redup)}
.ringkas .total{font-size:1.5rem;font-weight:700;color:var(--emas)}
#catatan{color:var(--bahaya);font-size:.88rem;min-height:1.3em;margin:6px 0 10px}

/* tabel */
.gulung{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:.93rem}
th{text-align:left;color:var(--redup);font-weight:500;padding:8px 12px;border-bottom:1px solid var(--garis);white-space:nowrap}
td{padding:11px 12px;border-bottom:1px solid #ffffff12;vertical-align:top}
td.angka,th.angka{text-align:right}

.pesanan{margin-bottom:34px}
.pesanan-kepala{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap;margin-bottom:12px}
.pesanan-kepala h3{font-size:1.1rem}
.pesanan-kepala span{color:var(--redup);font-size:.93rem}
.tumpuk{display:grid;gap:14px}

footer{padding:34px 5vw 44px;color:var(--redup);font-size:.88rem;border-top:1px solid var(--garis);margin-top:50px}
@media print{.nav,footer,.pesan,.tombol{display:none!important}body{background:#fff}.stub{break-inside:avoid}}
"""

BASE = r"""<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{% block judul %}Bioskop Kita{% endblock %}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Limelight&display=swap" rel="stylesheet">
<style>__CSS__</style>
</head>
<body>
<header class="nav">
  <a class="merek" href="{{ url_for('index') }}">Bioskop Kita</a>
  <a class="tautan" href="{{ url_for('index') }}">Jadwal</a>
  {% if admin %}
    <a class="tautan" href="{{ url_for('admin') }}">Kelola film dan jadwal</a>
  {% elif pelanggan %}
    <a class="tautan" href="{{ url_for('riwayat') }}">Tiket saya</a>
  {% endif %}
  <div class="akun">
    {% if admin %}
      <span class="lencana">Admin</span>
      <form method="post" action="{{ url_for('keluar') }}"><button class="tombol garis kecil">Keluar</button></form>
    {% elif pelanggan %}
      <span>{{ pelanggan.nama }} <small>{{ pelanggan.id_pelanggan }}</small></span>
      <form method="post" action="{{ url_for('keluar') }}"><button class="tombol garis kecil">Keluar</button></form>
    {% else %}
      <a class="tombol kecil" href="{{ url_for('masuk') }}">Masuk</a>
    {% endif %}
  </div>
</header>
{% with pesan_semua = get_flashed_messages(with_categories=true) %}
  {% for kategori, isi in pesan_semua %}
    <div class="pesan {{ kategori }}" role="status">{{ isi }}</div>
  {% endfor %}
{% endwith %}
{% block isi %}{% endblock %}
<footer>Data disimpan di memori. Jika server dimatikan, semua pemesanan dan pelanggan akan hilang.</footer>
</body>
</html>"""

MAKRO = r"""
{% macro tiket_stub(t, bisa_batal=False) %}
<article class="stub {{ 'batal' if not t.aktif() }}">
  <div class="stub-jam"><strong>{{ t.kursi.kode }}</strong><span>kursi</span></div>
  <div class="stub-isi">
    <h3>{{ t.jadwal.film.judul }}</h3>
    <p>{{ t.jadwal.studio.nama }}, {{ t.jadwal.studio.tipe }}</p>
    <p>{{ t.jadwal.waktu_mulai|tgl_pendek }}, {{ t.jadwal.waktu_mulai|jam }} sampai {{ t.jadwal.waktu_selesai()|jam }}</p>
    <p class="kecil">{{ t.id_tiket }}, tiket {{ t.JENIS|lower }}</p>
  </div>
  <div class="stub-aksi">
    <span class="harga">{{ t.hitung_harga()|rupiah }}</span>
    {% if not t.aktif() %}
      <span class="status batal">Dibatalkan</span>
    {% elif bisa_batal %}
      <form method="post" action="{{ url_for('batal', id_tiket=t.id_tiket) }}"
            onsubmit="return confirm('Batalkan tiket {{ t.id_tiket }}?')">
        <button class="tombol bahaya kecil">Batalkan</button>
      </form>
    {% else %}
      <span class="status ok">Aktif</span>
    {% endif %}
  </div>
</article>
{% endmacro %}
"""

BERANDA = r"""{% extends 'base.html' %}
{% block judul %}Jadwal tayang | Bioskop Kita{% endblock %}
{% block isi %}
<section class="tirai">
  <div class="papan">
    {% if film_tayang %}
      <p class="kecil">Sedang tayang</p>
      {% for f in film_tayang %}
        <div class="film">
          <h1>{{ f.judul }}</h1>
          <p class="info">{{ f.genre }}, {{ f.durasi|durasi_fmt }}, rating usia {{ f.rating_usia|rating_fmt }}</p>
        </div>
      {% endfor %}
      <a class="tombol" href="#jadwal">Lihat jadwal</a>
    {% else %}
      <h1>Belum ada film tayang</h1>
      <p class="info">Film dan jadwal ditambahkan oleh admin.</p>
      {% if admin %}<a class="tombol" href="{{ url_for('admin') }}">Tambah film dan jadwal</a>{% endif %}
    {% endif %}
  </div>
</section>

<section class="bagian" id="jadwal">
  <h2 class="judul">Jadwal tayang</h2>
  <p class="sub">{% if admin %}Anda melihat jadwal sebagai admin. Pemesanan hanya bisa dilakukan akun pelanggan.{% else %}Pilih jam tayang, lalu pilih kursi Anda di denah studio.{% endif %}</p>
  {% for tgl, daftar in per_hari %}
    <div class="hari">
      <h3>{{ tgl|tgl_panjang }}</h3>
      {% if tgl.weekday() >= 5 %}<span>Akhir pekan, tiket Weekend tersedia</span>{% endif %}
    </div>
    <div class="grid">
      {% for j in daftar %}
        {% set sisa = j.kursi_tersedia()|length %}
        <article class="stub">
          <div class="stub-jam"><strong>{{ j.waktu_mulai|jam }}</strong><span>selesai {{ j.waktu_selesai()|jam }}</span></div>
          <div class="stub-isi">
            <h3>{{ j.film.judul }}</h3>
            <p>{{ j.studio.nama }}, {{ j.studio.tipe }}</p>
            <p class="sisa {{ 'menipis' if sisa <= 5 }}">
              {% if sisa == 0 %}Kursi penuh{% else %}{{ sisa }} dari {{ j.studio.total_kursi() }} kursi tersisa{% endif %}
            </p>
          </div>
          <div class="stub-aksi">
            <span class="harga">{{ j.harga_dasar|rupiah }}</span>
            {% if not admin %}<a class="tombol kecil {{ 'mati' if sisa == 0 }}" href="{{ url_for('pilih_kursi', kode=j.kode) }}">Pilih kursi</a>{% endif %}
          </div>
        </article>
      {% endfor %}
    </div>
  {% else %}
    <div class="kosong"><p>Belum ada jadwal yang akan tayang.</p>
      {% if admin %}<a class="tombol" href="{{ url_for('admin') }}">Tambah jadwal</a>{% endif %}</div>
  {% endfor %}
</section>
{% endblock %}"""

MASUK = r"""{% extends 'base.html' %}
{% block judul %}Masuk | Bioskop Kita{% endblock %}
{% block isi %}
<section class="bagian">
{% if peran == 'pelanggan' %}
  <h2 class="judul">Masuk sebagai pelanggan</h2>
  <p class="sub">Belum punya akun? Daftar dalam satu menit. Sudah pernah daftar? Masukkan ID pelanggan Anda.</p>
  <div class="dua">
    <form class="kartu" method="post">
      <input type="hidden" name="aksi" value="daftar">
      <h2>Daftar pelanggan baru</h2>
      <p class="sub">Usia dipakai untuk memeriksa rating film.</p>
      <label class="f">Nama
        <input type="text" name="nama" placeholder="Nama lengkap" required></label>
      <label class="f">Nomor telepon
        <input type="tel" name="telepon" placeholder="081234567890" inputmode="numeric" required>
        <small>8 sampai 15 digit angka.</small></label>
      <label class="f">Usia
        <input type="number" name="usia" min="1" max="120" placeholder="20" required></label>
      <button class="tombol penuh">Daftar dan lanjut</button>
    </form>
    <form class="kartu" method="post">
      <input type="hidden" name="aksi" value="masuk">
      <h2>Masuk dengan ID</h2>
      <p class="sub">ID Anda tampil saat mendaftar, contoh P001.</p>
      <label class="f">ID pelanggan
        <input type="text" name="id_pelanggan" placeholder="P001" required></label>
      <button class="tombol garis penuh">Masuk</button>
    </form>
  </div>
  <p class="ganti"><a href="{{ url_for('masuk', lanjut=lanjut or None) }}">Ganti peran</a></p>
{% elif peran == 'admin' %}
  <h2 class="judul">Masuk sebagai admin</h2>
  <p class="sub">Admin mengelola film dan jadwal tayang. Masukkan kata sandi admin.</p>
  <div class="dua">
    <form class="kartu" method="post">
      <input type="hidden" name="aksi" value="admin">
      <h2>Kata sandi admin</h2>
      <p class="sub">Hanya petugas bioskop yang memiliki kata sandi ini.</p>
      <label class="f">Kata sandi
        <input type="password" name="sandi" autocomplete="current-password" required
               style="display:block;width:100%;margin-top:6px;padding:11px 12px;border-radius:8px;border:1px solid var(--garis);background:#00000040;color:var(--teks);font:inherit"></label>
      <button class="tombol penuh">Masuk sebagai admin</button>
    </form>
  </div>
  <p class="ganti"><a href="{{ url_for('masuk', lanjut=lanjut or None) }}">Ganti peran</a></p>
{% else %}
  <h2 class="judul">Masuk sebagai siapa?</h2>
  <p class="sub">Pilih peran Anda. Pelanggan memesan tiket, admin mengelola film dan jadwal.</p>
  <div class="pilih-peran">
    <a class="peran" href="{{ url_for('masuk', peran='pelanggan', lanjut=lanjut or None) }}">
      <h2>Pelanggan</h2>
      <p>Pesan tiket, pilih kursi, lihat dan batalkan tiket Anda.</p>
    </a>
    <a class="peran" href="{{ url_for('masuk', peran='admin', lanjut=lanjut or None) }}">
      <h2>Admin</h2>
      <p>Tambah film dan jadwal tayang. Perlu kata sandi.</p>
    </a>
  </div>
{% endif %}
</section>
{% endblock %}"""

KURSI = r"""{% extends 'base.html' %}
{% block judul %}Pilih kursi | {{ j.film.judul }}{% endblock %}
{% block isi %}
<form id="form-pesan" method="post" action="{{ url_for('pesan', kode=j.kode) }}" class="pilih">
  <div>
    <div class="kepala-film">
      <h1>{{ j.film.judul }}</h1>
      <p>{{ j.studio.nama }}, {{ j.studio.tipe }}. {{ j.waktu_mulai|tgl_panjang }}, {{ j.waktu_mulai|jam }} sampai {{ j.waktu_selesai()|jam }}.</p>
    </div>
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
      <span><i></i>Kosong</span><span><i class="p"></i>Pilihan Anda</span><span><i class="t"></i>Sudah terisi</span>
    </div>
  </div>

  <aside class="panel">
    <h2>Pesanan Anda</h2>
    {% for kode, nama, ket in jenis_info %}
      <label class="opsi">
        <input type="radio" name="jenis" value="{{ kode }}" {{ 'checked' if kode == 'reguler' }} {{ 'disabled' if kode == 'weekend' and not weekend_ok }}>
        <div><b><span>{{ nama }}</span><span>{{ harga[kode]|rupiah }}</span></b><small>{{ ket }}</small></div>
      </label>
    {% endfor %}
    {% if not weekend_ok %}<small style="color:var(--redup)">Tiket Weekend tidak tersedia karena jadwal ini hari biasa.</small>{% endif %}
    <div class="ringkas">
      <div class="baris-r"><span>Kursi</span><span id="daftar-dipilih">Belum ada kursi dipilih</span></div>
      <div class="baris-r"><span>Total</span><span class="total" id="total">Rp0</span></div>
    </div>
    <div id="catatan" role="alert"></div>
    <button class="tombol penuh" id="kirim" disabled>Pesan tiket</button>
  </aside>
</form>
<script>
(function(){
  var harga = {{ harga|tojson }}, maks = {{ maks }};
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
    var jenis = form.querySelector('input[name=jenis]:checked').value;
    daftar.textContent = pilih.length ? pilih.join(', ') : 'Belum ada kursi dipilih';
    total.textContent = rp(harga[jenis] * pilih.length);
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
  Array.prototype.forEach.call(form.querySelectorAll('input[name=jenis]'), function(r){
    r.addEventListener('change', perbarui);
  });
  perbarui();
})();
</script>
{% endblock %}"""

PEMESANAN = r"""{% extends 'base.html' %}
{% from 'makro.html' import tiket_stub %}
{% block judul %}Tiket {{ pm.id_pemesanan }} | Bioskop Kita{% endblock %}
{% block isi %}
<section class="bagian">
  <h2 class="judul">Tiket Anda siap</h2>
  <p class="sub">Pemesanan {{ pm.id_pemesanan }}, total {{ pm.hitung_total()|rupiah }}. Tunjukkan kode tiket di pintu studio.</p>
  <div class="tumpuk">
    {% for t in pm.daftar_tiket %}{{ tiket_stub(t) }}{% endfor %}
  </div>
  <p style="margin-top:26px;display:flex;gap:12px;flex-wrap:wrap">
    <a class="tombol" href="{{ url_for('riwayat') }}">Lihat semua tiket saya</a>
    <a class="tombol garis" href="{{ url_for('index') }}">Pesan jadwal lain</a>
  </p>
</section>
{% endblock %}"""

RIWAYAT = r"""{% extends 'base.html' %}
{% from 'makro.html' import tiket_stub %}
{% block judul %}Tiket saya | Bioskop Kita{% endblock %}
{% block isi %}
<section class="bagian">
  <h2 class="judul">Tiket saya</h2>
  <p class="sub">Tiket bisa dibatalkan paling lambat 1 jam sebelum film tayang.</p>
  {% for pm in daftar %}
    <div class="pesanan">
      <div class="pesanan-kepala">
        <h3>{{ pm.id_pemesanan }}</h3>
        <span>{{ 'Aktif' if pm.status == 'aktif' else 'Dibatalkan' }}, total {{ pm.hitung_total()|rupiah }}</span>
      </div>
      <div class="tumpuk">
        {% for t in pm.daftar_tiket %}{{ tiket_stub(t, bisa_batal=True) }}{% endfor %}
      </div>
    </div>
  {% else %}
    <div class="kosong"><p>Anda belum memesan tiket.</p>
      <a class="tombol" href="{{ url_for('index') }}">Lihat jadwal tayang</a></div>
  {% endfor %}
</section>
{% endblock %}"""

ADMIN = r"""{% extends 'base.html' %}
{% block judul %}Admin | Bioskop Kita{% endblock %}
{% block isi %}
<section class="bagian">
  <h2 class="judul">Kelola film dan jadwal</h2>
  <p class="sub">Jadwal baru ditolak otomatis jika bentrok dengan jadwal lain di studio yang sama.</p>
  <div class="dua">
    <form class="kartu" method="post" action="{{ url_for('admin_film') }}">
      <h2>Tambah film</h2>
      <p class="sub">Film baru bisa langsung dipakai untuk membuat jadwal.</p>
      <label class="f">Judul <input type="text" name="judul" required></label>
      <div class="baris-form">
        <label class="f">Genre <input type="text" name="genre" required></label>
        <label class="f">Durasi (menit) <input type="number" name="durasi" min="1" required></label>
      </div>
      <label class="f">Rating usia
        <select name="rating">
          <option value="0">SU (semua umur)</option><option value="13">13+</option>
          <option value="17">17+</option><option value="21">21+</option>
        </select></label>
      <button class="tombol penuh">Simpan film</button>
    </form>

    <form class="kartu" method="post" action="{{ url_for('admin_jadwal') }}">
      <h2>Tambah jadwal</h2>
      <p class="sub">Pilih film, studio, dan waktu mulai.</p>
      <label class="f">Film
        <select name="film" required>
          {% for f in bioskop_film %}<option value="{{ loop.index0 }}">{{ f.judul }} ({{ f.durasi }} menit)</option>{% endfor %}
        </select></label>
      <label class="f">Studio
        <select name="studio" required>
          {% for s in bioskop_studio %}<option value="{{ loop.index0 }}">{{ s.nama }}, {{ s.tipe }} ({{ s.total_kursi() }} kursi)</option>{% endfor %}
        </select></label>
      <div class="baris-form">
        <label class="f">Waktu mulai <input type="datetime-local" name="waktu" required></label>
        <label class="f">Harga dasar (Rp) <input type="number" name="harga" min="0" step="1000" value="50000" required></label>
      </div>
      <button class="tombol penuh">Simpan jadwal</button>
    </form>
  </div>

  <h2 class="judul" style="margin-top:46px;margin-bottom:16px;font-size:1.35rem">Semua jadwal</h2>
  <div class="kartu gulung">
    <table>
      <thead><tr><th>Kode</th><th>Film</th><th>Studio</th><th>Tayang</th><th class="angka">Harga dasar</th><th class="angka">Kursi kosong</th><th>Status</th></tr></thead>
      <tbody>
        {% for j in semua %}
          <tr>
            <td>{{ j.kode }}</td>
            <td>{{ j.film.judul }}</td>
            <td>{{ j.studio.nama }}, {{ j.studio.tipe }}</td>
            <td>{{ j.waktu_mulai|tgl_pendek }}, {{ j.waktu_mulai|jam }} sampai {{ j.waktu_selesai()|jam }}</td>
            <td class="angka">{{ j.harga_dasar|rupiah }}</td>
            <td class="angka">{{ j.kursi_tersedia()|length }} dari {{ j.studio.total_kursi() }}</td>
            <td>{{ 'Akan tayang' if j.waktu_mulai > sekarang else 'Sudah mulai' }}</td>
          </tr>
        {% else %}
          <tr><td colspan="7">Belum ada jadwal.</td></tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
</section>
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
