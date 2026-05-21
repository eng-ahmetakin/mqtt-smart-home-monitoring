# -*- coding: utf-8 -*-
"""
=============================================================
  COE214 - Bilgisayar Aglari Donem Projesi
  MQTT Tabanli Akilli Ev Izleme Sistemi
  Yayinci (Publisher) - Grafiksel Arayuz (Tkinter)

  Ogrenciler : Ahmet Akin & Mustafa Talha Akgul
=============================================================

Bu uygulama publisher.py'nin grafiksel arayuz versiyonudur.
- Baslat / Durdur butonlari
- Canli son yayinlanan sicaklik / nem degerleri
- Yayim sayaci ve toplam mesaj kaydi
- Mesaj log paneli
- Last Will & Testament + Retained ONLINE/OFFLINE durumu
"""

import paho.mqtt.client as mqtt
import json
import random
import threading
import queue
import time
from datetime import datetime
import tkinter as tk
from tkinter import ttk, scrolledtext

# =========================================================
#  BROKER / TOPIC YAPILANDIRMASI
# =========================================================
BROKER_ADRES   = "localhost"
BROKER_PORT    = 1883
ISTEMCI_ID     = "istun_publisher_gui"
TOPIC_SICAKLIK = "istun/ev/sicaklik"
TOPIC_NEM      = "istun/ev/nem"
TOPIC_DURUM    = "istun/ev/durum"
QOS_DUZEYI     = 1
YAYIM_ARALIGI  = 5

# Renkler
RENK_ARKAPLAN = "#F4F6F9"
RENK_BASLIK   = "#2E7D32"
RENK_BEYAZ    = "#FFFFFF"
RENK_KIRMIZI  = "#B71C1C"
RENK_MAVI     = "#1565C0"
RENK_TURUNCU  = "#E65100"
RENK_GRI      = "#666666"
RENK_AC_GRI   = "#E0E0E0"


class MQTTPublisherGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("MQTT Publisher - Akilli Ev Izleme | ISTUN COE214")
        self.root.geometry("720x540")
        self.root.configure(bg=RENK_ARKAPLAN)
        self.root.minsize(680, 500)

        self.mesaj_kuyrugu = queue.Queue()
        self.istemci = None
        self.baglanti_durumu = False
        self.yayim_aktif = False
        self.yayim_sayaci = 0
        self.toplam_mesaj = 0

        self._arayuz_olustur()
        self._mqtt_baslat()
        self.root.after(100, self._kuyrugu_isle)

    # -----------------------------------------------------
    #  ARAYUZ
    # -----------------------------------------------------
    def _arayuz_olustur(self):
        # Banner
        banner = tk.Frame(self.root, bg=RENK_BASLIK, height=52)
        banner.pack(fill=tk.X)
        banner.pack_propagate(False)

        tk.Label(
            banner, text="MQTT Publisher",
            font=("Segoe UI", 13, "bold"),
            bg=RENK_BASLIK, fg=RENK_BEYAZ
        ).pack(side=tk.LEFT, padx=12, pady=6)

        tk.Label(
            banner, text="ISTUN COE214",
            font=("Segoe UI", 9, "italic"),
            bg=RENK_BASLIK, fg="#C8E6C9"
        ).pack(side=tk.LEFT, padx=4, pady=14)

        self.baglanti_etiketi = tk.Label(
            banner, text="● BAGLANIYOR...",
            font=("Segoe UI", 11, "bold"),
            bg=RENK_BASLIK, fg="#FFC107"
        )
        self.baglanti_etiketi.pack(side=tk.RIGHT, padx=20)

        # Kartlar
        kart_panel = tk.Frame(self.root, bg=RENK_ARKAPLAN)
        kart_panel.pack(fill=tk.X, padx=10, pady=8)

        self.sicaklik_kart = self._gosterge_karti(
            kart_panel, "SICAKLIK GONDERILDI", "--.--", "°C", RENK_KIRMIZI, 0
        )
        self.nem_kart = self._gosterge_karti(
            kart_panel, "NEM GONDERILDI", "--.--", "%", RENK_MAVI, 1
        )
        self.sayac_kart = self._gosterge_karti(
            kart_panel, "YAYIM SAYACI", "0", "donguler", RENK_TURUNCU, 2
        )
        for i in range(3):
            kart_panel.grid_columnconfigure(i, weight=1)

        # Kontrol paneli
        kontrol = tk.LabelFrame(
            self.root, text="  Kontrol Paneli  ",
            font=("Segoe UI", 10, "bold"),
            bg=RENK_BEYAZ, fg=RENK_BASLIK, bd=1, relief=tk.SOLID,
            padx=12, pady=10
        )
        kontrol.pack(fill=tk.X, padx=10, pady=(0, 6))

        sol = tk.Frame(kontrol, bg=RENK_BEYAZ)
        sol.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        tk.Label(sol, text="Topic Yapisi (Hiyerarsik)",
                 font=("Segoe UI", 9, "bold"),
                 bg=RENK_BEYAZ, fg=RENK_BASLIK).pack(anchor=tk.W)
        tk.Label(sol,
                 text=("  • " + TOPIC_SICAKLIK + "  (QoS=1)\n"
                       "  • " + TOPIC_NEM + "       (QoS=1)\n"
                       "  • " + TOPIC_DURUM + "    (QoS=1, Retained, LWT)"),
                 font=("Consolas", 9), bg=RENK_BEYAZ, fg="#333333",
                 justify=tk.LEFT).pack(anchor=tk.W, pady=(2, 0))
        tk.Label(sol, text=f"Yayim Periyodu: {YAYIM_ARALIGI} saniye",
                 font=("Segoe UI", 9), bg=RENK_BEYAZ, fg=RENK_GRI).pack(anchor=tk.W, pady=(5, 0))

        sag = tk.Frame(kontrol, bg=RENK_BEYAZ)
        sag.pack(side=tk.RIGHT, fill=tk.BOTH)

        self.baslat_btn = tk.Button(
            sag, text="▶  YAYIMI BASLAT",
            font=("Segoe UI", 11, "bold"),
            bg=RENK_BASLIK, fg=RENK_BEYAZ,
            activebackground="#1B5E20", activeforeground=RENK_BEYAZ,
            bd=0, padx=20, pady=10, cursor="hand2",
            command=self._yayimi_baslat
        )
        self.baslat_btn.pack(pady=4)

        self.durdur_btn = tk.Button(
            sag, text="■  YAYIMI DURDUR",
            font=("Segoe UI", 11, "bold"),
            bg=RENK_KIRMIZI, fg=RENK_BEYAZ,
            activebackground="#8B0000", activeforeground=RENK_BEYAZ,
            bd=0, padx=20, pady=10, cursor="hand2",
            command=self._yayimi_durdur, state=tk.DISABLED
        )
        self.durdur_btn.pack(pady=4)

        # Log paneli
        log_frame = tk.LabelFrame(
            self.root, text="  Yayim Akisi  ",
            font=("Segoe UI", 10, "bold"),
            bg=RENK_BEYAZ, fg=RENK_BASLIK, bd=1, relief=tk.SOLID
        )
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 6))

        self.log_alani = scrolledtext.ScrolledText(
            log_frame, font=("Consolas", 9), wrap=tk.WORD,
            bg="#FAFAFA", fg="#222222", bd=0, padx=8, pady=8
        )
        self.log_alani.pack(fill=tk.BOTH, expand=True)
        self.log_alani.config(state=tk.DISABLED)

        self.log_alani.tag_config("sicaklik", foreground=RENK_KIRMIZI, font=("Consolas", 9, "bold"))
        self.log_alani.tag_config("nem",      foreground=RENK_MAVI,    font=("Consolas", 9, "bold"))
        self.log_alani.tag_config("durum",    foreground=RENK_TURUNCU, font=("Consolas", 9, "bold"))
        self.log_alani.tag_config("zaman",    foreground=RENK_GRI)
        self.log_alani.tag_config("sistem",   foreground=RENK_BASLIK,  font=("Consolas", 9, "italic"))

        # Status bar
        durum_bar = tk.Frame(self.root, bg=RENK_AC_GRI, height=24)
        durum_bar.pack(fill=tk.X, side=tk.BOTTOM)
        durum_bar.pack_propagate(False)
        self.status_etiket = tk.Label(
            durum_bar,
            text=f"Broker: {BROKER_ADRES}:{BROKER_PORT}  |  Client ID: {ISTEMCI_ID}  |  LWT: aktif",
            font=("Segoe UI", 8), bg=RENK_AC_GRI, fg="#555555"
        )
        self.status_etiket.pack(side=tk.LEFT, padx=10, pady=4)

    def _gosterge_karti(self, parent, baslik, deger, birim, renk, col):
        kart = tk.Frame(parent, bg=RENK_BEYAZ, bd=1, relief=tk.SOLID,
                        highlightthickness=2, highlightbackground=renk)
        kart.grid(row=0, column=col, sticky="nsew", padx=5)

        tk.Frame(kart, bg=renk, height=4).pack(fill=tk.X)

        ic = tk.Frame(kart, bg=RENK_BEYAZ, padx=15, pady=12)
        ic.pack(fill=tk.BOTH, expand=True)

        tk.Label(ic, text=baslik, font=("Segoe UI", 10, "bold"),
                 bg=RENK_BEYAZ, fg=renk).pack(anchor=tk.W)

        deger_label = tk.Label(ic, text=f"{deger}",
                                font=("Segoe UI", 18, "bold"),
                                bg=RENK_BEYAZ, fg="#222222")
        deger_label.pack(pady=4)

        alt_label = tk.Label(ic, text=birim,
                              font=("Segoe UI", 9),
                              bg=RENK_BEYAZ, fg=RENK_GRI)
        alt_label.pack(anchor=tk.W)

        return {"frame": kart, "deger": deger_label, "alt": alt_label, "renk": renk}

    # -----------------------------------------------------
    #  MQTT
    # -----------------------------------------------------
    def _mqtt_baslat(self):
        self.istemci = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION1,
            client_id=ISTEMCI_ID,
            clean_session=True
        )
        # LWT
        lwt = json.dumps({
            "durum": "OFFLINE",
            "sensor": "SISTEM",
            "kopus": "ANORMAL"
        }, ensure_ascii=False)
        self.istemci.will_set(TOPIC_DURUM, lwt, qos=QOS_DUZEYI, retain=True)

        self.istemci.on_connect    = self._on_connect
        self.istemci.on_publish    = self._on_publish
        self.istemci.on_disconnect = self._on_disconnect
        self.istemci.reconnect_delay_set(min_delay=1, max_delay=60)

        threading.Thread(target=self._mqtt_thread, daemon=True).start()

    def _mqtt_thread(self):
        try:
            self.istemci.connect(BROKER_ADRES, BROKER_PORT, keepalive=60)
            self.istemci.loop_forever()
        except (ConnectionRefusedError, OSError) as e:
            self.mesaj_kuyrugu.put({"tip": "hata", "metin": f"Broker'a baglanilamadi: {e}"})

    def _on_connect(self, istemci, kullanici_verisi, bayraklar, sonuc_kodu):
        if sonuc_kodu == 0:
            self.baglanti_durumu = True
            self.mesaj_kuyrugu.put({"tip": "baglanti", "durum": True})
            online = json.dumps({
                "durum": "ONLINE",
                "sensor": "SISTEM",
                "zaman": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }, ensure_ascii=False)
            istemci.publish(TOPIC_DURUM, online, qos=QOS_DUZEYI, retain=True)
            self.mesaj_kuyrugu.put({"tip": "log_durum", "metin": "Retained ONLINE durumu yayinlandi"})
        else:
            self.mesaj_kuyrugu.put({"tip": "hata", "metin": f"CONNACK rc={sonuc_kodu}"})

    def _on_publish(self, istemci, kullanici_verisi, mid):
        pass

    def _on_disconnect(self, istemci, kullanici_verisi, sonuc_kodu):
        self.baglanti_durumu = False
        self.mesaj_kuyrugu.put({"tip": "baglanti", "durum": False})

    # -----------------------------------------------------
    #  KONTROL
    # -----------------------------------------------------
    def _yayimi_baslat(self):
        if not self.baglanti_durumu:
            self._log("[!] Broker'a bagli degil. Yayim baslatilamiyor.\n", "sistem")
            return
        if self.yayim_aktif:
            return
        self.yayim_aktif = True
        self.baslat_btn.config(state=tk.DISABLED)
        self.durdur_btn.config(state=tk.NORMAL)
        self._log("[>>] Yayim baslatildi.\n", "sistem")
        threading.Thread(target=self._yayim_dongusu, daemon=True).start()

    def _yayimi_durdur(self):
        self.yayim_aktif = False
        self.baslat_btn.config(state=tk.NORMAL)
        self.durdur_btn.config(state=tk.DISABLED)
        self._log("[||] Yayim duraklatildi.\n", "sistem")

    def _yayim_dongusu(self):
        while self.yayim_aktif:
            self.yayim_sayaci += 1
            zaman = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # Sicaklik
            sicak_deger = round(random.uniform(20.0, 30.0), 2)
            payload = json.dumps({
                "packet_id": self.yayim_sayaci,
                "deger": sicak_deger, "birim": "C", "zaman": zaman,
                "sensor": "DHT22-SALON", "lokasyon": "salon"
            }, ensure_ascii=False)
            sonuc = self.istemci.publish(TOPIC_SICAKLIK, payload, qos=QOS_DUZEYI)
            self.mesaj_kuyrugu.put({
                "tip": "yayim", "topic": TOPIC_SICAKLIK, "deger": sicak_deger,
                "birim": "°C", "etiket": "sicaklik",
                "mid": sonuc.mid, "ok": sonuc.rc == mqtt.MQTT_ERR_SUCCESS
            })

            # Nem
            nem_deger = round(random.uniform(40.0, 60.0), 2)
            payload = json.dumps({
                "packet_id": self.yayim_sayaci,
                "deger": nem_deger, "birim": "%", "zaman": zaman,
                "sensor": "DHT22-SALON", "lokasyon": "salon"
            }, ensure_ascii=False)
            sonuc = self.istemci.publish(TOPIC_NEM, payload, qos=QOS_DUZEYI)
            self.mesaj_kuyrugu.put({
                "tip": "yayim", "topic": TOPIC_NEM, "deger": nem_deger,
                "birim": "%", "etiket": "nem",
                "mid": sonuc.mid, "ok": sonuc.rc == mqtt.MQTT_ERR_SUCCESS
            })

            # Heartbeat her 5 dongude
            if self.yayim_sayaci % 5 == 0:
                hb = json.dumps({
                    "durum": "ONLINE",
                    "uptime_dongu": self.yayim_sayaci,
                    "sensor": "SISTEM",
                    "zaman": zaman
                }, ensure_ascii=False)
                self.istemci.publish(TOPIC_DURUM, hb, qos=QOS_DUZEYI, retain=True)
                self.mesaj_kuyrugu.put({
                    "tip": "yayim", "topic": TOPIC_DURUM, "deger": "heartbeat",
                    "birim": "(retained)", "etiket": "durum",
                    "mid": 0, "ok": True
                })

            time.sleep(YAYIM_ARALIGI)

    # -----------------------------------------------------
    #  KUYRUK
    # -----------------------------------------------------
    def _kuyrugu_isle(self):
        try:
            while True:
                olay = self.mesaj_kuyrugu.get_nowait()
                self._olay_isle(olay)
        except queue.Empty:
            pass
        self.root.after(100, self._kuyrugu_isle)

    def _olay_isle(self, olay):
        tip = olay["tip"]
        if tip == "baglanti":
            if olay["durum"]:
                self.baglanti_etiketi.config(text="● BAGLI", fg="#4CAF50")
                self._log("[+] MQTT Broker'a baglanildi.\n", "sistem")
            else:
                self.baglanti_etiketi.config(text="● BAGLANTI KESILDI", fg="#FF5252")
                self._log("[!] Broker baglantisi kesildi.\n", "sistem")
        elif tip == "hata":
            self.baglanti_etiketi.config(text="● HATA", fg="#FF5252")
            self._log(f"[!] HATA: {olay['metin']}\n", "sistem")
        elif tip == "log_durum":
            self._log(f"[>>] {olay['metin']}\n", "sistem")
        elif tip == "yayim":
            self._yayim_goster(olay)

    def _yayim_goster(self, olay):
        topic = olay["topic"]
        deger = olay["deger"]
        birim = olay["birim"]
        etiket = olay["etiket"]
        mid = olay["mid"]
        ok = olay["ok"]
        zaman_str = datetime.now().strftime("%H:%M:%S")

        self.toplam_mesaj += 1

        # Kart guncelle
        if etiket == "sicaklik":
            self.sicaklik_kart["deger"].config(text=f"{deger} {birim}")
        elif etiket == "nem":
            self.nem_kart["deger"].config(text=f"{deger} {birim}")
        elif etiket == "durum":
            pass  # heartbeat - kart guncellenmiyor

        # Sayac karti
        self.sayac_kart["deger"].config(text=str(self.yayim_sayaci))

        # Log
        self.log_alani.config(state=tk.NORMAL)
        self.log_alani.insert(tk.END, f"[{zaman_str}] ", "zaman")
        self.log_alani.insert(tk.END, f"PUBLISH {topic:25s} ", etiket)
        self.log_alani.insert(tk.END, f"= {deger} {birim:6s}  ")
        if mid:
            self.log_alani.insert(tk.END, f"mid={mid}  ", "zaman")
        self.log_alani.insert(tk.END, "[OK]\n" if ok else "[ERR]\n", "zaman")
        self.log_alani.see(tk.END)
        self.log_alani.config(state=tk.DISABLED)

    def _log(self, metin, etiket=None):
        self.log_alani.config(state=tk.NORMAL)
        if etiket:
            self.log_alani.insert(tk.END, metin, etiket)
        else:
            self.log_alani.insert(tk.END, metin)
        self.log_alani.see(tk.END)
        self.log_alani.config(state=tk.DISABLED)


def main():
    root = tk.Tk()
    app = MQTTPublisherGUI(root)

    def kapatma_islemi():
        # Temiz kapanis: OFFLINE retained yayinla
        if app.istemci and app.baglanti_durumu:
            try:
                offline = json.dumps({
                    "durum": "OFFLINE",
                    "sensor": "SISTEM",
                    "zaman": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "kopus": "TEMIZ"
                }, ensure_ascii=False)
                app.istemci.publish(TOPIC_DURUM, offline, qos=QOS_DUZEYI, retain=True)
                time.sleep(0.3)
                app.istemci.disconnect()
                app.istemci.loop_stop()
            except Exception:
                pass
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", kapatma_islemi)
    root.mainloop()


if __name__ == "__main__":
    main()
