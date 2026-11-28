"""
TUGAS BESAR FUZZY SYSTEMS - KASUS 2: SELEKSI BEASISWA UKT
Analisis data + sistem fuzzy (Mamdani, defuzzification centroid)

Alur program:
  1. baca_data()          -> membaca beasiswa_ukt.xlsx
  2. profil_data()        -> ringkasan statistik & grafik data
  3. fuzzifikasi()        -> nilai tegas  -> derajat keanggotaan
  4. inferensi()          -> evaluasi 9 rule IF-THEN
  5. defuzzifikasi()      -> hasil inferensi -> 1 skor (centroid)
  6. buat_peringkat()     -> urutkan + aturan tie-break
  7. simpan_output()      -> peringkat.xlsx (10 terbaik)

Tidak memakai library fuzzy (hanya numpy, pandas, matplotlib).
"""
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# =====================================================================
# PENGATURAN
# =====================================================================
# Folder tempat file ini berada (agar file Excel selalu ketemu)
try:
    FOLDER = os.path.dirname(os.path.abspath(__file__))
except NameError:               # jika dijalankan di Google Colab
    FOLDER = os.getcwd()

FILE_DATA = os.path.join(FOLDER, "beasiswa_ukt.xlsx")
FILE_OUTPUT = os.path.join(FOLDER, "peringkat.xlsx")
FOLDER_GAMBAR = os.path.join(FOLDER, "gambar")
TAMPILKAN_GRAFIK = True         # False = grafik hanya disimpan, tidak ditampilkan

# =====================================================================
# DESAIN SISTEM FUZZY
# Setiap himpunan fuzzy = trapesium (a, b, c, d)
#   naik dari a ke b, bernilai 1 dari b ke c, turun dari c ke d
#   segitiga = trapesium dengan b == c
# =====================================================================
MF_IPK = {
    "Rendah": (0, 0, 2.8, 3.2),
    "Sedang": (2.8, 3.2, 3.2, 3.7),
    "Tinggi": (3.2, 3.7, 4.0, 4.0),
}
MF_PENGHASILAN = {                      # juta rupiah / bulan
    "Rendah": (0, 0, 3, 6),
    "Sedang": (3, 6, 6, 10),
    "Tinggi": (6, 10, 20, 20),
}
MF_OUTPUT = {                           # skor kelayakan 0 - 100
    "Rendah": (0, 0, 25, 50),
    "Sedang": (25, 50, 50, 75),
    "Tinggi": (50, 75, 100, 100),
}

# Rule base: (IPK, Penghasilan) -> Kelayakan
RULES = {
    ("Tinggi", "Rendah"): "Tinggi",
    ("Tinggi", "Sedang"): "Tinggi",
    ("Tinggi", "Tinggi"): "Sedang",
    ("Sedang", "Rendah"): "Tinggi",
    ("Sedang", "Sedang"): "Sedang",
    ("Sedang", "Tinggi"): "Rendah",
    ("Rendah", "Rendah"): "Sedang",
    ("Rendah", "Sedang"): "Rendah",
    ("Rendah", "Tinggi"): "Rendah",
}

# Sumbu skor output (0 sampai 100, 1001 titik) untuk defuzzification
SUMBU_SKOR = np.linspace(0, 100, 1001)


# =====================================================================
# 1. MEMBACA DATA
# =====================================================================
def baca_data(path):
    """Membaca file Excel dan merapikan nama kolom."""
    df = pd.read_excel(path)
    df.columns = ["ID", "IPK", "Penghasilan"]
    return df


