"""Yol Masrafım: ofis günleri takvimi ve PİK formunu dolduran buton."""

import calendar
import ctypes
import json
import queue
import threading
import tkinter as tk
from datetime import date
from tkinter import messagebox, simpledialog

import ajan
import pik

BASLIK = "Yol Masrafım"
YAZI = "Segoe UI"
ZEMIN = "#f5f6fa"
RENKLER = {  # durum: (arka plan, yazı)
    "gitti": ("#2e9e5b", "white"),
    "gitmedi": ("#cfd3dc", "#444a57"),
    "eksik": ("#ffd35c", "#4a3b00"),
    "bos": ("#ffffff", "#b4b9c4"),
}


class Pencere(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(BASLIK)
        self.configure(bg=ZEMIN, padx=18, pady=14)
        self.resizable(False, False)
        self.con = ajan.db_ac()
        self.kuyruk = queue.Queue()
        self.calisiyor = False
        self.hucreler = {}

        bugun = date.today()
        # Ay başında masraf girilir: ilk hafta geçen ayı göster
        self.yil, self.ay = ajan.onceki_ay(bugun) if bugun.day <= 7 else (bugun.year, bugun.month)

        ust = tk.Frame(self, bg=ZEMIN)
        ust.pack(fill="x")
        self._dugme(ust, "◀", lambda: self.ay_degistir(-1)).pack(side="left")
        self._dugme(ust, "▶", lambda: self.ay_degistir(1)).pack(side="right")
        self.ay_yazi = tk.Label(ust, bg=ZEMIN, font=(YAZI, 15, "bold"))
        self.ay_yazi.pack(expand=True)

        self.takvim = tk.Frame(self, bg=ZEMIN)
        self.takvim.pack(pady=10)

        aciklama = tk.Frame(self, bg=ZEMIN)
        aciklama.pack()
        for durum, ad in (("gitti", "Gittim"), ("gitmedi", "Gitmedim"), ("eksik", "Kayıt yok")):
            tk.Label(aciklama, bg=RENKLER[durum][0], width=2).pack(side="left", padx=(8, 4))
            tk.Label(aciklama, text=ad, bg=ZEMIN, font=(YAZI, 9)).pack(side="left")
        tk.Label(self, text="Değiştirmek için güne tıkla", bg=ZEMIN, fg="#7a8090",
                 font=(YAZI, 9)).pack(pady=(4, 0))

        self.toplam = tk.Label(self, bg=ZEMIN, font=(YAZI, 13, "bold"))
        self.toplam.pack(pady=10)
        self.gir = tk.Button(self, text="Masrafı gir", command=self.masraf_gir, bg="#ff5e3a", fg="white",
                             activebackground="#e64f2d", activeforeground="white", relief="flat",
                             font=(YAZI, 12, "bold"), pady=6, cursor="hand2")
        self.gir.pack(fill="x")
        self.durum = tk.Label(self, bg=ZEMIN, fg="#4a5060", font=(YAZI, 9), wraplength=380)
        self.durum.pack(pady=(8, 0))

        self.ay_ciz()
        # 14:00 sorusu bu pencere açıkken cevaplanmış olabilir
        self.bind("<FocusIn>", lambda e: e.widget is self and self.yenile())

    def _dugme(self, ust, metin, komut):
        return tk.Button(ust, text=metin, command=komut, relief="flat", bg=ZEMIN,
                         font=(YAZI, 12), width=3, cursor="hand2")

    # ------------------------------------------------------------ takvim

    def ay_degistir(self, yon):
        sira = self.yil * 12 + self.ay - 1 + yon
        self.yil, self.ay = sira // 12, sira % 12 + 1
        self.ay_ciz()

    def ay_ciz(self):
        for w in self.takvim.winfo_children():
            w.destroy()
        self.hucreler = {}
        for s, ad in enumerate(("Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz")):
            tk.Label(self.takvim, text=ad, bg=ZEMIN, fg="#7a8090", font=(YAZI, 9)).grid(row=0, column=s)
        for r, hafta in enumerate(calendar.Calendar().monthdatescalendar(self.yil, self.ay), start=1):
            for s, g in enumerate(hafta):
                if g.month != self.ay:
                    continue
                d = tk.Button(self.takvim, text=str(g.day), width=5, height=2, relief="flat",
                              font=(YAZI, 10), command=lambda g=g: self.gun_tikla(g))
                d.grid(row=r, column=s, padx=2, pady=2)
                self.hucreler[g] = d
        self.yenile()

    def yenile(self):
        kayit = ajan.ay_kayitlari(self.con, self.yil, self.ay)
        bugun = date.today()
        self.ay_yazi.config(text=f"{ajan.AY_ADLARI[self.ay - 1]} {self.yil}")
        for g, d in self.hucreler.items():
            if g in kayit:
                durum = "gitti" if kayit[g] else "gitmedi"
            else:
                durum = "eksik" if g <= bugun and g.weekday() < 5 else "bos"
            arka, yazi = RENKLER[durum]
            d.config(bg=arka, fg=yazi, activebackground=arka, disabledforeground=yazi,
                     state="normal" if g <= bugun else "disabled")
        bilgi = ajan.masraf_bilgisi(self.con, ajan.ayarlari_oku(), self.yil, self.ay)
        if bilgi:
            self.toplam.config(text=f"{len(bilgi['ofis_gunleri'])} gün × {ajan.para_yaz(bilgi['ucret'])} = "
                                    f"{ajan.para_yaz(bilgi['tutar'])} TL")
        else:
            self.toplam.config(text=f"{sum(kayit.values())} gün ({self.yil} ücreti girilmedi)")

    def gun_tikla(self, g):
        gitti = ajan.ay_kayitlari(self.con, self.yil, self.ay).get(g)
        ajan.kaydet(self.con, g, not gitti)
        self.yenile()

    # ------------------------------------------------------------ masraf

    def ucret_sor(self):
        ucret = simpledialog.askinteger(BASLIK, f"{self.yil} yılının günlük yol ücreti kaç TL?",
                                        parent=self, minvalue=1)
        if ucret:
            ayar = ajan.ayarlari_oku()
            ayar["gunluk_ucret"][str(self.yil)] = ucret
            ajan.AYAR_YOLU.write_text(json.dumps(ayar, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf-8")
            self.yenile()
        return ucret

    def masraf_gir(self):
        if self.calisiyor:
            return
        ayar = ajan.ayarlari_oku()
        if str(self.yil) not in ayar["gunluk_ucret"]:
            if not self.ucret_sor():
                return
            ayar = ajan.ayarlari_oku()
        bilgi = ajan.masraf_bilgisi(self.con, ayar, self.yil, self.ay)
        if not bilgi["ofis_gunleri"]:
            messagebox.showinfo(BASLIK, "Bu ay için ofis günü yok, girilecek masraf da yok.", parent=self)
            return

        uyari = []
        if date.today() < bilgi["tarih"]:
            uyari.append("Bu ay henüz bitmedi, tutar değişebilir.")
        if bilgi["eksik"]:
            uyari.append("Kayıt olmayan iş günleri var: " + ", ".join(str(g.day) for g in bilgi["eksik"]))
        if uyari and not messagebox.askyesno(BASLIK, "\n".join(uyari) + "\n\nYine de form doldurulsun mu?",
                                             icon="warning", default="no", parent=self):
            return

        alanlar = [
            ("Başlık", ayar["baslik"]),
            ("Masraf Grubu", ayar["masraf_grubu"]),
            ("Masraf Tipi", ayar["masraf_tipi"]),
            ("Proje", ayar["proje"]),
            ("Tarih", bilgi["tarih"].isoformat()),
            ("Para Birimi", ayar["para_birimi"]),
            ("Toplam Tutar", str(bilgi["tutar"])),
            ("Açıklama", bilgi["aciklama"]),
        ]
        self.baslat(alanlar, bilgi["tarih"], zorla=False)

    def baslat(self, alanlar, tarih, zorla):
        self.calisiyor = True
        self.gir.config(state="disabled", text="Dolduruluyor…")

        def is_parcacigi():
            try:
                pik.doldur(alanlar, ajan.AY_ADLARI[tarih.month - 1], tarih.year,
                           lambda m: self.kuyruk.put(("bilgi", m)), zorla)
                self.kuyruk.put(("tamam", None))
            except pik.ZatenVar:
                self.kuyruk.put(("zaten_var", None))
            except pik.PikHatasi as e:
                self.kuyruk.put(("hata", str(e)))
            except Exception as e:
                self.kuyruk.put(("hata", f"Beklenmeyen hata: {e}"))

        threading.Thread(target=is_parcacigi, daemon=True).start()
        self.dinle(alanlar, tarih)

    def dinle(self, alanlar, tarih):
        while not self.kuyruk.empty():
            tur, metin = self.kuyruk.get()
            if tur == "bilgi":
                self.durum.config(text=metin)
                continue
            self.calisiyor = False
            self.gir.config(state="normal", text="Masrafı gir")
            if tur == "tamam":
                self.durum.config(text="✅ Form dolu. Edge'de kontrol et, önce Ekle'ye sonra Kaydet'e bas.")
            elif tur == "hata":
                self.durum.config(text="")
                messagebox.showerror(BASLIK, metin, parent=self)
            else:
                self.durum.config(text="Bu ayın masrafı PİK'te zaten var.")
                if messagebox.askyesno(BASLIK, f"PİK'te {ajan.AY_ADLARI[tarih.month - 1]} {tarih.year} tarihli bir "
                                       "yol masrafı zaten var.\n\nYine de yeni form doldurulsun mu?",
                                       icon="warning", default="no", parent=self):
                    self.baslat(alanlar, tarih, zorla=True)
            return
        self.after(200, self.dinle, alanlar, tarih)


if __name__ == "__main__":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # yazılar bulanık olmasın
    except (AttributeError, OSError):
        pass
    Pencere().mainloop()
