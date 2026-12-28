"""
Yol Masrafı Ajanı - 1. aşama

Komutlar:
  python ajan.py sor                      Cevaplanmamış iş günlerini sorar (14:00 görevi bunu çalıştırır)
  python ajan.py masraf [YYYY-AA]         Masraf bilgilerini hazırlar (varsayılan: geçen ay)
  python ajan.py liste [YYYY-AA]          Bir ayın kayıtlarını gösterir (varsayılan: bu ay)
  python ajan.py duzelt e|h GG.AA[.YYYY]  Bir veya birkaç günün kaydını ekler/düzeltir
                                          örn: python ajan.py duzelt e 02.12 04.12 09.12
"""

import argparse
import json
import sqlite3
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

KLASOR = Path(__file__).resolve().parent
DB_YOLU = KLASOR / "kayitlar.db"
AYAR_YOLU = KLASOR / "ayarlar.json"
CIKTI_KLASORU = KLASOR / "masraflar"

AY_ADLARI = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
             "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
GUN_ADLARI = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]

# Windows konsolunda Türkçe karakterler düzgün görünsün
if sys.stdout is not None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


# ---------------------------------------------------------------- yardımcılar

def ayarlari_oku():
    with open(AYAR_YOLU, encoding="utf-8") as f:
        return json.load(f)


def db_ac():
    con = sqlite3.connect(DB_YOLU)
    con.execute("""CREATE TABLE IF NOT EXISTS gunler (
                       tarih        TEXT PRIMARY KEY,   -- YYYY-AA-GG
                       ofis         INTEGER NOT NULL,   -- 1 = ofise gitti, 0 = gitmedi
                       kayit_zamani TEXT NOT NULL)""")
    con.execute("CREATE TABLE IF NOT EXISTS meta (anahtar TEXT PRIMARY KEY, deger TEXT NOT NULL)")
    # Ajanın ilk çalıştığı gün: bundan öncesini kendiliğinden sormaz
    con.execute("INSERT OR IGNORE INTO meta VALUES ('baslangic', ?)", (date.today().isoformat(),))
    con.commit()
    return con


def kaydet(con, gun, ofis):
    con.execute("INSERT OR REPLACE INTO gunler VALUES (?, ?, ?)",
                (gun.isoformat(), int(ofis), datetime.now().isoformat(timespec="seconds")))
    con.commit()


def ay_kayitlari(con, yil, ay):
    satirlar = con.execute("SELECT tarih, ofis FROM gunler WHERE tarih LIKE ? ORDER BY tarih",
                           (f"{yil:04d}-{ay:02d}-%",)).fetchall()
    return {date.fromisoformat(t): bool(o) for t, o in satirlar}


def is_gunleri(yil, ay):
    g = date(yil, ay, 1)
    while g.month == ay:
        if g.weekday() < 5:
            yield g
        g += timedelta(days=1)


def tarih_yaz(g):
    return g.strftime("%d.%m.%Y")


def para_yaz(tutar):
    return f"{tutar:,}".replace(",", ".")


def onceki_ay(bugun):
    son = bugun.replace(day=1) - timedelta(days=1)
    return son.year, son.month


def ay_coz(metin, varsayilan):
    if not metin:
        return varsayilan
    yil, ay = metin.split("-")
    return int(yil), int(ay)


# ------------------------------------------------------------ açılır pencereler

def _tk_kok():
    import tkinter as tk
    kok = tk.Tk()
    kok.withdraw()
    kok.attributes("-topmost", True)  # pencere diğerlerinin üstünde açılsın
    return kok


def evet_hayir_sor(baslik, mesaj):
    """True = Evet, False = Hayır, None = İptal (sonra sor)"""
    from tkinter import messagebox
    kok = _tk_kok()
    try:
        return messagebox.askyesnocancel(baslik, mesaj, parent=kok)
    finally:
        kok.destroy()


def bilgi_goster(baslik, mesaj):
    from tkinter import messagebox
    kok = _tk_kok()
    try:
        messagebox.showinfo(baslik, mesaj, parent=kok)
    finally:
        kok.destroy()


# -------------------------------------------------------------------- komutlar

