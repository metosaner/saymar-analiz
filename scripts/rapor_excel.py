"""Adım 4: Excel raporları (cikti/00_ANA_RAPOR.xlsx, 01..08 bölüm dosyaları, 09_MAL_ALIM_LISTESI.xlsx)."""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from xlsxwriter.utility import xl_col_to_name, xl_rowcol_to_cell

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
from xlsx_yardim import Kitap, guvenli_ad, f_bol, f_pay, f_pay_grup, f_gunluk, _temiz

R = None
AY_NO = AY_ADI = GUN = None
ANA_DOSYA = dict(C.ANA_BOLUMLER)
AY_KISA = {1: "Oca", 2: "Şub", 3: "Mar", 4: "Nis", 5: "May", 6: "Haz", 7: "Tem", 8: "Ağu", 9: "Eyl*"}
ICINDEKILER = "ICINDEKILER"
ANA_LINK = f"external:00_ANA_RAPOR.xlsx#'{ICINDEKILER}'!A1"


def yukle():
    global R, AY_NO, AY_ADI, GUN
    with open(C.ISLENMIS / "analiz.pkl", "rb") as f:
        R = pickle.load(f)
    AY_NO, AY_ADI, GUN = R["AY_NO"], R["AY_ADI"], R["GUN"]


def plan():
    """Her bölüm dosyasındaki sheet adlarını önceden belirle (ana rapordaki linkler için)."""
    P = {}
    at = R["alt_toplu"]
    for ana, dosya in C.ANA_BOLUMLER:
        used = {"ICINDEKILER", "BOLUM OZETI"}
        alts = at[at["ana_bolum"] == ana].sort_values("ciro", ascending=False)
        sh = {}
        for alt in alts["alt_grup"]:
            sh[alt] = guvenli_ad(alt, used)
        ekstra = []
        if ana == "ALKOL":
            for e in ["Hacim Kirilimi", "Bira Ambalaj Paket", "Sarap Yerli Ithal", "Viski Turu"]:
                ekstra.append(guvenli_ad(e, used))
        P[ana] = {"dosya": dosya, "sheets": sh, "ekstra": ekstra}
    return P


# ---------------------------------------------------------------- kolon setleri
def k(b, kol, f="normal", w=None, formul=None):
    d = {"b": b, "k": kol, "f": f}
    if w:
        d["w"] = w
    if formul:
        d["formul"] = formul
    return d


def metrik_kolonlari(pay_grup=None, gunluk=True, extra_fiyat=True):
    ks = [k("Adet", "adet", "adet", 11), k("Ciro (TL)", "ciro", "tl", 14), k("Maliyet (TL)", "maliyet", "tl", 14),
          k("Brüt Kâr (TL)", "kar", "tl", 14),
          k("Marj %", None, "yuzde", 9, f_bol("Brüt Kâr (TL)", "Ciro (TL)")),
          k("Markup %", None, "yuzde", 10, f_bol("Brüt Kâr (TL)", "Maliyet (TL)"))]
    if pay_grup:
        ks += [k("Ciro payı %", None, "yuzde", 10, f_pay_grup("Ciro (TL)", pay_grup)),
               k("Kâr payı %", None, "yuzde", 10, f_pay_grup("Brüt Kâr (TL)", pay_grup))]
    else:
        ks += [k("Ciro payı %", None, "yuzde", 10, f_pay("Ciro (TL)")),
               k("Kâr payı %", None, "yuzde", 10, f_pay("Brüt Kâr (TL)"))]
    if gunluk:
        ks += [k("Günlük ort. adet", None, "adet1", 11, f_gunluk("Adet"))]
    if extra_fiyat:
        ks += [k("Ort. satış fiyatı", None, "tl2", 12, f_bol("Ciro (TL)", "Adet"))]
    return ks


def sira_kolonlari():
    return [k("Sıra (ciro)", "sira_ciro", "tam", 7), k("Sıra (adet)", "sira_adet", "tam", 7),
            k("Sıra (kâr)", "sira_kar", "tam", 7)]


def aciklama(ws, K, r, c, metin):
    ws.write(r, c, metin, K.f["aciklama"])
    return r + 1


# ---------------------------------------------------------------- ay ay pivot tabloları
def pivot_tablo(K, ws, r, c, ay_df, by, deger, baslik_ad, fmt, toplam=True, tum_aylar=True,
                ilk_kolonlar=None, en_iyi_vurgu=True, ad=None):
    p = ay_df.pivot_table(index=by, columns="ay_no", values=deger, aggfunc="sum").reindex(columns=AY_NO)
    sira = ay_df.groupby(by)["ciro"].sum().sort_values(ascending=False).index
    p = p.reindex(sira).reset_index()
    goster = {"marka": "Marka", "alt_grup": "Alt grup", "ana_bolum": "Ana bölüm", "urun_adi": "Ürün"}
    kols = ([k(goster.get(b, b), b, "metin", 28 if i == len(by) - 1 else 16) for i, b in enumerate(by)]
            if ilk_kolonlar is None else ilk_kolonlar)
    df = p.rename(columns={a: f"{AY_KISA[a]}" for a in AY_NO})
    for a in AY_NO:
        kols.append(k(f"{AY_KISA[a]} {baslik_ad}", AY_KISA[a], fmt, 14 if fmt == "tl" else 11))
        df[f"{AY_KISA[a]}"] = df[f"{AY_KISA[a]}"]
    if toplam:
        def ftop(ctx, rr, first=AY_KISA[AY_NO[0]], last=AY_KISA[AY_NO[-1]], b=baslik_ad):
            h = ctx["harf"]
            return f"=SUM({h[f'{first} {b}']}{rr}:{h[f'{last} {b}']}{rr})"
        kols.append(k(f"Toplam {baslik_ad}", None, fmt, 13, ftop))
    son, harf, a0, a1 = K.tablo(ws, r, c, df, kols, ad=ad, ilk_son=False)
    if en_iyi_vurgu and len(df) > 1:
        for a in AY_NO:
            L = harf[f"{AY_KISA[a]} {baslik_ad}"]
            ws.conditional_format(f"{L}{a0}:{L}{a1}", {"type": "top", "value": 1, "format": K.f["koyu_yesil"]})
    return son, harf, a0, a1


# ---------------------------------------------------------------- yorumlar
def yorum_alt(alt, M, mt, ay):
    s = []
    mt = mt[mt["ciro"] > 0].copy()
    if len(mt) == 0:
        return "Bu alt grupta satış yok."
    lider_adet = mt.sort_values("adet", ascending=False).iloc[0]
    lider_ciro = mt.sort_values("ciro", ascending=False).iloc[0]
    top_adet = mt["adet"].sum()
    s.append(f"{alt} içinde adette lider marka {lider_adet['marka']} (adetin %{lider_adet['adet']/max(top_adet,1)*100:.0f}'i, "
             f"marj %{lider_adet['marj']*100:.0f}).")
    if lider_ciro["marka"] != lider_adet["marka"]:
        s.append(f"Ciroda ise {lider_ciro['marka']} önde (cironun %{lider_ciro['ciro_pay']*100:.0f}'i).")
    buyuk = mt[mt["ciro_pay"] >= 0.03]
    if len(buyuk) >= 2:
        iyi = buyuk.sort_values("marj", ascending=False).iloc[0]
        kotu = buyuk.sort_values("marj").iloc[0]
        if iyi["marka"] != kotu["marka"] and iyi["marj"] - kotu["marj"] > 0.05:
            s.append(f"Payı %3'ün üstündeki markalar içinde en yüksek marj {iyi['marka']} (%{iyi['marj']*100:.0f}), "
                     f"en düşük {kotu['marka']} (%{kotu['marj']*100:.0f}); rafta ikisi birlikte olmalı, "
                     f"kâr için {iyi['marka']} öne çıkarılabilir.")
    g = ay.groupby("ay_no")["gunluk_adet"].sum()
    if len(g) >= 3 and g.mean() > 0:
        zirve = g.idxmax(); dip = g.idxmin()
        s.append(f"Günlük satış en yüksek {AY_ADI[zirve]} ({g[zirve]/g.mean():.1f}× ortalama), en düşük {AY_ADI[dip]} "
                 f"({g[dip]/g.mean():.1f}×).")
    return " ".join(s[:4])


