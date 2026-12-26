"""Adım 9: Tek dosyalık yerel uygulama -> cikti/SAYMAR_Uygulama.html

Çift tıklayınca tarayıcıda açılır; internet ve kurulum gerekmez. Tüm veri dosyanın içine gömülür.
Hesaplananlar (bu dosyada, Python'da):
  - Ürün × ay satışları (adet, ciro, kâr, satış ve alış fiyatı)
  - Ay ay fiyat önerisi (Aralık 2026 – Kasım 2027)
  - 100 ürünlük sipariş planı (ne zaman artır / azalt)
  - Tarihli kampanya takvimi (2026 verisi + 2027 takvimi)
"""
import json
import math
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C

AY_KISA = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl"]
AY_TAM = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
# Plan ayları: SAYMAR'ın ilk 12 ayı (Aralık 2026 – Kasım 2027)
PLAN = [(2026, 12)] + [(2027, m) for m in range(1, 12)]
PLAN_AD = [f"{AY_TAM[m-1]} {y}" for y, m in PLAN]
GUN_AY = {1: 31, 2: 28, 3: 31, 4: 30, 5: 31, 6: 30, 7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31}
ACILIS_KATSAYI = [0.65, 0.65, 0.80, 0.80] + [1.0] * 8   # ilk aylarda rakibin %65'i, sonra %80, sonra %100

TRAFIK_GRUP = {"Su", "Ekmek / Unlu Mamul", "Süt", "Yumurta", "Gazlı İçecek", "Ayran / Kefir", "Buz", "Bira", "Soda / Maden Suyu"}
TURIST_GRUP = {"Plaj, Seyahat & Giyim", "Güneş Bakımı", "Hediyelik / Hatıra", "Dondurma", "Hazır Kokteyl / RTD / Cider",
               "Pil / Elektronik", "Puro / Sigarillo"}
ARALIK_ARTIS = {"Köpüklü / Şampanya": 1.6, "Likör": 1.3, "Votka": 1.3, "Çikolata / Şekerleme": 1.25, "Viski": 1.15,
                "Şarap – Kırmızı": 1.2, "Şarap – Beyaz": 1.1, "Şarap – Diğer": 1.1}


def r2(x, n=2):
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return None
    return round(float(x), n)


def psikolojik(f, yon="yakin"):
    """Raf fiyatını rakibin kullandığı biçime yuvarlar: 24,99 / 54,99 / 149,99 / 1.499,99.
    yon="asagi": müşteri çeken ürünlerde aşağı yuvarla (rakipten pahalı görünmesin)."""
    if f is None or f <= 0:
        return None
    adim = 0.5 if f < 100 else (5 if f < 1000 else 50)
    k = f / adim
    k = math.floor(k + 0.01) if yon == "asagi" else round(k)
    return max(adim, k * adim) - 0.01


def sezon_endeksi_12(R):
    """Alt grup -> 12 aylık endeks. Ekim-Aralık veride yok: Ekim ≈ (Mayıs+Haziran)/2, Kasım ≈ Şubat,
    Aralık ≈ Ocak (yılbaşı etkisi olan gruplarda artırıldı). Hepsi 'tahmin'."""
    se = R["sezon_alt"].reset_index()
    out = {}
    for _, r in se.iterrows():
        v = [float(r[a]) if pd.notna(r[a]) else 1.0 for a in range(1, 10)]
        ek = (v[4] + v[5]) / 2
        ka = v[1]
        ar = v[0] * ARALIK_ARTIS.get(r["alt_grup"], 1.0)
        out[(r["ana_bolum"], r["alt_grup"])] = v + [ek, ka, ar]
    return out


