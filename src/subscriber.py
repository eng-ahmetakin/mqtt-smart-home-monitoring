"""
=============================================================
  COE214 - Bilgisayar Aglari Donem Projesi
  MQTT Tabanli Akilli Ev Izleme Sistemi
  Abone (Subscriber) Uygulamasi

  Ogrenciler : Ahmet Akin & Mustafa Talha Akgul
  Universite : ISTUN - Istanbul Saglik ve Teknoloji Universitesi
  Ders       : COE214 Bilgisayar Aglari
  Donem      : 2025-2026 Bahar
=============================================================

Bu uygulama, Mosquitto MQTT Broker'a baglanir ve
"istun/ev/#" wildcard topic filtresiyle tek bir SUBSCRIBE
paketi gondererek tum sensor ve durum topiclerini dinler.

Kullanilan MQTT ozellikleri:
  - Wildcard subscription (# operatoru)
  - QoS = 1 (At Least Once teslim garantisi)
  - on_subscribe callback (SUBACK paketinin gozlemlenmesi)
  - Otomatik yeniden baglanma
  - Mesaj istatistikleri (topic basina sayim)
"""

import paho.mqtt.client as mqtt
import json
import sys
from datetime import datetime
from collections import Counter


# =========================================================
#  BROKER ve TOPIC YAPILANDIRMASI
# =========================================================
BROKER_ADRES  = "localhost"
BROKER_PORT   = 1883
ISTEMCI_ID    = "istun_subscriber"

# Wildcard ile tek SUBSCRIBE paketinde 3 topic'i de dinle
TOPIC_WILDCARD = "istun/ev/#"
QOS_DUZEYI     = 1

# Mesaj istatistikleri
istatistik = {
    "toplam_mesaj": 0,
    "topic_sayilari": Counter(),
    "baslama_zamani": None
}


# =========================================================
#  GERI CAGIRIM (CALLBACK) FONKSIYONLARI
# =========================================================
def on_connect(istemci, kullanici_verisi, bayraklar, sonuc_kodu):
    """Broker'a baglanti sonrasi tetiklenir; wildcard topic'e abone olur."""
    if sonuc_kodu == 0:
        print("=" * 60)
        print("  [+] MQTT Broker'a basariyla baglanildi!")
        print(f"  Broker      : {BROKER_ADRES}:{BROKER_PORT}")
        print(f"  Istemci ID  : {ISTEMCI_ID}")
        print(f"  Session     : {'Yeni (Clean)' if not bayraklar.get('session present') else 'Devam Eden'}")
        print("=" * 60)

        # Wildcard abonelik: tek SUBSCRIBE ile tum istun/ev/* topiclerini dinle
        istemci.subscribe(TOPIC_WILDCARD, qos=QOS_DUZEYI)
        print(f"  [*] SUBSCRIBE gonderildi -> {TOPIC_WILDCARD} (QoS={QOS_DUZEYI})")
        print(f"      Bu tek abonelik su topiclere karsilik gelir:")
        print(f"        - istun/ev/sicaklik")
        print(f"        - istun/ev/nem")
        print(f"        - istun/ev/durum")
        print()
        print("  [i] Mesajlar bekleniyor... (Cikis: Ctrl+C)\n")
        istatistik["baslama_zamani"] = datetime.now()
    else:
        print(f"  [!] Baglanti basarisiz! Hata kodu: {sonuc_kodu}")


def on_subscribe(istemci, kullanici_verisi, mid, granted_qos):
    """Broker SUBACK paketi gonderdiginde tetiklenir."""
    qos_listesi = ", ".join(str(q) for q in granted_qos)
    print(f"  [<<] SUBACK alindi | mid={mid} | Granted QoS=[{qos_listesi}]\n")


