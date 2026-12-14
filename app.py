import os
import re
import random
import joblib
import pandas as pd
from flask import Flask, render_template, request, jsonify, session

from kamus import NAMA_HEWAN, CATATAN, MATERI

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "kunci-pengembangan-ganti-saat-deploy") # dipakai untuk mengamankan session

# ---------------------------------------------------------------
# 1. Muat model dan data latih (sekali saja saat server dijalankan)
# ---------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
paket = joblib.load(os.path.join(BASE_DIR, "model", "model.pkl"))
model = paket["model"]
FITUR = paket["fitur"]
data_latih = pd.read_csv(os.path.join(BASE_DIR, "data", "zoo.csv"))
IMPORTANCE = dict(zip(FITUR, model.feature_importances_))

# Nama kelas dalam bahasa Indonesia + ciri umum singkat (untuk edukasi)
KELAS = {
    1: ("Mamalia", "bertulang belakang, menyusui anaknya, dan umumnya berambut."),
    2: ("Burung", "berbulu, punya sayap, dan berkembang biak dengan bertelur."),
    3: ("Reptil", "bertulang belakang, kulitnya bersisik, dan umumnya bertelur."),
    4: ("Ikan", "hidup di air, bersirip, dan bernapas dengan insang."),
    5: ("Amfibi", "kulitnya lembap dan hidupnya di dua alam, air dan darat."),
    6: ("Serangga (Bug)", "tidak bertulang belakang, tubuhnya beruas, dan berkaki enam."),
    7: ("Invertebrata (selain serangga)", "tidak bertulang belakang, misalnya kepiting, gurita, atau cacing."),
}

# Nama singkat untuk tombol dan untuk mengenali jawaban kuis / permintaan materi
KELAS_PENDEK = {1: "Mamalia", 2: "Burung", 3: "Reptil", 4: "Ikan", 5: "Amfibi", 6: "Serangga", 7: "Invertebrata"}
KELAS_ALIAS = {
    "mamalia": 1, "mammal": 1,
    "burung": 2, "bird": 2,
    "reptil": 3, "reptile": 3,
    "ikan": 4, "fish": 4,
    "amfibi": 5, "amphibian": 5,
    "serangga": 6, "bug": 6, "insect": 6,
    "invertebrata": 7, "invertebrate": 7,
}
PILIHAN_KELAS = [KELAS_PENDEK[i] for i in range(1, 8)]

# ---------------------------------------------------------------
# 2. Daftar pertanyaan klasifikasi (urutan percakapan)
# ---------------------------------------------------------------
PERTANYAAN = [
    ("backbone", "Apakah hewannya punya tulang belakang?"),
    ("hair", "Apakah tubuhnya berambut atau berbulu halus (seperti kucing atau sapi)? Bulu burung tidak dihitung."),
    ("feathers", "Apakah hewannya punya bulu burung (feathers)?"),
    ("milk", "Apakah hewannya menyusui anaknya?"),
    ("eggs", "Apakah hewannya berkembang biak dengan bertelur?"),
    ("airborne", "Apakah hewannya bisa terbang?"),
    ("aquatic", "Apakah hewannya hidup di air?"),
    ("fins", "Apakah hewannya punya sirip?"),
    ("breathes", "Apakah hewannya bernapas dengan udara (paru-paru), bukan dengan insang?"),
    ("legs", "Berapa jumlah kakinya? Pilih salah satu: 0, 2, 4, 5, 6, atau 8."),
    ("tail", "Apakah hewannya punya ekor?"),
    ("toothed", "Apakah hewannya punya gigi?"),
    ("predator", "Apakah hewannya pemangsa (berburu hewan lain)?"),
    ("venomous", "Apakah hewannya berbisa?"),
    ("domestic", "Apakah hewannya hewan peliharaan atau ternak?"),
    ("catsize", "Apakah ukuran tubuhnya sebesar kucing atau lebih besar?"),
]

# Pastikan 16 fitur di pertanyaan sama dengan fitur yang dipakai saat melatih model
assert sorted(f for f, _ in PERTANYAAN) == sorted(FITUR), "Daftar pertanyaan tidak cocok dengan fitur model"