def enflasyon(R):
    """Ana bölüm bazında aylık fiyat artışı: Ocak ve Eylül'de satılan ürünlerin fiyat oranının medyanından."""
    A = R["ay_urun"]; M = R["urun"].set_index("urun_id")
    p = A[A["adet"] > 0].pivot_table(index="urun_id", columns="ay_no", values="satis_birim")
    out = {}
    if 1 in p.columns and 9 in p.columns:
        oran = (p[9] / p[1]).dropna()
        oran = oran[(oran > 0.5) & (oran < 3)]
        df = pd.DataFrame({"o": oran}).join(M["ana_bolum"])
        for ana, g in df.groupby("ana_bolum"):
            aylik = g["o"].median() ** (1 / 8) - 1
            out[ana] = float(np.clip(aylik, 0.0, 0.035))
        genel = float(np.clip(oran.median() ** (1 / 8) - 1, 0, 0.035))
    else:
        genel = 0.02
    return out, genel


def fiyat_onerileri(R, se12, enf, enf_genel, aktif):
    M = R["urun"]
    A = R["ay_urun"]
    pv_s = A[A["adet"] > 0].pivot_table(index="urun_id", columns="ay_no", values="satis_birim")
    adet_sira = M[M["ana_bolum"] != "TÜTÜN VE AKSESUAR"]["adet"].rank(ascending=False)
    fiyat_tertil = M.groupby(["ana_bolum", "alt_grup"])["ort_satis_fiyati"].transform(lambda s: s.quantile(2 / 3))
    out = {}
    for i, u in M[M["urun_id"].isin(aktif)].iterrows():
        son_s = u["son_satis"]; son_a = u["son_alis_any"] if pd.notna(u["son_alis_any"]) and u["son_alis_any"] > 0 else u["son_alis"]
        if pd.isna(son_s) or son_s <= 0:
            continue
        alt = u["alt_grup"]; ana = u["ana_bolum"]
        if ana == "TÜTÜN VE AKSESUAR" and alt != "Puro / Sigarillo":
            rol = "Sabit"
        elif alt in TRAFIK_GRUP or (adet_sira.get(i, 1e9) <= 300 and u["ort_satis_fiyati"] < 150):
            rol = "Trafik"
        elif alt in TURIST_GRUP or (u["marj"] >= 0.45 and u["marj"] < 0.9):
            rol = "Kâr"
        elif ana == "ALKOL" and u["ort_satis_fiyati"] >= fiyat_tertil.get(i, 1e12):
            rol = "Premium"
        else:
            rol = "Normal"
        e = enf.get(ana, enf_genel)
        idx = se12.get((ana, alt), [1.0] * 12)
        fiyatlar, marjlar, rakip, notlar = [], [], [], []
        for k, (y, m) in enumerate(PLAN):
            ay_fark = (y - 2026) * 12 + m - 9          # Eylül 2026'dan bu yana ay
            baz = son_s * (1 + e) ** ay_fark
            maliyet = (son_a * (1 + e) ** ay_fark) if pd.notna(son_a) and son_a > 0 else None
            ayar = 0.0
            if rol == "Trafik":
                ayar = -0.03
            elif rol == "Kâr" and idx[m - 1] >= 1.3:
                ayar = 0.05
            if rol == "Sabit":      # tütün: fiyatı dağıtıcı belirler -> rakibin güncel fiyatı, enflasyon eklenmez
                f = son_s
                maliyet = son_a if pd.notna(son_a) and son_a > 0 else None
            else:
                f = baz * (1 + ayar)
                taban = 1.03 if rol == "Trafik" else 1.12      # müşteri çeken ürünlerde en az %3, diğerlerinde %12 kâr payı
                if maliyet:
                    f = max(f, maliyet * taban)
                f = psikolojik(f, "asagi" if rol == "Trafik" and not (maliyet and f <= maliyet * taban * 1.01) else "yakin")
            fiyatlar.append(r2(f))
            marjlar.append(r2((f - maliyet) / f, 3) if maliyet and f else None)
            rk = pv_s.loc[u["urun_id"], m] if (m <= 9 and u["urun_id"] in pv_s.index and m in pv_s.columns) else np.nan
            rakip.append(r2(rk))
        out[u["urun_id"]] = {"rol": rol, "f": fiyatlar, "mj": marjlar, "rk": rakip, "enf": r2(e * 100, 1),
                             "son_s": r2(son_s), "son_a": r2(son_a)}
    return out