# =====================================================================
# 2. PROFIL DATA (analisis awal)
# =====================================================================
def profil_data(df):
    """Mencetak ringkasan data dan menyimpan grafik distribusi."""
    print("=" * 60)
    print("PROFIL DATA")
    print("=" * 60)
    print("Jumlah data          :", len(df))
    print("Data kosong (missing):", int(df.isna().sum().sum()))
    print("ID duplikat          :", int(df.ID.duplicated().sum()))
    print("Pasangan nilai kembar:", int(df.duplicated(["IPK", "Penghasilan"]).sum()))
    print("Korelasi IPK-Penghasilan:", round(df.IPK.corr(df.Penghasilan), 3))
    print()
    print(df[["IPK", "Penghasilan"]].describe().round(3))

    fig, ax = plt.subplots(1, 3, figsize=(15, 4))
    ax[0].hist(df.IPK, bins=10, edgecolor="black")
    ax[0].set_title("Distribusi IPK")
    ax[1].hist(df.Penghasilan, bins=10, edgecolor="black")
    ax[1].set_title("Distribusi Penghasilan Orang Tua (juta)")
    ax[2].scatter(df.Penghasilan, df.IPK)
    ax[2].set_xlabel("Penghasilan (juta)")
    ax[2].set_ylabel("IPK")
    ax[2].set_title("IPK vs Penghasilan")
    plt.tight_layout()
    simpan_gambar(fig, "01_profil_data.png")


# =====================================================================
# 3. FUNGSI KEANGGOTAAN & FUZZIFIKASI
# =====================================================================
def trapesium(x, a, b, c, d):
    """Derajat keanggotaan x pada himpunan trapesium (a, b, c, d)."""
    x = np.asarray(x, dtype=float)
    y = np.zeros_like(x)
    if b > a:                                   # sisi naik
        y = np.where((x >= a) & (x < b), (x - a) / (b - a), y)
    y = np.where((x >= b) & (x <= c), 1.0, y)   # puncak
    if d > c:                                   # sisi turun
        y = np.where((x > c) & (x <= d), (d - x) / (d - c), y)
    return y


def fuzzifikasi(nilai, mf):
    """Mengubah 1 nilai tegas menjadi derajat keanggotaan tiap himpunan.
    Contoh: IPK 3.5 -> {'Rendah': 0.0, 'Sedang': 0.4, 'Tinggi': 0.6}"""
    return {nama: float(trapesium(nilai, *p)) for nama, p in mf.items()}


# =====================================================================
# 4. INFERENSI (Mamdani)
# =====================================================================
def inferensi(derajat_ipk, derajat_pen):
    """Mengevaluasi semua rule.
    - kekuatan rule  = min(derajat IPK, derajat Penghasilan)   (operator AND)
    - hasil rule     = bentuk output dipotong setinggi kekuatan rule
    - agregasi       = ambil nilai maksimum dari semua rule
    Mengembalikan kurva hasil agregasi di sepanjang SUMBU_SKOR."""
    agregasi = np.zeros_like(SUMBU_SKOR)
    for (kat_ipk, kat_pen), kat_out in RULES.items():
        kekuatan = min(derajat_ipk[kat_ipk], derajat_pen[kat_pen])
        potongan = np.minimum(kekuatan, trapesium(SUMBU_SKOR, *MF_OUTPUT[kat_out]))
        agregasi = np.maximum(agregasi, potongan)
    return agregasi


# =====================================================================
# 5. DEFUZZIFIKASI (centroid)
# =====================================================================
def defuzzifikasi(agregasi):
    """Skor akhir = titik berat (centroid) dari kurva hasil agregasi."""
    return float((SUMBU_SKOR * agregasi).sum() / agregasi.sum())


def hitung_skor(ipk, penghasilan):
    """Menjalankan fuzzifikasi -> inferensi -> defuzzifikasi untuk 1 data."""
    d_ipk = fuzzifikasi(ipk, MF_IPK)
    d_pen = fuzzifikasi(penghasilan, MF_PENGHASILAN)
    return defuzzifikasi(inferensi(d_ipk, d_pen))


# =====================================================================
# 6. PERINGKAT
# =====================================================================
def buat_peringkat(df):
    """Hitung skor semua data lalu urutkan.
    Urutan: skor terbesar; jika sama -> penghasilan lebih kecil,
    jika masih sama -> IPK lebih tinggi."""
    df = df.copy()
    df["Skor"] = [hitung_skor(i, p) for i, p in zip(df.IPK, df.Penghasilan)]
    df["SkorBanding"] = df.Skor.round(6)        # hindari selisih desimal semu
    hasil = df.sort_values(
        ["SkorBanding", "Penghasilan", "IPK"],
        ascending=[False, True, False],
    ).reset_index(drop=True)
    hasil.insert(0, "Peringkat", hasil.index + 1)
    return hasil


