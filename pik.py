"""
PİK masraf formunu Edge'de açıp doldurur. Ekle ve Kaydet'e basmaz; girişi kullanıcı yapar.

Edge, ajana ait ayrı bir profille açılır ve yalnızca bu bilgisayardan erişilen
hata ayıklama bağlantısı (DevTools) üzerinden yönetilir. Ek kütüphane gerekmez.
"""

import base64
import json
import os
import socket
import struct
import subprocess
import time
import urllib.request
from pathlib import Path

ADRES = "https://pik.pikonline.net/"
MASRAF_SAYFASI = "#/request/expense-request"
# Oturum bilgisi burada durur: kullanıcı klasörü, diğer kullanıcılara kapalı
PROFIL = Path.home() / ".masraf-ajani" / "tarayici"
GIRIS_BEKLEME_SN = 300
EDGE_YOLLARI = [Path(os.environ.get(k, "C:\\")) / "Microsoft/Edge/Application/msedge.exe"
                for k in ("ProgramFiles(x86)", "ProgramFiles")]


class PikHatasi(Exception):
    pass


class ZatenVar(Exception):
    """Bu ayın masrafı listede görünüyor."""


class _Sayfa:
    """Tek bir sekmeye bağlanan küçük DevTools (WebSocket) istemcisi."""

    def __init__(self, ws_url):
        adres, yol = ws_url[len("ws://"):].split("/", 1)
        host, port = adres.rsplit(":", 1)
        self.s = socket.create_connection((host, int(port)), timeout=60)
        anahtar = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall((f"GET /{yol} HTTP/1.1\r\nHost: {adres}\r\nUpgrade: websocket\r\n"
                        f"Connection: Upgrade\r\nSec-WebSocket-Key: {anahtar}\r\n"
                        "Sec-WebSocket-Version: 13\r\n\r\n").encode())
        self.tampon = b""
        while b"\r\n\r\n" not in self.tampon:
            self._al()
        bas, self.tampon = self.tampon.split(b"\r\n\r\n", 1)
        if b" 101 " not in bas.split(b"\r\n")[0]:
            raise PikHatasi("Tarayıcıya bağlanılamadı.")
        self.no = 0

    def _al(self):
        parca = self.s.recv(65536)
        if not parca:
            raise ConnectionError("Tarayıcı kapandı")
        self.tampon += parca

    def _oku(self, n):
        while len(self.tampon) < n:
            self._al()
        veri, self.tampon = self.tampon[:n], self.tampon[n:]
        return veri

    def _cerceve_gonder(self, kod, veri):
        n = len(veri)
        if n < 126:
            bas = struct.pack("!BB", 0x80 | kod, 0x80 | n)
        elif n < 65536:
            bas = struct.pack("!BBH", 0x80 | kod, 0x80 | 126, n)
        else:
            bas = struct.pack("!BBQ", 0x80 | kod, 0x80 | 127, n)
        maske = os.urandom(4)
        self.s.sendall(bas + maske + bytes(b ^ maske[i % 4] for i, b in enumerate(veri)))

    def _mesaj_oku(self):
        toplam = b""
        while True:
            b1, b2 = self._oku(2)
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack("!H", self._oku(2))[0]
            elif n == 127:
                n = struct.unpack("!Q", self._oku(8))[0]
            veri = self._oku(n)
            kod = b1 & 0x0F
            if kod == 8:
                raise ConnectionError("Tarayıcı kapandı")
            if kod == 9:
                self._cerceve_gonder(10, veri)
            elif kod in (0, 1):
                toplam += veri
                if b1 & 0x80:
                    return json.loads(toplam)

    def komut(self, ad, **parametreler):
        self.no += 1
        self._cerceve_gonder(1, json.dumps(
            {"id": self.no, "method": ad, "params": parametreler}).encode())
        while True:
            m = self._mesaj_oku()
            if m.get("id") == self.no:
                if "error" in m:
                    raise PikHatasi(m["error"].get("message", "Tarayıcı hatası"))
                return m["result"]

    def js(self, kod):
        r = self.komut("Runtime.evaluate", expression=kod, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in r:
            raise PikHatasi("Sayfada hata oluştu, tekrar dene.")
        return r["result"].get("value")

    def kapat(self):
        self.s.close()


def _json_al(port, yol):
    # Yerel adres: şirket vekil sunucusuna (proxy) gitmesin
    acici = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with acici.open(f"http://127.0.0.1:{port}{yol}", timeout=5) as r:
        return json.load(r)


def _calisan_port():
    try:
        port = int((PROFIL / "DevToolsActivePort").read_text().split()[0])
        _json_al(port, "/json/version")
        return port
    except (OSError, ValueError, IndexError):
        return None


def _sayfa_bul(port):
    for s in _json_al(port, "/json/list"):
        if s.get("type") == "page" and s.get("url", "").startswith(ADRES):
            return s
    return None


def _sayfa_ac():
    edge = next((y for y in EDGE_YOLLARI if y.exists()), None)
    if edge is None:
        raise PikHatasi("Microsoft Edge bulunamadı.")
    port = _calisan_port()
    if port is None or _sayfa_bul(port) is None:
        PROFIL.mkdir(parents=True, exist_ok=True)
        subprocess.Popen([str(edge), "--remote-debugging-port=0", f"--user-data-dir={PROFIL}",
                          "--no-first-run", "--no-default-browser-check", ADRES])
    son = time.time() + 40
    while time.time() < son:
        port = _calisan_port()
        s = _sayfa_bul(port) if port else None
        if s:
            sayfa = _Sayfa(s["webSocketDebuggerUrl"])
            sayfa.komut("Page.bringToFront")
            return sayfa
        time.sleep(0.5)
    raise PikHatasi("Edge açıldı ama ajan ona bağlanamadı.\n"
                    "Ajanın açtığı Edge pencerelerini kapatıp tekrar dene.")


def _giris_bekle(sayfa, bildir):
    """Giriş yapılmış bir sayfa görünene kadar bekler."""
    son = time.time() + GIRIS_BEKLEME_SN
    soylendi = False
    while time.time() < son:
        durum = sayfa.js("""(() => {
            if (location.hash.includes('/auth/')) return 'giris';
            return document.querySelector('a[href="#/request"]') ? 'icerde' : 'yukleniyor';
        })()""")
        if durum == "icerde":
            return
        if durum == "giris" and not soylendi:
            bildir("Açılan Edge penceresinde PİK'e giriş yap, devamını ben hallederim…")
            soylendi = True
        time.sleep(1)
    raise PikHatasi("PİK'e giriş yapılmadı. Giriş yapıp tekrar dene.")


def doldur(alanlar, ay_adi, yil, bildir, zorla=False):
    """alanlar: [(alan adı, değer), ...]; ay_adi/yil: masraf tarihinin ayı (aynı kayıt kontrolü için)"""
    try:
        bildir("Edge açılıyor…")
        sayfa = _sayfa_ac()
        try:
            bildir("PİK yükleniyor…")
            _giris_bekle(sayfa, bildir)
            bildir("Form dolduruluyor…")
            sayfa.js(f"location.hash = '{MASRAF_SAYFASI}'")
            time.sleep(2)
            kod = (Path(__file__).resolve().parent / "doldur.js").read_text(encoding="utf-8")
            kod = kod[kod.index("async (alanlar"):].strip()
            secenek = {"ay": ay_adi, "yil": yil, "zorla": zorla}
            sonuc = sayfa.js(f"({kod})({json.dumps(alanlar)}, {json.dumps(secenek)})") or {}
        finally:
            sayfa.kapat()
    except OSError as e:  # bağlantı koptu / zaman aşımı
        raise PikHatasi("Tarayıcıyla bağlantı koptu. Tekrar dene.") from e

    if sonuc.get("durum") == "zaten_var":
        raise ZatenVar()
    if sonuc.get("durum") != "tamam":
        raise PikHatasi((sonuc.get("mesaj") or "Form doldurulamadı.") +
                        "\nSayfayı yenileyip (gerekirse yeniden giriş yapıp) tekrar dene.")
