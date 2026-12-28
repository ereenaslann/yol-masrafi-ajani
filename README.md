# Yol Masrafı Ajanı

Ofise gittiğin günleri tutan, ay sonunda yol masrafını hesaplayan ve PİK'teki masraf formunu
dolduran küçük bir Windows programı. Ek kütüphane gerekmez; Python ve Microsoft Edge yeterlidir.

## Ne yapar?

- **Günlük soru:** Hafta içi her gün 14:00'te "Bugün ofise gittin mi?" diye sorar. Bilgisayar
  kapalıysa açılınca sorar, son 7 günün kaçan sorularını da tamamlar.
- **Aylık özet:** Ayın ilk iş günü 09:30'da geçen ayın gün sayısını ve tutarını gösterir.
- **Yol Masrafım uygulaması:** Masaüstü simgesiyle açılan takvim. Günleri renkli gösterir, tıklayınca
  düzeltir. **Masrafı gir** düğmesi Edge'de PİK'i açıp formu doldurur.

PİK'e girişi sen yaparsın. Program **Ekle** ve **Kaydet** düğmelerine basmaz; formu kontrol edip
sen gönderirsin.

## Kurulum

1. [Python 3.11 veya üstünü](https://www.python.org/downloads/) kur.
2. Bu depoyu indir (**Code → Download ZIP**) ve kalıcı bir klasöre çıkar, örneğin `C:\masraf-ajani`.
3. `kur.bat` dosyasına çift tıkla. Masaüstü simgesini ve iki zamanlanmış görevi oluşturur.
4. `ayarlar.json` dosyasını açıp proje adını, açıklamayı ve günlük ücreti kendine göre düzelt.

Ayrıntılar: [KURULUM.md](KURULUM.md)

## Dosyalar

| Dosya | Görevi |
|---|---|
| `pencere.pyw` | **Yol Masrafım** uygulaması (takvim ve "Masrafı gir" düğmesi) |
| `ajan.py` | Günlük soru, aylık özet, kayıtlar ve hesaplama |
| `pik.py`, `doldur.js` | PİK formunu Edge'de dolduran kısım |
| `kur.bat`, `kur.ps1` | Kurulum |
| `ayarlar.ornek.json` | Örnek ayarlar; kurulum bundan `ayarlar.json` oluşturur |

## Gizlilik

Kayıtlar (`kayitlar.db`), özetler (`masraflar/`) ve `ayarlar.json` yalnızca bilgisayarında durur,
`.gitignore` ile depoya alınmaz. PİK oturumu `%USERPROFILE%\.masraf-ajani` klasöründeki ayrı Edge
profilindedir. Program şifre istemez ve kaydetmez.
