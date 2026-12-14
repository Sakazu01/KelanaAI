# KelanaAI

Asisten wisata Indonesia berbasis AI untuk turis asing dan domestik. Jawaban soal
visa, bea cukai, dan aturan daerah diambil dari dokumen resmi (RAG sendiri:
Amazon Titan + pgvector) dengan sumbernya, lalu rencana perjalanan bisa disimpan
sebagai trip.

Berjalan sama di Windows, macOS, dan Linux.

## Tech stack

**Backend**
* Python 3.11+ dengan FastAPI (REST API)
* SQLAlchemy + PostgreSQL lewat `psycopg2`
* `boto3` untuk Amazon Bedrock (Converse API + Titan embeddings)
* pgvector untuk pencarian dokumen
* PyJWT + bcrypt untuk autentikasi
* Runner migrasi SQL kecil (`migrate.py`), tanpa Alembic

**Frontend**
* Next.js 16 (App Router) + React 19 + TypeScript
* Tailwind CSS 4

## Fitur

* **Auth**: register / login, JWT bearer token (umur `JWT_EXPIRE_MINUTES`, default
  15 menit), sesi di `sessionStorage` (hilang saat tab ditutup) dan otomatis
  logout setelah 15 menit tanpa aktivitas. `register` / `login` di-rate-limit
  per IP (5 dan 10 per menit). Setiap data trip dan percakapan di-*scope* ke
  pemiliknya.
* **Asisten** (`/chat`): satu percakapan chat dengan memori (seluruh riwayat
  dikirim tiap giliran) plus grounding ke dokumen di `backend/data/documents`. Jawaban dirender
  sebagai markdown, ada tombol salin, dan menampilkan dokumen sumber; PDF terbuka
  di halaman yang dipakai.
* **Khusus Indonesia**: perjalanan ke luar negeri ditolak; datang ke Indonesia dari
  negara mana pun dijawab (visa, syarat masuk, cara datang).
* **Rencana perjalanan**: tempat diambil dari `backend/data/places.json`, tiap
  tempat punya tautan Google Maps.
* **Chat ke trip**: saat asisten mengusulkan rencana konkret, muncul kartu
  "Save as trip" yang membuat row `Trip` + itinerary tanpa mengetik ulang.
* **Sidebar percakapan**: daftar semua percakapan lama, ganti-ganti percakapan,
  buat baru tanpa menghapus yang lama, hapus percakapan.
* **Riwayat trip** (`/trips`, `/trips/{id}`): daftar berpaginasi + detail.
* **Profil** (`/profile`): identitas, "member since", statistik perjalanan
  (jumlah trip, total anggaran, total hari, jumlah destinasi), rincian per
  kategori dan gaya perjalanan.

## Kredit foto

Foto destinasi dari Wikimedia Commons; nama pembuat dan lisensinya ada di
`frontend/lib/destinations.ts`.

## Quickstart

Butuh PostgreSQL berjalan dengan database kosong `kelana_db`, Python 3.11+, dan
Node.js 22.

```bash
# Backend
cd backend
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env                  # Windows: copy .env.example .env
# lalu isi .env: DATABASE_URL, JWT_SECRET_KEY (>= 32 karakter),
# AWS_BEARER_TOKEN_BEDROCK, AWS_REGION, CHAT_MODEL_ID
python migrate.py
uvicorn main:app --reload
```

```bash
# Frontend (terminal lain)
cd frontend
npm install
npm run dev
```

Buka `http://localhost:3000`.

## Prasyarat

* PostgreSQL berjalan, dengan database kosong bernama `kelana_db`
* Python 3.11 atau lebih baru
* Node.js 22 LTS (Next.js 16 butuh minimal 20.9; `npm test` butuh 22.6+)
* Kredensial AWS dengan akses Bedrock (Nova Pro) dan, untuk chat yang
  ter-*ground*, Titan Text Embeddings V2 dan PostgreSQL dengan pgvector

## Setup dan menjalankan

Backend dan frontend adalah dua proses; buka dua terminal.

### 1. Backend

```bash
cd backend
python -m venv .venv
```

Aktifkan virtualenv:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Windows (cmd)
.venv\Scripts\activate.bat
```

```bash
pip install -r requirements.txt
```

Salin `.env.example` lalu isi nilainya:

```bash
cp .env.example .env      # Windows: copy .env.example .env
```

Yang wajib: `DATABASE_URL`, `JWT_SECRET_KEY` (minimal 32 karakter, server menolak
start kalau kosong), kredensial Bedrock (`AWS_BEARER_TOKEN_BEDROCK` atau
`AWS_ACCESS_KEY_ID` + `AWS_SECRET_ACCESS_KEY`), `AWS_REGION`, `CHAT_MODEL_ID` (bawaan Nova Pro).
Setelah migrasi, isi dokumen dengan `python -m scripts.ingest`; tanpa itu chat
tetap jalan tapi tidak mengutip dokumen.

Jalankan migrasi lalu server:

```bash
python migrate.py
uvicorn main:app --reload
```

API di `http://localhost:8000`. Swagger UI di `/docs` hanya aktif kalau
`ENV=development` (sudah diset di `.env.example`); di deployment sengaja dimatikan.