# ---------------------------------------------------------------- alt grup sayfası
def alt_sayfa(K, ws, ana, alt, sheet_adi):
    M = R["urun"]; M = M[(M["ana_bolum"] == ana) & (M["alt_grup"] == alt)].sort_values("ciro", ascending=False)
    mt = R["marka_toplu"]; mt = mt[(mt["ana_bolum"] == ana) & (mt["alt_grup"] == alt)].sort_values("ciro", ascending=False)
    ma = R["marka_ay"]; ma = ma[(ma["ana_bolum"] == ana) & (ma["alt_grup"] == alt)]
    au = R["ay_urun"].merge(M[["urun_id", "urun_adi", "marka", "hacim_gramaj"]], on="urun_id")
    ay_alt = R["alt_ay"]; ay_alt = ay_alt[(ay_alt["ana_bolum"] == ana) & (ay_alt["alt_grup"] == alt)].sort_values("ay_no")
    n_mt, n_m = max(len(mt), 1), max(len(M), 1)
    ws.write(1, 1, f"{alt}", K.f["baslik"])
    ws.write(1, 6, f"Ana bölüm: {ana}", K.f["altbaslik"])
    ws.write(2, 1, "Rakip mağazanın açılıştan 15 Eylül 2026'ya kadarki satışı. Tüm tabloların başlığındaki ▼ düğmesiyle "
                   "sıralama/filtre yapabilirsiniz. Yeşil = en çok satan 3, kırmızı = en az satan 3 (ciroya göre).",
             K.f["aciklama"])
    # Satır planı
    r_yorum = 6
    r_b1 = 10
    r_b1_tab = r_b1 + 2
    r_b2 = r_b1_tab + n_mt + 3
    r_b2a = r_b2 + 2
    r_b2b = r_b2a + n_mt + 3
    r_b3 = r_b2b + n_mt + 3
    r_b3_tab = r_b3 + 2
    r_b4 = r_b3_tab + n_m + 3
    r_b4_tab = r_b4 + 2
    # Ürün tablosu harfleri (KPI formülleri için): B=Sıra, C=Ürün ... kolon sırası aşağıda sabit
    urun_kols = ([k("Sıra", "sira_ciro", "tam", 6), k("Ürün", "urun_adi", "metin", 42), k("Marka", "marka", "metin", 18),
                  k("Hacim / Gramaj", "hacim_gramaj", "metin", 11), k("Paket", "paket", "metin", 10)]
                 + metrik_kolonlari(gunluk=True, extra_fiyat=True)
                 + [k("Sıra (adet)", "sira_adet_alt", "tam", 7), k("Sıra (kâr)", "sira_kar_alt", "tam", 7),
                    k("Satıldığı ay (9)", "satildigi_ay", "tam", 9), k("ABC (ciro)", "abc_ciro", "metin", 7),
                    k("ABC (kâr)", "abc_kar", "metin", 7), k("XYZ", "xyz", "metin", 6),
                    k("XYZ (trend arındırılmış)", "xyz_duz", "metin", 9),
                    k("İlk ay alış (TL)", "ilk_alis", "tl2", 11), k("Son ay alış (TL)", "son_alis", "tl2", 11),
                    k("Alış değişim %", "alis_degisim", "yuzde", 9)])
    cA = 1
    from xlsxwriter.utility import xl_col_to_name as cn
    harf_u = {kk["b"]: cn(cA + i) for i, kk in enumerate(urun_kols)}
    u0, u1 = r_b3_tab + 2, r_b3_tab + 1 + n_m
    rng = lambda b: f"{harf_u[b]}{u0}:{harf_u[b]}{u1}"
    K.kpi(ws, 3, 1, [("Toplam ciro", f"=SUM({rng('Ciro (TL)')})", "kutu_tl"),
                     ("Brüt kâr", f"=SUM({rng('Brüt Kâr (TL)')})", "kutu_tl"),
                     ("Marj", f"=IF(SUM({rng('Ciro (TL)')})=0,0,SUM({rng('Brüt Kâr (TL)')})/SUM({rng('Ciro (TL)')}))", "kutu_yuzde"),
                     ("Adet", f"=SUM({rng('Adet')})", "kutu_adet"),
                     ("Ürün sayısı", len(M), "kutu_adet"), ("Marka sayısı", len(mt), "kutu_adet")])
    # Blok 6 yorum (üstte görünür)
    ws.merge_range(r_yorum, 1, r_yorum + 2, 14, "Kısa yorum: " + yorum_alt(alt, M, mt, ay_alt), K.f["metin_wrap"])
    ws.set_row(r_yorum, 30)
    # Blok 1 marka toplu
    K.blok_baslik(ws, r_b1, 1, "BLOK 1 · MARKA SIRALAMASI – TOPLU", 16,
                  "Hangi marka en çok / en az satıyor? Pay %: bu alt grubun toplamı içindeki payı. ABC: alt grup içinde ciroya göre.")
    mk = ([k("Sıra", "sira_ciro", "tam", 6), k("Marka", "marka", "metin", 22)] + metrik_kolonlari()
          + [k("Sıra (adet)", "sira_adet", "tam", 7), k("Sıra (kâr)", "sira_kar", "tam", 7),
             k("Satıldığı ay", "satildigi_ay", "tam", 8), k("Ürün sayısı", "urun_sayisi", "tam", 8), k("ABC", "abc", "metin", 6)])
    us = M.groupby("marka")["urun_id"].nunique()
    mt = mt.assign(urun_sayisi=mt["marka"].map(us))
    _, harf_m, m0, m1 = K.tablo(ws, r_b1_tab, 1, mt, mk, ad="Marka", renk_kolon="Ciro (TL)")
    # Grafik verisi: aylık trend (sağda)
    cT = 20
    ws.write(r_b1, cT, "Aylık trend (grafik verisi)", K.f["altbaslik"])
    tr = ay_alt[["ay_no", "ciro", "kar", "gunluk_adet"]].copy()
    tr["Ay"] = tr["ay_no"].map(AY_KISA)
    _, harf_t, t0, t1 = K.tablo(ws, r_b1 + 1, cT, tr, [k("Ay", "Ay", "metin", 8), k("Ciro", "ciro", "tl", 13),
                                                        k("Kâr", "kar", "tl", 13), k("Günlük adet", "gunluk_adet", "adet1", 11)],
                                ad="Trend", ilk_son=False)
    if len(tr) >= 2:
        ch = K.wb.add_chart({"type": "column"})
        ch.add_series({"name": "Ciro", "categories": [ws.adi, t0 - 1, cT, t1 - 1, cT],
                       "values": [ws.adi, t0 - 1, cT + 1, t1 - 1, cT + 1], "fill": {"color": "#1F3864"}})
        ln = K.wb.add_chart({"type": "line"})
        ln.add_series({"name": "Günlük adet", "categories": [ws.adi, t0 - 1, cT, t1 - 1, cT],
                       "values": [ws.adi, t0 - 1, cT + 3, t1 - 1, cT + 3], "y2_axis": True,
                       "line": {"color": "#C00000", "width": 2.25}, "marker": {"type": "circle"}})
        ch.combine(ln)
        ch.set_title({"name": f"{alt}: aylık ciro ve günlük adet", "overlay": False, "name_font": {"size": 11}})
        ch.set_legend({"position": "bottom", "overlay": False})
        ch.set_x_axis({"visible": True}); ch.set_y_axis({"visible": True, "num_format": "#,##0"})
        ln.set_y2_axis({"visible": True})
        ch.set_size({"width": 620, "height": 300})
        ch.set_chartarea({"border": {"none": True}})
        ws.insert_chart(r_b1 + 12, cT, ch)
    if len(mt) >= 2:
        nb = min(8, len(mt))
        bc = K.wb.add_chart({"type": "bar"})
        bc.add_series({"name": "Ciro (TL)", "categories": [ws.adi, m0 - 1, 2, m0 - 1 + nb - 1, 2],
                       "values": [ws.adi, m0 - 1, 4, m0 - 1 + nb - 1, 4], "fill": {"color": "#2E75B6"},
                       "data_labels": {"value": True, "series_name": False, "category": False, "legend_key": False,
                                       "num_format": "#,##0"}})
        bc.set_title({"name": "Marka cirosu (ilk 8)", "overlay": False, "name_font": {"size": 11}})
        bc.set_legend({"none": True})
        bc.set_y_axis({"reverse": True, "visible": True}); bc.set_x_axis({"visible": True, "num_format": "#,##0"})
        bc.set_size({"width": 620, "height": 300})
        ws.insert_chart(r_b1 + 28, cT, bc)
    # Blok 2 marka ay ay
    K.blok_baslik(ws, r_b2, 1, "BLOK 2 · MARKA – AY AY (adet)", 16,
                  "Satırlar markalar, kolonlar aylar. Her ayın en çok satan markası koyu yeşil. *Eylül sadece 1-15 Eylül.")
    pivot_tablo(K, ws, r_b2a, 2, ma, ["marka"], "adet", "adet", "adet", ad="MarkaAyAdet")
    ws.write(r_b2b - 1, 2, "MARKA – AY AY (ciro, TL)", K.f["altbaslik"])
    pivot_tablo(K, ws, r_b2b, 2, ma, ["marka"], "ciro", "ciro", "tl", ad="MarkaAyCiro")
    # Blok 3 ürün toplu
    K.blok_baslik(ws, r_b3, 1, "BLOK 3 · ÜRÜN (SKU) SIRALAMASI – TOPLU", 16,
                  "Aynı ürünün farklı gramajı ayrı satırdır. Alış fiyatı: ürünün ilk ve son satıldığı ayın birim maliyeti "
                  "(kâr her ayın kendi maliyetiyle hesaplandı).")
    M = M.copy()
    M["sira_ciro"] = M["ciro"].rank(ascending=False, method="min").astype(int)
    M["sira_adet_alt"] = M["adet"].rank(ascending=False, method="min").astype(int)
    M["sira_kar_alt"] = M["kar"].rank(ascending=False, method="min").astype(int)
    K.tablo(ws, r_b3_tab, cA, M, urun_kols, ad="Urun", renk_kolon="Ciro (TL)")
    # Blok 4 ürün ay ay: adet, ciro, alış
    K.blok_baslik(ws, r_b4, 1, "BLOK 4 · ÜRÜN – AY AY (adet · ciro · o ayın alış fiyatı)", 16,
                  "Her ay için üç kolon: satılan adet, ciro ve o ayın birim alış fiyatı (o ayın toplam maliyeti / adedi).")
    pa = au.pivot_table(index="urun_id", columns="ay_no", values=["adet", "ciro", "alis_birim"], aggfunc="sum")
    pa = pa.reindex(M["urun_id"])
    df4 = M[["urun_id", "urun_adi", "marka", "hacim_gramaj"]].set_index("urun_id").copy()
    kols4 = [k("Ürün", "urun_adi", "metin", 42), k("Marka", "marka", "metin", 16), k("Hacim / Gramaj", "hacim_gramaj", "metin", 10)]
    for a in AY_NO:
        for deg, ad, fmt in (("adet", "adet", "adet"), ("ciro", "ciro", "tl"), ("alis_birim", "alış", "tl2")):
            col = f"{AY_KISA[a]} {ad}"
            df4[col] = pa[(deg, a)] if (deg, a) in pa.columns else np.nan
            if deg == "alis_birim":
                df4.loc[df4[f"{AY_KISA[a]} adet"].fillna(0) <= 0, col] = np.nan
            kols4.append(k(col, col, fmt, 10))
    K.tablo(ws, r_b4_tab, 2, df4.reset_index(drop=True), kols4, ad="UrunAy", ilk_son=False)
    ws.freeze_panes(1, 0)


