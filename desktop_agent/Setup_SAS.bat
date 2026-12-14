@echo off
setlocal
title ASID SAS - Device Setup

echo ASID Security Alert System
echo =========================
echo.
echo Masukkan SAS Device Token dari Railway.
echo Token tidak disimpan di file ini.
echo.

for /f "usebackq delims=" %%T in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=Read-Host 'SAS Device Token' -AsSecureString; $b=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($s); try {[Runtime.InteropServices.Marshal]::PtrToStringBSTR($b)} finally {[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b)}"`) do set "SAS_DEVICE_TOKEN=%%T"

if not defined SAS_DEVICE_TOKEN (
    echo.
    echo Token kosong. Konfigurasi dibatalkan.
    pause
    exit /b 1
)

setx SAS_DEVICE_TOKEN "%SAS_DEVICE_TOKEN%" >nul
set "SAS_DEVICE_TOKEN="

echo.
echo Konfigurasi selesai.
echo Tutup jendela ini, lalu jalankan ASID_Security_Agent.exe.
pause