def siparis_plani(R, se12, n=100):
    M = R["urun"]; A = R["ay_urun"]
    o = R["olu_stok"]
    olu = set(o[o["karar"].isin(["Almayın", "Fiyat verisi eksik"])]["urun_id"])
    aday = M[(~M["urun_id"].isin(olu)) & (M["satildigi_ay"] >= 7) & (M["abc_ciro"].isin(["A", "B"])) & (M["kar"] > 0) & (M["alt_grup"] != "Poşet / Hizmet")]
    aday = aday.sort_values("kar", ascending=False)
    secim, grup_say, tutun = [], {}, 0
    for _, u in aday.iterrows():
        g = u["alt_grup"]
        if grup_say.get(g, 0) >= 8:
            continue
        if u["ana_bolum"] == "TÜTÜN VE AKSESUAR":
            if tutun >= 15:
                continue
            tutun += 1
        grup_say[g] = grup_say.get(g, 0) + 1
        secim.append(u)
        if len(secim) >= n:
            break
    gunluk = A.pivot_table(index="urun_id", columns="ay_no", values="gunluk_adet").reindex(columns=range(1, 10)).fillna(0)
    plan = []
    for u in secim:
        g = gunluk.loc[u["urun_id"]].values
        idx = se12.get((u["ana_bolum"], u["alt_grup"]), [1.0] * 12)
        aktif = g[g > 0]
        ort = aktif.mean() if len(aktif) else 0
        idx_ort = np.mean(idx[:9])
        miktar, kaynak = [], []
        # Ürünün kendi ortalaması × grubunun sezon eğrisi: tek ürünün ay ay gürültüsü yerine düzgün bir sezon planı
        aktif_aylar = [i for i in range(9) if g[i] > 0]
        baz = (sum(g[i] / idx[i] for i in aktif_aylar if idx[i] > 0) / len(aktif_aylar)) if aktif_aylar else 0
        for k, (y, m) in enumerate(PLAN):
            gun_adet = baz * idx[m - 1]
            kaynak.append("veri" if m <= 9 else "tahmin")
            miktar.append(int(math.ceil(gun_adet * GUN_AY[m] * ACILIS_KATSAYI[k])))
        eylem = []
        for k in range(12):
            if k == 0:
                eylem.append("Başlangıç"); continue
            # açılış katsayısının etkisini ayıklayarak gerçek talep değişimine bak
            t0 = miktar[k - 1] / ACILIS_KATSAYI[k - 1] / GUN_AY[PLAN[k - 1][1]]
            t1 = miktar[k] / ACILIS_KATSAYI[k] / GUN_AY[PLAN[k][1]]
            d = (t1 - t0) / t0 if t0 > 0 else 0
            eylem.append(f"ARTIR %{d*100:.0f}" if d >= 0.25 else (f"AZALT %{-d*100:.0f}" if d <= -0.25 else "Aynı"))
        # İnsan diliyle öneri
        tal = [miktar[k] / ACILIS_KATSAYI[k] / GUN_AY[PLAN[k][1]] for k in range(12)]
        zirve = int(np.argmax(tal)); dip = int(np.argmin(tal))
        ilk_artis = next((k for k in range(1, 12) if eylem[k].startswith("ARTIR")), None)
        cumle = []
        if ilk_artis is not None:
            onceki = PLAN_AD[ilk_artis - 1].split()[0]
            cumle.append(f"{onceki} ayının ikinci yarısında siparişi artırmaya başlayın (talep {PLAN_AD[ilk_artis]} itibarıyla yükseliyor).")
        cumle.append(f"En çok satılan ay: {PLAN_AD[zirve]} (en düşük ayın {tal[zirve]/max(tal[dip],1e-9):.1f} katı).")
        dus = next((k for k in range(zirve + 1, 12) if eylem[k].startswith("AZALT")), None)
        if dus is not None:
            cumle.append(f"{PLAN_AD[dus]} itibarıyla siparişi azaltın, stok birikmesin.")
        plan.append({"id": u["urun_id"], "q": miktar, "src": kaynak, "act": eylem, "txt": " ".join(cumle),
                     "kar": r2(u["kar"], 0), "alis": r2(u["son_alis_any"])})
    return plan


