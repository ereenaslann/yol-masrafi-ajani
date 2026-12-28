// PİK "Masraf Talep Fişi" formunu doldurur. Ekle ve Kaydet'e ASLA basmaz.
// pik.py bu fonksiyonu sayfada çalıştırır: (fonksiyon)(alanlar, {ay, yil, zorla})
async (alanlar, secenek) => {
  const bekle = ms => new Promise(r => setTimeout(r, ms));
  const kucuk = s => (s || '').replace(/\s+/g, ' ').trim().toLocaleLowerCase('tr');
  const gorunur = e => !!e.offsetParent;
  const kadar = async (fn, ms) => {
    for (const son = Date.now() + ms; Date.now() < son; await bekle(250)) {
      const s = fn();
      if (s) return s;
    }
    return null;
  };

  // Sayfada aynı alanların gizli kopyaları var: yalnızca görünür olanı al
  const alanBul = ad => {
    for (const grup of document.querySelectorAll('.form-group')) {
      const etiket = grup.querySelector('label');
      if (!etiket || kucuk(etiket.textContent).replace(/\s*\*$/, '') !== kucuk(ad)) continue;
      const e = grup.querySelector('input, select, textarea');
      if (e && gorunur(e)) return e;
    }
    return null;
  };
  const oku = e => e.tagName === 'SELECT'
    ? (e.selectedOptions[0] ? e.selectedOptions[0].text : '') : e.value;
  const yaz = async (e, deger) => {
    if (e.tagName === 'SELECT') {
      const o = await kadar(() => [...e.options].find(o => kucuk(o.text) === kucuk(deger)), 8000);
      if (!o) return;
      e.value = o.value;
    } else {
      e.value = deger;
      e.dispatchEvent(new Event('input', { bubbles: true }));
    }
    e.dispatchEvent(new Event('change', { bubbles: true }));
    e.dispatchEvent(new Event('blur'));
  };

  if (!alanBul('Başlık')) {
    // Bu ayın masrafı zaten girilmiş mi?
    await kadar(() => document.querySelector('tr.event-item'), 8000);
    const varMi = [...document.querySelectorAll('tr.event-item')].some(tr => {
      const t = kucuk(tr.innerText);
      return t.includes(kucuk(secenek.ay) + ' ' + secenek.yil)
        && (t.includes('yol masrafı') || t.includes('ulaşım masrafı'));
    });
    if (varMi && !secenek.zorla) return { durum: 'zaten_var' };

    const ekle = await kadar(() => [...document.querySelectorAll('a')]
      .find(a => gorunur(a) && kucuk(a.innerText) === 'talep ekle'), 8000);
    if (!ekle) return { durum: 'hata', mesaj: '"Talep Ekle" düğmesi bulunamadı.' };
    ekle.click();
    if (!await kadar(() => alanBul('Başlık'), 20000))
      return { durum: 'hata', mesaj: 'Masraf formu açılmadı.' };
    await bekle(500);
  }

  // Masraf grubu seçilince masraf tipi sıfırlanıyor: tutmayan alanları yeniden dene
  let yanlis = [];
  for (let deneme = 0; deneme < 3; deneme++) {
    for (const [ad, deger] of alanlar) {
      const e = alanBul(ad);
      if (e && kucuk(oku(e)) !== kucuk(deger)) {
        await yaz(e, deger);
        await bekle(400);
      }
    }
    await bekle(600);
    yanlis = alanlar.filter(([ad, deger]) => {
      const e = alanBul(ad);
      return !e || kucuk(oku(e)) !== kucuk(deger);
    }).map(([ad]) => ad);
    if (!yanlis.length) break;
  }
  return yanlis.length
    ? { durum: 'hata', mesaj: 'Şu alanlar doldurulamadı: ' + yanlis.join(', ') }
    : { durum: 'tamam' };
}