### 2. Frontend

Di terminal lain:

```bash
cd frontend
npm install
npm run dev
```

Buka `http://localhost:3000`. Frontend memanggil `http://localhost:8000` secara
default; override dengan `NEXT_PUBLIC_API_URL`.

## Tes

```bash
# backend (dari backend/, venv aktif)
python -m unittest discover -s tests

# frontend (dari frontend/)
npm test
```

Tes backend memakai SQLite sementara di direktori temp OS, jadi database
`kelana_db` tidak tersentuh. Panggilan Bedrock nyata (generate itinerary, kirim
pesan chat) dan pencarian dokumen tidak ikut dites.

## Deploy

Database di Neon; backend dan frontend di Vercel, sebagai dua project dari repo yang sama.

1. **Backend**: import repo di [vercel.com/new](https://vercel.com/new), Root
   Directory `backend` (FastAPI terdeteksi dari `main.py`). Environment Variables:

   | Nama | Nilai |
   |---|---|
   | `DATABASE_URL` | connection string Neon (**Pooled connection**) |
   | `JWT_SECRET_KEY` | string acak minimal 32 karakter |
   | `AWS_REGION` | wajib diisi, mis. `ap-southeast-2` |
   | `CHAT_MODEL_ID` | opsional, bawaan `amazon.nova-pro-v1:0` |
   | `AWS_BEARER_TOKEN_BEDROCK` | token Bedrock (atau `AWS_ACCESS_KEY_ID` + `AWS_SECRET_ACCESS_KEY`) |
   | `CORS_ORIGINS` | alamat frontend, tanpa `/` di akhir |

   Jangan set `ENV`, supaya `/docs` tertutup di publik.
2. **Frontend**: import lagi dengan Root Directory `frontend`, isi
   `NEXT_PUBLIC_API_URL` dengan alamat backend.
3. Isi `CORS_ORIGINS` di backend dengan alamat frontend, lalu Redeploy.

## Route frontend

| Route | Isi |
|---|---|
| `/` | Dashboard: ringkasan + trip terbaru |
| `/chat` | Asisten (memori + grounding) dengan sidebar percakapan |
| `/trips`, `/trips/{id}` | Riwayat trip berpaginasi + detail |
| `/profile` | Akun + statistik perjalanan |
| `/login`, `/register` | Autentikasi |

## API endpoints

Semua route `/api/v1/...` selain auth butuh header `Authorization: Bearer <token>`.

| Method | Endpoint | Fungsi |
|---|---|---|
| `GET` | `/health` | Health check |
| `GET` | `/api/v1/documents/{nama}` | PDF sumber (publik) |
| `POST` | `/api/v1/auth/register` | Buat akun (password 8 sampai 72 karakter; maks 5 per menit per IP) |
| `POST` | `/api/v1/auth/login` | Tukar email + password dengan bearer token (maks 10 per menit per IP) |
| `GET` | `/api/v1/auth/me` | Profil ringkas: id, nama, email, jenis wisatawan, tanggal daftar |
| `PATCH` | `/api/v1/auth/me` | Pilih turis asing (`foreign`) atau domestik (`domestic`) |
| `POST` | `/api/v1/trips/from-message` | Simpan rencana dari balasan chat sebagai trip |
| `GET` | `/api/v1/trips` | Semua trip milik user |
| `GET` | `/api/v1/trips/{id}` | Satu trip (404 kalau tak ada, 403 kalau bukan milik user) |
| `DELETE` | `/api/v1/trips/{id}` | Hapus trip |
| `POST` | `/api/v1/conversations` | Mulai percakapan baru |
| `GET` | `/api/v1/conversations` | Daftar percakapan user, terbaru dulu |
| `DELETE` | `/api/v1/conversations/{id}` | Hapus percakapan dan semua pesannya |
| `GET` | `/api/v1/conversations/{id}/messages` | Muat riwayat satu percakapan |
| `POST` | `/api/v1/conversations/{id}/messages` | Kirim pesan: simpan, cari di dokumen, panggil Bedrock, simpan + balas |

## Contoh

Mulai dengan **POST `/api/v1/conversations`** untuk dapat `conversation_id`, lalu
**POST `/api/v1/conversations/{id}/messages`** dengan `{"content": "..."}`. Balasan
asisten membawa `sources` (daftar nama dokumen) dan, kalau rencananya sudah
konkret, sebuah blok ```` ```trip ```` di akhir teks yang dipakai frontend untuk
kartu "Save as trip". Menyimpannya lewat
**POST `/api/v1/trips/from-message`** dengan `{"message_id": 12}`: yang tersimpan
persis rencana yang tampil di chat, tanpa memanggil model lagi.