def kampanyalar(R):
    """Tarihli kampanyalar. 2027 dini/ hareketli günler yaklaşıktır (teyit edilmeli)."""
    M = R["urun"]
    def b(alt, n=2):
        s = M[M["alt_grup"] == alt].nlargest(n, "ciro")["urun_adi"].str.title().tolist()
        return ", ".join(s)
    def e(alt, ay):
        se = R["sezon_alt"].reset_index(); r = se[se["alt_grup"] == alt]
        return float(r[ay].iloc[0]) if len(r) else float("nan")
    K = []
    def ek(bas, bit, ad, urun, tip, neden, risk, onc, tur="kampanya", dayanak="veri + takvim"):
        K.append({"bas": bas, "bit": bit, "ad": ad, "urun": urun, "tip": tip, "neden": neden, "risk": risk,
                  "onc": onc, "tur": tur, "day": dayanak})
    # --- Aralık 2026 (açılış) ---
    ek("2026-12-01", "2026-12-14", "Açılış kampanyası", f"Su, ekmek, süt, {b('Bira',1)}", "Trafik ürünlerinde açılış fiyatı (%5 indirim), sadakat kartı başlangıcı",
       "Müşteriyi rakipten önce kendinize alıştırın. Trafik ürünleri (su, ekmek, süt, bira) en çok adet satan ürünler.", "Marj kaybı küçük; tütünde indirim YOK (yasa).", "Yüksek")
    ek("2026-12-10", "2026-12-24", "Noel hediye sezonu", f"{b('Likör',2)}, {b('Çikolata / Şekerleme',2)}", "Hediye kutusu: likör + çikolata sabit fiyat",
       "Likör ve çikolata kutuları veride güçlü; İngiliz/Avrupalı sakinler Noel'i kutlar.", "İndirim %10'u geçmesin.", "Yüksek", dayanak="araştırma")
    ek("2026-12-20", "2026-12-31", "Yılbaşı gecesi", f"{b('Köpüklü / Şampanya',2)}, {b('Votka',2)}, buz, cips", "Şampanya + çikolata, votka + meyve suyu bundle; buz ve cipste 3 al 2 öde",
       "Rus/Ukraynalı sakinlerin en büyük bayramı Yılbaşı. Zirveden 1 hafta önce başlayın.", "En büyük risk stok tükenmesi.", "Yüksek", dayanak="araştırma")
    # --- 2027 ---
    ek("2027-01-02", "2027-01-08", "Ortodoks Noeli (7 Ocak)", f"{b('Votka',2)}, köpüklü, çikolata", "Votka + meyve suyu/soda bundle",
       f"Ocak votka endeksi {e('Votka',1):.2f}; Rus/Ukraynalı sakinler 7 Ocak'ı kutlar.", "Derin indirim yok.", "Orta")
    ek("2027-01-11", "2027-01-31", "Düşük sezon – sadakat", f"{b('Çay',2)}, kahve, hellim, ekmek, süt", "10 alışverişte 1 ekmek/süt hediye; çayda 4 al 3 öde",
       f"Ocak-Mart mağaza cirosu yazın yarısından az; müşteri yerleşik sakin. Çay Ocak endeksi {e('Çay',1):.2f}.", "Marj kaybı küçük.", "Yüksek")
    ek("2027-02-01", "2027-02-14", "Sevgililer Günü", f"{b('Şarap – Kırmızı',2)}, {b('Çikolata / Şekerleme',2)}", "Şarap + çikolata kutusu sabit fiyat",
       f"Kırmızı şarap Şubat endeksi {e('Şarap – Kırmızı',2):.2f} (Ocak {e('Şarap – Kırmızı',1):.2f}).", "Şarapta indirim %10'u geçmesin.", "Orta")
    ek("2027-02-08", "2027-03-08", "Ramazan (yaklaşık 8 Şubat – 8 Mart 2027)", f"Hurma, süt, yoğurt, ekmek, {b('Atıştırmalık – Kuruyemiş',2)}", "İftar sepeti; kuruyemişte multibuy",
       f"2026'da Ramazan ayında alkol düştü (Mart rakı endeksi {e('Rakı',3):.2f}). Bu dönemde alkol alımını %30-40 azaltın.", "Alkolde stok fazlası yapmayın.", "Orta")
    ek("2027-03-01", "2027-03-08", "8 Mart Kadınlar Günü", f"{b('Köpüklü / Şampanya',2)}, likör, çikolata", "Prosecco + çikolata bundle; kadın müşteriye küçük çikolata hediye",
       f"Köpüklü Mart endeksi {e('Köpüklü / Şampanya',3):.2f} (Şubat {e('Köpüklü / Şampanya',2):.2f}) — 8 Mart ile örtüşen sıçrama.", "Risk düşük.", "Yüksek")
    ek("2027-03-05", "2027-03-11", "Ramazan Bayramı (yaklaşık 9-11 Mart 2027)", f"Çikolata kutuları, lokum, kolonya, kahve", "Bayram çikolatası multibuy",
       "Bayram ziyaretleri şeker/çikolata talebi yaratır; Türkiye'den bayram turisti gelir.", "Bayram sonrası alkol hızla döner.", "Orta")
    ek("2027-03-15", "2027-03-28", "Batı Paskalyası (28 Mart 2027) + İngiltere tatili", f"{b('Rakı',2)}, {b('Hellim',2)}, {b('Viski',1)}, çikolata yumurta", "Rakı + hellim bundle; misafir sepeti",
       f"2026'da Paskalya ayında sıçrama: rakı {e('Rakı',4):.2f}, hellim {e('Hellim',4):.2f}, cin {e('Cin',4):.2f}.", "Rakıda %5-8'den fazla indirim yok.", "Yüksek")
    ek("2027-04-15", "2027-04-30", "Sezon öncesi güneş kremi", f"{b('Güneş Bakımı',2)}, plaj ürünleri", "Güneş kreminde 2. üründe %20",
       f"Güneş kremi endeksi Nisan {e('Güneş Bakımı',4):.2f} → Haziran {e('Güneş Bakımı',6):.2f} → Ağustos {e('Güneş Bakımı',8):.2f}.", "Marj ~%46, erken indirim kârı az etkiler.", "Orta")
    ek("2027-04-20", "2027-05-02", "Ortodoks Paskalyası (2 Mayıs 2027) + 1 Mayıs", f"{b('Rakı',1)}, şarap, kırmızı yumurta, {b('Peynir',1)}", "Paskalya sofrası bundle",
       "Rus/Ukraynalı ve Rum ziyaretçiler için önemli bayram.", "Kısa süreli talep.", "Orta")
    ek("2027-05-03", "2027-05-12", "9 Mayıs Zafer Günü + mangal sezonu", f"{b('Bira',2)}, votka, şarküteri, kömür", "Mangal paketi: bira + sucuk + kömür",
       f"Mayıs şarküteri endeksi {e('Şarküteri',5):.2f}, bira {e('Bira',5):.2f}; havalar ısınıyor.", "Birada %5-10, şarküteride tam fiyat.", "Orta")
    ek("2027-05-12", "2027-05-19", "Kurban Bayramı (yaklaşık 16-19 Mayıs 2027)", f"{b('Rakı',2)}, hellim, meze, 5L su", "Rakı + meze bundle; 5L suda multibuy",
       "Bayram tatili Türkiye'den kısa süreli turist getirir.", "Stok fazlası yapmayın.", "Orta")
    ek("2027-06-01", "2027-06-20", "Yaz sezonu açılışı", f"{b('Su',2)}, {b('Bira',2)}, {b('Dondurma',2)}", "Su ve birada multibuy; dondurmayı kasa önüne koyun",
       f"Su endeksi Mayıs {e('Su',5):.2f} → Temmuz {e('Su',7):.2f}; dondurma Haziran {e('Dondurma',6):.2f} → Temmuz {e('Dondurma',7):.2f}.", "Suda marj kaybı küçük.", "Yüksek")
    ek("2027-07-01", "2027-07-31", "Zirve sezon – plaj paketi", f"Su + {b('Atıştırmalık – Cips',1)} + {b('Güneş Bakımı',1)}", "Trafik ürününde %5 indirim, kâr ürününü bundle ile satın",
       f"Temmuz cips endeksi {e('Atıştırmalık – Cips',7):.2f}, plaj ürünleri {e('Plaj, Seyahat & Giyim',7):.2f}.", "Zirvede derin indirim yok; emniyet stoku yüksek.", "Yüksek")
    ek("2027-08-01", "2027-08-31", "En yüksek ay – içki eşleşmeleri", f"{b('Cin',2)} + tonik + buz, {b('Viski',2)} + buz", "Cin + tonik + buz; viski + buz bundle (tam fiyat)",
       f"Ağustos likör endeksi {e('Likör',8):.2f}, cin {e('Cin',8):.2f}.", "Stok devir hızı için; marj için değil.", "Yüksek")
    ek("2027-09-10", "2027-09-30", "Sezon sonu – çiftler / emekliler", f"Beyaz şarap, köpüklü", "Seçili şaraplarda 3 al 2 öde",
       f"Eylül beyaz şarap endeksi {e('Şarap – Beyaz',9):.2f}, köpüklü {e('Köpüklü / Şampanya',9):.2f}.", "Yavaş satan şarapları eritir.", "Orta")
    ek("2027-10-20", "2027-10-31", "İngiltere yarı dönem tatili + 29 Ekim", "PG Tips çay, McVitie's bisküvi, süt, bira", "İngiliz misafir sepeti: çay + bisküvi + süt",
       "Ekim verisi YOK. Omuz sezonu; İngiliz aileler gelir. Veride PG Tips ve McVitie's güçlü.", "Küçük ölçekte deneyin.", "Orta", dayanak="araştırma")
    ek("2027-11-10", "2027-11-30", "15 Kasım + Black Friday – kış stoku", "Temizlik, kâğıt ürünler, kahve, çay, konserve", "4 al 3 öde; sadakat programı",
       "Kasım verisi YOK. Düşük sezon, yerleşik sakin. Temizlik/kişisel bakım marjları ~%40.", "Risk düşük.", "Orta", dayanak="araştırma")
    gunler = [("2026-12-25", "Noel"), ("2026-12-31", "Yılbaşı gecesi"), ("2027-01-01", "Yılbaşı"), ("2027-01-07", "Ortodoks Noeli"),
              ("2027-02-14", "Sevgililer Günü"), ("2027-03-08", "Kadınlar Günü"), ("2027-03-09", "Ramazan Bayramı (yakl.)"),
              ("2027-03-28", "Batı Paskalyası"), ("2027-04-23", "23 Nisan"), ("2027-05-01", "1 Mayıs"), ("2027-05-02", "Ortodoks Paskalyası"),
              ("2027-05-09", "Zafer Günü (RU)"), ("2027-05-16", "Kurban Bayramı (yakl.)"), ("2027-05-19", "19 Mayıs"),
              ("2027-06-12", "Rusya Günü"), ("2027-07-20", "20 Temmuz (KKTC)"), ("2027-08-01", "1 Ağustos (KKTC)"),
              ("2027-08-24", "Ukrayna Bağımsızlık Günü"), ("2027-08-30", "30 Ağustos"), ("2027-10-29", "29 Ekim"),
              ("2027-11-15", "15 Kasım (KKTC)"), ("2027-11-26", "Black Friday")]
    return K, [{"t": t, "ad": a} for t, a in gunler]