# Kalimat untuk penjelasan hasil: (kalau jawabannya Ya, kalau Tidak)
DESKRIPSI = {
    "hair": ("berambut atau berbulu halus", "tidak berambut"),
    "feathers": ("berbulu burung", "tidak berbulu burung"),
    "eggs": ("berkembang biak dengan bertelur", "tidak bertelur"),
    "milk": ("menyusui anaknya", "tidak menyusui anaknya"),
    "airborne": ("bisa terbang", "tidak bisa terbang"),
    "aquatic": ("hidup di air", "tidak hidup di air"),
    "predator": ("pemangsa", "bukan pemangsa"),
    "toothed": ("bergigi", "tidak bergigi"),
    "backbone": ("bertulang belakang", "tidak bertulang belakang"),
    "breathes": ("bernapas dengan udara", "tidak bernapas dengan udara"),
    "venomous": ("berbisa", "tidak berbisa"),
    "fins": ("bersirip", "tidak bersirip"),
    "tail": ("berekor", "tidak berekor"),
    "domestic": ("hewan peliharaan atau ternak", "bukan hewan peliharaan atau ternak"),
    "catsize": ("sebesar kucing atau lebih besar", "lebih kecil dari kucing"),
}

PILIHAN_YA_TIDAK = ["Ya", "Tidak"]
PILIHAN_KAKI = ["0", "2", "4", "5", "6", "8"]
KAKI_VALID = (0, 2, 4, 5, 6, 8)
PILIHAN_MENU = ["Mulai klasifikasi", "Cari kelas hewan", "Materi kelas", "Kuis", "Bantuan"]
JUMLAH_SOAL = 5

GAMBAR_KELAS = {
    1: "/static/images/class-1.jpg",
    2: "/static/images/class-2.jpg",
    3: "/static/images/class-3.jpg",
    4: "/static/images/class-4.jpg",
    5: "/static/images/class-5.png",
    6: "/static/images/class-6.jpg",
    7: "/static/images/class-7.jpg",
}

GAMBAR_HEWAN = {
    "dolphin": "/static/images/dolphin.jpg",
    "fruitbat": "/static/images/fruitbat.jpg",
    "penguin": "/static/images/penguin.jpg",
    "platypus": "/static/images/platypus.jpg",
    "pussycat": "/static/images/pussycat.jpg",
    "seahorse": "/static/images/seahorse.jpg",
    "seasnake": "/static/images/seasnake.jpg",
    "tortoise": "/static/images/tortoise.jpg",
}

FITUR_RINGKAS = {
    "backbone": "Tulang belakang",
    "hair": "Berambut",
    "feathers": "Berbulu burung",
    "milk": "Menyusui",
    "eggs": "Bertelur",
    "airborne": "Bisa terbang",
    "aquatic": "Hidup di air",
    "fins": "Bersirip",
    "breathes": "Paru-paru",
    "legs": "Kaki",
    "tail": "Berekor",
    "toothed": "Bergigi",
    "predator": "Pemangsa",
    "venomous": "Berbisa",
    "domestic": "Peliharaan",
    "catsize": "Ukuran >= kucing",
}

HEWAN_POPULER = ["dolphin", "platypus", "penguin", "seahorse", "seasnake", "fruitbat", "pussycat", "tortoise"]

GAMBAR_KELAS = {
    1: "/static/images/class-1.jpg",
    2: "/static/images/class-2.jpg",
    3: "/static/images/class-3.jpg",
    4: "/static/images/class-4.jpg",
    5: "/static/images/class-5.png",
    6: "/static/images/class-6.jpg",
    7: "/static/images/class-7.jpg",
}

GAMBAR_HEWAN = {
    "dolphin": "/static/images/dolphin.jpg",
    "fruitbat": "/static/images/fruitbat.jpg",
    "penguin": "/static/images/penguin.jpg",
    "platypus": "/static/images/platypus.jpg",
    "pussycat": "/static/images/pussycat.jpg",
    "seahorse": "/static/images/seahorse.jpg",
    "seasnake": "/static/images/seasnake.jpg",
    "tortoise": "/static/images/tortoise.jpg",
}

FITUR_RINGKAS = {
    "backbone": "Tulang belakang",
    "hair": "Berambut",
    "feathers": "Berbulu burung",
    "milk": "Menyusui",
    "eggs": "Bertelur",
    "airborne": "Bisa terbang",
    "aquatic": "Hidup di air",
    "fins": "Bersirip",
    "breathes": "Paru-paru",
    "legs": "Kaki",
    "tail": "Berekor",
    "toothed": "Bergigi",
    "predator": "Pemangsa",
    "venomous": "Berbisa",
    "domestic": "Peliharaan",
    "catsize": "Ukuran >= kucing",
}