def komut_sor(args):
    ayar = ayarlari_oku()
    con = db_ac()
    bugun = date.today()
    baslangic = date.fromisoformat(
        con.execute("SELECT deger FROM meta WHERE anahtar='baslangic'").fetchone()[0])

    # Akşam saatinden önce çalıştıysa bugünü henüz sorma
    son_gun = bugun if datetime.now().hour >= ayar.get("soru_saati_en_erken", 17) else bugun - timedelta(days=1)
    # Bilgisayar birkaç gün kapalı kaldıysa kaçan günleri de sor (en fazla N gün geriye)
    ilk_gun = max(baslangic, bugun - timedelta(days=ayar.get("geriye_donuk_gun", 7)))

    kayitli = {r[0] for r in con.execute("SELECT tarih FROM gunler WHERE tarih >= ?", (ilk_gun.isoformat(),))}
    sorulacak = []
    g = ilk_gun
    while g <= son_gun:
        if g.weekday() < 5 and g.isoformat() not in kayitli:
            sorulacak.append(g)
        g += timedelta(days=1)

    if not sorulacak:
        print("Cevaplanmamış gün yok.")
        return

    for g in sorulacak:
        if g == bugun:
            hangi_gun = "Bugün"
        elif g == bugun - timedelta(days=1):
            hangi_gun = f"Dün ({tarih_yaz(g)})"
        else:
            hangi_gun = f"{tarih_yaz(g)} {GUN_ADLARI[g.weekday()]}"

        cevap = evet_hayir_sor("Yol Masrafı Ajanı",
                               f"{hangi_gun} ofise gittin mi?\n\n(İptal = sonra sor)")
        if cevap is None:
            print("Kalan günler bir sonraki sefer sorulacak.")
            break
        kaydet(con, g, cevap)
        print(f"{tarih_yaz(g)}: {'ofis ✅' if cevap else 'ofis yok'}")


def masraf_bilgisi(con, ayar, yil, ay):
    """Bir ayın masraf değerleri; yılın ücreti ayarlarda yoksa None."""
    ucret = ayar["gunluk_ucret"].get(str(yil))
    if ucret is None:
        return None
    kayit = ay_kayitlari(con, yil, ay)
    ofis_gunleri = sorted(g for g, gitti in kayit.items() if gitti)
    return {
        "ofis_gunleri": ofis_gunleri,
        "ucret": ucret,
        "tutar": len(ofis_gunleri) * ucret,
        "tarih": date(yil + 1, 1, 1) if ay == 12 else date(yil, ay + 1, 1),
        "aciklama": ayar["aciklama_sablonu"].format(gun=len(ofis_gunleri)),
        "eksik": [g for g in is_gunleri(yil, ay) if g not in kayit and g <= date.today()],
    }


def komut_masraf(args):
    ayar = ayarlari_oku()
    con = db_ac()
    bugun = date.today()
    yil, ay = ay_coz(args.ay, onceki_ay(bugun))

    # Zamanlanmış görev ayın 1-7'sinde her gün çalışır; özet ayda bir kez, hafta içi gösterilir.
    # Böylece ayın 1'i hafta sonuysa (veya bilgisayar kapalıysa) sonraki iş gününe kalır.
    ozet_anahtari = f"ozet_{yil:04d}-{ay:02d}"
    if args.otomatik:
        if bugun.weekday() >= 5:
            print("Hafta sonu: özet pazartesi gösterilecek.")
            return
        if con.execute("SELECT 1 FROM meta WHERE anahtar=?", (ozet_anahtari,)).fetchone():
            print("Bu ayın özeti zaten gösterildi.")
            return

    bilgi = masraf_bilgisi(con, ayar, yil, ay)
    if bilgi is None:
        hata = (f"{yil} yılı için günlük ücret ayarlar.json dosyasında yok.\n"
                f"'gunluk_ucret' bölümüne \"{yil}\": TUTAR satırını ekle.")
        print("❌ " + hata)
        if args.bildirim:
            bilgi_goster("Yol Masrafı Ajanı", hata)
        sys.exit(1)

    ofis_gunleri, ucret, tutar = bilgi["ofis_gunleri"], bilgi["ucret"], bilgi["tutar"]
    masraf_tarihi, aciklama, eksik = bilgi["tarih"], bilgi["aciklama"], bilgi["eksik"]
    gun_sayisi = len(ofis_gunleri)

    satirlar = [
        f"📅 {AY_ADLARI[ay - 1]} {yil} yol masrafı",
        f"   Ofis günleri ({gun_sayisi}): {', '.join(str(g.day) for g in ofis_gunleri) or '-'}",
        "",
        f"   Başlık        : {ayar['baslik']}",
        f"   Masraf Grubu  : {ayar['masraf_grubu']}",
        f"   Masraf Tipi   : {ayar['masraf_tipi']}",
        f"   Proje         : {ayar['proje']}",
        f"   Tarih         : {tarih_yaz(masraf_tarihi)}",
        f"   Para Birimi   : {ayar['para_birimi']}",
        f"   Toplam Tutar  : {gun_sayisi} x {para_yaz(ucret)} = {para_yaz(tutar)} TL",
        f"   Açıklama      : {aciklama}",
    ]
    if eksik:
        satirlar += ["",
                     f"⚠️ {len(eksik)} iş günü için kayıt yok: {', '.join(str(g.day) for g in eksik)}",
                     "   Masrafı girmeden önce 'duzelt' komutuyla tamamla."]
    metin = "\n".join(satirlar)
    print(metin)

    CIKTI_KLASORU.mkdir(exist_ok=True)
    dosya = CIKTI_KLASORU / f"{yil}-{ay:02d}.txt"
    dosya.write_text(metin + "\n", encoding="utf-8")
    print(f"\n💾 Kaydedildi: {dosya}")

    if args.bildirim:
        bilgi_goster("Yol Masrafı Ajanı",
                     metin + "\n\nGirmek için masaüstündeki 'Yol Masrafım' simgesini aç, 'Masrafı gir'e bas.")

    if args.otomatik:
        con.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (ozet_anahtari, bugun.isoformat()))
        con.commit()


