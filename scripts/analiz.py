"""Adım 3: Tüm analiz tablolarını hesapla -> islenmis/analiz.pkl

Kâr kuralı: Her ürünün her ayki kârı = o ayın cirosu - o ayın maliyeti (o ayın kendi alış fiyatıyla).
Toplam kâr = aylık kârların toplamı. Tek bir ortalama alış fiyatı ile kâr HESAPLANMAZ.
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C

AY_NO = sorted(v[0] for v in C.AYLAR.values())
AY_ADI = {v[0]: v[1] for v in C.AYLAR.values()}
GUN = {v[0]: v[2] for v in C.AYLAR.values()}
TOPLAM_GUN = sum(GUN.values())
SON_AY = max(AY_NO)


def _bol(a, b):
    a = np.asarray(a, dtype=float); b = np.asarray(b, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(b != 0, a / b, np.nan)
    return r


def yukle():
    sat = pd.read_parquet(C.ISLENMIS / "satislar.parquet")
    dim = pd.read_parquet(C.ISLENMIS / "urun_boyutlari.parquet")
    dim = dim.drop(columns=["urun_adi"])
    F = sat.merge(dim, on="urun_id", how="left")
    return F, dim


def ozet(F, by, parent=None, toplam_gun=TOPLAM_GUN):
    """Toplu metrikler. by: grup kolonları; parent: pay % için üst grup kolonları (by'ın ön eki)."""
    g = F.groupby(by, dropna=False).agg(adet=("adet", "sum"), ciro=("ciro", "sum"),
                                        maliyet=("maliyet", "sum"), kar=("kar", "sum")).reset_index()
    g["marj"] = _bol(g["kar"], g["ciro"])
    g["markup"] = _bol(g["kar"], g["maliyet"])
    if parent:
        pc = g.groupby(parent)["ciro"].transform("sum")
        pk = g.groupby(parent)["kar"].transform("sum")
    else:
        pc = g["ciro"].sum(); pk = g["kar"].sum()
    g["ciro_pay"] = _bol(g["ciro"], pc)
    g["kar_pay"] = _bol(g["kar"], pk)
    g["gunluk_ort_adet"] = g["adet"] / toplam_gun
    ay_say = F[F["adet"] > 0].groupby(by)["ay_no"].nunique().rename("satildigi_ay").reset_index()
    g = g.merge(ay_say, on=by, how="left")
    g["satildigi_ay"] = g["satildigi_ay"].fillna(0).astype(int)
    g["ort_satis_fiyati"] = _bol(g["ciro"], g["adet"])
    g["ort_alis_fiyati"] = _bol(g["maliyet"], g["adet"])
    grp = g.groupby(parent) if parent else None
    for m in ["ciro", "adet", "kar"]:
        if parent:
            g[f"sira_{m}"] = grp[m].rank(ascending=False, method="min").astype(int)
        else:
            g[f"sira_{m}"] = g[m].rank(ascending=False, method="min").astype(int)
    srt = (parent or []) + ["ciro"]
    asc = [True] * len(parent or []) + [False]
    return g.sort_values(srt, ascending=asc).reset_index(drop=True)


def aylik(F, by, parent=None):
    """Ay ay: her ay için adet, ciro, kar, günlük ort. adet, değişim % (günlük bazında)."""
    g = F.groupby(by + ["ay_no"], dropna=False).agg(adet=("adet", "sum"), ciro=("ciro", "sum"),
                                                     maliyet=("maliyet", "sum"),
                                                     kar=("kar", "sum")).reset_index()
    g["gun"] = g["ay_no"].map(GUN)
    g["gunluk_adet"] = g["adet"] / g["gun"]
    g["gunluk_ciro"] = g["ciro"] / g["gun"]
    g["alis_birim"] = _bol(g["maliyet"], g["adet"])
    g["satis_birim"] = _bol(g["ciro"], g["adet"])
    g["marj"] = _bol(g["kar"], g["ciro"])
    return g


def pivot(ay, by, deger):
    p = ay.pivot_table(index=by, columns="ay_no", values=deger, aggfunc="sum")
    p = p.reindex(columns=AY_NO)
    return p


def degisim(p):
    """Bir önceki aya göre % değişim (günlük ortalama pivotu üzerinde)."""
    d = p.copy() * np.nan
    for i, a in enumerate(AY_NO[1:], 1):
        onceki = p[AY_NO[i - 1]]
        d[a] = _bol(p[a] - onceki, onceki)
    d[AY_NO[0]] = np.nan
    return d


def abc(df, deger, grup):
    """Grup içinde değere göre ABC (önceki ürünlerin kümülatif payı < %80 -> A, < %95 -> B)."""
    out = pd.Series("C", index=df.index)
    for _, g in df.groupby(grup):
        g = g.sort_values(deger, ascending=False)
        v = g[deger].clip(lower=0)
        tot = v.sum()
        if tot <= 0:
            continue
        onceki = (v.cumsum() - v) / tot
        cls = np.where(onceki < C.ABC_A, "A", np.where(onceki < C.ABC_B, "B", "C"))
        cls = np.where(v <= 0, "C", cls)
        out.loc[g.index] = cls
    return out


def xyz(ay_urun, endeks=None):
    """Her ürün için: ilk satış ayından son aya kadar aylık günlük ortalama adetlerin CV'si.
    endeks verilirse (ay -> mağaza geneli sezon endeksi) önce o aya bölünür: mağaza trendinden arındırılmış XYZ."""
    p = pivot(ay_urun, ["urun_id"], "gunluk_adet").fillna(0)
    if endeks is not None:
        p = p.div(pd.Series(endeks).reindex(p.columns).values, axis=1)
    res = {}
    for uid, row in p.iterrows():
        vals = row.values
        aktif = np.nonzero(vals > 0)[0]
        if len(aktif) == 0:
            res[uid] = (np.nan, "Z", 0)
            continue
        seri = vals[aktif[0]:]
        mu = seri.mean()
        cv = seri.std(ddof=0) / mu if mu > 0 else np.nan
        n = len(seri)
        if n < 3:
            sinif = "Z"
        else:
            sinif = "X" if cv < C.XYZ_X else ("Y" if cv <= C.XYZ_Y else "Z")
        res[uid] = (cv, sinif, n)
    return pd.DataFrame.from_dict(res, orient="index", columns=["cv", "xyz", "xyz_ay_sayisi"])


def urun_master(F, dim):
    """Ürün bazında tüm metrikler: toplu + ABC + XYZ + sezon günlük ortalamaları + alış değişimi."""
    by = ["urun_id"]
    t = ozet(F, by)
    t = t.merge(dim, on="urun_id", how="left")
    urun_adi = F.drop_duplicates("urun_id").set_index("urun_id")["urun_adi"]
    t["urun_adi"] = t["urun_id"].map(urun_adi)
    # Pay % ana bölüm ve alt grup içinde
    t["ciro_pay_ana"] = _bol(t["ciro"], t.groupby("ana_bolum")["ciro"].transform("sum"))
    t["ciro_pay_alt"] = _bol(t["ciro"], t.groupby(["ana_bolum", "alt_grup"])["ciro"].transform("sum"))
    t["kar_pay_alt"] = _bol(t["kar"], t.groupby(["ana_bolum", "alt_grup"])["kar"].transform("sum"))
    t["ciro_pay_marka"] = _bol(t["ciro"], t.groupby(["ana_bolum", "alt_grup", "marka"])["ciro"].transform("sum"))
    t["abc_ciro"] = abc(t, "ciro", "ana_bolum")
    t["abc_kar"] = abc(t, "kar", "ana_bolum")
    ay = aylik(F, by)
    x = xyz(ay)
    t = t.merge(x, left_on="urun_id", right_index=True, how="left")
    # Mağaza geneli günlük adet endeksi (ay / ortalama ay)
    ga = aylik(F.assign(_t=1), ["_t"]).set_index("ay_no")["gunluk_adet"]
    endeks = (ga / ga.mean()).to_dict()
    x2 = xyz(ay, endeks).rename(columns={"cv": "cv_duz", "xyz": "xyz_duz", "xyz_ay_sayisi": "_n"}).drop(columns="_n")
    t = t.merge(x2, left_on="urun_id", right_index=True, how="left")
    t["abc_xyz"] = t["abc_ciro"] + t["xyz"]
    t["abc_xyz_duz"] = t["abc_ciro"] + t["xyz_duz"]
    # Alış fiyatı: ilk satıldığı ay ve son satıldığı ay (her ay kendi birim maliyeti)
    a = ay[(ay["adet"] > 0) & (ay["maliyet"] > 0)].sort_values("ay_no")
    ilk = a.groupby("urun_id").first()
    son = a.groupby("urun_id").last()
    t["ilk_ay"] = t["urun_id"].map(ilk["ay_no"]).map(AY_ADI)
    t["son_ay"] = t["urun_id"].map(son["ay_no"]).map(AY_ADI)
    t["ilk_alis"] = t["urun_id"].map(ilk["alis_birim"])
    t["son_alis"] = t["urun_id"].map(son["alis_birim"])
    t["alis_degisim"] = _bol(t["son_alis"] - t["ilk_alis"], t["ilk_alis"])
    ilk_s = ay[ay["adet"] > 0].sort_values("ay_no").groupby("urun_id").first()["satis_birim"]
    son_s = ay[ay["adet"] > 0].sort_values("ay_no").groupby("urun_id").last()["satis_birim"]
    t["ilk_satis"] = t["urun_id"].map(ilk_s)
    t["son_satis"] = t["urun_id"].map(son_s)
    t["satis_degisim"] = _bol(t["son_satis"] - t["ilk_satis"], t["ilk_satis"])
    son_ay_alis = ay[ay["adet"] > 0].sort_values("ay_no").groupby("urun_id").last()["alis_birim"]
    t["son_alis_any"] = t["urun_id"].map(son_ay_alis)
    # Sezon bazlı günlük ortalama adet
    for sezon, aylar in C.SEZONLAR.items():
        sub = ay[ay["ay_no"].isin(aylar)].groupby("urun_id")["adet"].sum()
        gun = sum(GUN[a] for a in aylar if a in GUN)
        t[f"gunluk_{sezon}"] = t["urun_id"].map(sub).fillna(0) / gun
    son3 = [a for a in AY_NO if a > SON_AY - C.OLU_STOK_SON_AY_SAYISI]
    s3 = ay[ay["ay_no"].isin(son3)].groupby("urun_id")["adet"].sum()
    t["son3_adet"] = t["urun_id"].map(s3).fillna(0)
    t["sifir_maliyet_ciro"] = t["urun_id"].map(F.groupby("urun_id")["sifir_maliyetli_ciro"].sum())
    return t, ay


def sezon_endeksi(F, by):
    ay = aylik(F, by)
    p = pivot(ay, by, "gunluk_adet").fillna(0)
    ort = p.mean(axis=1)
    e = p.div(ort.replace(0, np.nan), axis=0)
    return e, p


def fiyat_bantlari(M):
    """Alt grup bazında: ürün ortalama satış fiyatı dağılımı ve fiyat bandına göre satış."""
    rows, bant_rows = [], []
    for (ana, alt), g in M[M["adet"] > 0].groupby(["ana_bolum", "alt_grup"]):
        p = g["ort_satis_fiyati"]
        if len(g) < 3:
            continue
        q1, q2 = p.quantile([1 / 3, 2 / 3])
        rows.append({"ana_bolum": ana, "alt_grup": alt, "urun_sayisi": len(g), "en_dusuk": p.min(),
                     "medyan": p.median(), "en_yuksek": p.max(),
                     "adet_agirlikli_ort": (g["ciro"].sum() / g["adet"].sum()),
                     "bant1_ust": q1, "bant2_ust": q2})
        band = np.where(p <= q1, "1-Ekonomik", np.where(p <= q2, "2-Orta", "3-Premium"))
        gg = g.assign(bant=band).groupby("bant").agg(urun=("urun_id", "size"), adet=("adet", "sum"),
                                                     ciro=("ciro", "sum"), kar=("kar", "sum"),
                                                     min_fiyat=("ort_satis_fiyati", "min"),
                                                     max_fiyat=("ort_satis_fiyati", "max")).reset_index()
        gg["ciro_pay"] = gg["ciro"] / gg["ciro"].sum()
        gg["adet_pay"] = gg["adet"] / gg["adet"].sum()
        gg["marj"] = _bol(gg["kar"], gg["ciro"])
        gg.insert(0, "alt_grup", alt); gg.insert(0, "ana_bolum", ana)
        bant_rows.append(gg)
    return pd.DataFrame(rows), pd.concat(bant_rows, ignore_index=True)


def ay_top(ay_urun, M, n=10, deger="ciro"):
    """Her ayın en çok satan n ürünü (ad listesi)."""
    ad = M.set_index("urun_id")["urun_adi"]
    out = {}
    for a in AY_NO:
        s = ay_urun[ay_urun["ay_no"] == a].nlargest(n, deger)
        out[AY_ADI[a]] = [f"{ad[u]}" for u in s["urun_id"]] + [""] * (n - len(s))
    df = pd.DataFrame(out)
    df.index = range(1, n + 1)
    return df


def main():
    F, dim = yukle()
    R = {"AY_NO": AY_NO, "AY_ADI": AY_ADI, "GUN": GUN, "TOPLAM_GUN": TOPLAM_GUN}
    M, ay_urun = urun_master(F, dim)
    R["urun"] = M
    R["ay_urun"] = ay_urun
    R["ana_toplu"] = ozet(F, ["ana_bolum"])
    R["ana_ay"] = aylik(F, ["ana_bolum"])
    R["alt_toplu"] = ozet(F, ["ana_bolum", "alt_grup"], parent=["ana_bolum"])
    R["alt_toplu_genel"] = ozet(F, ["ana_bolum", "alt_grup"])
    R["alt_ay"] = aylik(F, ["ana_bolum", "alt_grup"])
    R["marka_toplu"] = ozet(F, ["ana_bolum", "alt_grup", "marka"], parent=["ana_bolum", "alt_grup"])
    R["marka_ay"] = aylik(F, ["ana_bolum", "alt_grup", "marka"])
    # Marka ABC (alt grup içinde)
    mt = R["marka_toplu"]
    mt["abc"] = abc(mt, "ciro", ["ana_bolum", "alt_grup"])
    # Alkol ek kırılımları
    alk = F[F["ana_bolum"] == "ALKOL"]
    R["alkol_hacim"] = ozet(alk[~alk["alt_grup"].isin(["Bira", "Hazır Kokteyl / RTD / Cider"])],
                            ["alt_grup", "hacim_sinifi"], parent=["alt_grup"])
    bira = alk[alk["alt_grup"] == "Bira"]
    R["bira_ambalaj"] = ozet(bira, ["ambalaj"])
    R["bira_paket"] = ozet(bira.assign(paket2=np.where(bira["paket"].str.contains("tekli"), "Tekli", "Multipack / Koli")),
                           ["paket2"])
    R["bira_mensei"] = ozet(bira, ["alt_alt_grup"])
    R["bira_hacim"] = ozet(bira, ["hacim_sinifi"])
    sar = alk[alk["alt_grup"].str.startswith("Şarap") | (alk["alt_grup"] == "Köpüklü / Şampanya")]
    R["sarap_mensei"] = ozet(sar, ["alt_grup", "alt_alt_grup"], parent=["alt_grup"])
    R["viski_tur"] = ozet(alk[alk["alt_grup"] == "Viski"], ["alt_alt_grup"])
    # Sezon
    R["sezon_alt"], R["sezon_alt_gunluk"] = sezon_endeksi(F, ["ana_bolum", "alt_grup"])
    R["sezon_ana"], R["sezon_ana_gunluk"] = sezon_endeksi(F, ["ana_bolum"])
    # Fiyat
    R["fiyat_ozet"], R["fiyat_bant"] = fiyat_bantlari(M)
    # Top listeler
    R["ay_top10_ciro"] = ay_top(ay_urun, M, 10, "ciro")
    R["ay_top10_adet"] = ay_top(ay_urun, M, 10, "adet")
    # Gizli kâr: ciroda C, kârda A
    R["gizli_kar"] = M[(M["abc_ciro"] == "C") & (M["abc_kar"] == "A")].sort_values("kar", ascending=False)
    R["gizli_kar_b"] = M[(M["abc_ciro"] == "B") & (M["abc_kar"] == "A")].sort_values("kar", ascending=False)
    alt_marj = M.groupby(["ana_bolum", "alt_grup"]).apply(lambda g: g["kar"].sum() / g["ciro"].sum() if g["ciro"].sum() else np.nan)
    M["alt_grup_marj"] = [alt_marj.get((a, b), np.nan) for a, b in zip(M["ana_bolum"], M["alt_grup"])]
    R["gizli_kar_aday"] = M[(M["abc_ciro"].isin(["B", "C"])) & (M["marj"] >= M["alt_grup_marj"] * 1.5) &
                            (M["marj"] < C.ASIRI_MARJ) & (M["satildigi_ay"] >= 3) & (M["kar"] > 0) &
                            (M["sifir_maliyet_ciro"].fillna(0) == 0)].sort_values("kar", ascending=False).head(150)
    # Ölü / yavaş stok
    olu = M[(M["adet"] < C.OLU_STOK_TOPLAM_ADET) | (M["son3_adet"] <= 0)].copy()
    olu["neden"] = np.select(
        [(olu["adet"] < C.OLU_STOK_TOPLAM_ADET) & (olu["son3_adet"] <= 0),
         olu["adet"] < C.OLU_STOK_TOPLAM_ADET],
        [f"Toplam < {C.OLU_STOK_TOPLAM_ADET} adet ve son {C.OLU_STOK_SON_AY_SAYISI} ayda satış yok",
         f"Toplam < {C.OLU_STOK_TOPLAM_ADET} adet"],
        default=f"Son {C.OLU_STOK_SON_AY_SAYISI} ayda (Tem-Eyl) satış yok")
    R["olu_stok"] = olu.sort_values(["ana_bolum", "ciro"], ascending=[True, False])
    # Genel toplamlar
    R["genel"] = {"adet": F["adet"].sum(), "ciro": F["ciro"].sum(), "maliyet": F["maliyet"].sum(),
                  "kar": F["kar"].sum(), "urun_sayisi": M["urun_id"].nunique()}
    R["genel_ay"] = aylik(F.assign(_t="TOPLAM"), ["_t"])
    with open(C.ISLENMIS / "analiz.pkl", "wb") as f:
        pickle.dump(R, f)
    M.to_csv(C.ISLENMIS / "urun_ozet.csv", index=False, encoding="utf-8-sig")
    print(f"Analiz tamam: {len(M):,} ürün | gizli kâr: {len(R['gizli_kar'])} | ölü/yavaş: {len(olu):,}")


if __name__ == "__main__":
    main()
