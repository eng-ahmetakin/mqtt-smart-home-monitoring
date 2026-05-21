# COE214 - MQTT Tabanli Akilli Ev Izleme Sistemi

**Ders:** COE214 Bilgisayar Aglari - Donem Projesi
**Universite:** Istanbul Saglik ve Teknoloji Universitesi (ISTUN)
**Donem:** 2025-2026 Bahar
**Grup Uyeleri:** Ahmet Akin, Mustafa Talha Akgul

---

## 1. Proje Ozeti

Bu proje, MQTT (Message Queuing Telemetry Transport) protokolu kullanarak
publish-subscribe mimarisi uzerinde calisan bir Akilli Ev Izleme Sistemi
gelistirir. Sistem; Mosquitto MQTT Broker, periyodik olarak sicaklik/nem/durum
verisi yayinlayan bir Publisher istemcisi ve bu verileri wildcard abonelikle
dinleyen bir Subscriber istemcisinden olusur.

### Uygulanan MQTT Ozellikleri
- **QoS = 1** (At Least Once teslim garantisi - PUBACK ile dogrulanir)
- **Hiyerarsik Topic** yapisi: `istun/ev/<sensor_turu>`
- **Wildcard subscription**: `istun/ev/#` (tek SUBSCRIBE ile tum topicler)
- **Last Will & Testament (LWT)**: Anormal kopusta OFFLINE bildirimi
- **Retained Messages**: Yeni aboneye son durum otomatik gonderilir
- **Otomatik Yeniden Baglanma**: 1-60 saniye arasi exponential backoff
- **JSON Payload**: packet_id, deger, birim, zaman, sensor, lokasyon

---

## 2. Sistem Gereksinimleri

| Bilesen              | Versiyon                       |
| -------------------- | ------------------------------ |
| Python               | 3.10 veya uzeri                |
| paho-mqtt            | 2.0.0 veya uzeri               |
| Mosquitto Broker     | 2.x                            |
| Wireshark (opsiyonel)| 4.x + Npcap (Windows icin)     |
| Isletim Sistemi      | Windows / Linux / macOS        |

---

## 3. Kurulum

### 3.1 Mosquitto MQTT Broker

#### Windows
1. https://mosquitto.org/download/ adresinden Windows yukleyiciyi indirin.
2. Kurulumda **"Install as a service"** secenegini isaretleyin.
3. Komut Istemi'ni **yonetici** olarak acin:
   ```cmd
   net start mosquitto
   ```
4. Servisi dogrulayin:
   ```cmd
   sc query mosquitto
   ```
   Cikti'da `STATE: RUNNING` gorulmelidir.

#### Linux (Ubuntu / Debian)
```bash
sudo apt update
sudo apt install -y mosquitto mosquitto-clients
sudo systemctl enable mosquitto
sudo systemctl start mosquitto
sudo systemctl status mosquitto  # "Active: running" olmali
```

#### macOS
```bash
brew install mosquitto
brew services start mosquitto
```

### 3.2 Python Bagimliliklari
```bash
pip install -r src/requirements.txt
```

Bu komut `paho-mqtt 2.0+` kutuphanesini yukler.

---

## 4. Calistirma

### 4.1 Grafiksel Arayuz (GUI) - Onerilen

Proje hem CLI hem de Tkinter tabanli grafiksel arayuz versiyonlariyla gelir.
GUI versiyonlari **mesajlari renkli kartlarda canli gosterir**, log paneli ve
istatistik takibiyle daha okunabilir bir deneyim saglar.

Iki ayri terminal acin:

**Terminal 1 - Subscriber GUI:**
```bash
python subscriber_gui.py
```

**Terminal 2 - Publisher GUI:**
```bash
python publisher_gui.py
```
Publisher GUI'sinde **"YAYIMI BASLAT"** dugmesine basinca yayim baslar.

### 4.2 Komut Satiri (CLI) Versiyonu

Iki ayri terminal acin:

**Terminal 1 - Subscriber:**
```bash
python subscriber.py
```

**Terminal 2 - Publisher:**
```bash
python publisher.py
```

Durdurmak icin her iki terminalde `Ctrl+C` tuslayin.

### 4.3 Tek-Tikla Demo (CLI)

#### Windows
```cmd
cd src
run_demo.bat
```

#### Linux / macOS
```bash
cd src
chmod +x run_demo.sh
./run_demo.sh
```

---

## 5. Topic Yapisi

Sistem ucsenli (tier) hiyerarsik bir topic adresleme kullanir:

```
istun / ev / <sensor>
   |     |        |
prefix  loc    veri_turu
```

