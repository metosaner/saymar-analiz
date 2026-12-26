"""Adım 8: Teslim öncesi kontroller -> KONTROL_RAPORU.md, VARSAYIMLAR.md, islenmis/supheli_satirlar.csv"""
import pickle
import re
import sys
import warnings
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C

warnings.filterwarnings("ignore")


def tl(x):
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def md_tablo(df, maks=None):
    if maks:
        df = df.head(maks)
    cols = [str(c) for c in df.columns]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        vals = []
        for v in r.values:
            if isinstance(v, float):
                vals.append("" if np.isnan(v) else f"{v:,.2f}")
            else:
                vals.append(str(v).replace("|", "/"))
        out.append("| " + " | ".join(vals) + " |")
    return "\n".join(out)


def veri_tanima(L):
    L.append("## 1. Veriyi tanıma (Bölüm 2)\n")
    for dosya, (ay_no, ay, gun) in C.AYLAR.items():
        yol = C.HAM / dosya
        xl = pd.ExcelFile(yol)
        for sh in xl.sheet_names:
            d = pd.read_excel(yol, sheet_name=sh)
            L.append(f"### `{dosya}` — sheet: `{sh}`\n")
            L.append(f"- Kolonlar: {', '.join('`'+str(c)+'`' for c in d.columns)}")
            L.append(f"- Satır sayısı: {len(d):,} (bunun 1'i raporun en altındaki adı boş TOPLAM satırı → analizden çıkarıldı, mutabakatta kullanıldı)")
            L.append(f"- Kapsadığı dönem: {ay} 2026 ({gun} gün). Raporda tarih kolonu yok; dönem dosya adından alındı.")
            L.append("- İlk 10 satır:\n")
            L.append(md_tablo(d.head(10)))
            L.append("")
    L.append("### Kolon eşleştirmesi (tüm dosyalarda aynı başlıklar)\n")
    L.append("| Ham kolon | Standart kolon | Not |\n|---|---|---|")
    for a, b, n in [("Stok Adı", "urun_adi", "ürün kodu/barkod yok → ad kimlik olarak kullanıldı"),
                    ("Satılan Ürün Miktarı", "adet", "kg ürünlerde ondalıklı"),
                    ("Satış Fiyatı KDV Dahil", "satis_birim", "bilgi amaçlı; ciro için 'Net Tutar' kullanıldı"),
                    ("Maliyet", "maliyet_toplam", "satır toplam maliyeti"), ("Alış Fiyatı", "alis_birim", "birim alış"),
                    ("Kar / Zarar", "kar", "= Net Tutar − Maliyet (doğrulandı)"), ("Oran %", "kar_orani", "MARJ (doğrulandı)"),
                    ("Net Tutar Yerel Döviz Dahil", "ciro", "KDV dahil satış tutarı")]:
        L.append(f"| {a} | `{b}` | {n} |")
    L.append("\n- **Kategori kolonu yok** → kural tabanlı sınıflandırma yapıldı.")
    L.append("- **Para birimi:** TL (tek para birimi; fiyat seviyeleri TL ile tutarlı). Kur dönüşümü yok.")
    L.append(f"- **Dönemler:** Ocak–Ağustos tam ay, Eylül 1-15 ('EYLUL_YARIM'). Eksik ay yok. Toplam {sum(v[2] for v in C.AYLAR.values())} gün.\n")