def analisis_skor_sama(hasil):
    """Menampilkan data yang skornya sama (bahan analisis laporan)."""
    kembar = hasil[hasil.SkorBanding.duplicated(keep=False)]
    print("\n" + "=" * 60)
    print("DATA DENGAN SKOR SAMA")
    print("=" * 60)
    print("Jumlah data yang berbagi skor dengan data lain:", len(kembar))
    print(kembar[["Peringkat", "ID", "IPK", "Penghasilan", "Skor"]]
          .round(4).to_string(index=False))


# =====================================================================
# 7. MENYIMPAN OUTPUT
# =====================================================================
def simpan_output(hasil, path):
    """Menyimpan 10 data terbaik ke peringkat.xlsx."""
    top10 = hasil.head(10)[["Peringkat", "ID", "IPK", "Penghasilan", "Skor"]].copy()
    top10.columns = ["Peringkat", "ID", "IPK",
                     "Penghasilan orang tua (juta rupiah/bulan)",
                     "Skor (hasil defuzzification)"]
    top10.iloc[:, 4] = top10.iloc[:, 4].round(4)
    top10.to_excel(path, index=False)
    return top10


# =====================================================================
# GRAFIK
# =====================================================================
def simpan_gambar(fig, nama_file):
    """Menyimpan grafik ke folder 'gambar' (berguna untuk laporan)."""
    os.makedirs(FOLDER_GAMBAR, exist_ok=True)
    fig.savefig(os.path.join(FOLDER_GAMBAR, nama_file), dpi=150, bbox_inches="tight")
    if TAMPILKAN_GRAFIK:
        plt.show()
    plt.close(fig)


def gambar_mf(mf, batas_x, judul, xlabel, nama_file):
    """Menggambar fungsi keanggotaan sebuah variabel."""
    fig = plt.figure(figsize=(7, 3.5))
    x = np.linspace(*batas_x, 600)
    for nama, p in mf.items():
        plt.plot(x, trapesium(x, *p), label=nama, linewidth=2)
    plt.title(judul)
    plt.xlabel(xlabel)
    plt.ylabel("Derajat keanggotaan")
    plt.ylim(-0.05, 1.1)
    plt.grid(alpha=0.3)
    plt.legend()
    simpan_gambar(fig, nama_file)


def gambar_hasil(hasil):
    """Sebaran skor di ruang IPK x Penghasilan, top 10 dilingkari merah."""
    fig = plt.figure(figsize=(7, 5))
    plt.scatter(hasil.Penghasilan, hasil.IPK, c=hasil.Skor, cmap="viridis")
    plt.colorbar(label="Skor kelayakan")
    t = hasil.head(10)
    plt.scatter(t.Penghasilan, t.IPK, facecolors="none",
                edgecolors="red", s=160, label="10 terbaik")
    plt.xlabel("Penghasilan orang tua (juta/bulan)")
    plt.ylabel("IPK")
    plt.title("Sebaran skor kelayakan")
    plt.legend()
    simpan_gambar(fig, "05_sebaran_skor.png")


# =====================================================================
# PROGRAM UTAMA
# =====================================================================
def main():
    df = baca_data(FILE_DATA)
    profil_data(df)

    gambar_mf(MF_IPK, (2.5, 4.0), "Fungsi Keanggotaan IPK", "IPK", "02_mf_ipk.png")
    gambar_mf(MF_PENGHASILAN, (0, 18), "Fungsi Keanggotaan Penghasilan Orang Tua",
              "Penghasilan (juta rupiah/bulan)", "03_mf_penghasilan.png")
    gambar_mf(MF_OUTPUT, (0, 100), "Fungsi Keanggotaan Output (Skor Kelayakan)",
              "Skor", "04_mf_output.png")

    hasil = buat_peringkat(df)
    top10 = simpan_output(hasil, FILE_OUTPUT)

    print("\n" + "=" * 60)
    print("10 PENERIMA BEASISWA TERBAIK")
    print("=" * 60)
    print(top10.to_string(index=False))

    analisis_skor_sama(hasil)
    gambar_hasil(hasil)
    print("\nSelesai. File tersimpan:", FILE_OUTPUT)


if __name__ == "__main__":
    main()