def main():
    R = pickle.load(open(C.ISLENMIS / "analiz.pkl", "rb"))
    M = R["urun"].copy(); A = R["ay_urun"]
    se12 = sezon_endeksi_12(R)
    enf, enf_genel = enflasyon(R)
    o = R["olu_stok"]
    olu = set(o[o["karar"].isin(["Almayın", "Fiyat verisi eksik"])]["urun_id"])
    aktif = set(M[(~M["urun_id"].isin(olu)) & (M["adet"] >= 10)]["urun_id"])
    fiyat = fiyat_onerileri(R, se12, enf, enf_genel, aktif)
    plan = siparis_plani(R, se12)

    # Sözlükler (boyut küçültmek için)
    def sozluk(kol):
        v = sorted(M[kol].fillna("").unique().tolist())
        return v, {x: i for i, x in enumerate(v)}
    markalar, mi = sozluk("marka"); analar, ai = sozluk("ana_bolum"); altlar, li = sozluk("alt_grup")
    pv = {k: A.pivot_table(index="urun_id", columns="ay_no", values=k, aggfunc="sum").reindex(columns=range(1, 10))
          for k in ("adet", "ciro", "kar", "maliyet")}
    M = M.sort_values("ciro", ascending=False)
    urunler = []
    oi = R["olu_stok"].set_index("urun_id")
    olu_neden = oi["neden"].to_dict(); olu_karar = oi["karar"].to_dict()
    from analiz import KARARLAR, KARAR_EYLEM
    kararlar = list(KARARLAR); ki = {k: i for i, k in enumerate(kararlar)}
    for _, u in M.iterrows():
        uid = u["urun_id"]
        ad = [r2(x, 2) or 0 for x in pv["adet"].loc[uid].fillna(0).values]
        ci = [r2(x, 0) or 0 for x in pv["ciro"].loc[uid].fillna(0).values]
        ka = [r2(x, 0) or 0 for x in pv["kar"].loc[uid].fillna(0).values]
        ma = [r2(x, 0) or 0 for x in pv["maliyet"].loc[uid].fillna(0).values]
        urunler.append([uid, u["urun_adi"], mi[u["marka"]], ai[u["ana_bolum"]], li[u["alt_grup"]], u["hacim_gramaj"] or "",
                        u["abc_ciro"], u["xyz_duz"], ad, ci, ka, ma, olu_neden.get(uid, ""),
                        ki.get(olu_karar.get(uid), -1), u.get("alt_alt_grup") or ""])
    gen = R["genel_ay"].sort_values("ay_no")
    veri = {
        "aylar": AY_KISA, "aylarTam": AY_TAM[:9], "gun": [R["GUN"][a] for a in range(1, 10)],
        "plan": PLAN_AD, "kararlar": kararlar, "kararEylem": [KARAR_EYLEM.get(k, "") for k in kararlar],
        "markalar": markalar, "analar": analar, "altlar": altlar, "urunler": urunler,
        "fiyat": fiyat, "siparis": plan, "enflasyon": {k: r2(v * 100, 2) for k, v in enf.items()},
        "acilis": ACILIS_KATSAYI,
        "sezon": {f"{a}|{b}": [r2(x, 2) for x in v] for (a, b), v in se12.items()},
    }
    veri["kampanya"], veri["gunler"] = kampanyalar(R)
    burasi = Path(__file__).parent
    sablon = (burasi / "uygulama_sablon.html").read_text(encoding="utf-8")
    ek = (burasi / "uygulama_ek.js").read_text(encoding="utf-8") + "\n" + (burasi / "uygulama_asistan.js").read_text(encoding="utf-8")
    sablon = sablon.replace("/*__EK__*/", ek)
    vd = burasi / "vendor"
    def ascii_js(t):
        # ASCII dışı karakterleri \\uXXXX kaçışına çevir (string/regex içinde aynı anlama gelir)
        out = []
        for ch in t:
            o = ord(ch)
            if o < 128:
                out.append(ch)
            elif o <= 0xFFFF:
                out.append("\\u%04x" % o)
            else:
                o -= 0x10000
                out.append("\\u%04x\\u%04x" % (0xD800 + (o >> 10), 0xDC00 + (o & 0x3FF)))
        return "".join(out)

    def gom(ad):
        return "<script>" + ascii_js((vd / ad).read_text(encoding="utf-8")).replace("</script", "<\\/script") + "</script>"
    import base64
    f_r = base64.b64encode((vd / "Inter_400Regular.ttf").read_bytes()).decode()
    f_b = base64.b64encode((vd / "Inter_700Bold.ttf").read_bytes()).decode()
    font_kayit = ("<script>(function(){try{if(!window.FontFace||!FONT_R)return;"
                  "[[FONT_R,'400'],[FONT_B,'700']].forEach(function(x){var f=new FontFace('Inter','url(data:font/ttf;base64,'+x[0]+')',{weight:x[1]});"
                  "f.load().then(function(y){document.fonts.add(y);}).catch(function(){});});}catch(e){}})();</script>")
    kutuphane_yerel = (gom("xlsx.full.min.js") + "\n" + gom("jspdf.umd.min.js") + "\n" + gom("jspdf.plugin.autotable.min.js") + "\n"
                       + f'<script>const FONT_R="{f_r}",FONT_B="{f_b}";</script>' + font_kayit)
    kutuphane_telefon = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
                         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap">\n'
                         + gom("xlsx.full.min.js") + "\n" + gom("jspdf.umd.min.js") + "\n" + gom("jspdf.plugin.autotable.min.js") + "\n"
                         '<script>const FONT_R=null,FONT_B=null;</script>')
    js = json.dumps(veri, ensure_ascii=False, separators=(",", ":"))
    # 1) Yerel tek dosya: veri gömülü, çift tıklayınca açılır
    html = sablon.replace("<!--__KUTUPHANE__-->", kutuphane_yerel).replace("/*__VERI__*/null", js.replace("</", "<\\/"))
    yol = C.CIKTI / "SAYMAR_Uygulama.html"
    yol.write_text(html, encoding="utf-8")
    # 2) claude.ai sayfası (telefonda açmak için): veri ayrı veri.json, sayfa iskeletsiz
    ad = C.CIKTI / "telefon"; ad.mkdir(exist_ok=True)
    (ad / "veri.json").write_text(js, encoding="utf-8")
    import shutil
    shutil.copy(vd / "Inter_400Regular.ttf", ad / "inter-regular.ttf"); shutil.copy(vd / "Inter_700Bold.ttf", ad / "inter-bold.ttf")
    sayfa = (sablon.replace("<!--__KUTUPHANE__-->", kutuphane_telefon).replace("/*__VERI__*/null", "null")
             .replace('"/*__MOD__*/yerel"', '"artifact"'))
    bas = sayfa.index("<title>"); son = sayfa.index("</head>")
    ust = sayfa[bas:son].replace('<meta name="viewport" content="width=device-width, initial-scale=1">\n', "")
    govde = sayfa[sayfa.index("<body>") + 6: sayfa.rindex("</body>")]
    ust = ust.replace("</title>", '</title>\n<meta name="claude:search" content="Bir marketin satış ve satın alma paneli. Ürün, marka ve aya göre ciro, fiyat önerileri, sipariş planı ve kampanya takvimi gösterir. Koyu yeşil ve krem renkli, menülü bir yönetim paneli.">'
                      '\n<meta name="claude:viewport-fit-sides" content="cover">', 1)
    (ad / "index.html").write_text(ust + govde, encoding="utf-8")
    print(f"SAYMAR_Uygulama.html: {len(urunler):,} ürün, {len(fiyat):,} fiyat önerisi, {len(plan)} sipariş planı, "
          f"{len(veri['kampanya'])} kampanya | {yol.stat().st_size/1e6:.1f} MB")


if __name__ == "__main__":
    main()
