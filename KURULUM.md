# Yol Masrafı Ajanı – Kurulum

## 1. Python'u kur
- python.org'dan Python 3.11 veya üstünü indir.
- Kurulumda **"Add python.exe to PATH"** kutusunu işaretle.
- Ek kütüphane gerekmiyor: program sadece Python'un kendi parçalarını kullanıyor.

## 2. Dosyaları yerleştir
`C:\masraf-ajani` klasörünü oluştur, içine şu iki dosyayı koy:
- `ajan.py`
- `ayarlar.json`

> Klasör yolunda boşluk olmasın, aşağıdaki komutlar böyle daha kolay çalışıyor.

## 3. Elle dene
CMD'yi aç:

```
cd C:\masraf-ajani
python ajan.py sor
```

"Bugün ofise gittin mi?" penceresi açılmalı (saat 17:00'den sonra denersen).

Diğer komutlar:

| Komut | Ne yapar |
|---|---|
| `python ajan.py liste` | Bu ayın kayıtlarını gösterir |
| `python ajan.py liste 2026-11` | Belirli bir ayın kayıtlarını gösterir |
| `python ajan.py masraf` | Geçen ayın masraf bilgilerini hazırlar |
| `python ajan.py masraf 2026-12` | Belirli bir ayın masrafını hazırlar |
| `python ajan.py duzelt e 02.12 04.12 09.12` | Bu günlerde ofise gittim diye kaydeder |
| `python ajan.py duzelt h 17.12` | Bu gün ofise gitmedim diye kaydeder |

## 4. Aralık'ın geçmiş günlerini gir
Ajan sadece ilk çalıştığı günden itibaren soru sorar. Aralık'ta bugüne kadar ofise
gittiğin günleri bir kere elle ekle, örneğin:

```
python ajan.py duzelt e 02.12 04.12 09.12 11.12 16.12 18.12 23.12
```

Sonra `python ajan.py liste` ile kontrol et.

## 5. Otomatik görevler (kurulu)
Görev Zamanlayıcı'da iki görev var:

- `YolMasrafi-GunlukSoru`: hafta içi her gün 14:00'de `ajan.py sor` çalıştırır.
- `YolMasrafi-AylikOzet`: ayın 1-7'si arasında her gün 09:30'da
  `ajan.py masraf --bildirim --otomatik` çalıştırır. Özet ayda bir kez, ayın ilk iş gününde
  görünür: ayın 1'i hafta sonuysa pazartesiye kalır.

Bilgisayar o saatte kapalıysa görev, açıldığında çalışır.
Soru saatini değiştirirsen hem görevi hem `ayarlar.json` içindeki `soru_saati_en_erken` değerini değiştir.

## 6. Yeni yılda zam gelince
`ayarlar.json` dosyasını aç, `gunluk_ucret` bölümüne yeni yılı ekle:

```json
"gunluk_ucret": {
  "2026": 200,
  "2027": 250
}
```

Ücret, ofise gidilen günün yılına göre seçilir: Aralık 2026 masrafı (1 Ocak'ta girilse
bile) 2026 ücretiyle hesaplanır.

## Proje değişirse
`ayarlar.json` içindeki `"proje"` satırını değiştirmen yeterli.

## Dosyalar
- `kayitlar.db` → ofis günlerinin tutulduğu SQLite veritabanı (ilk çalıştırmada oluşur)
- `masraflar\2026-12.txt` → her ayın hazırlanmış masraf özeti

## Yol Masrafım penceresi
Masaüstündeki "Yol Masrafım" simgesi `pencere.pyw` dosyasını açar: takvimde güne tıklayıp düzeltirsin,
"Masrafı gir" Edge'de PİK'i açıp formu doldurur. Girişi, Ekle'yi ve Kaydet'i sen yaparsın.

- `pik.py`, `doldur.js` → PİK formunu dolduran kısım (PİK'in sayfası değişirse burası güncellenir)
- `%USERPROFILE%\.masraf-ajani\tarayici` → ajanın Edge profili, PİK oturumu burada durur
