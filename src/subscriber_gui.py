# -*- coding: utf-8 -*-
"""
=============================================================
  COE214 - Bilgisayar Aglari Donem Projesi
  MQTT Tabanli Akilli Ev Izleme Sistemi
  Abone (Subscriber) - Grafiksel Arayuz (Tkinter)

  Ogrenciler : Ahmet Akin & Mustafa Talha Akgul
  Universite : ISTUN
  Ders       : COE214 Bilgisayar Aglari
=============================================================

Bu uygulama subscriber.py'nin grafiksel arayuz versiyonudur.
- Canli sicaklik / nem gostergeleri
- Sistem durumu (ONLINE / OFFLINE)
- Mesaj log paneli (renkli)
- Topic basina mesaj sayaclari
- Tek SUBSCRIBE paketi ile istun/ev/# wildcard abonelik
"""

import paho.mqtt.client as mqtt
import json
import threading
import queue
from datetime import datetime
from collections import Counter
import tkinter as tk
from tkinter import ttk, scrolledtext

# =========================================================
#  BROKER / TOPIC YAPILANDIRMASI
# =========================================================
BROKER_ADRES  = "localhost"
BROKER_PORT   = 1883
ISTEMCI_ID    = "istun_subscriber_gui"
TOPIC_WILDCARD = "istun/ev/#"
QOS_DUZEYI     = 1

# Renk paleti
RENK_ARKAPLAN   = "#F4F6F9"
RENK_BASLIK     = "#1A3A6C"
RENK_BEYAZ      = "#FFFFFF"
RENK_YESIL      = "#2E7D32"
RENK_KIRMIZI    = "#B71C1C"
RENK_TURUNCU    = "#E65100"
RENK_MAVI       = "#1565C0"
RENK_GRI        = "#666666"
RENK_AC_GRI     = "#E0E0E0"


class MQTTSubscriberGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("MQTT Subscriber - Akilli Ev Izleme | ISTUN COE214")
        self.root.geometry("720x540")
        self.root.configure(bg=RENK_ARKAPLAN)
        self.root.minsize(680, 500)

        # Thread-safe iletisim
        self.mesaj_kuyrugu = queue.Queue()
        self.istemci = None
        self.baglanti_durumu = False
        self.istatistik = Counter()
        self.toplam_mesaj = 0
        self.baslama_zamani = None

        self._arayuz_olustur()
        self._mqtt_baslat()

        # Periodik olarak kuyrugu kontrol et (GUI thread'inde)
        self.root.after(100, self._kuyrugu_isle)

    # -----------------------------------------------------
    #  ARAYUZ OLUSTURMA
    # -----------------------------------------------------
    def _arayuz_olustur(self):
        # Ust banner
        banner = tk.Frame(self.root, bg=RENK_BASLIK, height=52)
        banner.pack(fill=tk.X)
        banner.pack_propagate(False)

        tk.Label(
            banner, text="MQTT Subscriber",
            font=("Segoe UI", 13, "bold"),
            bg=RENK_BASLIK, fg=RENK_BEYAZ
        ).pack(side=tk.LEFT, padx=12, pady=6)

        tk.Label(
            banner, text="ISTUN COE214",
            font=("Segoe UI", 9, "italic"),
            bg=RENK_BASLIK, fg="#CCDBEE"
        ).pack(side=tk.LEFT, padx=4, pady=14)

        # Baglanti durumu (sag ust)
        self.baglanti_etiketi = tk.Label(
            banner, text="● BAGLANIYOR...",
            font=("Segoe UI", 11, "bold"),
            bg=RENK_BASLIK, fg="#FFC107"
        )
        self.baglanti_etiketi.pack(side=tk.RIGHT, padx=20)

        # Orta panel: kartlar
        kart_panel = tk.Frame(self.root, bg=RENK_ARKAPLAN)
        kart_panel.pack(fill=tk.X, padx=10, pady=8)

        self.sicaklik_kart = self._gosterge_karti_yap(
            kart_panel, "SICAKLIK", "--.--", "°C", RENK_KIRMIZI, 0
        )
        self.nem_kart = self._gosterge_karti_yap(
            kart_panel, "NEM", "--.--", "%", RENK_MAVI, 1
        )
        self.durum_kart = self._gosterge_karti_yap(
            kart_panel, "SISTEM DURUMU", "BEKLENIYOR", "", RENK_GRI, 2
        )

        for i in range(3):
            kart_panel.grid_columnconfigure(i, weight=1)

        # Topic ve istatistik bilgi paneli
        bilgi_frame = tk.Frame(self.root, bg=RENK_ARKAPLAN)
        bilgi_frame.pack(fill=tk.X, padx=10, pady=(0, 6))

        # Topic bilgi kutusu
        topic_kutu = tk.LabelFrame(
            bilgi_frame, text="  Abonelik (Wildcard Subscription)  ",
            font=("Segoe UI", 10, "bold"),
            bg=RENK_BEYAZ, fg=RENK_BASLIK, bd=1, relief=tk.SOLID,
            padx=12, pady=8
        )
        topic_kutu.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        tk.Label(
            topic_kutu, text=f"Topic Filter: {TOPIC_WILDCARD}",
            font=("Consolas", 11, "bold"),
            bg=RENK_BEYAZ, fg=RENK_TURUNCU
        ).pack(anchor=tk.W)
        tk.Label(
            topic_kutu, text="QoS = 1  |  Tek SUBSCRIBE paketi 3 topic'i dinler:",
            font=("Segoe UI", 9), bg=RENK_BEYAZ, fg=RENK_GRI
        ).pack(anchor=tk.W, pady=(4, 2))
        tk.Label(
            topic_kutu,
            text="  • istun/ev/sicaklik\n  • istun/ev/nem\n  • istun/ev/durum",
            font=("Consolas", 9), bg=RENK_BEYAZ, fg="#333333", justify=tk.LEFT
        ).pack(anchor=tk.W)

        # Istatistik kutusu
        stat_kutu = tk.LabelFrame(
            bilgi_frame, text="  Mesaj Istatistikleri  ",
            font=("Segoe UI", 10, "bold"),
            bg=RENK_BEYAZ, fg=RENK_BASLIK, bd=1, relief=tk.SOLID,
            padx=12, pady=8
        )
        stat_kutu.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.stat_etiket = tk.Label(
            stat_kutu, text="Toplam: 0\nSicaklik: 0  |  Nem: 0  |  Durum: 0",
            font=("Segoe UI", 10), bg=RENK_BEYAZ, fg="#333333", justify=tk.LEFT
        )
        self.stat_etiket.pack(anchor=tk.W)

        # Log paneli
        log_frame = tk.LabelFrame(
            self.root, text="  Mesaj Akisi  ",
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

        # Renk etiketleri (tag'ler)
        self.log_alani.tag_config("sicaklik", foreground=RENK_KIRMIZI, font=("Consolas", 9, "bold"))
        self.log_alani.tag_config("nem",      foreground=RENK_MAVI,    font=("Consolas", 9, "bold"))
        self.log_alani.tag_config("durum",    foreground=RENK_TURUNCU, font=("Consolas", 9, "bold"))
        self.log_alani.tag_config("retained", foreground="#9C27B0",    font=("Consolas", 9, "italic"))
        self.log_alani.tag_config("zaman",    foreground=RENK_GRI)
        self.log_alani.tag_config("sistem",   foreground=RENK_YESIL,  font=("Consolas", 9, "italic"))

        # Alt status bar
        durum_bar = tk.Frame(self.root, bg=RENK_AC_GRI, height=24)
        durum_bar.pack(fill=tk.X, side=tk.BOTTOM)
        durum_bar.pack_propagate(False)
        self.status_etiket = tk.Label(
            durum_bar,
            text=f"Broker: {BROKER_ADRES}:{BROKER_PORT}  |  Client ID: {ISTEMCI_ID}",
            font=("Segoe UI", 8), bg=RENK_AC_GRI, fg="#555555"
        )
        self.status_etiket.pack(side=tk.LEFT, padx=10, pady=4)

    def _gosterge_karti_yap(self, parent, baslik, deger, birim, renk, col):
        """Bir gosterge karti olusturur (sicaklik / nem / durum)."""
        kart = tk.Frame(parent, bg=RENK_BEYAZ, bd=1, relief=tk.SOLID,
                        highlightthickness=2, highlightbackground=renk)
        kart.grid(row=0, column=col, sticky="nsew", padx=5)

        # Renkli ust serit
        tk.Frame(kart, bg=renk, height=4).pack(fill=tk.X)

        ic = tk.Frame(kart, bg=RENK_BEYAZ, padx=15, pady=12)
        ic.pack(fill=tk.BOTH, expand=True)

        tk.Label(ic, text=baslik, font=("Segoe UI", 10, "bold"),
                 bg=RENK_BEYAZ, fg=renk).pack(anchor=tk.W)

        deger_label = tk.Label(ic, text=f"{deger} {birim}",
                                font=("Segoe UI", 18, "bold"),
                                bg=RENK_BEYAZ, fg="#222222")
        deger_label.pack(pady=4)

        zaman_label = tk.Label(ic, text="Son guncelleme: --:--:--",
                                font=("Segoe UI", 8),
                                bg=RENK_BEYAZ, fg=RENK_GRI)
        zaman_label.pack(anchor=tk.W)

        return {"frame": kart, "deger": deger_label, "zaman": zaman_label,
                "renk": renk, "birim": birim}

    # -----------------------------------------------------
    #  MQTT THREAD
    # -----------------------------------------------------
    def _mqtt_baslat(self):
        self.istemci = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION1,
            client_id=ISTEMCI_ID,
            clean_session=True
        )
        self.istemci.on_connect    = self._on_connect
        self.istemci.on_subscribe  = self._on_subscribe
        self.istemci.on_message    = self._on_message
        self.istemci.on_disconnect = self._on_disconnect
        self.istemci.reconnect_delay_set(min_delay=1, max_delay=60)

        # Baglanti ve loop ayri thread'de
        threading.Thread(target=self._mqtt_thread, daemon=True).start()

    def _mqtt_thread(self):
        try:
            self.istemci.connect(BROKER_ADRES, BROKER_PORT, keepalive=60)
            self.istemci.loop_forever()
        except (ConnectionRefusedError, OSError) as e:
            self.mesaj_kuyrugu.put({
                "tip": "hata",
                "metin": f"Broker'a baglanilamadi: {e}",
            })

    def _on_connect(self, istemci, kullanici_verisi, bayraklar, sonuc_kodu):
        if sonuc_kodu == 0:
            self.baglanti_durumu = True
            self.baslama_zamani = datetime.now()
            self.mesaj_kuyrugu.put({"tip": "baglanti", "durum": True})
            istemci.subscribe(TOPIC_WILDCARD, qos=QOS_DUZEYI)
        else:
            self.mesaj_kuyrugu.put({
                "tip": "hata",
                "metin": f"CONNACK return code: {sonuc_kodu}"
            })

    def _on_subscribe(self, istemci, kullanici_verisi, mid, granted_qos):
        self.mesaj_kuyrugu.put({
            "tip": "suback",
            "mid": mid,
            "qos": granted_qos
        })

    def _on_disconnect(self, istemci, kullanici_verisi, sonuc_kodu):
        self.baglanti_durumu = False
        self.mesaj_kuyrugu.put({"tip": "baglanti", "durum": False})

    def _on_message(self, istemci, kullanici_verisi, mesaj):
        try:
            veri = json.loads(mesaj.payload.decode("utf-8"))
        except json.JSONDecodeError:
            veri = {"ham": mesaj.payload.decode("utf-8", errors="replace")}
        self.mesaj_kuyrugu.put({
            "tip": "mesaj",
            "topic": mesaj.topic,
            "veri": veri,
            "qos": mesaj.qos,
            "retain": mesaj.retain,
            "zaman": datetime.now()
        })

    # -----------------------------------------------------
    #  KUYRUK ISLEME (GUI THREAD)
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
                self.baglanti_etiketi.config(
                    text="● BAGLI", fg="#4CAF50"
                )
                self._log("[+] MQTT Broker'a baglanildi. SUBSCRIBE gonderildi.\n",
                          "sistem")
            else:
                self.baglanti_etiketi.config(
                    text="● BAGLANTI KESILDI", fg="#FF5252"
                )
                self._log("[!] Broker baglantisi kesildi.\n", "sistem")
        elif tip == "suback":
            qos_str = ", ".join(str(q) for q in olay["qos"])
            self._log(
                f"[<<] SUBACK alindi | mid={olay['mid']} | Granted QoS=[{qos_str}]\n",
                "sistem"
            )
        elif tip == "hata":
            self.baglanti_etiketi.config(text="● HATA", fg="#FF5252")
            self._log(f"[!] HATA: {olay['metin']}\n", "sistem")
        elif tip == "mesaj":
            self._mesaj_goster(olay)

    def _mesaj_goster(self, olay):
        topic = olay["topic"]
        veri = olay["veri"]
        retain_bayrak = olay["retain"]
        qos = olay["qos"]
        zaman_str = olay["zaman"].strftime("%H:%M:%S")

        self.toplam_mesaj += 1
        self.istatistik[topic] += 1

        # Kart guncelle
        if topic.endswith("sicaklik"):
            deger = veri.get("deger", "?")
            birim = veri.get("birim", "C")
            self.sicaklik_kart["deger"].config(text=f"{deger} °{birim}")
            self.sicaklik_kart["zaman"].config(text=f"Son guncelleme: {zaman_str}")
            self._log_yaz(zaman_str, topic, f"{deger} °{birim}", qos, retain_bayrak,
                          veri.get("sensor", ""), "sicaklik")

        elif topic.endswith("nem"):
            deger = veri.get("deger", "?")
            birim = veri.get("birim", "%")
            self.nem_kart["deger"].config(text=f"{deger} {birim}")
            self.nem_kart["zaman"].config(text=f"Son guncelleme: {zaman_str}")
            self._log_yaz(zaman_str, topic, f"{deger} {birim}", qos, retain_bayrak,
                          veri.get("sensor", ""), "nem")

        elif topic.endswith("durum"):
            durum_metin = veri.get("durum", "?")
            renk = RENK_YESIL if durum_metin == "ONLINE" else RENK_KIRMIZI
            self.durum_kart["deger"].config(text=durum_metin, fg=renk)
            self.durum_kart["zaman"].config(text=f"Son guncelleme: {zaman_str}")
            self._log_yaz(zaman_str, topic, durum_metin, qos, retain_bayrak,
                          "SISTEM", "durum")

        # Istatistik etiketini guncelle
        sicak = self.istatistik.get("istun/ev/sicaklik", 0)
        nem   = self.istatistik.get("istun/ev/nem", 0)
        durum = self.istatistik.get("istun/ev/durum", 0)
        self.stat_etiket.config(
            text=f"Toplam: {self.toplam_mesaj}\n"
                 f"Sicaklik: {sicak}  |  Nem: {nem}  |  Durum: {durum}"
        )

    def _log_yaz(self, zaman, topic, deger, qos, retain, sensor, etiket):
        """Log paneline renkli bir satir yazar."""
        self.log_alani.config(state=tk.NORMAL)

        self.log_alani.insert(tk.END, f"[{zaman}] ", "zaman")
        self.log_alani.insert(tk.END, f"{topic:25s} ", etiket)
        self.log_alani.insert(tk.END, f"= {deger:12s}  ")
        self.log_alani.insert(tk.END, f"QoS:{qos} ", "zaman")
        if retain:
            self.log_alani.insert(tk.END, "[RETAINED] ", "retained")
        if sensor:
            self.log_alani.insert(tk.END, f"({sensor})", "zaman")
        self.log_alani.insert(tk.END, "\n")

        # Otomatik kaydir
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
    app = MQTTSubscriberGUI(root)

    def kapatma_islemi():
        if app.istemci:
            try:
                app.istemci.disconnect()
                app.istemci.loop_stop()
            except Exception:
                pass
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", kapatma_islemi)
    root.mainloop()


if __name__ == "__main__":
    main()
