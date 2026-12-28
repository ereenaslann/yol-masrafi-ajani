# Yol Masrafı Ajanı – Kurulum

## 1. Python'u kur
python.org'dan Python 3.11 veya üstünü kur. Ek kütüphane gerekmiyor.

## 2. Dosyaları yerleştir
Bütün dosyaları kalıcı bir klasöre koy, örneğin `C:\masraf-ajani`. Klasörü sonradan taşırsan
`kur.bat` dosyasını yeniden çalıştır.

## 3. Kur
`kur.bat` dosyasına çift tıkla. Şunları oluşturur:

- `ayarlar.json` (yoksa, `ayarlar.ornek.json` dosyasından)
- Masaüstünde **Yol Masrafım** simgesi
- `YolMasrafi-GunlukSoru` görevi: hafta içi her gün 14:00'te ofise gidip gitmediğini sorar
- `YolMasrafi-AylikOzet` görevi: ayın 1-7'si arasında her gün 09:30'da bakar, özeti ayda bir kez,
  ayın ilk iş gününde gösterir. Ayın 1'i hafta sonuysa pazartesiye kalır.

Bilgisayar o saatte kapalıysa görev, açıldığında çalışır.

## 4. Ayarları düzelt
`ayarlar.json` dosyasında proje adını, açıklamayı ve günlük ücreti kendine göre değiştir.
Soru saatini değiştirmek için `soru_saati_en_erken` değerini değiştirip `kur.bat` dosyasını yeniden çalıştır.

## Yol Masrafım uygulaması
Takvimde güne tıklayıp düzeltirsin. Ajan yalnızca ilk çalıştığı günden sonrasını sorar, ayın önceki
günlerini buradan işaretle.

**Masrafı gir**, Edge'de PİK'i açıp formu doldurur. Girişi, Ekle'yi ve Kaydet'i sen yaparsın.

Yeni yılın ücreti ayarlarda yoksa, o yılın masrafını girerken uygulama sorar ve kaydeder. Ücret, ofise
gidilen günün yılına göre seçilir: Aralık 2026 masrafı 1 Ocak'ta girilse bile 2026 ücretiyle hesaplanır.

## Komutlar (isteğe bağlı)

| Komut | Ne yapar |
|---|---|
| `py ajan.py liste [2026-11]` | Bir ayın kayıtlarını gösterir (varsayılan: bu ay) |
| `py ajan.py masraf [2026-12]` | Bir ayın masrafını hazırlar (varsayılan: geçen ay) |
| `py ajan.py duzelt e 02.12 04.12` | Bu günlerde ofise gittim diye kaydeder |
| `py ajan.py duzelt h 17.12` | Bu gün ofise gitmedim diye kaydeder |

## Oluşan dosyalar
- `kayitlar.db` → ofis günlerinin kaydı
- `masraflar\2026-12.txt` → her ayın masraf özeti
- `%USERPROFILE%\.masraf-ajani\tarayici` → ajanın Edge profili, PİK oturumu burada durur

PİK'in sayfası değişir ve form dolmazsa `doldur.js` dosyasının güncellenmesi gerekir.

## Kaldırma
Görev Zamanlayıcı'dan iki `YolMasrafi-` görevini, masaüstü simgesini, program klasörünü ve
`%USERPROFILE%\.masraf-ajani` klasörünü sil.
