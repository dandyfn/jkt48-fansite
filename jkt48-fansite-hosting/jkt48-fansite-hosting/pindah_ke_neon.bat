@echo off
setlocal EnableDelayedExpansion
title Pindahkan data JKT48 Fan Board ke Neon
REM ==========================================================
REM  Menyalin SEMUA data dari database laptop (SQLite)
REM  ke database online Neon. Jalankan SEKALI sebelum hosting.
REM  Isi database Neon akan DITIMPA dengan isi laptop.
REM ==========================================================
set "TUJUAN=D:\FansiteJKT\jkt48-fansite\backend"
if not exist "%TUJUAN%\pindah_ke_postgres.py" (
  echo [GAGAL] Jalankan pasang.bat dulu.
  pause
  exit /b 1
)

echo Tempel alamat database dari Neon (klik kanan untuk paste), lalu tekan Enter.
echo Bentuknya: postgresql://...neon.tech/neondb?sslmode=require...
set /p "ALAMAT=Alamat Neon: "
if "!ALAMAT!"=="" (
  echo [GAGAL] Alamat kosong.
  pause
  exit /b 1
)

cd /d "%TUJUAN%"
echo.
echo Menyalin data, tunggu sebentar (bisa 1-2 menit) ...
".venv\Scripts\python.exe" pindah_ke_postgres.py "!ALAMAT!"
if errorlevel 1 (
  echo [GAGAL] Data belum pindah. Cek lagi alamat Neon yang ditempel.
) else (
  echo.
  echo SELESAI. Data sudah ada di Neon. Lanjut ke Step 3 di Render.
)
pause
