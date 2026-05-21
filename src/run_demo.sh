#!/usr/bin/env bash
# =============================================================
#  COE214 MQTT Akilli Ev Izleme Sistemi - Demo Baslatici
#  Subscriber'i once, Publisher'i sonra ayri terminallerde acar.
# =============================================================

set -e

echo
echo "=== MQTT Akilli Ev Sistemi - Demo Baslatiliyor ==="
echo

# Mosquitto'nun calistigini kontrol et
if ! pgrep -x mosquitto > /dev/null; then
    echo "[!] Mosquitto calismiyor. Baslatmayi deniyoruz..."
    if command -v systemctl > /dev/null; then
        sudo systemctl start mosquitto
    elif command -v brew > /dev/null; then
        brew services start mosquitto
    else
        echo "[HATA] Mosquitto'yu manuel baslatın: mosquitto -v"
        exit 1
    fi
fi
echo "[+] Mosquitto servisi calisiyor."

# Subscriber'i once arka planda calistir (xterm/gnome-terminal/macOS Terminal varsa ayri pencere)
echo "[>] Subscriber baslatiliyor..."
if command -v gnome-terminal > /dev/null; then
    gnome-terminal -- bash -c "python3 subscriber.py; exec bash"
elif command -v xterm > /dev/null; then
    xterm -e "python3 subscriber.py" &
elif [[ "$OSTYPE" == "darwin"* ]]; then
    osascript -e "tell app \"Terminal\" to do script \"cd $(pwd) && python3 subscriber.py\""
else
    python3 subscriber.py &
fi

sleep 2

echo "[>] Publisher baslatiliyor..."
if command -v gnome-terminal > /dev/null; then
    gnome-terminal -- bash -c "python3 publisher.py; exec bash"
elif command -v xterm > /dev/null; then
    xterm -e "python3 publisher.py" &
elif [[ "$OSTYPE" == "darwin"* ]]; then
    osascript -e "tell app \"Terminal\" to do script \"cd $(pwd) && python3 publisher.py\""
else
    python3 publisher.py
fi

echo
echo "=== Iki pencere acildi. Durdurmak icin her iki pencerede Ctrl+C ==="