# ---------------------------------------------------------------- bölüm dosyası
def bolum_dosyasi(ana, P):
    dosya = C.CIKTI / P["dosya"]
    K = Kitap(dosya)
    K.wb.define_name("ToplamGun", f"={R['TOPLAM_GUN']}")
    ic = K.sayfa("ICINDEKILER", geri=("← 00_ANA_RAPOR (ana içindekiler)", ANA_LINK), tab_renk="#1F3864")
    oz = K.sayfa("BOLUM OZETI", geri=("← İçindekiler", f"internal:'{ICINDEKILER}'!A1"))
    alt_ws = {}
    for alt, sh in P["sheets"].items():
        alt_ws[alt] = K.sayfa(sh, geri=("← İçindekiler", f"internal:'{ICINDEKILER}'!A1"))
    ek_ws = [K.sayfa(e, geri=("← İçindekiler", f"internal:'{ICINDEKILER}'!A1"), tab_renk="#C00000") for e in P["ekstra"]]

    at = R["alt_toplu"]; at = at[at["ana_bolum"] == ana].sort_values("ciro", ascending=False)
    # İÇİNDEKİLER
    ic.write(1, 1, f"{ana} — İçindekiler", K.f["baslik"])
    ic.write(2, 1, "Alt grup adına tıklayın. Her alt grup sayfasında: marka sıralaması, marka ay ay, ürün (SKU) "
                   "sıralaması, ürün ay ay, grafik ve kısa yorum var.", K.f["aciklama"])
    ic.write(4, 1, "Sıra", K.f["ay_baslik"]); ic.write(4, 2, "Alt grup (tıklanabilir)", K.f["ay_baslik"])
    ic.write(4, 3, "Toplam ciro (TL)", K.f["ay_baslik"]); ic.write(4, 4, "Brüt kâr (TL)", K.f["ay_baslik"])
    ic.write(4, 5, "Marj %", K.f["ay_baslik"]); ic.write(4, 6, "Bölüm içi ciro payı", K.f["ay_baslik"])
    r = 5
    for i, (_, row) in enumerate(at.iterrows(), 1):
        sh = P["sheets"][row["alt_grup"]]
        ic.write(r, 1, i, K.f["tam"])
        ic.write_url(r, 2, f"internal:'{sh}'!A1", K.f["link"], string=row["alt_grup"])
        ic.write(r, 3, _temiz(row["ciro"]), K.f["tl"]); ic.write(r, 4, _temiz(row["kar"]), K.f["tl"])
        ic.write_formula(r, 5, f"=IF(D{r+1}=0,\"\",E{r+1}/D{r+1})", K.f["yuzde"])
        ic.write_formula(r, 6, f"=IF(SUM(D$6:D${5+len(at)})=0,\"\",D{r+1}/SUM(D$6:D${5+len(at)}))", K.f["yuzde"])
        r += 1
    ic.write(r, 2, "TOPLAM", K.f["altbaslik"])
    ic.write_formula(r, 3, f"=SUM(D6:D{r})", K.f["tl"]); ic.write_formula(r, 4, f"=SUM(E6:E{r})", K.f["tl"])
    r += 2
    ic.write_url(r, 2, f"internal:'BOLUM OZETI'!A1", K.f["link_b"], string="→ BÖLÜM ÖZETİ (alt grupların toplu ve ay ay tablosu)")
    for e in P["ekstra"]:
        r += 1
        ic.write_url(r, 2, f"internal:'{e}'!A1", K.f["link_b"], string=f"→ {e}")
    ic.set_column(1, 1, 6); ic.set_column(2, 2, 40); ic.set_column(3, 6, 16)
    ic.freeze_panes(5, 0)

    # BÖLÜM ÖZETİ
    oz.write(1, 1, f"{ana} — Bölüm özeti", K.f["baslik"])
    rr = K.blok_baslik(oz, 3, 1, "ALT GRUPLAR – TOPLU (ciroya göre sıralı)", 14,
                       "Pay %: bu ana bölümün toplamı içindeki pay. Günlük ort. adet = toplam adet / veri gün sayısı.")
    kols = [k("Alt grup", "alt_grup", "metin", 34)] + metrik_kolonlari() + sira_kolonlari() + [k("Satıldığı ay", "satildigi_ay", "tam", 8)]
    son, *_ = K.tablo(oz, rr, 1, at, kols, ad="AltToplu", renk_kolon="Ciro (TL)")
    rr = K.blok_baslik(oz, son + 2, 1, "ALT GRUPLAR – AY AY (ciro, TL)", 14, "*Eylül: 1-15 Eylül (15 gün).")
    aa = R["alt_ay"]; aa = aa[aa["ana_bolum"] == ana]
    son, *_ = pivot_tablo(K, oz, rr, 1, aa, ["alt_grup"], "ciro", "ciro", "tl", ad="AltAyCiro")
    rr = K.blok_baslik(oz, son + 2, 1, "ALT GRUPLAR – AY AY (günlük ortalama adet) — aylar arası adil karşılaştırma", 14,
                       "Ayın toplam adedi / ayın gün sayısı. Eylül kısmi olduğu için bununla karşılaştırın.")
    son, *_ = pivot_tablo(K, oz, rr, 1, aa, ["alt_grup"], "gunluk_adet", "gün.adet", "adet1", toplam=False, ad="AltAyGunluk")
    rr = K.blok_baslik(oz, son + 2, 1, "SEZON ENDEKSİ (1,00 = ortalama ay; 1,80 = ortalamanın 1,8 katı)", 14)
    se = R["sezon_alt"].reset_index(); se = se[se["ana_bolum"] == ana]
    se = se.set_index("alt_grup").reindex(at["alt_grup"]).reset_index()
    ks = [k("Alt grup", "alt_grup", "metin", 34)] + [k(AY_KISA[a], a, "endeks", 8) for a in AY_NO]
    son, harf, a0, a1 = K.tablo(oz, rr, 1, se, ks, ad="Sezon", ilk_son=False)
    oz.conditional_format(f"{harf[AY_KISA[AY_NO[0]]]}{a0}:{harf[AY_KISA[AY_NO[-1]]]}{a1}",
                          {"type": "3_color_scale", "min_color": "#5B9BD5", "mid_type": "num", "mid_value": 1,
                           "mid_color": "#FFFFFF", "max_color": "#F8696B"})
    oz.freeze_panes(1, 0)

    for alt, ws in alt_ws.items():
        alt_sayfa(K, ws, ana, alt, P["sheets"][alt])
    if ana == "ALKOL":
        alkol_ek(K, ek_ws)
    K.kapat()


def alkol_ek(K, ek_ws):
    ws = ek_ws[0]
    ws.write(1, 1, "Alkol — hacme göre kırılım (Bira ve RTD hariç)", K.f["baslik"])
    ws.write(2, 1, "Resort müşterisi küçük şişe mi büyük şişe mi alıyor? Pay %: o içki türü içindeki pay.", K.f["aciklama"])
    df = R["alkol_hacim"]
    kols = [k("İçki türü", "alt_grup", "metin", 26), k("Hacim sınıfı", "hacim_sinifi", "metin", 18)] + metrik_kolonlari(pay_grup="İçki türü")
    K.tablo(ws, 4, 1, df, kols, ad="Hacim", ilk_son=False, dondur=True)
    ws = ek_ws[1]
    ws.write(1, 1, "Bira — ambalaj, paket, menşei ve hacim", K.f["baslik"])
    r = 3
    for ad, key, kol in (("Kutu / şişe (ürün adından)", "bira_ambalaj", "ambalaj"),
                         ("Tekli / multipack", "bira_paket", "paket2"),
                         ("Yerli üretim-lisans / ithal", "bira_mensei", "alt_alt_grup"),
                         ("Hacim", "bira_hacim", "hacim_sinifi")):
        r = K.blok_baslik(ws, r, 1, ad.upper(), 12)
        son, *_ = K.tablo(ws, r, 1, R[key], [k(ad, kol, "metin", 30)] + metrik_kolonlari(), ad=key, ilk_son=False)
        r = son + 2
    ws.write(r, 1, "Not: Ambalaj ve paket bilgisi ürün adından çıkarıldı; adında 'KUTU' ya da 'ŞİŞE' yazmayanlar 'Belirsiz'.",
             K.f["aciklama"])
    ws = ek_ws[2]
    ws.write(1, 1, "Şarap ve köpüklü — yerli (Türkiye/Kıbrıs) / ithal", K.f["baslik"])
    ws.write(2, 1, "Menşei marka/üzüm adından tahmin edildi (güven: orta). Pay %: o şarap türü içindeki pay.", K.f["aciklama"])
    kols = [k("Tür", "alt_grup", "metin", 22), k("Menşei", "alt_alt_grup", "metin", 22)] + metrik_kolonlari(pay_grup="Tür")
    K.tablo(ws, 4, 1, R["sarap_mensei"], kols, ad="Sarap", ilk_son=False, dondur=True)
    ws = ek_ws[3]
    ws.write(1, 1, "Viski — tür kırılımı", K.f["baslik"])
    kols = [k("Viski türü", "alt_alt_grup", "metin", 30)] + metrik_kolonlari()
    K.tablo(ws, 3, 1, R["viski_tur"], kols, ad="Viski", ilk_son=False, dondur=True)


# ---------------------------------------------------------------- ana rapor
def bulgular():
    M = R["urun"]; at = R["alt_toplu_genel"].sort_values("ciro", ascending=False); an = R["ana_toplu"]
    g = R["genel"]; b = []
    t = an.iloc[0]
    b.append(f"Cironun %{t['ciro_pay']*100:.0f}'i {t['ana_bolum']} bölümünden geliyor; ama bu bölümün marjı %{t['marj']*100:.0f} "
             f"(mağaza ortalaması %{g['kar']/g['ciro']*100:.0f}). Trafik getirir, kârın asıl kaynağı değildir.")
    kb = an.sort_values("kar", ascending=False).iloc[0]
    b.append(f"En çok brüt kârı {kb['ana_bolum']} bırakıyor: {kb['kar']/1e6:,.1f} milyon TL (toplam kârın %{kb['kar_pay']*100:.0f}'i, marj %{kb['marj']*100:.0f}).")
    top_alt = at.head(5)
    b.append("Ciroda ilk 5 alt grup: " + ", ".join(f"{r.alt_grup} ({r.ciro/1e6:,.1f} mn TL)" for r in top_alt.itertuples()) + ".")
    ter = M[M["alt_grup"].str.startswith("Isıtılmış")]
    if len(ter):
        b.append(f"Terea (IQOS ısıtılmış tütün) tek başına {ter['ciro'].sum()/1e6:,.1f} milyon TL ile toplam cironun "
                 f"%{ter['ciro'].sum()/g['ciro']*100:.0f}'i; en çok satan 10 ürünün çoğu Terea çeşitleri. Stokta asla eksik olmamalı.")
    hel = M[M["alt_grup"] == "Hellim"]
    if len(hel):
        h1 = hel.sort_values("ciro", ascending=False).iloc[0]
        b.append(f"Gıdada en büyük kalem Hellim ({hel['ciro'].sum()/1e6:,.1f} mn TL); lider ürün {h1['urun_adi']} "
                 f"(marj %{h1['marj']*100:.0f}).")
    rk = at[at["alt_grup"] == "Rakı"]
    if len(rk):
        r1 = rk.iloc[0]
        b.append(f"Alkolde Rakı ({r1['ciro']/1e6:,.1f} mn TL) ve Viski ({at[at['alt_grup']=='Viski']['ciro'].sum()/1e6:,.1f} mn TL) "
                 f"başı çekiyor; 2'li rakı promosyon paketleri (ör. Beylerbeyi 2×100cl) tek şişe kadar ciro yapıyor.")
    se = R["sezon_ana"]
    al = se.loc["ALKOLSÜZ İÇECEK"] if "ALKOLSÜZ İÇECEK" in se.index else None
    gen = R["genel_ay"].set_index("ay_no")["gunluk_ciro"]
    b.append(f"Sezon etkisi çok güçlü: mağazanın günlük cirosu Mart'ta {gen.get(3,0)/1e3:,.0f} bin TL iken Ağustos'ta "
             f"{gen.get(8,0)/1e3:,.0f} bin TL (×{gen.get(8,0)/max(gen.get(3,1),1):.1f}). Yaz için stok kış seviyesinin 2-3 katı planlanmalı.")
    if al is not None:
        b.append(f"Alkolsüz içecekte (su, gazlı, enerji) yaz/kış farkı en yüksek: Ağustos endeksi {al.get(8, np.nan):.2f}, "
                 f"Ocak endeksi {al.get(1, np.nan):.2f}.")
    sm = M[M["sifir_maliyet_ciro"].fillna(0) > 0]
    b.append(f"Raporlarda {len(sm):,} üründe en az bir ay alış fiyatı 0 girilmiş; bu satırlarda kâr = ciro görünüyor "
             f"(toplam {sm['sifir_maliyet_ciro'].sum()/1e6:,.2f} mn TL ciro). Kâr rakamları bu kadar şişkin olabilir; KONTROL_RAPORU'na bakın.")
    olu = R["olu_stok"]
    vc = olu["karar"].value_counts()
    b.append(f"{len(M):,} farklı üründen {len(olu):,} tanesi az satıyor; ama hepsi 'almayın' değil: "
             + ", ".join(f"{k} {vc.get(k, 0):,}" for k in olu["karar"].drop_duplicates()) +
             ". Sadece 'Almayın' olanları ilk alımda almayın (AZ SATANLAR sayfası).")
    return b[:10]


