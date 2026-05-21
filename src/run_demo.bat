@echo off
REM =============================================================
REM  COE214 MQTT Akilli Ev Izleme Sistemi - Demo Baslatici
REM  Subscriber'i once, Publisher'i sonra ayri pencerelerde acar.
REM =============================================================

echo.
echo === MQTT Akilli Ev Sistemi - Demo Baslatiliyor ===
echo.

REM Mosquitto servisini kontrol et
sc query mosquitto | findstr /I "RUNNING" >nul
if errorlevel 1 (
    echo [!] Mosquitto servisi calismiyor. Baslatiliyor...
    net start mosquitto
    if errorlevel 1 (
        echo [HATA] Mosquitto baslatilamadi. Yonetici olarak calistirin.
        pause
        exit /b 1
    )
)
echo [+] Mosquitto servisi calisiyor.

REM Subscriber'i ayri pencerede ac
echo [>] Subscriber baslatiliyor...
start "MQTT Subscriber" cmd /k "python subscriber.py"

REM Subscriber'in baglanmasi icin 2 sn bekle
timeout /t 2 /nobreak >nul

REM Publisher'i ayri pencerede ac
echo [>] Publisher baslatiliyor...
start "MQTT Publisher" cmd /k "python publisher.py"

echo.
echo === Iki pencere acildi. Durdurmak icin her iki pencerede Ctrl+C ===
echo.
pause
