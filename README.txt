TUGAS BESAR FUZZY SYSTEMS - KASUS 2: SELEKSI BEASISWA UKT
Mata Kuliah : Kecerdasan Buatan (Reasoning) - S1 Data Science
Kelas       : [DS-05-02]
Kelompok    : [ ]
Anggota     : [Auliya Salwa Hayati - 108102530004], 
              [Nur Akhadia Ramadhani - NIM], 
              [Hanifah Hendyana - NIM], 
              [Putri Aliani Susanto - 108102500040]

DESKRIPSI
Program memilih 10 dari 50 pendaftar beasiswa UKT dengan sistem Fuzzy
(Mamdani, defuzzification centroid) berdasarkan IPK dan penghasilan
orang tua. Fuzzification, inferensi, dan defuzzification ditulis sendiri
tanpa library fuzzy.

ISI FOLDER
- analisis_data.py   : program utama
- beasiswa_ukt.xlsx  : data input (50 pendaftar)
- peringkat.xlsx     : output 10 terbaik
- gambar/            : grafik fungsi keanggotaan dan hasil
- requirements.txt   : daftar library

CARA MENJALANKAN
1. Pastikan Python 3.10 atau lebih baru sudah terpasang.
2. Install library:
   python -m pip install -r requirements.txt
3. Letakkan beasiswa_ukt.xlsx di folder yang sama dengan analisis_data.py.
4. Jalankan:
   python analisis_data.py
5. Tutup jendela grafik satu per satu (atau ubah TAMPILKAN_GRAFIK = False
   di analisis_data.py agar grafik hanya disimpan).
6. Hasil: peringkat.xlsx dan folder gambar/ di folder yang sama.