def komut_liste(args):
    con = db_ac()
    bugun = date.today()
    yil, ay = ay_coz(args.ay, (bugun.year, bugun.month))
    kayit = ay_kayitlari(con, yil, ay)

    print(f"📅 {AY_ADLARI[ay - 1]} {yil}")
    for g in is_gunleri(yil, ay):
        if g in kayit:
            durum = "✅ ofis" if kayit[g] else "➖ ofis yok"
        elif g <= bugun:
            durum = "❔ kayıt yok"
        else:
            continue
        print(f"   {tarih_yaz(g)} {GUN_ADLARI[g.weekday()]:<10} {durum}")
    print(f"\n   Toplam ofis günü: {sum(kayit.values())}")


def komut_duzelt(args):
    con = db_ac()
    ofis = args.cevap.lower() == "e"
    for metin in args.tarihler:
        parcalar = metin.split(".")
        try:
            gun, ay = int(parcalar[0]), int(parcalar[1])
            yil = int(parcalar[2]) if len(parcalar) > 2 else date.today().year
            g = date(yil, ay, gun)
        except (ValueError, IndexError):
            print(f"❌ Tarih anlaşılamadı: {metin} (örnek: 04.12 veya 04.12.2026)")
            continue
        kaydet(con, g, ofis)
        print(f"{tarih_yaz(g)}: {'ofis ✅' if ofis else 'ofis yok'}")


# ------------------------------------------------------------------------ main

def main():
    p = argparse.ArgumentParser(description="Yol Masrafı Ajanı")
    alt = p.add_subparsers(dest="komut", required=True)

    alt.add_parser("sor", help="Cevaplanmamış iş günlerini sor").set_defaults(fn=komut_sor)

    m = alt.add_parser("masraf", help="Masraf bilgilerini hazırla")
    m.add_argument("ay", nargs="?", help="YYYY-AA (varsayılan: geçen ay)")
    m.add_argument("--bildirim", action="store_true", help="Sonucu açılır pencerede de göster")
    m.add_argument("--otomatik", action="store_true",
                   help="Zamanlanmış görev için: hafta sonu gösterme, ayda bir kez göster")
    m.set_defaults(fn=komut_masraf)

    l = alt.add_parser("liste", help="Bir ayın kayıtlarını göster")
    l.add_argument("ay", nargs="?", help="YYYY-AA (varsayılan: bu ay)")
    l.set_defaults(fn=komut_liste)

    d = alt.add_parser("duzelt", help="Gün kaydı ekle/düzelt")
    d.add_argument("cevap", choices=["e", "h", "E", "H"], help="e = ofise gittim, h = gitmedim")
    d.add_argument("tarihler", nargs="+", help="GG.AA veya GG.AA.YYYY")
    d.set_defaults(fn=komut_duzelt)

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
