"""
=============================================================
  COE214 - Bilgisayar Aglari Donem Projesi
  MQTT Tabanli Akilli Ev Izleme Sistemi
  Yayinci (Publisher) Uygulamasi

  Ogrenciler : Ahmet Akin & Mustafa Talha Akgul
  Universite : ISTUN - Istanbul Saglik ve Teknoloji Universitesi
  Ders       : COE214 Bilgisayar Aglari
  Donem      : 2025-2026 Bahar
=============================================================

Bu uygulama, simule edilmis bir DHT22 sensorunden alinan
sicaklik ve nem verilerini MQTT Broker'a yayimlar.
Ayrica sistemin online/offline durumunu bildiren bir
durum mesaji (retained + LWT) yayimlar.

Kullanilan MQTT ozellikleri:
  - QoS = 1 (At Least Once teslim garantisi)
  - Retained Messages (yeni abonelere son durumu otomatik gonderir)
  - Last Will & Testament (anormal kopmada OFFLINE bildirir)
  - Hiyerarsik Topic yapisi (istun/ev/<sensor>)
"""

import paho.mqtt.client as mqtt
import time
import random
import json
import sys
from datetime import datetime


# =========================================================
#  BROKER ve TOPIC YAPILANDIRMASI
# =========================================================
BROKER_ADRES  = "localhost"
BROKER_PORT   = 1883
ISTEMCI_ID    = "istun_publisher"

TOPIC_SICAKLIK = "istun/ev/sicaklik"
TOPIC_NEM      = "istun/ev/nem"
TOPIC_DURUM    = "istun/ev/durum"

YAYIM_ARALIGI = 5
QOS_DUZEYI    = 1


# =========================================================
#  GERI CAGIRIM (CALLBACK) FONKSIYONLARI
# =========================================================
def on_connect(istemci, kullanici_verisi, bayraklar, sonuc_kodu):
    """Broker'a baglanti kuruldugunda tetiklenir."""
    if sonuc_kodu == 0:
        print("=" * 60)
        print("  [+] MQTT Broker'a basariyla baglanildi!")
        print(f"  Broker      : {BROKER_ADRES}:{BROKER_PORT}")
        print(f"  Istemci ID  : {ISTEMCI_ID}")
        print(f"  Session     : {'Yeni (Clean)' if not bayraklar.get('session present') else 'Devam Eden'}")
        print("=" * 60)

        # ONLINE durumunu retained olarak yayinla (yeni aboneler hemen gorur)
        online_mesaji = json.dumps({
            "durum": "ONLINE",
            "sensor": "SISTEM",
            "zaman": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }, ensure_ascii=False)
        istemci.publish(TOPIC_DURUM, online_mesaji, qos=QOS_DUZEYI, retain=True)
        print(f"  [>>] Retained ONLINE durumu yayinlandi -> {TOPIC_DURUM}")
        print()
    else:
        print(f"  [!] Baglanti basarisiz! Hata kodu: {sonuc_kodu}")


def on_publish(istemci, kullanici_verisi, mid):
    """Bir PUBLISH paketi icin PUBACK (QoS=1) alindiginda tetiklenir."""
    # Yogun cikti olmasin diye sadece DEBUG seviyesinde gostermiyoruz
    pass


def on_disconnect(istemci, kullanici_verisi, sonuc_kodu):
    """Baglanti kesildiginde tetiklenir."""
    if sonuc_kodu != 0:
        print(f"\n[!] Beklenmedik baglanti kesildi (kod={sonuc_kodu}). Yeniden baglanilacak...")
    else:
        print("\n[i] Baglanti temiz sekilde kapatildi.")


# =========================================================
#  SENSOR VERI URETICILERI
# =========================================================
def sicaklik_verisi_uret(sayac: int) -> dict:
    """20.0 - 30.0 C arasi DHT22 sicaklik simulasyonu."""
    return {
        "packet_id": sayac,
        "deger": round(random.uniform(20.0, 30.0), 2),
        "birim": "C",
        "zaman": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "sensor": "DHT22-SALON",
        "lokasyon": "salon"
    }


def nem_verisi_uret(sayac: int) -> dict:
    """%40 - %60 arasi DHT22 nem simulasyonu."""
    return {
        "packet_id": sayac,
        "deger": round(random.uniform(40.0, 60.0), 2),
        "birim": "%",
        "zaman": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "sensor": "DHT22-SALON",
        "lokasyon": "salon"
    }