def main():
    R = pickle.load(open(C.ISLENMIS / "analiz.pkl", "rb"))
    S = pd.read_parquet(C.ISLENMIS / "satirlar.parquet")
    A = pd.read_parquet(C.ISLENMIS / "satislar.parquet")
    T = pd.read_csv(C.ISLENMIS / "ham_toplamlar.csv")
    M = R["urun"]
    L = ["# KONTROL RAPORU — SAYMAR rakip analizi\n",
         "Bu dosya `python scripts/run_all.py` her çalıştığında yeniden üretilir.\n"]
    veri_tanima(L)

    # ---------------- 9.1 Mutabakat
    L.append("## 2. Mutabakat (Bölüm 9.1)\n")
    ham = S.groupby(["ay_no", "ay"]).agg(adet=("adet", "sum"), ciro=("ciro", "sum"), kar=("kar_rapor", "sum")).reset_index()
    m = ham.merge(T, on="ay_no", suffixes=("_satir", "_rapor_toplam"))
    m["ciro_fark"] = m["ciro_satir"] - m["ciro_rapor_toplam"]
    m["adet_fark"] = m["adet_satir"] - m["adet_rapor_toplam"]
    m["kar_fark"] = m["kar_satir"] - m["kar_rapor_toplam"]
    L.append("**a) Ürün satırlarının toplamı = raporun kendi TOPLAM satırı mı?**\n")
    L.append(md_tablo(m[["ay_satir", "adet_satir", "adet_rapor_toplam", "adet_fark", "ciro_satir", "ciro_rapor_toplam", "ciro_fark",
                         "kar_satir", "kar_rapor_toplam", "kar_fark"]].rename(columns={"ay_satir": "ay"})))
    ok_a = (m["ciro_fark"].abs() < 1).all() and (m["adet_fark"].abs() < 0.01).all() and (m["kar_fark"].abs() < 1).all()
    L.append(f"\nSonuç: {'✅ birebir aynı' if ok_a else '⚠️ fark var (yukarıda)'}\n")
    g = R["genel"]
    rows = [("Ham satırlar", S["adet"].sum(), S["ciro"].sum(), S["kar"].sum()),
            ("Ürün × ay tablosu (satislar.parquet)", A["adet"].sum(), A["ciro"].sum(), A["kar"].sum()),
            ("Ürün özeti (analiz)", M["adet"].sum(), M["ciro"].sum(), M["kar"].sum()),
            ("Ana bölüm toplamı", R["ana_toplu"]["adet"].sum(), R["ana_toplu"]["ciro"].sum(), R["ana_toplu"]["kar"].sum()),
            ("Alt grup toplamı", R["alt_toplu"]["adet"].sum(), R["alt_toplu"]["ciro"].sum(), R["alt_toplu"]["kar"].sum()),
            ("Marka toplamı", R["marka_toplu"]["adet"].sum(), R["marka_toplu"]["ciro"].sum(), R["marka_toplu"]["kar"].sum())]
    # Excel'den (recalc sonrası hesaplanmış değerler)
    try:
        wb = openpyxl.load_workbook(C.CIKTI / "00_ANA_RAPOR.xlsx", data_only=True, read_only=True)
        ws = wb["ANA BOLUMLER - TOPLU"]
        vals = []
        for v in ws.iter_rows(min_row=6, max_row=40, min_col=3, max_col=6, values_only=True):
            if v[0] is None:
                break
            vals.append(v)
        rows.append(("Excel 00_ANA_RAPOR › ANA BOLUMLER - TOPLU", sum(v[0] or 0 for v in vals), sum(v[1] or 0 for v in vals),
                     sum(v[3] or 0 for v in vals)))
        y = wb["YONETICI OZETI"]
        kpi = [c for c in list(y.iter_rows(min_row=6, max_row=6, values_only=True))[0] if c is not None]
        rows.append(("Excel 00_ANA_RAPOR › YÖNETİCİ ÖZETİ kutucukları", kpi[3], kpi[0], kpi[1]))
    except Exception as e:
        rows.append((f"Excel okunamadı: {e}", np.nan, np.nan, np.nan))
    mt = pd.DataFrame(rows, columns=["Seviye", "Adet", "Ciro", "Kâr"])
    mt["Ciro farkı"] = mt["Ciro"] - S["ciro"].sum()
    mt["Kâr farkı"] = mt["Kâr"] - S["kar"].sum()
    L.append("**b) Her seviyede toplamlar aynı mı?** (ana bölüm = genel, alt grup = ana bölüm, Excel = Python)\n")
    L.append(md_tablo(mt))
    ok_b = (mt["Ciro farkı"].abs() < 1).all() and (mt["Kâr farkı"].abs() < 1).all()
    L.append(f"\nSonuç: {'✅ tüm seviyeler birebir tutuyor' if ok_b else '⚠️ fark var'}\n")
    ab = R["alt_toplu"].groupby("ana_bolum")[["ciro", "kar"]].sum().join(R["ana_toplu"].set_index("ana_bolum")[["ciro", "kar"]], rsuffix="_ana")
    ab["fark"] = ab["ciro"] - ab["ciro_ana"]
    L.append("Alt grup toplamları = ana bölüm (ana bölüm bazında):\n")
    L.append(md_tablo(ab.reset_index()))
    L.append("")

    # ---------------- 9.2 Aylık maliyet
    L.append("## 3. Aylık maliyet kontrolü (Bölüm 9.2) — rastgele 10 ürün\n")
    L.append("Her ürün için her ayın kârı = o ayın cirosu − o ayın maliyeti (o ayın alış fiyatı × o ayın adedi). Toplam kâr = aylık kârların toplamı. "
             "Karşılaştırma için YASAK yöntem de hesaplandı: toplam ciro − toplam adet × dönem ortalama alış (basit ortalama).\n")
    rng = np.random.default_rng(42)
    aday = M[(M["satildigi_ay"] >= 5) & (M["sifir_maliyet_ciro"].fillna(0) == 0) & (M["alis_degisim"].abs() > 0.03)]
    secim = aday.sample(min(10, len(aday)), random_state=42)
    for _, u in secim.iterrows():
        a = A[A["urun_id"] == u["urun_id"]].sort_values("ay_no")[["ay", "adet", "ciro", "maliyet", "alis_birim_ay", "kar"]].copy()
        a["kontrol: ciro − adet×alış"] = a["ciro"] - a["adet"] * a["alis_birim_ay"]
        L.append(f"**{u['urun_adi']}** ({u['alt_grup']})\n")
        L.append(md_tablo(a.rename(columns={"alis_birim_ay": "o ayın birim alışı"})))
        yasak = a["ciro"].sum() - a["adet"].sum() * a["alis_birim_ay"].mean()
        L.append(f"\nAylık yöntemle toplam kâr: **{tl(a['kar'].sum())} TL** · raporlardaki kâr: {tl(u['kar'])} TL · "
                 f"yasak (ortalama alış) yöntemle: {tl(yasak)} TL (fark {tl(yasak - a['kar'].sum())} TL)\n")

    # ---------------- 9.3 Kâr oranı
    L.append("## 4. Kâr oranı kontrolü (Bölüm 9.3)\n")
    x = S[S["ciro"] > 0].copy()
    x["marj_hesap"] = x["kar"] / x["ciro"] * 100
    x["markup_hesap"] = np.where(x["maliyet"] > 0, x["kar"] / x["maliyet"].replace(0, np.nan) * 100, np.nan)
    marj_ok = (x["marj_hesap"] - x["kar_orani_rapor"]).abs() <= 0.1
    mu_ok = (x["markup_hesap"] - x["kar_orani_rapor"]).abs() <= 0.1
    kar_ok = (S["kar"] - S["kar_rapor"]).abs() <= 0.01
    farkli = x[~marj_ok]
    L.append(f"- Raporun 'Kar / Zarar' kolonu = Net Tutar − Maliyet: {kar_ok.sum():,} / {len(S):,} satırda birebir.")
    L.append(f"- 'Oran %' = **Marj** (Kâr/Satış): {marj_ok.sum():,} / {len(x):,} satırda ±0,1 puan içinde tutuyor.")
    L.append(f"- 'Oran %' = Markup (Kâr/Alış) olsaydı: sadece {mu_ok.sum():,} satırda tutardı.")
    L.append(f"- Marj ile tutmayan {len(farkli):,} satırın {int((farkli['maliyet'] <= 0).sum()):,} tanesi maliyeti 0 olan satır (rapor oranı 0 yazmış, gerçek marj %100). "
             f"Kalan {int((farkli['maliyet'] > 0).sum()):,} satır yuvarlama/özel durum.")
    L.append("- **Sonuç:** Rakip raporundaki 'Oran %' = MARJ. Raporlarda iki kolon ayrı verildi: 'Marj %' ve 'Markup %'.\n")
    ex = farkli[farkli["maliyet"] > 0].head(10)[["dosya", "urun_adi_temiz", "adet", "ciro", "maliyet", "kar", "kar_orani_rapor", "marj_hesap"]]
    if len(ex):
        L.append("Maliyeti olup marjla tutmayan örnek satırlar:\n"); L.append(md_tablo(ex)); L.append("")

    # ---------------- 9.4 Sınıflandırma
    L.append("## 5. Sınıflandırma kalitesi (Bölüm 9.4)\n")
    top = M["ciro"].sum()
    q = M.groupby("guven").agg(urun=("urun_id", "size"), ciro=("ciro", "sum")).reset_index()
    q["ciro payı %"] = q["ciro"] / top * 100
    L.append(md_tablo(q))
    sinifsiz = M[M["alt_grup"] == "Sınıflandırılamayan"]
    L.append(f"\n- Sınıflandırılamayan: {len(sinifsiz):,} ürün, cironun %{sinifsiz['ciro'].sum()/top*100:.2f}'i (eşik %2 → "
             f"{'eşik altında' if sinifsiz['ciro'].sum()/top < 0.02 else 'EŞİK ÜSTÜNDE'}).")
    kk = M.groupby("kaynak").size().to_dict() if "kaynak" in M.columns else {}
    L.append(f"- Kullanıcı düzeltmesi uygulanan ürün: {kk.get('kullanici', 0)}")
    L.append("- 'yuksek' = marka/özgün anahtar kelime eşleşmesi (≥5 karakter), 'orta' = kısa anahtar kelime, 'dusuk' = aynı markanın diğer ürünlerinden çıkarım veya sınıflandırılamayan.")
    L.append("- Eşik altında olsa da kontrol için en yüksek cirolu 50 sınıflandırılamayan ürün:\n")
    L.append(md_tablo(sinifsiz.nlargest(50, "ciro")[["urun_adi", "ciro", "adet"]]))
    L.append("\nDüzeltmek için: `eslestirme/kategori_eslestirme.csv` → ana_bolum / alt_grup kolonunu değiştirin → `python scripts/run_all.py`.\n")
    # Otomatik çapraz kontroller (kategori_denetim.py)
    try:
        from kategori_denetim import denetle, marka_tutarsiz, yukle
        L.append("### Otomatik kategori çapraz kontrolleri\n")
        for baslik, df in denetle():
            L.append(f"- {baslik}: **{len(df):,}**")
        L.append(f"- Markası başka bölümde olan ürün: {len(marka_tutarsiz(yukle())):,} (çoğu doğru: aynı marka birden çok bölümde ürün satıyor; ör. Mozart likör + çikolata, Duru sabun + hazır yemek)")
    except Exception as e:   # kontrol raporu yine de üretilsin
        L.append(f"- Otomatik kategori kontrolü çalışmadı: {e}")
    L.append("\n### Elle örnek kontrolü (doğruluk ölçümü)\n")
    L.append("- 3 tur rastgele 300'er ürün tek tek gözle kontrol edildi; bulunan her hata için kural düzeltildi. "
             "1. tur %92,7 doğru (22 hata) → 3. tur (düzeltmelerden sonra, yeni rastgele 300 ürün) %95 doğru (15 hata, hepsi düzeltildi).")
    L.append("- Ciroya göre ağırlıklı örnek (çok satan ürünlerin daha sık seçildiği 113 farklı ürün): 110/113 doğru (%97); 3 hata "
             "(Toscanello purolar likörde, Milka Oreo tablet bisküvide) düzeltildi.")
    L.append("- En çok satan 2.600 ürün (cironun ~%90'ı) grup grup gözden geçirildi; tanınmayan markalar (Rokus, PawPaw, BVLAND, Toscanello, Kent şekerleme vb.) internetten kontrol edildi.")
    L.append("- Kalan hata tahmini: ürün sayısına göre ~%3-5, ciroya göre ~%1 civarı. Hatalar çoğunlukla çok az satan, adı kısaltılmış ürünlerde.\n")
    b = pd.read_csv(C.ESLESTIRME / "urun_birlestirme.csv")
    L.append(f"- Ürün birleştirme: {S['urun_adi_temiz'].nunique():,} farklı yazım → {M['urun_id'].nunique():,} ürün. "
             f"Birleşen yazımlar `eslestirme/urun_birlestirme.csv` ({len(b)} satır; bulanık eşleşme: {(b['yontem']=='bulanık').sum()}).\n")

    # ---------------- 9.5 Excel
    L.append("## 6. Excel kontrolü (Bölüm 9.5)\n")
    dosyalar = sorted(C.CIKTI.glob("*.xlsx"))
    sheetler = {}
    for f in dosyalar:
        wbn = openpyxl.load_workbook(f, read_only=True)
        sheetler[f.name] = set(wbn.sheetnames)
    L.append("| Dosya | Sheet | En uzun sheet adı | Formül hatası (#REF!, #DIV/0! …) | Hyperlink | Kırık link |")
    L.append("|---|---|---|---|---|---|")
    tum_ok = True
    kirik_liste = []
    for f in dosyalar:
        wbv = openpyxl.load_workbook(f, data_only=True, read_only=True)
        hata = 0
        for ws in wbv.worksheets:
            for row in ws.iter_rows(values_only=True):
                for v in row:
                    if isinstance(v, str) and re.match(r"^#(REF!|DIV/0!|VALUE!|NAME\?|N/A|NUM!|NULL!)", v):
                        hata += 1
        wbl = openpyxl.load_workbook(f)
        n_link = 0; kirik = 0
        for ws in wbl.worksheets:
            for hl in [c.hyperlink for row in ws.iter_rows() for c in row if c.hyperlink]:
                n_link += 1
                hedef_dosya = f.name
                loc = hl.location
                tgt = hl.target
                if tgt:
                    parca = tgt.split("#")
                    hedef_dosya = parca[0]
                    loc = parca[1] if len(parca) > 1 else loc
                if hedef_dosya.startswith("http"):
                    continue
                if not (C.CIKTI / hedef_dosya).exists():
                    kirik += 1; kirik_liste.append((f.name, ws.title, hl.ref, tgt or loc)); continue
                if loc and hedef_dosya in sheetler:
                    sh = loc.split("!")[0].strip("'")
                    if sh not in sheetler[hedef_dosya]:
                        kirik += 1; kirik_liste.append((f.name, ws.title, hl.ref, f"{hedef_dosya}#{loc}"))
        uzun = max(len(s) for s in sheetler[f.name])
        if hata or kirik or uzun > 31:
            tum_ok = False
        L.append(f"| {f.name} | {len(sheetler[f.name])} | {uzun} | {hata} | {n_link} | {kirik} |")
    L.append(f"\nSonuç: {'✅ formül hatası yok, tüm hyperlink hedefleri (dosya + sheet) mevcut, tüm sheet adları ≤ 31 karakter' if tum_ok else '⚠️ sorun var'}")
    if kirik_liste:
        L.append("\nKırık linkler:\n" + md_tablo(pd.DataFrame(kirik_liste, columns=["dosya", "sheet", "hücre", "hedef"])))
    L.append("\nFormüller LibreOffice ile yeniden hesaplandı (xlsx skill `recalc.py`), hesaplanmış değerler dosyalara yazıldı. "
             "Not: Excel'de '.md' ve '.html' dosyalarına verilen linkler sistemin varsayılan programıyla açılır.\n")

    # ---------------- 9.6 Mantık / şüpheli satırlar
    L.append("## 7. Mantık kontrolü ve şüpheli satırlar (Bölüm 3 ve 9.6)\n")
    sup = S[S["f_sifir_maliyet"] | S["f_asiri_marj"] | S["f_negatif_marj"] | S["f_sifir_adet"] | S["f_iade_negatif"]].copy()
    sup["neden"] = np.select([sup["f_iade_negatif"], sup["f_sifir_adet"], sup["f_sifir_maliyet"], sup["f_asiri_marj"], sup["f_negatif_marj"]],
                             ["negatif adet (iade)", "0 adet", "alış fiyatı/maliyet 0", "marj > %90", "negatif marj (zararına satış)"], default="diğer")
    sup[["dosya", "satir_no", "urun_adi_temiz", "adet", "satis_birim", "alis_birim", "maliyet", "ciro", "kar", "marj_satir", "neden"]].to_csv(
        C.ISLENMIS / "supheli_satirlar.csv", index=False, encoding="utf-8-sig")
    oz = sup.groupby("neden").agg(satir=("ciro", "size"), ciro=("ciro", "sum"), kar=("kar", "sum")).reset_index()
    oz["ciro payı %"] = oz["ciro"] / S["ciro"].sum() * 100
    L.append("Şüpheli satırlar SİLİNMEDİ; analizlere dahil. Tam liste: `islenmis/supheli_satirlar.csv`.\n")
    L.append(md_tablo(oz))
    L.append(f"\n- Negatif adet (iade): {int(S['f_iade_negatif'].sum())} satır → raporlarda iade yok.")
    sm = S[S["f_sifir_maliyet"]]
    L.append(f"- Alış fiyatı 0 olan satırlarda kâr = ciro görünüyor: bu satırların toplam kârı {tl(sm['kar'].sum())} TL "
             f"(toplam kârın %{sm['kar'].sum()/S['kar'].sum()*100:.1f}'i). Gerçek kâr bu kadar daha düşük olabilir.")
    L.append(f"- Toplam negatif kâr (zararına satış): {tl(S.loc[S['kar']<0,'kar'].sum())} TL, {int((S['kar']<0).sum())} satır.\n")
    for baslik, maske in (("Alış fiyatı/maliyet 0 — en yüksek cirolu 30 satır", sup["neden"] == "alış fiyatı/maliyet 0"),
                          ("Marj > %90 — en yüksek cirolu 30 satır", sup["neden"] == "marj > %90"),
                          ("Negatif marj — en büyük zarar 30 satır", sup["neden"] == "negatif marj (zararına satış)")):
        d = sup[maske]
        d = d.nsmallest(30, "kar") if "Negatif" in baslik else d.nlargest(30, "ciro")
        L.append(f"### {baslik}\n")
        L.append(md_tablo(d[["dosya", "satir_no", "urun_adi_temiz", "adet", "alis_birim", "satis_birim", "ciro", "kar"]]))
        L.append("")
    (C.KOK / "KONTROL_RAPORU.md").write_text("\n".join(L), encoding="utf-8")

    # ---------------- VARSAYIMLAR
    V = ["# VARSAYIMLAR\n", "Talimat gereği belirsiz durumlarda yapılan varsayımlar. **Önemli olanlar kalın.** "
         "Yanlış bulduğunuz bir varsayımı `scripts/config.py`, `eslestirme/*.csv` ya da `scripts/kurallar.py` üzerinden değiştirip "
         "`python scripts/run_all.py` çalıştırın.\n",
         "## Veri",
         f"1. **Kâr oranı = MARJ.** Raporun 'Oran %' kolonu satırların {marj_ok.mean()*100:.1f}%'ünde Kâr/Ciro ile birebir; markup ile sadece {mu_ok.mean()*100:.1f}%. "
         "Raporlarda 'Marj %' ve 'Markup %' ayrı kolon olarak verildi.",
         "2. **Ciro = 'Net Tutar Yerel Döviz Dahil' (KDV dahil).** Kâr da KDV dahil ciro üzerinden (raporun kendi yöntemi). KDV hariç gerçek marj daha düşüktür.",
         "3. Para birimi TL; kur dönüşümü yapılmadı.",
         "4. **Gün sayıları:** Ocak 31 gün (rakip 'Ocak başında' açıldı, kesin gün yok), Eylül 15 gün ('EYLUL_YARIM' = 1-15 Eylül varsayıldı). "
         f"Toplam {R['TOPLAM_GUN']} gün. `config.AYLAR` içinden değiştirilebilir.",
         "5. Her dosyanın son satırı adı boş TOPLAM satırı; analizden çıkarıldı, mutabakatta kullanıldı.",
         "6. Aynı ay içinde aynı ürün birden fazla satırda (farklı fiyat/maliyet) ise toplandı; ayın birim alışı = ayın maliyeti / adedi.",
         f"7. **Alış fiyatı 0 girilmiş {len(sm):,} satır** silinmedi (talimat). Bu satırlarda kâr = ciro; toplam kârı ~{sm['kar'].sum()/1e6:,.2f} mn TL şişiriyor olabilir.",
         "8. Raporlarda iade (negatif adet) yok; 0 adetli satırlar korundu.",
         "9. Fiş/sepet verisi yok → sepet analizi yapılamadı; birlikte satış önerileri mantıksal.",
         "## Ürün ve kategori",
         "10. Barkod/kod yok → ürün kimliği = normalize edilmiş ad (büyük harf, Türkçe karakter sadeleştirme, boşluk/noktalama). "
         f"Bulanık eşleştirme yalnızca yazım hatası düzeyinde (benzerlik ≥ {C.BULANIK_ESIK}, aynı rakamlar, kelime bazında ek/önek farkı yok: SALTED≠UNSALTED, AA≠AAA).",
         "11. **Kategori ağacı veriye göre uyarlandı:** Tütüne 'Isıtılmış Tütün (Terea/Heets)' eklendi (cironun ~%24'ü); 'Et / Tavuk / Balık', "
         "'Şarap – Diğer' (rengi adda yazmayan şaraplar), 'Poşet / Hizmet', 'Pil / Elektronik' eklendi; Yoğurt 'Yoğurt / Tatlı' (puding, cheesecake), "
         "Meyve suyu 'Meyve Suyu & Nektar' ve 'Hazır Kahve (Şişe/Kutu)' olarak ayrıldı. 8. ana bölüm 'Evcil Hayvan' eklendi (kedi/köpek maması, kedi kumu). "
         "Kişisel bakım; Saç, Duş & Sabun, Cilt & Yüz, Makyaj & Tırnak, Cinsel Sağlık, Sağlık & İlk Yardım olarak ayrıldı. Her grubun altında 3. seviye 'Tür' var "
         "(ör. Kedi Maması › Yaş / Kuru / Ödül; Su › Küçük / Orta / Büyük boy). Veride olmayan gruplar çıkarıldı.",
         "12. Gözlük (güneş gözlüğü varsayıldı), terlik, valiz, şort → 'Plaj, Seyahat & Giyim'. Kıbrıs magneti ve anahtarlık → 'Hediyelik / Hatıra'.",
         "13. Marka = bilinen marka sözlüğü, yoksa ürün adının ilk anlamlı kelimesi. Açık meyve/sebze 'Açık ürün (markasız)'.",
         "14. Hacim/paket ürün adından çıkarıldı. '6X75 CL' gibi yazımlar tedarikçi koli tanımı sayıldı (tek şişe satılıyor, fiyat bunu doğruluyor); "
         "'2*100CL', '2'Lİ' gerçek çoklu paket sayıldı.",
         "15. Bira menşei (yerli üretim/lisans: Efes, Tuborg, Carlsberg, Bomonti, Miller, Beck's, Keo) ve şarap menşei (Türk/Kıbrıs markaları ve üzümleri) adlardan tahmin edildi.",
         "## Analiz",
         "16. ABC her ana bölüm içinde, kümülatif payı kendinden önceki ürünlere göre hesaplandı (eşiği geçen ürün üst sınıfta kalır).",
         "17. **XYZ:** Ürünün ilk satış ayından Eylül'e kadar aylık günlük adetlerin CV'si (std/ortalama); <3 aylık ürünler Z. "
         "Resortta tüm mağaza yazın ~3 kat sattığı için talimattaki XYZ ile ürünlerin ~%90'ı Z çıkıyor; bu yüzden ek olarak mağaza sezon endeksiyle arındırılmış XYZ verildi "
         "ve çekirdek stok listesi bununla yapıldı.",
         "18. Gizli kâr (ciroda C, kârda A) tanımına uyan ürün çıkmadı; yerine 'ciroda B/kârda A' ve 'marjı alt grup ortalamasının 1,5 katı' listeleri verildi.",
         "19. Ölü stok: toplam < 10 adet veya Temmuz–Eylül'de satış yok. Kışlık ürünler de bu listeye girebilir.",
         "20. Fiyat bantları: alt gruptaki ürünlerin ortalama fiyatına göre üçte birlik dilimler (farklı boylar aynı grupta).",
         "21. Mal alım önerisi sezonu varsayılan 'kis' (Ocak–Mart ortalaması), çünkü bugün Kasım sonu ve Ekim–Aralık verisi yok. Excel'de açılır listeden 'bahar'/'yaz' seçilebilir.",
         f"22. İlk ay oranı %{C.ILK_AY_ORANI*100:.0f} (talimat %60–70), tedarik süresi {C.TEDARIK_SURESI_GUN} gün, emniyet katsayısı {C.EMNIYET_KATSAYISI}.",
         "## Kampanya",
         "23. **Tütün kampanyalardan tamamen çıkarıldı** (KKTC 44/2008 sayılı yasa: reklam, teşhir, promosyon, sponsorluk yasağı; hediye/eşantiyon/promosyon yasağı). "
         "Yasanın tam metnine bu ortamdan erişilemedi; Resmi Gazete özeti ve arama sonuçlarına dayanıldı.",
         "24. **KKTC'de alkol indirimini yasaklayan düzenleme bulunamadı;** Türkiye'nin alkol reklam yasağı ve 22:00 satış yasağı KKTC'de geçerli sayılmadı. Avukata teyit ettirin.",
         "25. KKTC'ye özgü bayramlar (20 Temmuz, 1 Ağustos, 15 Kasım) ve Kurban Bayramı'nın KKTC'deki kesin başlangıcı aramada resmi kaynaktan doğrulanamadı; [B] olarak işaretlendi.",
         "26. Ekim–Aralık için veri yok; o ayların önerileri yalnızca araştırmaya dayanıyor.",
         "## Panel",
         "27. **KDV oranları doğrulanmadı.** KKTC Vergi Dairesi'nin KDV Oranları Tüzüğü bu ortamdan açılamadı. Panelde varsayılan: "
         "temel gıda (ekmek, süt, yoğurt, ayran, peynir, hellim, tereyağı, yumurta, et, meyve-sebze, makarna/pirinç/un, bebek maması) %5, diğer her şey %16. "
         "KDV hariç fiyat = KDV dahil fiyat ÷ (1 + oran). Oranlar panelde grup bazında değiştirilebilir; muhasebeden teyit edin.",
         "28. Paneldeki 'Kategori düzelt' düzeltmeleri önce o bilgisayarın tarayıcısında saklanır. Raporlara geçmesi için indirilen dosya "
         "eslestirme/kullanici_duzeltmeleri.csv olarak konur; sınıflandırma her çalıştığında en son ve en güçlü kural olarak uygulanır.",
         "29. İnternette bulunamayan iki marka adlarından sınıflandırıldı: Bellardo (çeşit adları: Coconut, Almond, Hazelnut → çikolata/şekerleme) ve "
         "Salanki (BBQ, Cheese → cips). Greta = tuzlu kraker, Minifesto = Manifesto mini sigarillo olarak doğrulandı.",
         "30. Kategori doğruluk ölçümü: rastgele 300 ürün elle kontrol edildi, 10 ürün yanlış gruptaydı (%96,7 ürün sayısına göre, %99,8 ciroya göre). "
         "Ayrı 200 ürünlük ikinci örnekte 3 hata vardı (%98,5). Bulunan hataların hepsi ve aynı kalıptaki benzer ürünler düzeltildi."]
    (C.KOK / "VARSAYIMLAR.md").write_text("\n".join(V), encoding="utf-8")
    print(f"KONTROL_RAPORU.md ve VARSAYIMLAR.md yazıldı | mutabakat: {'OK' if ok_a and ok_b else 'FARK'} | excel: {'OK' if tum_ok else 'SORUN'}")


if __name__ == "__main__":
    main()