HEWAN_POPULER = ["dolphin", "platypus", "penguin", "seahorse", "seasnake", "fruitbat", "pussycat", "tortoise"]

KATA_YA = {"ya", "y", "iya", "yes", "betul", "benar", "ada", "bisa", "punya", "yup", "yoi"}
KATA_TIDAK = {"tidak", "t", "no", "n", "bukan", "nggak", "ngga", "gak", "enggak", "tdk", "tidak ada", "tidak punya", "tidak bisa"}

TEKS_BANTUAN = (
    "Aku ZooBot. Yang bisa kulakukan:\n"
    "1. Klasifikasi: aku tanyakan 16 ciri hewan, lalu menebak kelasnya.\n"
    "2. Cari kelas hewan: ketik nama hewan, misalnya \"lumba-lumba\".\n"
    "3. Materi kelas: ketik nama kelas, misalnya \"amfibi\".\n"
    "4. Kuis: tebak kelas dari 5 hewan.\n\n"
    "Perintah:\n"
    "- menu: kembali ke menu utama\n"
    "- kembali: ubah jawaban sebelumnya saat klasifikasi\n"
    "- ulang: mulai klasifikasi dari awal\n"
    "- daftar hewan: lihat hewan yang dikenal ZooBot\n"
    "- bantuan: menampilkan pesan ini"
)


# ---------------------------------------------------------------
# 3. Fungsi bantu umum
# ---------------------------------------------------------------
def bersih(teks):
    """huruf kecil, buang tanda baca, rapikan spasi"""
    teks = re.sub(r"[^a-z0-9 ]", " ", teks.lower())
    return re.sub(r"\s+", " ", teks).strip()


def mengandung(t, kata):
    """True kalau kata/frasa ada di teks sebagai kata utuh (t dan kata sudah dibersihkan)"""
    return (" " + kata + " ") in (" " + t + " ")


def baca_ya_tidak(teks):
    t = bersih(teks)
    if t in KATA_YA:
        return 1
    if t in KATA_TIDAK:
        return 0
    return None


def baca_kaki(teks):
    cocok = re.fullmatch(r"(\d+)( kaki)?", bersih(teks))
    if cocok and int(cocok.group(1)) in KAKI_VALID:
        return int(cocok.group(1))
    return None


def teks_kaki(jumlah):
    return "tidak punya kaki" if jumlah == 0 else "punya " + str(jumlah) + " kaki"


# ---------------------------------------------------------------
# 4. Data hewan: indeks nama, kelas tiap hewan
# ---------------------------------------------------------------
BARIS_HEWAN = data_latih.drop_duplicates("animal_name").set_index("animal_name")
ADA_DI_DATASET = set(BARIS_HEWAN.index)

hilang = [n for n in NAMA_HEWAN if n not in ADA_DI_DATASET]
if hilang:
    print("PERINGATAN: nama ini ada di kamus tapi tidak ada di zoo.csv:", hilang)

# alias (sudah dibersihkan) -> nama di dataset; yang terpanjang dicek lebih dulu
INDEKS_ALIAS = {}
for en, daftar in NAMA_HEWAN.items():
    if en not in ADA_DI_DATASET:
        continue
    INDEKS_ALIAS[bersih(en)] = en
    for alias in daftar:
        INDEKS_ALIAS[bersih(alias)] = en
ALIAS_URUT = sorted(INDEKS_ALIAS, key=len, reverse=True)

KUIS_POOL = [n for n in NAMA_HEWAN if n in ADA_DI_DATASET and n != "girl"]


def nama_tampil(en):
    """nama Indonesia (dan nama dataset kalau berbeda)"""
    indo = NAMA_HEWAN[en][0]
    nama = indo[0].upper() + indo[1:]
    return nama if indo.lower() == en else nama + " (" + en + ")"


def kelas_hewan(en):
    return int(BARIS_HEWAN.loc[en, "class_type"])


def cari_nama_hewan(t):
    for alias in ALIAS_URUT:
        if mengandung(t, alias):
            return INDEKS_ALIAS[alias]
    return None


def cari_nama_kelas(t):
    for alias, kid in KELAS_ALIAS.items():
        if mengandung(t, alias):
            return kid
    return None