def ana_rapor(P):
    K = Kitap(C.CIKTI / "00_ANA_RAPOR.xlsx")
    K.wb.define_name("ToplamGun", f"={R['TOPLAM_GUN']}")
    geri = ("← İçindekiler", f"internal:'{ICINDEKILER}'!A1")
    sayfalar = ["ICINDEKILER", "YONETICI OZETI", "ANA BOLUMLER - TOPLU", "ANA BOLUMLER - AY AY", "ALT GRUPLAR - TOPLU",
                "ALT GRUPLAR - AY AY", "SEZON ISI HARITASI", "TOP 50 CIRO", "TOP 50 KAR", "TOP 50 ADET",
                "GIZLI KAR URUNLERI", "OLU STOK", "ALIS FIYATI DEGISIMLERI", "FIYAT KONUMLANDIRMA", "ABC-XYZ",
                "YONTEM VE VARSAYIMLAR"]
    ws = {}
    for s in sayfalar:
        ws[s] = K.sayfa(s, geri=None if s == "ICINDEKILER" else geri, tab_renk="#1F3864" if s == "ICINDEKILER" else None)
    g = R["genel"]

    # 1. İÇİNDEKİLER
    w = ws["ICINDEKILER"]
    w.write(1, 1, "SAYMAR — Rakip Off-Licence Satış Analizi", K.f["baslik"])
    w.write(2, 1, f"Veri: Grand Sapphire önündeki rakip market, Ocak – 15 Eylül 2026 ({R['TOPLAM_GUN']} gün). "
                  f"Para birimi TL. Tüm linkler tıklanabilir.", K.f["aciklama"])
    w.write(4, 1, "BU DOSYADAKİ SAYFALAR", K.f["altbaslik"])
    acik = {"YONETICI OZETI": "Toplamlar, bölüm payları, ayların en çok satanları, en önemli bulgular",
            "ANA BOLUMLER - TOPLU": "8 ana bölümün sıralaması", "ANA BOLUMLER - AY AY": "Ana bölümler ay ay (ciro + günlük adet)",
            "ALT GRUPLAR - TOPLU": "Tüm alt grupların tek tabloda sıralaması",
            "ALT GRUPLAR - AY AY": "Her ay alt grupların en çoktan aza sıralaması",
            "SEZON ISI HARITASI": "Hangi alt grup hangi ay ortalamanın üstünde/altında satıyor",
            "TOP 50 CIRO": "Ciroya göre en iyi 50 ürün", "TOP 50 KAR": "Brüt kâra göre en iyi 50 ürün",
            "TOP 50 ADET": "Adede göre en iyi 50 ürün", "GIZLI KAR URUNLERI": "Az ciro ama yüksek kâr bırakan ürünler",
            "OLU STOK": "Az satan ürünler ve her biri için karar (Premium, Sezonluk, Almayın…)", "ALIS FIYATI DEGISIMLERI": "Alış fiyatı en çok artan/azalan ürünler",
            "FIYAT KONUMLANDIRMA": "Alt grupların fiyat aralığı ve fiyat bandına göre satış",
            "ABC-XYZ": "Stok önceliği (ABC) × talep istikrarı (XYZ) özeti", "YONTEM VE VARSAYIMLAR": "Tanımlar ve varsayımlar"}
    r = 5
    for s in sayfalar[1:]:
        w.write_url(r, 1, f"internal:'{s}'!A1", K.f["link"], string=s)
        w.write(r, 4, acik.get(s, ""), K.f["aciklama"]); r += 1
    r += 1
    w.write(r, 1, "BÖLÜM DOSYALARI (aynı klasörde olmalı)", K.f["altbaslik"]); r += 1
    at = R["alt_toplu"]
    for ana, dosya in C.ANA_BOLUMLER:
        w.write_url(r, 1, f"external:{dosya}#'{ICINDEKILER}'!A1", K.f["link_b"], string=f"{dosya}  —  {ana}")
        row = R["ana_toplu"].set_index("ana_bolum").loc[ana]
        w.write(r, 6, _temiz(row["ciro"]), K.f["tl"]); w.write(r, 7, _temiz(row["ciro_pay"]), K.f["yuzde"]); r += 1
        sub = at[at["ana_bolum"] == ana].sort_values("ciro", ascending=False)
        for i, srow in enumerate(sub.itertuples(), 1):
            sh = P[ana]["sheets"][srow.alt_grup]
            w.write(r, 2, i, K.f["tam"])
            w.write_url(r, 3, f"external:{dosya}#'{sh}'!A1", K.f["link"], string=srow.alt_grup)
            w.write(r, 6, _temiz(srow.ciro), K.f["tl"]); w.write(r, 7, _temiz(srow.ciro_pay), K.f["yuzde"]); r += 1
        for e in P[ana]["ekstra"]:
            w.write_url(r, 3, f"external:{dosya}#'{e}'!A1", K.f["link"], string=f"(ek) {e}"); r += 1
    r += 1
    for d, a in (("09_MAL_ALIM_LISTESI.xlsx", "SAYMAR ilk mal alım önerisi"), ("10_KAMPANYA_TAKVIMI.xlsx", "Kampanya takvimi"),
                 ("10_KAMPANYA_STRATEJISI.md", "Kampanya stratejisi (metin)"), ("kesif_paneli.html", "Sürükle-bırak keşif paneli")):
        w.write_url(r, 1, f"external:{d}", K.f["link_b"], string=f"{d}  —  {a}"); r += 1
    w.write(4, 6, "Ciro (TL)", K.f["ay_baslik"]); w.write(4, 7, "Pay", K.f["ay_baslik"])
    w.set_column(1, 1, 34); w.set_column(2, 2, 5); w.set_column(3, 3, 36); w.set_column(4, 5, 14); w.set_column(6, 7, 14)

    # 3. ANA BÖLÜMLER – TOPLU
    w = ws["ANA BOLUMLER - TOPLU"]
    w.write(1, 1, "Ana bölümler — toplu sıralama", K.f["baslik"])
    w.write(2, 1, f"{len(R["ana_toplu"])} ana bölümün açılıştan 15 Eylül'e kadarki toplamı. Pay %: mağaza toplamı içindeki pay.", K.f["aciklama"])
    kols = [k("Ana bölüm", "ana_bolum", "metin", 24)] + metrik_kolonlari() + sira_kolonlari()
    son, harf_ab, a0, a1 = K.tablo(w, 4, 1, R["ana_toplu"], kols, ad="AnaToplu", renk_kolon="Ciro (TL)", dondur=True)
    w.write(son + 1, 1, "TOPLAM", K.f["altbaslik"])
    for b_ in ("Adet", "Ciro (TL)", "Maliyet (TL)", "Brüt Kâr (TL)"):
        L = harf_ab[b_]; w.write_formula(son + 1, ord(L) - 65, f"=SUM({L}{a0}:{L}{a1})", K.f["tl" if "TL" in b_ else "adet"])
    L = harf_ab
    w.write_formula(son + 1, ord(L["Marj %"]) - 65, f"={L['Brüt Kâr (TL)']}{son+2}/{L['Ciro (TL)']}{son+2}", K.f["yuzde"])
    w.write_formula(son + 1, ord(L["Markup %"]) - 65, f"={L['Brüt Kâr (TL)']}{son+2}/{L['Maliyet (TL)']}{son+2}", K.f["yuzde"])
    ana_ref = {b_: f"'ANA BOLUMLER - TOPLU'!{harf_ab[b_]}{son+2}" for b_ in ("Adet", "Ciro (TL)", "Brüt Kâr (TL)", "Maliyet (TL)")}
    ch = K.wb.add_chart({"type": "bar"})
    ch.add_series({"name": "Ciro", "categories": [w.adi, a0 - 1, 1, a1 - 1, 1], "values": [w.adi, a0 - 1, 3, a1 - 1, 3],
                   "fill": {"color": "#1F3864"}})
    ch.add_series({"name": "Brüt kâr", "categories": [w.adi, a0 - 1, 1, a1 - 1, 1], "values": [w.adi, a0 - 1, 5, a1 - 1, 5],
                   "fill": {"color": "#70AD47"}})
    ch.set_title({"name": "Ana bölümler: ciro ve brüt kâr", "overlay": False}); ch.set_legend({"position": "bottom", "overlay": False})
    ch.set_y_axis({"reverse": True, "visible": True}); ch.set_x_axis({"visible": True, "num_format": "#,##0"})
    ch.set_size({"width": 720, "height": 340}); w.insert_chart(son + 4, 1, ch)

    # 2. YÖNETİCİ ÖZETİ
    w = ws["YONETICI OZETI"]
    w.write(1, 1, "Yönetici özeti", K.f["baslik"])
    w.write(2, 1, f"Rakip mağaza, {R['TOPLAM_GUN']} gün (1 Ocak – 15 Eylül 2026). Rakamlar rakibin satışıdır; SAYMAR için tahmin değil, referanstır.",
            K.f["aciklama"])
    K.kpi(w, 4, 1, [("Toplam ciro", f"={ana_ref['Ciro (TL)']}", "kutu_tl"), ("Brüt kâr", f"={ana_ref['Brüt Kâr (TL)']}", "kutu_tl"),
                    ("Marj", f"={ana_ref['Brüt Kâr (TL)']}/{ana_ref['Ciro (TL)']}", "kutu_yuzde"),
                    ("Satılan adet", f"={ana_ref['Adet']}", "kutu_adet"),
                    ("Günlük ort. ciro", f"={ana_ref['Ciro (TL)']}/ToplamGun", "kutu_tl"),
                    ("Farklı ürün", g["urun_sayisi"], "kutu_adet")])
    r = K.blok_baslik(w, 7, 1, "EN ÖNEMLİ BULGULAR", 14)
    for i, t in enumerate(bulgular(), 1):
        w.merge_range(r, 1, r, 14, f"{i}. {t}", K.f["metin_wrap"]); w.set_row(r, 30); r += 1
    r = K.blok_baslik(w, r + 1, 1, "ANA BÖLÜMLERİN CİRO VE KÂR PAYI", 14)
    kols = [k("Ana bölüm", "ana_bolum", "metin", 24), k("Ciro (TL)", "ciro", "tl", 14), k("Brüt Kâr (TL)", "kar", "tl", 14),
            k("Marj %", None, "yuzde", 9, f_bol("Brüt Kâr (TL)", "Ciro (TL)")), k("Ciro payı %", None, "yuzde", 10, f_pay("Ciro (TL)")),
            k("Kâr payı %", None, "yuzde", 10, f_pay("Brüt Kâr (TL)"))]
    son, _, p0, p1 = K.tablo(w, r, 1, R["ana_toplu"], kols, ad="OzetAna", ilk_son=False)
    pie = K.wb.add_chart({"type": "doughnut"})
    pie.add_series({"name": "Ciro payı", "categories": [w.adi, p0 - 1, 1, p1 - 1, 1], "values": [w.adi, p0 - 1, 2, p1 - 1, 2],
                    "data_labels": {"percentage": True, "category": False}})
    pie.set_title({"name": "Ciro dağılımı", "overlay": False}); pie.set_legend({"position": "right", "overlay": False})
    pie.set_size({"width": 480, "height": 280}); w.insert_chart(r, 9, pie)
    r = max(son + 2, r + 16)
    r = K.blok_baslik(w, r, 1, "HER AYIN EN ÇOK SATAN 10 ÜRÜNÜ (ciroya göre)", 14, "*Eylül: 1-15 Eylül.")
    t10 = R["ay_top10_ciro"].reset_index().rename(columns={"index": "Sıra"})
    kols = [k("Sıra", "Sıra", "tam", 5)] + [k(c, c, "metin", 30) for c in t10.columns if c != "Sıra"]
    son, *_ = K.tablo(w, r, 1, t10, kols, ad="AyTop10", ilk_son=False)
    r = K.blok_baslik(w, son + 2, 1, "TOPLAMDA EN ÇOK SATAN 10 ÜRÜN", 14)
    M = R["urun"]
    kols = [k("Sıra", "sira_ciro", "tam", 5), k("Ürün", "urun_adi", "metin", 36), k("Alt grup", "alt_grup", "metin", 22)] + metrik_kolonlari()[:5]
    K.tablo(w, r, 1, M.nsmallest(10, "sira_ciro"), kols, ad="Top10", ilk_son=False)
    w.set_column(1, 1, 24)

    # 4. ANA BÖLÜMLER – AY AY
    w = ws["ANA BOLUMLER - AY AY"]
    w.write(1, 1, "Ana bölümler — ay ay", K.f["baslik"])
    r = K.blok_baslik(w, 3, 1, "CİRO (TL)", 12, "*Eylül sadece 1-15 Eylül; ayları karşılaştırırken alttaki günlük ortalamaya bakın.")
    aa = R["ana_ay"]
    son, *_ = pivot_tablo(K, w, r, 1, aa, ["ana_bolum"], "ciro", "ciro", "tl", ad="AnaAyCiro")
    r = K.blok_baslik(w, son + 2, 1, "GÜNLÜK ORTALAMA CİRO (TL/gün)", 12)
    son, *_ = pivot_tablo(K, w, r, 1, aa, ["ana_bolum"], "gunluk_ciro", "TL/gün", "tl", toplam=False, ad="AnaAyGunCiro")
    r = K.blok_baslik(w, son + 2, 1, "GÜNLÜK ORTALAMA ADET", 12)
    son, *_ = pivot_tablo(K, w, r, 1, aa, ["ana_bolum"], "gunluk_adet", "adet/gün", "adet1", toplam=False, ad="AnaAyGunAdet")
    r = K.blok_baslik(w, son + 2, 1, "AYLIK DEĞİŞİM % (günlük ortalama ciro bazında, bir önceki aya göre)", 12)
    pv = aa.pivot_table(index="ana_bolum", columns="ay_no", values="gunluk_ciro").reindex(columns=AY_NO)
    dg = pd.DataFrame(index=pv.index)
    for i, a in enumerate(AY_NO):
        dg[AY_KISA[a]] = np.nan if i == 0 else (pv[a] - pv[AY_NO[i - 1]]) / pv[AY_NO[i - 1]]
    dg = dg.reindex(R["ana_toplu"]["ana_bolum"]).reset_index()
    kols = [k("Ana bölüm", "ana_bolum", "metin", 24)] + [k(AY_KISA[a], AY_KISA[a], "yuzde", 9) for a in AY_NO]
    son, harf, a0, a1 = K.tablo(w, r, 1, dg, kols, ad="AnaDegisim", ilk_son=False)
    w.conditional_format(f"{harf[AY_KISA[AY_NO[1]]]}{a0}:{harf[AY_KISA[AY_NO[-1]]]}{a1}",
                         {"type": "3_color_scale", "min_color": "#F8696B", "mid_type": "num", "mid_value": 0,
                          "mid_color": "#FFFFFF", "max_color": "#63BE7B"})
    gen = R["genel_ay"].sort_values("ay_no")
    r = son + 2
    w.write(r, 1, "Mağaza toplamı (grafik verisi)", K.f["altbaslik"])
    gtab = gen.assign(Ay=gen["ay_no"].map(AY_KISA))[["Ay", "ciro", "gunluk_ciro", "kar"]]
    son, _, g0, g1 = K.tablo(w, r + 1, 1, gtab, [k("Ay", "Ay", "metin", 8), k("Ciro", "ciro", "tl", 14),
                                                  k("Günlük ciro", "gunluk_ciro", "tl", 14), k("Kâr", "kar", "tl", 14)],
                             ad="Genel", ilk_son=False)
    ch = K.wb.add_chart({"type": "line"})
    ch.add_series({"name": "Günlük ortalama ciro (TL)", "categories": [w.adi, g0 - 1, 1, g1 - 1, 1],
                   "values": [w.adi, g0 - 1, 3, g1 - 1, 3], "line": {"color": "#1F3864", "width": 2.5}, "marker": {"type": "circle"}})
    ch.set_title({"name": "Mağaza günlük ortalama cirosu", "overlay": False}); ch.set_legend({"none": True})
    ch.set_x_axis({"visible": True}); ch.set_y_axis({"visible": True, "num_format": "#,##0"})
    ch.set_size({"width": 640, "height": 300}); w.insert_chart(r, 7, ch)

    # 5. ALT GRUPLAR – TOPLU
    w = ws["ALT GRUPLAR - TOPLU"]
    w.write(1, 1, "Tüm alt gruplar — toplu sıralama", K.f["baslik"])
    w.write(2, 1, "Ciro payı %: kendi ana bölümü içindeki pay. Genel pay %: mağaza toplamı içindeki pay.", K.f["aciklama"])
    df = R["alt_toplu_genel"].sort_values("ciro", ascending=False)
    kols = ([k("Ana bölüm", "ana_bolum", "metin", 20), k("Alt grup", "alt_grup", "metin", 32)] + metrik_kolonlari(pay_grup="Ana bölüm")
            + [k("Genel pay %", None, "yuzde", 10, f_pay("Ciro (TL)"))] + sira_kolonlari() + [k("Satıldığı ay", "satildigi_ay", "tam", 8)])
    K.tablo(w, 4, 1, df, kols, ad="AltGenel", renk_kolon="Ciro (TL)", dondur=True)

    # 6. ALT GRUPLAR – AY AY: her ay bir blok (yan yana)
    w = ws["ALT GRUPLAR - AY AY"]
    w.write(1, 1, "Alt gruplar — her ay en çoktan en aza", K.f["baslik"])
    w.write(2, 1, "Her ay için ayrı blok (ciroya göre sıralı). Günlük adet: aylar arası adil karşılaştırma için.", K.f["aciklama"])
    aa = R["alt_ay"]
    c = 1
    for a in AY_NO:
        s = aa[aa["ay_no"] == a].sort_values("ciro", ascending=False).copy()
        s["sira"] = range(1, len(s) + 1)
        s["pay"] = s["ciro"] / s["ciro"].sum()
        w.merge_range(3, c, 3, c + 4, f"{AY_ADI[a]} ({GUN[a]} gün)", K.f["blok"])
        K.tablo(w, 4, c, s, [k("Sıra", "sira", "tam", 5), k(f"Alt grup ({AY_KISA[a]})", "alt_grup", "metin", 26),
                             k(f"Ciro {AY_KISA[a]}", "ciro", "tl", 12), k(f"Pay {AY_KISA[a]}", "pay", "yuzde", 7),
                             k(f"Gün.adet {AY_KISA[a]}", "gunluk_adet", "adet1", 9)], ad=f"AltAy{a}", ilk_son=False)
        c += 6
    w.freeze_panes(5, 0)

    # 7. SEZON ISI HARİTASI
    w = ws["SEZON ISI HARITASI"]
    w.write(1, 1, "Sezon ısı haritası (günlük ortalama adet endeksi)", K.f["baslik"])
    w.write(2, 1, "1,00 = o alt grubun ortalama ayı. 1,80 = o ay ortalamanın 1,8 katı satılmış. Kırmızı = yüksek sezon, mavi = düşük.",
            K.f["aciklama"])
    se = R["sezon_alt"].reset_index()
    ordr = R["alt_toplu_genel"].sort_values(["ana_bolum", "ciro"], ascending=[True, False])[["ana_bolum", "alt_grup"]]
    se = ordr.merge(se, on=["ana_bolum", "alt_grup"], how="left")
    zirve = se[AY_NO].idxmax(axis=1).map(AY_ADI)
    se["Zirve ay"] = zirve
    kols = [k("Ana bölüm", "ana_bolum", "metin", 20), k("Alt grup", "alt_grup", "metin", 32)] + \
           [k(AY_KISA[a], a, "endeks", 8) for a in AY_NO] + [k("Zirve ay", "Zirve ay", "metin", 12)]
    son, harf, a0, a1 = K.tablo(w, 4, 1, se, kols, ad="Isi", ilk_son=False, dondur=True)
    w.conditional_format(f"{harf[AY_KISA[AY_NO[0]]]}{a0}:{harf[AY_KISA[AY_NO[-1]]]}{a1}",
                         {"type": "3_color_scale", "min_color": "#5B9BD5", "mid_type": "num", "mid_value": 1,
                          "mid_color": "#FFFFFF", "max_color": "#F8696B"})
    r = K.blok_baslik(w, son + 2, 1, "ANA BÖLÜM SEZON ENDEKSİ", 12)
    sa = R["sezon_ana"].reset_index()
    kols = [k("Ana bölüm", "ana_bolum", "metin", 20)] + [k(AY_KISA[a], a, "endeks", 8) for a in AY_NO]
    son, harf, a0, a1 = K.tablo(w, r, 1, sa, kols, ad="IsiAna", ilk_son=False)
    w.conditional_format(f"{harf[AY_KISA[AY_NO[0]]]}{a0}:{harf[AY_KISA[AY_NO[-1]]]}{a1}",
                         {"type": "3_color_scale", "min_color": "#5B9BD5", "mid_type": "num", "mid_value": 1,
                          "mid_color": "#FFFFFF", "max_color": "#F8696B"})

    # 8. TOP 50
    urun_k = ([k("Sıra", "sira", "tam", 5), k("Ürün", "urun_adi", "metin", 40), k("Ana bölüm", "ana_bolum", "metin", 18),
               k("Alt grup", "alt_grup", "metin", 24), k("Marka", "marka", "metin", 16)] + metrik_kolonlari(pay_grup=None)
              + [k("Satıldığı ay", "satildigi_ay", "tam", 7), k("ABC", "abc_ciro", "metin", 5), k("XYZ", "xyz", "metin", 5)])
    for s, kol, ac in (("TOP 50 CIRO", "ciro", "ciroya"), ("TOP 50 KAR", "kar", "brüt kâra"), ("TOP 50 ADET", "adet", "adede")):
        w = ws[s]
        w.write(1, 1, f"En iyi 50 ürün — {ac} göre", K.f["baslik"])
        w.write(2, 1, "Pay %: bu 50 ürünün toplamı içindeki pay. Kâr = her ayın kendi alış fiyatıyla hesaplanan aylık kârların toplamı.",
                K.f["aciklama"])
        df = M.nlargest(50, kol).copy(); df["sira"] = range(1, len(df) + 1)
        K.tablo(w, 4, 1, df, urun_k, ad=s.replace(" ", ""), renk_kolon={"ciro": "Ciro (TL)", "kar": "Brüt Kâr (TL)", "adet": "Adet"}[kol], dondur=True)

    # 9. GİZLİ KÂR
    w = ws["GIZLI KAR URUNLERI"]
    w.write(1, 1, "Gizli kâr ürünleri", K.f["baslik"])
    gk = R["gizli_kar"]
    r = 3
    w.merge_range(r, 1, r + 1, 14, f"1) Talimattaki tanım: ana bölüm içinde ciroda C, kârda A sınıfı olan ürünler → {len(gk)} ürün. "
                  + ("Veride bu tanıma uyan ürün YOK (az ciro yapan bir ürünün kârda ilk %80'e girmesi bu veride görülmüyor). "
                     "Bu yüzden aşağıda iki yakın liste verildi." if len(gk) == 0 else ""), K.f["uyari"])
    r += 3
    kk = ([k("Ürün", "urun_adi", "metin", 40), k("Ana bölüm", "ana_bolum", "metin", 18), k("Alt grup", "alt_grup", "metin", 22)]
          + metrik_kolonlari()[:6] + [k("Alt grup marjı", "alt_grup_marj", "yuzde", 10), k("ABC ciro", "abc_ciro", "metin", 6),
                                       k("ABC kâr", "abc_kar", "metin", 6), k("Satıldığı ay", "satildigi_ay", "tam", 7)])
    if len(gk):
        son, *_ = K.tablo(w, r, 1, gk, kk, ad="Gizli", renk_kolon="Brüt Kâr (TL)"); r = son + 2
    r = K.blok_baslik(w, r, 1, f"2) CİRODA B, KÂRDA A OLAN ÜRÜNLER ({len(R['gizli_kar_b'])} ürün)", 14,
                      "Cirosu orta, ama ana bölümün kârının ilk %80'ine giren ürünler. Rafta yer verin, kampanyada derin indirim yapmayın.")
    son, *_ = K.tablo(w, r, 1, R["gizli_kar_b"], kk, ad="GizliB", renk_kolon="Brüt Kâr (TL)")
    r = K.blok_baslik(w, son + 2, 1, f"3) MARJI ALT GRUP ORTALAMASININ 1,5 KATI OLAN B/C ÜRÜNLER (ilk {len(R['gizli_kar_aday'])})", 14,
                      "En az 3 ay satılmış, alış fiyatı 0 girilmemiş, marjı %90'ın altında. Çapraz satış ve 'kasa önü' için aday.")
    K.tablo(w, r, 1, R["gizli_kar_aday"], kk, ad="GizliAday", renk_kolon="Brüt Kâr (TL)")
    w.freeze_panes(1, 0)

    # 10. ÖLÜ STOK
    w = ws["OLU STOK"]
    w.write(1, 1, "Az satan ürünler — her biri için ne yapmalı?", K.f["baslik"])
    w.write(2, 1, f"Az satan = 8,5 ayda {C.OLU_STOK_TOPLAM_ADET} adetten az ya da son {C.OLU_STOK_SON_AY_SAYISI} ayda (Temmuz-15 Eylül) satış yok. "
                  "Bunlar 7 karara ayrıldı: Premium / vitrin (pahalı ama kâr bırakıyor), Rakip bırakmış (satıyordu, rakipte bitti), Yeni ürün, "
                  "Sezonluk (kış ürünü), Temel ürün (markette olmalı), Fiyat verisi eksik ve Almayın. Sadece 'Almayın' olanları ilk alımda almayın.",
            K.f["aciklama"])
    kols = ([k("Karar", "karar", "metin", 16), k("Ne yapmalı", "eylem", "metin", 40),
             k("Ana bölüm", "ana_bolum", "metin", 18), k("Alt grup", "alt_grup", "metin", 24), k("Tür", "alt_alt_grup", "metin", 22),
             k("Ürün", "urun_adi", "metin", 40), k("Birim fiyat (TL)", "birim_fiyat", "tl", 11),
             k("Marka", "marka", "metin", 14), k("Adet", "adet", "adet", 8), k("Ciro (TL)", "ciro", "tl", 12),
             k("Brüt Kâr (TL)", "kar", "tl", 12), k("Satıldığı ay", "satildigi_ay", "tam", 7),
             k("Son 3 ay adet", "son3_adet", "adet", 8), k("İlk ay", "ilk_ay", "metin", 10), k("Son ay", "son_ay", "metin", 10),
             k("Neden", "neden", "metin", 48)])
    K.tablo(w, 4, 1, R["olu_stok"], kols, ad="Olu", ilk_son=False, dondur=True)

    # 11. ALIŞ FİYATI DEĞİŞİMLERİ
    w = ws["ALIS FIYATI DEGISIMLERI"]
    w.write(1, 1, "Alış fiyatı değişimleri (ilk satılan ay → son satılan ay)", K.f["baslik"])
    w.write(2, 1, "En az 3 ay satılmış ve toplam cirosu 20.000 TL üstü ürünler. Birim alış = o ayın toplam maliyeti / adedi. "
                  "Alış fiyatı 0 girilen aylar hesaba katılmadı.", K.f["aciklama"])
    cand = M[(M["satildigi_ay"] >= 3) & (M["ciro"] >= 20000) & M["alis_degisim"].notna() & (M["ilk_ay"] != M["son_ay"])]
    kols = ([k("Ürün", "urun_adi", "metin", 40), k("Alt grup", "alt_grup", "metin", 22), k("İlk ay", "ilk_ay", "metin", 9),
             k("İlk ay alış (TL)", "ilk_alis", "tl2", 12), k("Son ay", "son_ay", "metin", 9), k("Son ay alış (TL)", "son_alis", "tl2", 12),
             k("Alış değişim %", "alis_degisim", "yuzde", 10), k("İlk satış fiyatı", "ilk_satis", "tl2", 12),
             k("Son satış fiyatı", "son_satis", "tl2", 12), k("Satış değişim %", "satis_degisim", "yuzde", 10),
             k("Ciro (TL)", "ciro", "tl", 13)])
    r = K.blok_baslik(w, 4, 1, "ALIŞ FİYATI EN ÇOK ARTAN 50 ÜRÜN", 12)
    son, *_ = K.tablo(w, r, 1, cand.nlargest(50, "alis_degisim"), kols, ad="AlisArtan", ilk_son=False)
    r = K.blok_baslik(w, son + 2, 1, "ALIŞ FİYATI EN ÇOK AZALAN 50 ÜRÜN", 12)
    son, *_ = K.tablo(w, r, 1, cand.nsmallest(50, "alis_degisim"), kols, ad="AlisAzalan", ilk_son=False)
    r = K.blok_baslik(w, son + 2, 1, "ALT GRUP BAZINDA ORTALAMA ALIŞ DEĞİŞİMİ (ciro ağırlıklı)", 12)
    cg = cand.groupby(["ana_bolum", "alt_grup"]).apply(
        lambda x: pd.Series({"urun": len(x), "ort": np.average(x["alis_degisim"], weights=x["ciro"])})).reset_index()
    K.tablo(w, r, 1, cg.sort_values("ort", ascending=False),
            [k("Ana bölüm", "ana_bolum", "metin", 18), k("Alt grup", "alt_grup", "metin", 26), k("Ürün sayısı", "urun", "tam", 8),
             k("Ort. alış değişimi", "ort", "yuzde", 12)], ad="AlisAlt", ilk_son=False)

    # 12. FİYAT KONUMLANDIRMA
    w = ws["FIYAT KONUMLANDIRMA"]
    w.write(1, 1, "Fiyat konumlandırma — rakibin raf fiyatları", K.f["baslik"])
    w.write(2, 1, "Ürünlerin dönem ortalama satış fiyatı (KDV dahil, TL). Bantlar: alt gruptaki ürünlerin fiyatına göre üçe bölündü "
                  "(en ucuz 1/3 = Ekonomik, orta 1/3 = Orta, en pahalı 1/3 = Premium). Farklı boy/gramajlar aynı alt grupta olduğu için yorumlarken dikkat.",
            K.f["aciklama"])
    r = K.blok_baslik(w, 4, 1, "ALT GRUP FİYAT ARALIĞI", 12)
    kols = [k("Ana bölüm", "ana_bolum", "metin", 18), k("Alt grup", "alt_grup", "metin", 28), k("Ürün sayısı", "urun_sayisi", "tam", 8),
            k("En düşük", "en_dusuk", "tl2", 11), k("Medyan", "medyan", "tl2", 11), k("En yüksek", "en_yuksek", "tl2", 11),
            k("Adet ağırlıklı ort.", "adet_agirlikli_ort", "tl2", 12), k("Ekonomik üst sınır", "bant1_ust", "tl2", 12),
            k("Orta üst sınır", "bant2_ust", "tl2", 12)]
    son, *_ = K.tablo(w, r, 1, R["fiyat_ozet"], kols, ad="FiyatOzet", ilk_son=False)
    r = K.blok_baslik(w, son + 2, 1, "FİYAT BANDINA GÖRE SATIŞ (hangi bant en çok satıyor?)", 12,
                      "Ciro payı / adet payı: o alt grubun toplamı içindeki pay.")
    kols = [k("Ana bölüm", "ana_bolum", "metin", 18), k("Alt grup", "alt_grup", "metin", 28), k("Bant", "bant", "metin", 12),
            k("Fiyat min", "min_fiyat", "tl2", 11), k("Fiyat max", "max_fiyat", "tl2", 11), k("Ürün", "urun", "tam", 7),
            k("Adet", "adet", "adet", 10), k("Ciro (TL)", "ciro", "tl", 13), k("Adet payı", "adet_pay", "yuzde", 9),
            k("Ciro payı", "ciro_pay", "yuzde", 9), k("Marj", "marj", "yuzde", 8)]
    son, harf, a0, a1 = K.tablo(w, r, 1, R["fiyat_bant"], kols, ad="FiyatBant", ilk_son=False)
    w.conditional_format(f"{harf['Ciro payı']}{a0}:{harf['Ciro payı']}{a1}", {"type": "data_bar", "bar_color": "#5B9BD5"})
    w.freeze_panes(1, 0)

    # 13. ABC-XYZ
    w = ws["ABC-XYZ"]
    w.write(1, 1, "ABC × XYZ — stok önceliği ve talep istikrarı", K.f["baslik"])
    w.write(2, 1, "ABC: ana bölüm içinde ciroya göre (A = cironun ilk %80'i, B = %80-95, C = son %5). "
                  "XYZ: aylık günlük satışın değişkenliği (X < 0,25 istikrarlı, Y 0,25-0,50 dalgalı, Z > 0,50 sezonluk/düzensiz).",
            K.f["aciklama"])
    w.write(3, 1, "Trend arındırılmış XYZ: önce mağazanın genel sezon etkisi çıkarılır (resortta her şey yazın artıyor), "
                  "sonra ürünün kendi dalgalanması ölçülür. Sipariş planı için bu daha anlamlı.", K.f["aciklama"])
    r = 5
    for kol, bas in (("abc_xyz", "TALİMATTAKİ XYZ (ham)"), ("abc_xyz_duz", "TREND ARINDIRILMIŞ XYZ")):
        r = K.blok_baslik(w, r, 1, bas, 10)
        mx = M.groupby(kol).agg(urun=("urun_id", "size"), ciro=("ciro", "sum"), kar=("kar", "sum")).reset_index()
        mx["anlam"] = mx[kol].map(lambda x: {"AX": "Çekirdek stok — düzenli sipariş, asla eksik kalmasın",
                                            "AY": "Önemli, dalgalı — emniyet stoku yüksek tut",
                                            "AZ": "Önemli, sezonluk — sezon öncesi büyük alım",
                                            "BX": "Düzenli, orta önem", "BY": "Orta önem, dalgalı", "BZ": "Orta önem, sezonluk",
                                            "CX": "Az ama düzenli — az çeşit", "CY": "Az, dalgalı — sınırlı",
                                            "CZ": "Az ve düzensiz — alma ya da deneme"}.get(x, ""))
        son, *_ = K.tablo(w, r, 1, mx, [k("Sınıf", kol, "metin", 8), k("Ürün sayısı", "urun", "tam", 10),
                                        k("Ciro (TL)", "ciro", "tl", 14), k("Brüt Kâr (TL)", "kar", "tl", 14),
                                        k("Ciro payı %", None, "yuzde", 10, f_pay("Ciro (TL)")), k("Anlamı", "anlam", "metin", 50)],
                          ad=kol, ilk_son=False)
        r = son + 2
    r = K.blok_baslik(w, r, 1, "ÇEKİRDEK STOK (AX + AY, trend arındırılmış) — ciroya göre", 12)
    cek = M[M["abc_xyz_duz"].isin(["AX", "AY"])].sort_values("ciro", ascending=False)
    K.tablo(w, r, 1, cek, [k("Ürün", "urun_adi", "metin", 40), k("Ana bölüm", "ana_bolum", "metin", 18),
                           k("Alt grup", "alt_grup", "metin", 22), k("Ciro (TL)", "ciro", "tl", 13), k("Adet", "adet", "adet", 9),
                           k("ABC-XYZ (düz.)", "abc_xyz_duz", "metin", 8), k("ABC-XYZ (ham)", "abc_xyz", "metin", 8),
                           k("CV (düz.)", "cv_duz", "ondalik", 8)], ad="Cekirdek", renk_kolon="Ciro (TL)")

    # 14. YÖNTEM
    w = ws["YONTEM VE VARSAYIMLAR"]
    w.write(1, 1, "Yöntem ve varsayımlar", K.f["baslik"])
    satirlar = [
        ("Veri", f"Rakip marketin 9 aylık özet satış raporu (Ocak-Ağustos tam ay, Eylül 1-15). Her raporda ürün bazında: satılan adet, "
                 f"satış fiyatı (KDV dahil), maliyet, alış fiyatı, kâr/zarar, oran %, net tutar. Ürün kodu/barkod ve kategori yok."),
        ("Gün sayıları", ", ".join(f"{AY_ADI[a]}: {GUN[a]}" for a in AY_NO) + f". Toplam {R['TOPLAM_GUN']} gün. Ocak'ın tamamı açık "
                         "kabul edildi (rakip 'Ocak başında' açıldı; kesin gün veride yok)."),
        ("Ciro", "Raporun 'Net Tutar Yerel Döviz Dahil' kolonu (KDV dahil satış tutarı)."),
        ("Maliyet", "Raporun 'Maliyet' kolonu (satır bazında toplam maliyet). Aynı ay içinde aynı ürün birden fazla satırda ise maliyetler toplandı; "
                    "ayın birim alışı = ayın toplam maliyeti / ayın adedi (adet ağırlıklı ortalama)."),
        ("Brüt kâr", "Her ürünün her ayı için: ciro − o ayın maliyeti. Toplam kâr = aylık kârların toplamı. Tek bir ortalama alış fiyatı ile kâr hesaplanmadı."),
        ("Marj %", "Brüt kâr / Ciro. Rakip raporundaki 'Oran %' kolonu MARJ'dır (kontrol: 39.582 satırın 38.793'ünde birebir; farklı olanlar alış fiyatı 0 girilen satırlar, raporda 0 yazıyor)."),
        ("Markup %", "Brüt kâr / Maliyet."),
        ("KDV", "Satış fiyatları ve ciro KDV dahil. Raporun kârı da KDV dahil ciro üzerinden. Gerçek (KDV hariç) brüt marj daha düşüktür; "
                "karşılaştırmalar kendi içinde tutarlıdır."),
        ("Para birimi", "Tüm tutarlar TL (fiyat seviyeleri TL ile tutarlı: ör. 70cl viski 900-1.500 TL). Kur dönüşümü yapılmadı."),
        ("Alış fiyatı 0", "Bazı satırlarda alış fiyatı/maliyet 0 girilmiş (kâr = ciro görünür). Silinmedi; KONTROL_RAPORU'nda listelendi. "
                          "Gizli kâr aday listesi ve alış fiyatı değişimi bu satırları dışarıda bırakır."),
        ("İade", "Hiçbir raporda negatif adet (iade) yok. 0 adetli satırlar korundu."),
        ("Ürün kimliği", "Barkod yok; ürün adı normalize edilerek (büyük harf, Türkçe karakter, boşluk/noktalama) eşleştirildi. "
                         "Yazım hatası düzeyindeki farklar bulanık eşleştirme ile birleştirildi (eslestirme/urun_birlestirme.csv)."),
        ("Kategori", "Marka sözlüğü + anahtar kelime kuralları (scripts/kurallar.py). Düzeltme: eslestirme/kategori_eslestirme.csv dosyasını "
                     "düzeltip 'python scripts/run_all.py' çalıştırın."),
        ("ABC", "Her ana bölüm içinde ürünler ciroya göre sıralandı; önceki ürünlerin kümülatif payı < %80 → A, < %95 → B, kalan → C. Kâra göre ABC aynı şekilde."),
        ("XYZ", "Ürünün ilk satıldığı aydan Eylül'e kadar aylık günlük ortalama adetlerinin değişim katsayısı (std/ortalama). "
                "3 aydan az verisi olan ürünler Z sayıldı. Ek olarak mağaza genel sezon endeksine bölünmüş 'trend arındırılmış' XYZ verildi."),
        ("Sezon endeksi", "Alt grubun ay içindeki günlük ortalama adedi / 9 ayın günlük ortalamalarının ortalaması. Ekim-Aralık veride yok."),
        ("Az satanlar", f"Toplam adet < {C.OLU_STOK_TOPLAM_ADET} ya da son {C.OLU_STOK_SON_AY_SAYISI} ayda (Temmuz-Eylül) satış yok. Karar sırası: "
                        f"alış fiyatı 0 payı > %{C.SIFIR_MALIYET_PAY*100:.0f} → Fiyat verisi eksik; çok pahalı ve hâlâ satan alkol/puro/parfüm → Premium; "
                        f"ilk satışı Temmuz ve sonrası → Yeni ürün; son 3 ayda satış yok ama ≥{C.RAKIP_BIRAKTI_ADET} adet ya da ≥{C.RAKIP_BIRAKTI_AY} ay satmış → Rakip bırakmış; "
                        f"satışın ≥%80'i Ocak-Mart → Sezonluk; kâr ≥ {C.PREMIUM_KAR:,} TL ya da birim fiyat ≥ {C.PREMIUM_FIYAT:,} TL → Premium; "
                        "temel ihtiyaç listesindeyse → Temel ürün; kalanlar → Almayın (aynı türde iyi satan bir alternatif yazılır)."),
        ("Mal alım önerisi", f"önerilen aylık adet = sezonun günlük ortalaması × {C.SIPARIS_GUN}; emniyet stoku = günlük ort. × "
                             f"{C.TEDARIK_SURESI_GUN} gün × {C.EMNIYET_KATSAYISI}; ilk alım = (aylık + emniyet) × %{C.ILK_AY_ORANI*100:.0f}. "
                             "Parametreler 09_MAL_ALIM_LISTESI.xlsx içinde sarı hücrelerden değiştirilebilir."),
        ("Uyarı", "Bu rakamlar rakibin satışıdır. SAYMAR'ın açılış dönemi, konumu ve fiyatı farklı olacağı için ilk ay önerilerin "
                  "yaklaşık %60-70'i ile başlayıp gerçek satışa göre ayarlamak daha güvenlidir."),
    ]
    r = 3
    for a, b_ in satirlar:
        w.write(r, 1, a, K.f["altbaslik"]); w.merge_range(r, 2, r, 12, b_, K.f["metin_wrap"]); w.set_row(r, 42); r += 1
    w.set_column(1, 1, 20); w.set_column(2, 12, 12)
    K.kapat()


