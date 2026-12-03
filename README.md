# TrueLens AI

Aplikasi untuk melihat indikasi visual gambar buatan AI dan menyimpan hasil pemindaian. Backend memakai FastAPI, Jinja2, SQLModel, dan PostgreSQL. Model aktif **TrueLens-GenMix v3** memakai EfficientNet-B0 dengan PyTorch CPU FP32. Paket lokal `truelens-image-detector` versi `2.0.0` memverifikasi SHA-256 bobot saat startup.

Website menerima JPG, JPEG, PNG, dan WebP hingga 10 MiB. Hasil menampilkan skor indikasi AI dan keputusan REAL/FAKE. Skor berasal dari sigmoid pada skala 0–100% dan belum terkalibrasi sebagai probabilitas. Keputusan FAKE diambil pada skor mentah `>= 0.3429914116859436`.

## Setup Windows dan Python 3.13

Dari root repository di PowerShell, buat venv jika belum tersedia dan aktifkan.

```powershell
py -3.13 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.11.0 torchvision==0.26.0
python -m pip install -r requirements-ai.txt
python -m pip install --no-deps -e .\ai_package_v3\truelens-image-detector
python .\ai_package_v3\truelens-image-detector\smoke_test.py --device cpu
```

Baris instalasi PyTorch memilih wheel CPU. `requirements-ai.txt` menetapkan versi runtime AI yang sama dengan metadata package. `requirements-research.txt` hanya untuk skrip TensorFlow dan scikit-learn lama dalam `ai/`.

## PostgreSQL dan konfigurasi

Buat database pengembangan di PostgreSQL dan beri akun aplikasi akses ke database tersebut. Aplikasi menyiapkan tabel `users` dan `scan_history` saat startup jika tabel belum tersedia. Untuk setup SQL manual gunakan `database/truelens_db.sql` pada database pengembangan yang dipilih.

Set `DATABASE_URL` pada sesi PowerShell yang menjalankan Uvicorn. Ganti placeholder dengan nilai lokal dan URL-encode karakter khusus pada kredensial. Aplikasi membaca variabel proses. Nilai dari file `.env` perlu dimuat sendiri ke environment.

```powershell
$env:DATABASE_URL = 'postgresql+psycopg2://USERNAME:PASSWORD@127.0.0.1:5432/NAMA_DATABASE'
```

Untuk mempertahankan sesi login setelah restart atau di beberapa worker, set `TRUELENS_SESSION_SECRET` ke nilai acak yang sama melalui environment. Jika kosong, aplikasi membuat secret baru saat proses dimulai. Simpan kedua nilai secara lokal.

## Jalankan website

Dengan virtual environment aktif dan PostgreSQL berjalan, jalankan dari folder `app`.

```powershell
Set-Location .\app
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Buka `http://127.0.0.1:8000`. Log startup menampilkan **TrueLens-GenMix v3**, ID `truelens-genmix-v3`, paket `2.0.0`, threshold penuh, CPU FP32, dan lokasi bobot.

## Pengujian

- Jalankan smoke test AI dari root repository. Output yang diharapkan adalah 15 pemeriksaan lulus dengan model ID `truelens-genmix-v3`.
- Untuk uji HTTP, gunakan database PostgreSQL disposable dan salinan kerja dengan folder unggahan kosong. Arahkan `DATABASE_URL` ke database tersebut sebelum startup.
- Cek Beranda, Kontak, Pindai, Hasil Analisis, Riwayat, registrasi, login, logout, lalu uji unggahan valid dan penolakan input rusak atau melebihi 10 MiB.
- Simpan hasil, filter status dan tanggal, lalu hapus hasil. Dua entri yang menunjuk file sama mempertahankan file sampai entri terakhir dihapus. Pemindaian baru hanya bisa dihapus oleh akun yang mengunggahnya. Entri lama tanpa informasi pemilik tersedia untuk dibaca.

## Rollback model

Hentikan proses aktif. Untuk rollback lengkap, gunakan salinan snapshot aplikasi yang kompatibel dengan v2 (commit `52ed047627e04a555816e3f6fa9fdb2efd3b6b34`) beserta virtual environment terpisah. Instal package v2 dan jalankan smoke test dari root salinan tersebut.

```powershell
python -m pip install --no-deps -e .\ai_package_v2\truelens-image-detector
python .\ai_package_v2\truelens-image-detector\smoke_test.py --device cpu
```

Verifikasi startup snapshot dengan database disposable. Log v2 menunjukkan paket `1.0.0` dan threshold aplikasi `0.65`. Aplikasi v3 memverifikasi identitas paket saat startup sehingga rollback memerlukan backend dan template yang sesuai dengan snapshot.