# =========================================================
#  ANA PROGRAM
# =========================================================
def main():
    print("\n*** Akilli Ev Izleme Sistemi - Publisher Baslatiliyor ***\n")

    # paho-mqtt 2.x ile uyumlu istemci olusturma (VERSION1 = eski callback imzasi)
    istemci = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION1,
        client_id=ISTEMCI_ID,
        clean_session=True
    )

    # ----- LAST WILL & TESTAMENT -----
    # Istemci anormal sekilde koparsa Broker, abonelere bu mesaji gonderir.
    lwt_mesaji = json.dumps({
        "durum": "OFFLINE",
        "sensor": "SISTEM",
        "zaman": "ANORMAL_KOPUS"
    }, ensure_ascii=False)
    istemci.will_set(TOPIC_DURUM, lwt_mesaji, qos=QOS_DUZEYI, retain=True)

    # Geri cagirim fonksiyonlarini bagla
    istemci.on_connect    = on_connect
    istemci.on_publish    = on_publish
    istemci.on_disconnect = on_disconnect

    # Otomatik yeniden baglanma (min 1 sn, max 60 sn arasi geri cekilme)
    istemci.reconnect_delay_set(min_delay=1, max_delay=60)

    # Broker'a baglan
    try:
        istemci.connect(BROKER_ADRES, BROKER_PORT, keepalive=60)
    except ConnectionRefusedError:
        print("[!] HATA: Broker'a baglanilamadi.")
        print("    Mosquitto servisinin calistigindan emin olun:")
        print("    Windows : net start mosquitto")
        print("    Linux   : sudo systemctl start mosquitto")
        sys.exit(1)
    except OSError as e:
        print(f"[!] Ag hatasi: {e}")
        sys.exit(1)

    # Ag dongusunu arka planda baslat
    istemci.loop_start()
    time.sleep(1)

    # ----- MESAJ GONDERME DONGUSU -----
    sayac = 1
    try:
        while True:
            print(f"--- Yayim #{sayac} | {datetime.now().strftime('%H:%M:%S')} ---")

            # 1) Sicaklik
            sicaklik = sicaklik_verisi_uret(sayac)
            sonuc = istemci.publish(TOPIC_SICAKLIK, json.dumps(sicaklik, ensure_ascii=False), qos=QOS_DUZEYI)
            durum = "OK" if sonuc.rc == mqtt.MQTT_ERR_SUCCESS else f"HATA(rc={sonuc.rc})"
            print(f"  [T] Sicaklik -> {TOPIC_SICAKLIK} | {sicaklik['deger']} {sicaklik['birim']} | mid={sonuc.mid} | {durum}")

            # 2) Nem
            nem = nem_verisi_uret(sayac)
            sonuc = istemci.publish(TOPIC_NEM, json.dumps(nem, ensure_ascii=False), qos=QOS_DUZEYI)
            durum = "OK" if sonuc.rc == mqtt.MQTT_ERR_SUCCESS else f"HATA(rc={sonuc.rc})"
            print(f"  [H] Nem      -> {TOPIC_NEM} | {nem['deger']} {nem['birim']} | mid={sonuc.mid} | {durum}")

            # 3) Heartbeat durum (her 5. dongude bir)
            if sayac % 5 == 0:
                heartbeat = json.dumps({
                    "durum": "ONLINE",
                    "uptime_dongu": sayac,
                    "sensor": "SISTEM",
                    "zaman": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }, ensure_ascii=False)
                istemci.publish(TOPIC_DURUM, heartbeat, qos=QOS_DUZEYI, retain=True)
                print(f"  [S] Durum    -> {TOPIC_DURUM} | heartbeat (retained)")

            print()
            sayac += 1
            time.sleep(YAYIM_ARALIGI)

    except KeyboardInterrupt:
        print("\n[!] Yayinci durduruluyor (Ctrl+C)...")
        # Temiz kapanis icin OFFLINE durumunu retained olarak yayinla
        offline_mesaji = json.dumps({
            "durum": "OFFLINE",
            "sensor": "SISTEM",
            "zaman": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "kopus": "TEMIZ"
        }, ensure_ascii=False)
        istemci.publish(TOPIC_DURUM, offline_mesaji, qos=QOS_DUZEYI, retain=True)
        time.sleep(0.5)
    finally:
        istemci.loop_stop()
        istemci.disconnect()
        print("[i] Broker baglantisi kapatildi.\n")


if __name__ == "__main__":
    main()