def on_message(istemci, kullanici_verisi, mesaj):
    """Abone olunan bir topic'e mesaj geldiginde tetiklenir."""
    istatistik["toplam_mesaj"] += 1
    istatistik["topic_sayilari"][mesaj.topic] += 1

    topic   = mesaj.topic
    payload = mesaj.payload.decode("utf-8")
    qos     = mesaj.qos
    retain  = "RETAINED" if mesaj.retain else "normal"
    zaman   = datetime.now().strftime("%H:%M:%S")

    try:
        veri = json.loads(payload)

        # Topic turune gore okunabilir etiket sec
        if topic.endswith("sicaklik"):
            etiket = "[SICAKLIK]"
            deger = veri.get("deger", "?")
            birim = veri.get("birim", "C")
            sensor = veri.get("sensor", "Bilinmiyor")
            print(f"[{zaman}] Gelen Veri -> Topic: {topic} | Mesaj: {deger} {birim} | "
                  f"Sensor: {sensor} | QoS: {qos} | Bayrak: {retain}")
            print(f"           {etiket} {deger} {birim}")

        elif topic.endswith("nem"):
            etiket = "[NEM]     "
            deger = veri.get("deger", "?")
            birim = veri.get("birim", "%")
            sensor = veri.get("sensor", "Bilinmiyor")
            print(f"[{zaman}] Gelen Veri -> Topic: {topic} | Mesaj: {deger} {birim} | "
                  f"Sensor: {sensor} | QoS: {qos} | Bayrak: {retain}")
            print(f"           {etiket} {deger} {birim}")

        elif topic.endswith("durum"):
            etiket = "[DURUM]   "
            durum = veri.get("durum", "?")
            print(f"[{zaman}] Gelen Veri -> Topic: {topic} | Durum: {durum} | "
                  f"QoS: {qos} | Bayrak: {retain}")
            print(f"           {etiket} Sistem durumu: {durum}")

        else:
            print(f"[{zaman}] Gelen Veri -> Topic: {topic} | Payload: {payload} | QoS: {qos}")

        print(f"           Toplam alinan mesaj: {istatistik['toplam_mesaj']}")
        print()

    except json.JSONDecodeError:
        print(f"[{zaman}] (Ham mesaj) Topic: {topic} | Payload: {payload} | QoS: {qos}")
        print()


def on_disconnect(istemci, kullanici_verisi, sonuc_kodu):
    """Baglanti kesildiginde tetiklenir."""
    if sonuc_kodu != 0:
        print(f"\n[!] Beklenmedik baglanti kesildi (kod={sonuc_kodu}). Yeniden baglaniliyor...")
    else:
        print("\n[i] Baglanti temiz sekilde kapatildi.")


# =========================================================
#  ISTATISTIK YAZDIRMA
# =========================================================
def istatistik_yazdir():
    """Cikista mesaj istatistiklerini ekrana basar."""
    print("\n" + "=" * 60)
    print("  OTURUM ISTATISTIKLERI")
    print("=" * 60)
    if istatistik["baslama_zamani"]:
        sure = datetime.now() - istatistik["baslama_zamani"]
        print(f"  Calisma suresi    : {sure}")
    print(f"  Toplam alinan mesaj: {istatistik['toplam_mesaj']}")
    print(f"  Topic dagilimi:")
    for topic, sayi in istatistik["topic_sayilari"].most_common():
        print(f"    {topic:30s} -> {sayi} mesaj")
    print("=" * 60 + "\n")


# =========================================================
#  ANA PROGRAM
# =========================================================
def main():
    print("\n*** Akilli Ev Izleme Sistemi - Subscriber Baslatiliyor ***\n")

    # paho-mqtt 2.x ile uyumlu istemci olusturma
    istemci = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION1,
        client_id=ISTEMCI_ID,
        clean_session=True
    )

    # Geri cagirim fonksiyonlarini bagla
    istemci.on_connect    = on_connect
    istemci.on_subscribe  = on_subscribe
    istemci.on_message    = on_message
    istemci.on_disconnect = on_disconnect

    # Otomatik yeniden baglanma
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

    # Blocking dongu (Ctrl+C ile durur)
    try:
        istemci.loop_forever()
    except KeyboardInterrupt:
        print("\n[!] Abone durduruluyor (Ctrl+C)...")
    finally:
        istatistik_yazdir()
        istemci.disconnect()
        print("[i] Broker baglantisi kapatildi.\n")


if __name__ == "__main__":
    main()
