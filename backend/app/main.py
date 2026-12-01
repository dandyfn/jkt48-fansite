# main.py
# Pintu masuk API. Uvicorn menjalankan objek "app" di file ini.
#
# Cara jalan (dari folder backend):
#   .venv\Scripts\python.exe -m uvicorn app.main:app --reload
# Lalu buka: http://127.0.0.1:8000/docs

import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from . import ml as mesin_ml
from .config import settings
from .database import SessionLocal
from .penjadwal import hentikan_penjadwal, mulai_penjadwal
from .routers import (aktivitas, aturan_poin, auth, grup, infografis, leaderboard, lencana,
                      members, ml, projek, show, sosmed, ssk)


def _siapkan_model():
    db = SessionLocal()
    try:
        mesin_ml.muat(db)
    except Exception as e:   # gagal di sini tidak boleh membuat API ikut mati
        print("Model ML belum bisa disiapkan:", e)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Dijalankan SEKALI saat API menyala ...
    if settings.fitur_follower:
        mulai_penjadwal()      # tarik follower IG otomatis tiap Minggu
    # Siapkan model ML di latar belakang. Di hosting gratis, file model ikut
    # terhapus setiap server restart. Dengan ini model langsung dilatih ulang
    # saat server menyala, jadi pengunjung halaman Prediksi AI tidak perlu menunggu lama.
    threading.Thread(target=_siapkan_model, daemon=True).start()
    yield
    # ... dan sekali saat API dimatikan
    hentikan_penjadwal()


app = FastAPI(
    title="JKT48 Fan Board API",
    description="Backend untuk web user dan web admin fansite JKT48.",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS: izinkan web-user & web-admin (dibuka lewat Live Server) memanggil API ini.
# Saat development semua alamat diizinkan; nanti dibatasi saat deploy.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Daftarkan kelompok endpoint
app.include_router(auth.router)
app.include_router(members.router)
app.include_router(projek.router)
app.include_router(show.router)
app.include_router(ssk.router)
app.include_router(lencana.router)
app.include_router(aktivitas.router)
app.include_router(aturan_poin.router)
app.include_router(leaderboard.router)
if settings.fitur_follower:
    app.include_router(sosmed.router)
app.include_router(grup.router)
app.include_router(infografis.router)
app.include_router(ml.router)


@app.get("/sehat", tags=["Umum"])
def cek_api():
    """Cek ringan bahwa server hidup (dipakai Render dan UptimeRobot). Tidak menyentuh database."""
    return {"pesan": "API JKT48 Fan Board berjalan", "dokumentasi": "/docs"}


# ---------------------------------------------------------------------
# Web user & web admin ikut disajikan oleh server ini.
# Saat online, satu alamat melayani semuanya:
#   https://<alamat>/web-user/index.html   -> web user
#   https://<alamat>/web-admin/login.html  -> web admin
#   https://<alamat>/api/...               -> API
# Di laptop, cara lama (Live Server port 5500) tetap bisa dipakai.
# ---------------------------------------------------------------------
FOLDER_PROYEK = Path(__file__).resolve().parents[2]
for nama in ("web-user", "web-admin"):
    if (FOLDER_PROYEK / nama).is_dir():
        app.mount(f"/{nama}", StaticFiles(directory=FOLDER_PROYEK / nama, html=True), name=nama)


@app.get("/", include_in_schema=False)
def beranda():
    return RedirectResponse("/web-user/index.html")
