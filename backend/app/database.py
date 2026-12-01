# database.py
# Menyiapkan koneksi ke database. Semua file lain cukup memakai:
#   - engine       : "kabel" penghubung ke file database
#   - SessionLocal : pembuka "sesi" untuk membaca/menulis data
#   - Base         : induk dari semua tabel di models.py

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

def alamat_database(url: str) -> str:
    """Neon/Render memberi alamat 'postgresql://...' atau 'postgres://...'.
    SQLAlchemy perlu tahu driver yang dipakai (psycopg), jadi awalannya diganti
    menjadi 'postgresql+psycopg://'. Alamat SQLite dibiarkan apa adanya."""
    for awalan in ("postgres://", "postgresql://"):
        if url.startswith(awalan):
            return "postgresql+psycopg://" + url[len(awalan):]
    return url


DATABASE_URL = alamat_database(settings.database_url)
pakai_sqlite = DATABASE_URL.startswith("sqlite")

engine = create_engine(
    DATABASE_URL,
    # Postgres online (Neon) memutus koneksi yang lama menganggur. pool_pre_ping
    # mengecek dulu koneksinya masih hidup sebelum dipakai, supaya tidak error.
    pool_pre_ping=not pakai_sqlite,
    # SQLite butuh opsi ini supaya bisa dipakai FastAPI (banyak request sekaligus)
    connect_args={"check_same_thread": False} if pakai_sqlite else {},
)

if pakai_sqlite:
    @event.listens_for(engine, "connect")
    def _atur_koneksi(dbapi_conn, _record):
        # 1) SQLite secara default TIDAK mengecek relasi antar tabel (foreign key).
        #    Baris ini menyalakannya, supaya misalnya tidak bisa mencatat show
        #    untuk member yang tidak ada.
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
        # 2) Matikan pengaturan transaksi bawaan driver sqlite3 Python, karena
        #    tidak mendukung SAVEPOINT dengan benar. Transaksi diatur SQLAlchemy
        #    (lihat _mulai_transaksi). Ini resep resmi dari dokumentasi SQLAlchemy.
        dbapi_conn.isolation_level = None

    @event.listens_for(engine, "begin")
    def _mulai_transaksi(conn):
        conn.exec_driver_sql("BEGIN")

SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """Dipakai FastAPI nanti: buka sesi saat ada request, tutup setelah selesai."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
