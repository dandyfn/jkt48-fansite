# pindah_ke_postgres.py
# Menyalin SEMUA data dari database SQLite di laptop (data/jkt48.db)
# ke database Postgres online (Neon). Dijalankan sekali sebelum hosting,
# atau kapan saja kalau ingin menimpa isi Postgres dengan isi SQLite laptop.
#
# Cara jalan (dari folder backend, PowerShell):
#   .venv\Scripts\python.exe pindah_ke_postgres.py "postgresql://user:pass@host/db?sslmode=require"
#
# PERINGATAN: isi tabel di Postgres tujuan DIHAPUS dulu, lalu diisi ulang
# dari SQLite. Jangan jalankan setelah kamu mulai mengedit data lewat web
# admin online, kecuali memang ingin mengembalikannya ke isi laptop.

import sys
from pathlib import Path

from sqlalchemy import create_engine, func, select, text

from app import models  # noqa: F401  (memastikan semua tabel terdaftar di Base)
from app.database import Base, alamat_database

FILE_SQLITE = Path(__file__).parent / "data" / "jkt48.db"


def main():
    if len(sys.argv) < 2:
        print("Cara pakai: python pindah_ke_postgres.py \"<alamat Postgres dari Neon>\"")
        sys.exit(1)
    if not FILE_SQLITE.exists():
        print(f"File SQLite tidak ditemukan: {FILE_SQLITE}")
        sys.exit(1)

    asal = create_engine(f"sqlite:///{FILE_SQLITE}")
    tujuan = create_engine(alamat_database(sys.argv[1]))

    # 1) Buat tabel di Postgres (yang sudah ada dibiarkan)
    Base.metadata.create_all(tujuan)
    urutan = Base.metadata.sorted_tables   # induk dulu, baru anak (urutan foreign key)

    with asal.connect() as baca, tujuan.begin() as tulis:
        # 2) Kosongkan tabel tujuan, dari anak ke induk
        for tabel in reversed(urutan):
            tulis.execute(tabel.delete())

        # 3) Salin isi setiap tabel
        for tabel in urutan:
            baris = [dict(r._mapping) for r in baca.execute(select(tabel))]
            if baris:
                tulis.execute(tabel.insert(), baris)
            print(f"  {tabel.name:<22} {len(baris):>6} baris")

        # 4) Setel ulang penghitung id otomatis. Data disalin lengkap dengan id-nya,
        #    jadi Postgres perlu diberi tahu id terakhir, supaya data baru dari
        #    web admin tidak bentrok (misal mencoba memakai id 1 lagi).
        for tabel in urutan:
            if "id" in tabel.c and tabel.c.id.autoincrement in (True, "auto") and tabel.c.id.primary_key:
                terbesar = tulis.execute(select(func.max(tabel.c.id))).scalar()
                if terbesar:
                    tulis.execute(text(
                        f"SELECT setval(pg_get_serial_sequence('\"{tabel.name}\"', 'id'), :n)"), {"n": terbesar})

    print("Selesai. Semua data sudah ada di Postgres.")


if __name__ == "__main__":
    main()