def ciri_hewan(en):
    """daftar ciri 'ya' dari baris data hewan tersebut"""
    baris = BARIS_HEWAN.loc[en]
    ciri = [DESKRIPSI[f][0] for f in FITUR if f != "legs" and int(baris[f]) == 1]
    ciri.append(teks_kaki(int(baris["legs"])))
    return ciri


# ---------------------------------------------------------------
# 5. Fitur: menu, cari hewan, materi kelas, daftar hewan
# ---------------------------------------------------------------
def ringkas_jawaban(jawaban):
    """ubah dict jawaban fitur menjadi daftar chip ringkas untuk widget UI"""
    hasil = []
    for f, _ in PERTANYAAN:
        if f not in jawaban:
            continue
        v = jawaban[f]
        if f == "legs":
            hasil.append({"fitur": f, "label": str(v) + " Kaki", "positif": True})
        else:
            hasil.append({
                "fitur": f,
                "label": FITUR_RINGKAS.get(f, f),
                "positif": int(v) == 1,
            })
    return hasil


def bangun_katalog():
    """data ringkas 7 kelas + hewan populer untuk widget interaktif di frontend"""
    kelas_list = []
    for kid in range(1, 8):
        jumlah = int((data_latih["class_type"] == kid).sum())
        hewan_kelas = [
            NAMA_HEWAN[n][0].capitalize()
            for n in NAMA_HEWAN
            if n in ADA_DI_DATASET and kelas_hewan(n) == kid
        ]
        kelas_list.append({
            "id": kid,
            "nama": KELAS[kid][0],
            "pendek": KELAS_PENDEK[kid],
            "jumlah": jumlah,
            "deskripsi": KELAS[kid][1],
            "ciri": MATERI[kid]["ciri"],
            "contoh": MATERI[kid]["contoh"],
            "pengecualian": MATERI[kid]["pengecualian"],
            "gambar": GAMBAR_KELAS[kid],
            "hewan": hewan_kelas,
        })

    populer_list = []
    for en in HEWAN_POPULER:
        if en not in ADA_DI_DATASET:
            continue
        kid = kelas_hewan(en)
        populer_list.append({
            "en": en,
            "nama": NAMA_HEWAN[en][0].capitalize(),
            "tampil": nama_tampil(en),
            "kelas_id": kid,
            "kelas_nama": KELAS_PENDEK[kid],
            "gambar": GAMBAR_HEWAN.get(en, GAMBAR_KELAS[kid]),
            "catatan": CATATAN.get(en, KELAS[kid][1]),
            "ciri": ciri_hewan(en),
        })

    return {
        "kelas": kelas_list,
        "hewan_populer": populer_list,
        "total_hewan": len(ADA_DI_DATASET),
        "total_data": len(data_latih),
    }


def tampil_menu():
    session["tahap"] = "menu"
    return (
        "Kamu mau apa? Pilih salah satu atau ketik langsung (misalnya nama hewan).",
        PILIHAN_MENU,
        {"tahap": "menu", "mode": "menu"},
    )


def jawab_cari_hewan(en):
    kid = kelas_hewan(en)
    nama_kelas = KELAS[kid][0]
    ciri = ciri_hewan(en)
    teks = nama_tampil(en) + " termasuk kelas " + nama_kelas + ".\n\n"
    teks += "Ciri-cirinya: " + ", ".join(ciri) + "."
    if en in CATATAN:
        teks += "\n\nCatatan: " + CATATAN[en]
    if kid in (6, 7):
        teks += "\n\nIngat: kelas ini adalah pengelompokan khusus dari data pelatihan, bukan kelas resmi di taksonomi."
    meta = {
        "tahap": session.get("tahap", "menu"),
        "mode": "cari_hasil",
        "spotlight": {
            "tipe": "hewan",
            "judul": nama_tampil(en),
            "subjudul": "Kelas " + str(kid) + " · " + nama_kelas,
            "kelas_id": kid,
            "kelas_nama": KELAS_PENDEK[kid],
            "gambar": GAMBAR_HEWAN.get(en, GAMBAR_KELAS[kid]),
            "bg_gambar": GAMBAR_KELAS[kid],
            "catatan": CATATAN.get(en, KELAS[kid][1]),
            "ciri": ciri[:6],
        },
    }
    return teks, ["Cari hewan lain", "Materi " + KELAS_PENDEK[kid], "Menu"], meta