| Topic             | Veri                       | Bayraklar           | Periyot   |
| ----------------- | -------------------------- | ------------------- | --------- |
| istun/ev/sicaklik | DHT22 sicaklik (20-30 C)   | QoS=1               | 5 sn      |
| istun/ev/nem      | DHT22 nem (%40-60)         | QoS=1               | 5 sn      |
| istun/ev/durum    | Sistem durumu (ON/OFF)     | QoS=1, Retained, LWT| Olaya bagli |

**Wildcard:** Subscriber `istun/ev/#` filtresi ile tek SUBSCRIBE paketinde
uc topic'i de dinler.

---

## 6. Ornek JSON Mesaj Formati

### Sicaklik / Nem mesaji
```json
{
  "packet_id": 7,
  "deger": 24.73,
  "birim": "C",
  "zaman": "2026-05-16 14:23:05",
  "sensor": "DHT22-SALON",
  "lokasyon": "salon"
}
```

### Durum mesaji
```json
{
  "durum": "ONLINE",
  "uptime_dongu": 5,
  "sensor": "SISTEM",
  "zaman": "2026-05-16 14:23:30"
}
```

---

## 7. Klasor Yapisi

```
COE214_MQTT_Projesi_AhmetAkin_MustafaTalhaAkgul/
|-- README.md                   Bu dosya
|-- src/
|   |-- publisher.py            Yayinci uygulamasi (CLI)
|   |-- subscriber.py           Abone uygulamasi (CLI)
|   |-- publisher_gui.py        Yayinci uygulamasi (Tkinter GUI)
|   |-- subscriber_gui.py       Abone uygulamasi (Tkinter GUI)
|   |-- requirements.txt        Python bagimliliklari
|   |-- run_demo.bat            Windows hizli demo
|   `-- run_demo.sh             Linux/macOS hizli demo
|-- docs/
|   |-- COE214_MQTT_Rapor.pdf   Proje raporu (PDF)
|   |-- COE214_MQTT_Rapor.docx  Proje raporu (Word)
|   `-- COE214_MQTT_Sunum.pptx  Sunum dosyasi
|-- diagrams/
|   |-- architecture_diagram.png   Mimari diyagram
|   `-- packet_flow_diagram.png    MQTT paket akis siragrami
|-- screenshots/                Terminal + Wireshark ekran goruntuleri
`-- wireshark_capture.pcapng    Wireshark paket yakalama dosyasi
```

---

## 8. Sorun Giderme

### "Connection refused" hatasi
Mosquitto servisi calismiyor demektir.
```cmd
net start mosquitto     # Windows
sudo systemctl start mosquitto  # Linux
```

### "Port 1883 already in use"
Onceden calisan bir Mosquitto instance var. Hepsini sonlandirin:
```cmd
taskkill /F /IM mosquitto.exe   # Windows
sudo pkill mosquitto            # Linux
```

### Wireshark'ta MQTT trafigi gorunmuyor
- Windows: **Npcap** yuklu olmali (Wireshark kurulumunda secilebilir).
- Loopback (localhost) trafigi icin "Adapter for loopback traffic capture"
  arayuzunu secin.
- Filtre: `mqtt` veya `tcp.port == 1883`.

### "DeprecationWarning: Callback API version 1"
Bu uyari normaldir. paho-mqtt 2.x VERSION1 callback'leri hala destekler;
VERSION2'ye gecisi gelecek surumlerde planliyoruz.

---

## 9. Wireshark ile Trafik Analizi

Sistemin MQTT paket trafigini incelemek icin:

1. Wireshark'i acin -> **Adapter for loopback traffic capture** (Windows) veya
   **Loopback: lo** (Linux/macOS) secin.
2. Filtre kutusuna: `mqtt`
3. **Capture > Start**.
4. `python subscriber.py` ve `python publisher.py`'i ayri terminallerde baslatin.
5. ~30 saniye trafik biriktirin.
6. **Capture > Stop**, `File > Save As > wireshark_capture.pcapng`.

Gozlemlenmesi beklenen paket turleri:
- **CONNECT / CONNACK** (her iki istemci icin)
- **SUBSCRIBE / SUBACK** (Subscriber)
- **PUBLISH / PUBACK** (Publisher, QoS=1)
- **PUBLISH** (Broker -> Subscriber teslim)
- **PINGREQ / PINGRESP** (Keep-Alive)
- **DISCONNECT** (temiz kapanis)

Daha detayli analiz icin `docs/COE214_MQTT_Rapor.pdf` belgesinin
"Wireshark ile MQTT Trafik Analizi" bolumune bakiniz.

---

## 10. Lisans / Iletisim

Bu proje yalnizca egitim amacli COE214 dersi kapsaminda gelistirilmistir.

- Ahmet Akin
- Mustafa Talha Akgul
- ISTUN Bilgisayar Muhendisligi Bolumu
- Mayis 2026