# ---------------------------------------------------------------- mal alım listesi
def mal_alim():
    K = Kitap(C.CIKTI / "09_MAL_ALIM_LISTESI.xlsx")
    M = R["urun"].copy()
    ac = K.sayfa("ACIKLAMA VE PARAMETRELER", geri=("← 00_ANA_RAPOR", ANA_LINK), tab_renk="#FFC000")
    ab = K.sayfa("A-B URUNLER (ONERI)", geri=("← Açıklama ve parametreler", "internal:'ACIKLAMA VE PARAMETRELER'!A1"))
    bu = K.sayfa("BUTCE OZETI", geri=("← Açıklama ve parametreler", "internal:'ACIKLAMA VE PARAMETRELER'!A1"))
    ce = K.sayfa("CEKIRDEK STOK", geri=("← Açıklama ve parametreler", "internal:'ACIKLAMA VE PARAMETRELER'!A1"))
    cc = K.sayfa("C URUNLER (DENEME)", geri=("← Açıklama ve parametreler", "internal:'ACIKLAMA VE PARAMETRELER'!A1"))
    ac.write(1, 1, "SAYMAR — ilk mal alım ve sipariş önerisi", K.f["baslik"])
    ac.merge_range(3, 1, 5, 10, "UYARI: Bu rakamlar RAKİBİN satışıdır. SAYMAR'ın açılış dönemi, konumu ve fiyatı farklı olacağı için "
                   "ilk ay önerilerin yaklaşık %60-70'i ile başlayıp gerçek satışa göre ayarlamak daha güvenli. Aşağıdaki 'İlk ay oranı' bunu yapar.",
                   K.f["uyari"])
    ac.write(7, 1, "PARAMETRELER (sarı hücreleri değiştirin, tüm liste otomatik güncellenir)", K.f["altbaslik"])
    params = [("Tedarik süresi (gün)", C.TEDARIK_SURESI_GUN, "param", "TedarikGun"),
              ("Emniyet katsayısı", C.EMNIYET_KATSAYISI, "param", "EmniyetKatsayi"),
              ("İlk ay oranı (rakip satışının yüzdesi)", C.ILK_AY_ORANI, "param_y", "IlkAyOrani"),
              ("Sipariş dönemi (gün)", C.SIPARIS_GUN, "param", "SiparisGun"),
              ("Sezon (kis / bahar / yaz)", C.VARSAYILAN_SEZON, "param", "Sezon")]
    for i, (et, v, f, nm) in enumerate(params):
        ac.write(8 + i, 1, et, K.f["normal"]); ac.write(8 + i, 5, v, K.f[f])
        K.wb.define_name(nm, f"='ACIKLAMA VE PARAMETRELER'!$F${9 + i}")
    ac.data_validation(12, 5, 12, 5, {"validate": "list", "source": ["kis", "bahar", "yaz"]})
    acik = [f"kis = Ocak-Mart günlük ortalaması (Aralık-Şubat açılışı için en yakın veri; Ekim-Aralık veride yok)",
            "bahar = Nisan-Mayıs günlük ortalaması", "yaz = Haziran-15 Eylül günlük ortalaması (yüksek sezon)",
            "Önerilen aylık adet = seçili sezonun günlük ortalama adedi × sipariş dönemi",
            "Emniyet stoku = günlük ortalama adet × tedarik süresi × emniyet katsayısı",
            "İlk alım önerisi = YUKARI YUVARLA((aylık + emniyet) × ilk ay oranı)",
            "Tahmini alım tutarı = ilk alım × rakibin son ay alış fiyatı (SAYMAR'ın kendi alış fiyatı farklı olabilir)",
            "Sadece A ve B ürünleri için öneri üretildi. C ürünleri ayrı sayfada: 'minimum / deneme'."]
    for i, t in enumerate(acik):
        ac.write(15 + i, 1, "• " + t, K.f["normal"])
    for i, (s, a) in enumerate((("A-B URUNLER (ONERI)", "Ürün ürün öneri listesi"), ("BUTCE OZETI", "Ana bölüm ve alt grup bazında toplam bütçe"),
                                ("CEKIRDEK STOK", "Asla eksik olmaması gereken AX/AY ürünleri"), ("C URUNLER (DENEME)", "C sınıfı: minimum / deneme"))):
        ac.write_url(25 + i, 1, f"internal:'{s}'!A1", K.f["link_b"], string=f"→ {s}"); ac.write(25 + i, 5, a, K.f["aciklama"])
    ac.set_column(1, 4, 14); ac.set_column(5, 5, 12)

    df = M[M["abc_ciro"].isin(["A", "B"])].sort_values(["ana_bolum", "alt_grup", "ciro"], ascending=[True, True, False])
    ab.write(1, 1, "A ve B ürünleri — sipariş önerisi", K.f["baslik"])
    ab.write(2, 1, "Mavi/sarı parametreler 'ACIKLAMA VE PARAMETRELER' sayfasında. Formül kolonları: Seçili sezon günlük, Önerilen aylık, Emniyet, İlk alım, Tutar.",
             K.f["aciklama"])

    def f_sezon(ctx, r):
        h = ctx["harf"]
        return (f'=IF(Sezon="yaz",{h["Günlük ort. YAZ"]}{r},IF(Sezon="bahar",{h["Günlük ort. BAHAR"]}{r},{h["Günlük ort. KIŞ"]}{r}))')
    kols = [k("Ana bölüm", "ana_bolum", "metin", 16), k("Alt grup", "alt_grup", "metin", 22), k("Marka", "marka", "metin", 14),
            k("Ürün", "urun_adi", "metin", 40), k("Hacim / Gramaj", "hacim_gramaj", "metin", 9), k("ABC", "abc_ciro", "metin", 5),
            k("XYZ (düz.)", "xyz_duz", "metin", 6), k("Satıldığı ay", "satildigi_ay", "tam", 7),
            k("Rakip toplam adet", "adet", "adet", 10), k("Günlük ort. KIŞ", "gunluk_kis", "adet1", 9),
            k("Günlük ort. BAHAR", "gunluk_bahar", "adet1", 9), k("Günlük ort. YAZ", "gunluk_yaz", "adet1", 9),
            k("Seçili sezon günlük", None, "adet1", 10, f_sezon),
            k("Önerilen aylık adet", None, "adet", 10, lambda c, r: f'=ROUND({c["harf"]["Seçili sezon günlük"]}{r}*SiparisGun,0)'),
            k("Emniyet stoku", None, "adet", 9, lambda c, r: f'=ROUNDUP({c["harf"]["Seçili sezon günlük"]}{r}*TedarikGun*EmniyetKatsayi,0)'),
            k("İLK ALIM ÖNERİSİ", None, "adet", 11,
              lambda c, r: f'=ROUNDUP(({c["harf"]["Önerilen aylık adet"]}{r}+{c["harf"]["Emniyet stoku"]}{r})*IlkAyOrani,0)'),
            k("Son ay alış (TL)", "son_alis_any", "tl2", 11),
            k("Tahmini alım tutarı (TL)", None, "tl", 13,
              lambda c, r: f'=IF(N({c["harf"]["Son ay alış (TL)"]}{r})=0,0,{c["harf"]["İLK ALIM ÖNERİSİ"]}{r}*{c["harf"]["Son ay alış (TL)"]}{r})'),
            k("Son ay satış (TL)", "son_satis", "tl2", 11), k("Marj %", "marj", "yuzde", 8)]
    son, harf, a0, a1 = K.tablo(ab, 4, 1, df, kols, ad="Oneri", ilk_son=False, dondur=True)
    ab.conditional_format(f"{harf['İLK ALIM ÖNERİSİ']}{a0}:{harf['İLK ALIM ÖNERİSİ']}{a1}", {"type": "data_bar", "bar_color": "#70AD47"})

    # Bütçe özeti (SUMIF ile)
    bu.write(1, 1, "Bütçe özeti — ilk alım (seçili sezon ve parametrelere göre)", K.f["baslik"])
    sh = "'A-B URUNLER (ONERI)'"
    rng = lambda b: f"{sh}!${harf[b]}${a0}:${harf[b]}${a1}"
    bu.write_row(3, 1, ["Ana bölüm", "Ürün sayısı", "İlk alım adedi", "Tahmini tutar (TL)", "Pay %"], K.f["ay_baslik"])
    anas = [a for a, _ in C.ANA_BOLUMLER if a in set(df["ana_bolum"])]
    for i, a in enumerate(anas):
        rr = 4 + i
        bu.write(rr, 1, a, K.f["normal"])
        bu.write_formula(rr, 2, f'=COUNTIF({rng("Ana bölüm")},B{rr+1})', K.f["tam"])
        bu.write_formula(rr, 3, f'=SUMIF({rng("Ana bölüm")},B{rr+1},{rng("İLK ALIM ÖNERİSİ")})', K.f["adet"])
        bu.write_formula(rr, 4, f'=SUMIF({rng("Ana bölüm")},B{rr+1},{rng("Tahmini alım tutarı (TL)")})', K.f["tl"])
        bu.write_formula(rr, 5, f'=IF(SUM($E$5:$E${4+len(anas)})=0,0,E{rr+1}/SUM($E$5:$E${4+len(anas)}))', K.f["yuzde"])
    rr = 4 + len(anas)
    bu.write(rr, 1, "TOPLAM", K.f["altbaslik"])
    for cidx, L in ((2, "C"), (3, "D"), (4, "E")):
        bu.write_formula(rr, cidx, f"=SUM({L}5:{L}{rr})", K.f["tl" if L == "E" else "adet"])
    r2 = rr + 3
    bu.write(r2 - 1, 1, "Alt grup bazında", K.f["altbaslik"])
    bu.write_row(r2, 1, ["Ana bölüm", "Alt grup", "Ürün sayısı", "İlk alım adedi", "Tahmini tutar (TL)"], K.f["ay_baslik"])
    alts = df[["ana_bolum", "alt_grup"]].drop_duplicates().values.tolist()
    for i, (a, al) in enumerate(alts):
        rr = r2 + 1 + i
        bu.write(rr, 1, a, K.f["normal"]); bu.write(rr, 2, al, K.f["normal"])
        bu.write_formula(rr, 3, f'=COUNTIFS({rng("Ana bölüm")},B{rr+1},{rng("Alt grup")},C{rr+1})', K.f["tam"])
        bu.write_formula(rr, 4, f'=SUMIFS({rng("İLK ALIM ÖNERİSİ")},{rng("Ana bölüm")},B{rr+1},{rng("Alt grup")},C{rr+1})', K.f["adet"])
        bu.write_formula(rr, 5, f'=SUMIFS({rng("Tahmini alım tutarı (TL)")},{rng("Ana bölüm")},B{rr+1},{rng("Alt grup")},C{rr+1})', K.f["tl"])
    bu.set_column(1, 2, 28); bu.set_column(3, 5, 16)

    ce.write(1, 1, "Çekirdek stok — rafta asla eksik olmamalı (A sınıfı ve trend arındırılmış X/Y)", K.f["baslik"])
    cek = M[M["abc_xyz_duz"].isin(["AX", "AY"])].sort_values("ciro", ascending=False)
    K.tablo(ce, 3, 1, cek, [k("Ana bölüm", "ana_bolum", "metin", 16), k("Alt grup", "alt_grup", "metin", 22),
                            k("Ürün", "urun_adi", "metin", 40), k("Ciro (TL)", "ciro", "tl", 13), k("Adet", "adet", "adet", 9),
                            k("Günlük ort. KIŞ", "gunluk_kis", "adet1", 9), k("Günlük ort. YAZ", "gunluk_yaz", "adet1", 9),
                            k("Sınıf", "abc_xyz_duz", "metin", 6)], ad="Cek", renk_kolon="Ciro (TL)", dondur=True)
    cc.write(1, 1, "C ürünleri — minimum / deneme", K.f["baslik"])
    cc.write(2, 1, "Ana bölüm cirosunun son %5'ini yapan ürünler. Öneri: hiç almayın ya da 1 koli/birkaç adetle deneyin; satarsa B'ye yükseltin.",
             K.f["aciklama"])
    dc = M[M["abc_ciro"] == "C"].sort_values(["ana_bolum", "ciro"], ascending=[True, False]).copy()
    dc["oneri"] = "minimum / deneme"
    K.tablo(cc, 4, 1, dc, [k("Ana bölüm", "ana_bolum", "metin", 16), k("Alt grup", "alt_grup", "metin", 22),
                           k("Ürün", "urun_adi", "metin", 40), k("Adet", "adet", "adet", 8), k("Ciro (TL)", "ciro", "tl", 12),
                           k("Satıldığı ay", "satildigi_ay", "tam", 7), k("Öneri", "oneri", "metin", 18)], ad="CUrun", ilk_son=False, dondur=True)
    K.kapat()


def main():
    C.CIKTI.mkdir(exist_ok=True)
    yukle()
    P = plan()
    with open(C.ISLENMIS / "sheet_plani.pkl", "wb") as f:
        pickle.dump(P, f)
    ana_rapor(P)
    print("00_ANA_RAPOR.xlsx")
    for ana, _ in C.ANA_BOLUMLER:
        bolum_dosyasi(ana, P[ana])
        print(P[ana]["dosya"])
    mal_alim()
    print("09_MAL_ALIM_LISTESI.xlsx")


if __name__ == "__main__":
    main()