def prompt_cari():
    return (
        "Ketik nama hewan yang ingin kamu cek, misalnya: lumba-lumba, kucing, katak, atau kepiting.\n"
        "Aku mengenal 100 hewan. Ketik \"daftar hewan\" untuk melihat semuanya."
    ), ["Lumba-lumba", "Kucing", "Katak", "Daftar hewan", "Menu"], {"tahap": session.get("tahap", "menu"), "mode": "cari"}


def tidak_ketemu():
    return (
        "Aku tidak menemukan hewan atau perintah itu. Aku baru mengenal 100 jenis hewan "
        "(misalnya anjing dan penyu belum ada).\n"
        "Kamu tetap bisa menebak kelasnya lewat klasifikasi ciri-ciri, tapi untuk hewan yang belum "
        "kukenal tebakan model bisa meleset."
    ), PILIHAN_MENU, {"tahap": session.get("tahap", "menu"), "mode": "menu"}


def daftar_hewan():
    baris = ["Hewan yang kukenal (per kelas):"]
    for kid in range(1, 8):
        nama = [NAMA_HEWAN[n][0] for n in NAMA_HEWAN if n in ADA_DI_DATASET and kelas_hewan(n) == kid]
        jumlah = int((data_latih["class_type"] == kid).sum())
        baris.append("")
        baris.append(KELAS_PENDEK[kid] + " (" + str(jumlah) + " data): " + ", ".join(nama))
    baris.append("")
    baris.append("Catatan: katak tercatat dua kali, jadi ada 101 data tetapi 100 jenis hewan.")
    return "\n".join(baris), ["Cari hewan lain", "Menu"], {"tahap": session.get("tahap", "menu"), "mode": "daftar"}


def prompt_materi():
    return "Materi kelas apa yang ingin kamu pelajari?", PILIHAN_KELAS + ["Menu"], {"tahap": session.get("tahap", "menu"), "mode": "materi"}


def jawab_materi(kid):
    nama = KELAS[kid][0]
    m = MATERI[kid]
    jumlah = int((data_latih["class_type"] == kid).sum())
    teks = nama + "\n\nCiri-ciri:\n"
    teks += "\n".join("- " + c for c in m["ciri"])
    teks += "\n\nContoh: " + m["contoh"] + "."
    teks += "\nJumlah hewan yang kukenal di kelas ini: " + str(jumlah) + "."
    teks += "\nPerlu diingat: " + m["pengecualian"]
    meta = {
        "tahap": session.get("tahap", "menu"),
        "mode": "materi_hasil",
        "spotlight": {
            "tipe": "kelas",
            "judul": nama,
            "subjudul": str(jumlah) + " hewan dalam dataset",
            "kelas_id": kid,
            "kelas_nama": KELAS_PENDEK[kid],
            "gambar": GAMBAR_KELAS[kid],
            "bg_gambar": GAMBAR_KELAS[kid],
            "catatan": m["pengecualian"],
            "ciri": m["ciri"],
            "contoh": m["contoh"],
        },
    }
    return teks, ["Cari kelas hewan", "Kuis", "Materi kelas", "Menu"], meta


# ---------------------------------------------------------------
# 6. Fitur: kuis tebak kelas hewan
# ---------------------------------------------------------------
def teks_soal():
    no = session["no"]
    en = session["soal"][no]
    return "Soal " + str(no + 1) + " dari " + str(JUMLAH_SOAL) + "\n" + nama_tampil(en) + " termasuk kelas apa?"


def mulai_kuis():
    session["tahap"] = "kuis"
    session["soal"] = random.sample(KUIS_POOL, JUMLAH_SOAL)
    session["no"] = 0
    session["skor"] = 0
    meta = {
        "tahap": "kuis",
        "mode": "kuis",
        "progress": {"current": 1, "total": JUMLAH_SOAL, "skor": 0},
        "kuis_hewan": nama_tampil(session["soal"][0]),
    }
    return "Kuis tebak kelas hewan! Ada " + str(JUMLAH_SOAL) + " soal.\n\n" + teks_soal(), PILIHAN_KELAS + ["Menu"], meta


