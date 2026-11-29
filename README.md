# saymar-analiz

Rakip off-licence / market aylık satış raporlarından SAYMAR için kategori, marka, ürün, sezon, ABC/XYZ,
mal alım ve kampanya analizi üreten pipeline.

> **Veri bu depoda yok.** Depo herkese açık olduğu için `ham_veri/` ve tüm çıktılar `.gitignore` ile dışarıda tutulur.

## Kurulum
```bash
pip install pandas openpyxl xlsxwriter pyarrow rapidfuzz pygwalker
npx skills add https://github.com/anthropics/skills --skill xlsx   # formül hesaplama (recalc) için; LibreOffice gerekir
```

## Kullanım
1. Aylık raporları (`OCAK_2026.xlsx` … `EYLUL_YARIM_2026.xlsx`) `ham_veri/` klasörüne koyun.
   Dosya adı → ay/gün eşlemesi `scripts/config.py` içindeki `AYLAR` sözlüğündedir.
2. Çalıştırın:
   ```bash
   python scripts/run_all.py
   ```
3. Çıktılar `cikti/` klasöründe: `00_ANA_RAPOR.xlsx` (buradan başlayın, tüm dosyalara linkli), `01..07` bölüm dosyaları,
   `08_MAL_ALIM_LISTESI.xlsx`, `09_KAMPANYA_STRATEJISI.md` + `09_KAMPANYA_TAKVIMI.xlsx`, `kesif_paneli.html`.
   Kök dizinde `KONTROL_RAPORU.md` ve `VARSAYIMLAR.md`.

## Düzeltme döngüsü
- **Kategori/marka:** `eslestirme/kategori_eslestirme.csv` → `marka`, `ana_bolum`, `alt_grup` kolonlarını Excel'de değiştirip
  UTF-8 CSV olarak kaydedin → `python scripts/run_all.py`. Değiştirdiğiniz satırlar sonraki çalıştırmalarda korunur (`kaynak = kullanici`).
- **Ürün birleştirme:** `eslestirme/urun_birlestirme.csv` → bir yazımı başka ürüne bağlamak için `duzeltme_urun_id` kolonuna hedef `urun_id` yazın.
- **Parametreler:** `scripts/config.py` (gün sayıları, ABC/XYZ eşikleri, tedarik süresi, emniyet katsayısı, ilk ay oranı, sezonlar).
- **Kurallar:** `scripts/kurallar.py` (anahtar kelime / marka sözlüğü).

## Adımlar
| Script | İş |
|---|---|
| `veri_hazirla.py` | Okuma, TOPLAM satırını ayırma, normalizasyon, ürün kimliği (bulanık eşleştirme), ürün × ay tablosu |
| `siniflandir.py` | Ana bölüm → alt grup → marka, hacim/paket/ambalaj, alkol kırılımları |
| `analiz.py` | Metrikler (aylık maliyetle kâr), ABC, XYZ, sezon endeksi, ölü stok, fiyat bantları |
| `rapor_excel.py` | Excel raporları (formüllü, tablolar, linkler, grafikler) |
| `kampanya.py` | Kampanya stratejisi (veri + araştırma) |
| `kesif_paneli.py` | PyGWalker sürükle-bırak HTML (offline) |
| `kontrol.py` | Mutabakat, maliyet ispatı, kâr oranı, Excel link/formül kontrolü |
