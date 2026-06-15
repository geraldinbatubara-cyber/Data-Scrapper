# BPS Data Scrapper

MVP untuk mengambil tabel statistik dari Web API BPS, membersihkan struktur tabel, menampilkan preview dataset, dan mengekspor hasilnya ke CSV.

## Fitur

- API key hanya dibaca oleh backend dari environment variable.
- Pencarian tabel statistik berdasarkan domain dan kata kunci.
- Normalisasi tabel HTML, termasuk `rowspan` dan `colspan`.
- Normalisasi data dinamis BPS menjadi format tidy/long.
- Pembersihan nilai kosong dan angka desimal Indonesia.
- Preview web dan ekspor CSV UTF-8.
- Dokumentasi API otomatis di `/docs`.

## Menjalankan aplikasi

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Isi `BPS_API_KEY` pada `.env`, kemudian jalankan:

```powershell
uvicorn app.main:app --reload
```

Buka `http://127.0.0.1:8000`. Dokumentasi API tersedia di `http://127.0.0.1:8000/docs`.

## Pengujian

```powershell
pytest
```

## Format dataset dinamis

Dataset dinamis dinormalisasi ke kolom berikut:

```text
wilayah_kode, wilayah, indikator_kode, indikator, kategori_kode,
kategori, periode_kode, periode, subperiode_kode, subperiode, nilai, satuan
```

## Catatan keamanan

Jangan commit file `.env` atau API key BPS. `.gitignore` sudah dikonfigurasi untuk mengabaikannya.