def jawab_kuis(pesan):
    t = bersih(pesan)
    kid_jawab = cari_nama_kelas(t)
    if kid_jawab is None:
        meta = {
            "tahap": "kuis",
            "mode": "kuis",
            "progress": {"current": session["no"] + 1, "total": JUMLAH_SOAL, "skor": session["skor"]},
        }
        return "Pilih salah satu kelas ya.\n\n" + teks_soal(), PILIHAN_KELAS + ["Menu"], meta

    en = session["soal"][session["no"]]
    kid_benar = kelas_hewan(en)
    benar = kid_jawab == kid_benar
    if benar:
        session["skor"] = session["skor"] + 1
        umpan = "Benar! " + nama_tampil(en) + " termasuk " + KELAS[kid_benar][0] + "."
    else:
        umpan = "Kurang tepat. Jawaban yang benar: " + KELAS[kid_benar][0] + "."
    if en in CATATAN:
        umpan += "\n" + CATATAN[en]

    spotlight_kuis = {
        "tipe": "hewan",
        "judul": nama_tampil(en),
        "subjudul": ("Benar · " if benar else "Jawaban: ") + KELAS[kid_benar][0],
        "kelas_id": kid_benar,
        "kelas_nama": KELAS_PENDEK[kid_benar],
        "gambar": GAMBAR_HEWAN.get(en, GAMBAR_KELAS[kid_benar]),
        "bg_gambar": GAMBAR_KELAS[kid_benar],
        "catatan": CATATAN.get(en, KELAS[kid_benar][1]),
        "ciri": ciri_hewan(en)[:5],
    }

    session["no"] = session["no"] + 1
    if session["no"] >= JUMLAH_SOAL:
        skor = session["skor"]
        session["tahap"] = "menu"
        meta = {
            "tahap": "menu",
            "mode": "kuis_selesai",
            "progress": {"current": JUMLAH_SOAL, "total": JUMLAH_SOAL, "skor": skor, "selesai": True},
            "spotlight": spotlight_kuis,
        }
        return umpan + "\n\nKuis selesai! Skormu: " + str(skor) + " dari " + str(JUMLAH_SOAL) + ".", ["Kuis lagi", "Materi kelas", "Menu"], meta

    meta = {
        "tahap": "kuis",
        "mode": "kuis",
        "progress": {"current": session["no"] + 1, "total": JUMLAH_SOAL, "skor": session["skor"], "benar_terakhir": benar},
        "kuis_hewan": nama_tampil(session["soal"][session["no"]]),
        "spotlight": spotlight_kuis,
    }
    return umpan + "\n\n" + teks_soal(), PILIHAN_KELAS + ["Menu"], meta


# ---------------------------------------------------------------
# 7. Fitur: klasifikasi lewat ciri-ciri (Random Forest)
# ---------------------------------------------------------------
def pertanyaan_ke(idx):
    """kembalikan (teks pertanyaan, daftar tombol pilihan)"""
    fitur, teks = PERTANYAAN[idx]
    nomor = "Pertanyaan " + str(idx + 1) + " dari " + str(len(PERTANYAAN)) + "\n"
    pilihan = PILIHAN_KAKI if fitur == "legs" else PILIHAN_YA_TIDAK
    if idx > 0:
        pilihan = pilihan + ["Kembali"]
    return nomor + teks, pilihan


def meta_tanya(idx):
    return {
        "tahap": "tanya",
        "mode": "tanya",
        "progress": {
            "current": idx + 1,
            "total": len(PERTANYAAN),
            "fitur": PERTANYAAN[idx][0],
        },
        "jawaban": ringkas_jawaban(session.get("jawaban", {})),
    }


def mulai_klasifikasi():
    session["tahap"] = "tanya"
    session["idx"] = 0
    session["jawaban"] = {}
    teks, pilihan = pertanyaan_ke(0)
    return "Oke, kita mulai! Bayangkan satu hewan, lalu jawab pertanyaanku.\n\n" + teks, pilihan, meta_tanya(0)


def kembali_satu():
    """hapus jawaban terakhir lalu tanyakan lagi pertanyaan sebelumnya"""
    idx = session["idx"] - 1
    jawaban = dict(session.get("jawaban", {}))
    jawaban.pop(PERTANYAAN[idx][0], None)
    session["jawaban"] = jawaban
    session["idx"] = idx
    session["tahap"] = "tanya"
    teks, pilihan = pertanyaan_ke(idx)
    return "Oke, jawab ulang pertanyaan ini.\n\n" + teks, pilihan, meta_tanya(idx)


def bangun_alasan(kelas_id, jawaban, proba_urut):
    """susun penjelasan: ciri jawaban pengguna yang paling khas untuk kelas hasil prediksi"""
    nama = KELAS[kelas_id][0]
    dalam = data_latih[data_latih["class_type"] == kelas_id]
    luar = data_latih[data_latih["class_type"] != kelas_id]

    kandidat = []
    for f in FITUR:
        v = jawaban[f]
        di_kelas = (dalam[f] == v).mean()  # porsi hewan sekelas yang jawabannya sama
        di_lain = (luar[f] == v).mean()  # porsi hewan kelas lain yang jawabannya sama
        skor = IMPORTANCE[f] * (di_kelas - di_lain)
        if di_kelas >= 0.7 and skor > 0:
            kandidat.append((skor, f, v, di_kelas))
    kandidat.sort(reverse=True)

    baris = ["Alasan prediksi: " + nama]
    if kandidat:
        for _, f, v, di_kelas in kandidat[:3]:
            ciri = teks_kaki(v) if f == "legs" else DESKRIPSI[f][0 if v == 1 else 1]
            persen = round(di_kelas * 100)
            baris.append("- Hewanmu " + ciri + ". Ciri ini dimiliki " + str(persen) + "% hewan " + nama + " yang kukenal.")
    else:
        baris.append("- Kombinasi ciri yang kamu jawab paling mirip dengan hewan " + nama + " yang kukenal.")

    lain = [KELAS[k][0] + " " + str(round(p * 100)) + "%" for k, p in proba_urut[1:3] if p > 0]
    if lain:
        baris.append("")
        baris.append("Kemungkinan lain: " + ", ".join(lain) + ".")

    if kelas_id in (6, 7):
        baris.append("")
        baris.append(
            "Catatan: \"Serangga\" dan \"Invertebrata\" di sini adalah pengelompokan khusus "
            "dari data pelatihan, bukan kelas resmi dalam taksonomi."
        )
    return "\n".join(baris)


def prediksi(jawaban):
    """susun baris data sesuai urutan fitur model, lalu prediksi"""
    baris = pd.DataFrame([[jawaban[f] for f in FITUR]], columns=FITUR)
    proba = model.predict_proba(baris)[0]
    pasangan = sorted(zip([int(k) for k in model.classes_], proba), key=lambda x: x[1], reverse=True)
    kelas_id, peluang = pasangan[0]
    nama, ciri_umum = KELAS[kelas_id]
    persen = round(peluang * 100)

    hasil = "Hasil prediksi: " + nama + " (keyakinan " + str(persen) + "%)\n"
    hasil += "Ciri umum " + nama + ": " + ciri_umum
    if peluang < 0.6:
        hasil += "\n\nCatatan: model kurang yakin. Coba cek lagi jawabanmu, atau hewannya mungkin tidak umum."

    session["alasan"] = bangun_alasan(kelas_id, jawaban, pasangan)
    session["tahap"] = "selesai"

    lainnya = [
        {"id": k, "nama": KELAS_PENDEK[k], "persen": round(p * 100)}
        for k, p in pasangan[1:4]
        if p > 0
    ]
    meta = {
        "tahap": "selesai",
        "mode": "prediksi",
        "jawaban": ringkas_jawaban(jawaban),
        "spotlight": {
            "tipe": "prediksi",
            "judul": nama,
            "subjudul": "Keyakinan Model " + str(persen) + "%",
            "kelas_id": kelas_id,
            "kelas_nama": KELAS_PENDEK[kelas_id],
            "gambar": GAMBAR_KELAS[kelas_id],
            "bg_gambar": GAMBAR_KELAS[kelas_id],
            "catatan": ciri_umum,
            "peluang": persen,
            "lainnya": lainnya,
        },
    }
    return hasil, ["Kenapa hasilnya begitu?", "Kembali", "Ulang", "Menu"], meta


# ---------------------------------------------------------------
# 8. Logika percakapan
# ---------------------------------------------------------------
def proses(pesan):
    t = bersih(pesan)
    tahap = session.get("tahap", "menu")

    # --- "kembali" saat klasifikasi atau di layar hasil: mundur satu pertanyaan ---
    if t == "kembali" and tahap in ("tanya", "selesai") and session.get("idx", 0) > 0:
        return kembali_satu()

    # --- perintah yang berlaku kapan saja ---
    if t in ("menu", "kembali"):
        return tampil_menu()
    if t in ("ulang", "reset", "mulai ulang", "mulai klasifikasi", "mulai"):
        return mulai_klasifikasi()
    if t in ("bantuan", "help"):
        if tahap == "tanya":
            teks, pilihan = pertanyaan_ke(session["idx"])
            return TEKS_BANTUAN + "\n\nKita lanjutkan ya.\n\n" + teks, pilihan, meta_tanya(session["idx"])
        if tahap == "kuis":
            meta = {
                "tahap": "kuis",
                "mode": "kuis",
                "progress": {"current": session["no"] + 1, "total": JUMLAH_SOAL, "skor": session["skor"]},
            }
            return TEKS_BANTUAN + "\n\nKita lanjutkan kuisnya ya.\n\n" + teks_soal(), PILIHAN_KELAS + ["Menu"], meta
        return TEKS_BANTUAN, PILIHAN_MENU, {"tahap": tahap, "mode": "bantuan"}

    # --- sedang menjawab 16 pertanyaan klasifikasi ---
    if tahap == "tanya":
        idx = session["idx"]
        fitur = PERTANYAAN[idx][0]
        nilai = baca_kaki(pesan) if fitur == "legs" else baca_ya_tidak(pesan)

        if nilai is None:
            teks, pilihan = pertanyaan_ke(idx)
            return "Maaf, aku belum paham jawabanmu. Coba jawab dengan pilihan yang tersedia.\n\n" + teks, pilihan, meta_tanya(idx)

        jawaban = dict(session.get("jawaban", {}))
        jawaban[fitur] = nilai
        session["jawaban"] = jawaban
        idx += 1
        session["idx"] = idx

        if idx >= len(PERTANYAAN):
            return prediksi(jawaban)
        teks, pilihan = pertanyaan_ke(idx)
        return teks, pilihan, meta_tanya(idx)

    # --- sedang kuis ---
    if tahap == "kuis":
        return jawab_kuis(pesan)

    # --- tahap menu atau selesai: kenali maksud pengguna ---
    if tahap == "selesai" and ("kenapa" in t or "alasan" in t):
        return (
            session.get("alasan", "Belum ada hasil untuk dijelaskan."),
            ["Ulang", "Menu"],
            {"tahap": "selesai", "mode": "alasan", "jawaban": ringkas_jawaban(session.get("jawaban", {}))},
        )

    if mengandung(t, "kuis"):
        return mulai_kuis()
    if t in ("daftar hewan", "daftar"):
        return daftar_hewan()
    if t in ("cari kelas hewan", "cari hewan", "cari", "cari hewan lain"):
        return prompt_cari()
    if t in ("materi kelas", "materi"):
        return prompt_materi()

    en = cari_nama_hewan(t)
    if en is not None:
        return jawab_cari_hewan(en)

    # materi hanya dibuka kalau yang diminta memang nama kelasnya ("ikan", "materi ikan"),
    # supaya "ikan paus" atau "burung hantu" tidak dijawab sebagai materi kelas
    inti = re.sub(r"^((materi|kelas|apa itu|jelaskan|tentang|ceritakan|info|pelajari) )+", "", t)
    if inti in KELAS_ALIAS:
        return jawab_materi(KELAS_ALIAS[inti])

    if "mulai" in t:
        return mulai_klasifikasi()
    return tidak_ketemu()


# ---------------------------------------------------------------
# 9. Route Flask
# ---------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/awal")
def awal():
    session.clear()
    session["tahap"] = "menu"
    sapaan = (
        "Halo! Aku ZooBot, asisten klasifikasi kelas hewan.\n"
        "Aku bisa menebak kelas hewan dari ciri-cirinya, mencari kelas hewan dari namanya, "
        "menjelaskan materi tiap kelas, dan mengajak kamu kuis.\n\n"
        "Mau mulai dari mana?"
    )
    return jsonify({
        "balasan": sapaan,
        "pilihan": PILIHAN_MENU,
        "meta": {"tahap": "menu", "mode": "menu"},
        "katalog": bangun_katalog(),
    })


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    pesan = str(data.get("pesan", "")).strip()
    if not pesan:
        return jsonify({
            "balasan": "Pesanmu masih kosong. Coba ketik sesuatu ya.",
            "pilihan": [],
            "meta": {"tahap": session.get("tahap", "menu"), "mode": "menu"},
        })
    balasan, pilihan, meta = proses(pesan)
    return jsonify({"balasan": balasan, "pilihan": pilihan, "meta": meta})


if __name__ == "__main__":
    app.run(debug=True, port=5001)
