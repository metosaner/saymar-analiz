"""Adım 1: Ham raporları oku, temizle, ürünleri birleştir.

Çıktılar:
  islenmis/satirlar.parquet   – ham satırlar (her ayın her satırı), standart kolonlarla
  islenmis/satislar.parquet   – ürün × ay bazında birleşik tablo (analizin temeli)
  islenmis/satislar.csv       – aynısı, CSV
  islenmis/ham_toplamlar.csv  – raporların kendi TOPLAM satırları (mutabakat için)
  eslestirme/urun_birlestirme.csv – hangi ham adların hangi ürüne birleştirildiği (kullanıcı düzeltebilir)
"""
import re
import sys
import warnings
from collections import defaultdict

import numpy as np
import pandas as pd
from rapidfuzz import fuzz, process

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import config as C
from kurallar import anahtar, sikistir

warnings.filterwarnings("ignore")

KOLON_ESLESTIRME = {
    "Stok Adı": "urun_adi_ham",
    "Satılan Ürün Miktarı": "adet",
    "Satış Fiyatı KDV Dahil": "satis_birim",
    "Maliyet": "maliyet",
    "Alış Fiyatı": "alis_birim",
    "Kar / Zarar": "kar_rapor",
    "Oran %": "kar_orani_rapor",
    "Net Tutar Yerel Döviz Dahil": "ciro",
}


def oku():
    parcalar, toplamlar = [], []
    for dosya, (ay_no, ay_adi, gun) in C.AYLAR.items():
        yol = C.HAM / dosya
        if not yol.exists():
            print(f"UYARI: {dosya} bulunamadı, atlanıyor")
            continue
        xl = pd.ExcelFile(yol)
        for sh in xl.sheet_names:
            d = pd.read_excel(yol, sheet_name=sh)
            d = d.rename(columns=KOLON_ESLESTIRME)
            eksik = [c for c in KOLON_ESLESTIRME.values() if c not in d.columns]
            if eksik:
                raise SystemExit(f"{dosya}/{sh}: beklenen kolonlar yok: {eksik}")
            # Raporun son satırı: adı boş TOPLAM satırı
            top = d[d["urun_adi_ham"].isna()]
            for _, r in top.iterrows():
                toplamlar.append({"dosya": dosya, "ay_no": ay_no, "ay": ay_adi, "adet": r["adet"],
                                  "ciro": r["ciro"], "maliyet": r["maliyet"], "kar": r["kar_rapor"]})
            d = d[d["urun_adi_ham"].notna()].copy()
            d["dosya"] = dosya
            d["sheet"] = sh
            d["satir_no"] = d.index + 2  # Excel satır numarası (başlık 1. satır)
            d["ay_no"] = ay_no
            d["ay"] = ay_adi
            d["gun_sayisi"] = gun
            parcalar.append(d)
    if not parcalar:
        raise SystemExit("ham_veri/ içinde okunabilir dosya yok")
    return pd.concat(parcalar, ignore_index=True), pd.DataFrame(toplamlar)


def temizle(df):
    df["urun_adi_temiz"] = df["urun_adi_ham"].astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
    df["anahtar"] = df["urun_adi_temiz"].map(anahtar)
    df["sikistir"] = df["urun_adi_temiz"].map(sikistir)
    for c in ["adet", "satis_birim", "maliyet", "alis_birim", "kar_rapor", "kar_orani_rapor", "ciro"]:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0)
    # Kâr: ciro - maliyet (raporun Kar/Zarar kolonuyla birebir aynı olduğu kontrol raporunda doğrulanır)
    df["kar"] = df["ciro"] - df["maliyet"]
    # Bayraklar
    df["f_iade_negatif"] = df["adet"] < 0
    df["f_sifir_adet"] = df["adet"] == 0
    df["f_sifir_maliyet"] = (df["maliyet"] <= 0) | (df["alis_birim"] <= 0)
    marj = np.where(df["ciro"] != 0, df["kar"] / df["ciro"].replace(0, np.nan), np.nan)
    df["marj_satir"] = marj
    df["f_asiri_marj"] = (df["marj_satir"] > C.ASIRI_MARJ) & ~df["f_sifir_maliyet"]
    df["f_negatif_marj"] = df["marj_satir"] < 0
    return df


def _rakamlar(s):
    return tuple(re.findall(r"\d+(?:[.,]\d+)?", s))


def _kelimeler(ad):
    return [t for t in re.split(r"[^A-Z0-9]+", anahtar(ad)) if t]


def _yazim_farki_mi(a, b):
    """İki kelime sadece yazım hatasıyla mı farklı? (ör. VINEGER/VINEGAR, PRINGLESS/PRINGLES)
    Ek/önek farkı (SALTED/UNSALTED, AA/AAA, VS/VSOP) ve kısa kelimeler farklı sayılır."""
    if a == b:
        return True
    if min(len(a), len(b)) < 4 or a.isdigit() or b.isdigit():
        return False
    if a in b or b in a:
        return False
    return fuzz.ratio(a, b) >= 80


def _kelime_esdeger(ad1, ad2):
    k1, k2 = _kelimeler(ad1), _kelimeler(ad2)
    for x, y in ((k1, k2), (k2, k1)):
        for t in x:
            if t in y:
                continue
            if not any(_yazim_farki_mi(t, u) for u in y if u not in x):
                return False
    return True


def urun_kimligi(df):
    """Ürün kimliği: kod/barkod yok -> sıkıştırılmış ad + bulanık eşleştirme."""
    yol = C.ESLESTIRME / "urun_birlestirme.csv"
    kullanici = {}
    if yol.exists():
        u = pd.read_csv(yol, dtype=str).fillna("")
        if "duzeltme_urun_id" in u.columns:
            u = u[u["duzeltme_urun_id"].str.strip() != ""]
            kullanici = dict(zip(u["ham_ad"], u["duzeltme_urun_id"].str.strip()))

    # 1) tam (sıkıştırılmış) eşleşme
    ciro_key = df.groupby("sikistir")["ciro"].sum().sort_values(ascending=False)
    keys = list(ciro_key.index)
    temsil = (df.groupby(["sikistir", "urun_adi_temiz"])["ciro"].sum().reset_index()
              .sort_values("ciro", ascending=False).drop_duplicates("sikistir"))
    temsil = dict(zip(temsil["sikistir"], temsil["urun_adi_temiz"]))
    parent = {k: k for k in keys}

    def bul(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    # 2) bulanık eşleştirme: aynı rakam dizisi + aynı ilk 4 karakter + yüksek benzerlik
    bloklar = defaultdict(list)
    for k in keys:
        bloklar[(k[:4], _rakamlar(k))].append(k)
    skorlar = {}
    for _, grup in bloklar.items():
        if len(grup) < 2:
            continue
        for i, a in enumerate(grup):
            sonuc = process.extract(a, grup[i + 1:], scorer=fuzz.ratio, score_cutoff=C.BULANIK_ESIK, limit=None)
            for b, sk, _ in sonuc:
                if not _kelime_esdeger(temsil[a], temsil[b]):
                    continue
                ra, rb = bul(a), bul(b)
                if ra != rb:
                    # daha çok ciro yapan kök olsun
                    if ciro_key[ra] >= ciro_key[rb]:
                        parent[rb] = ra
                    else:
                        parent[ra] = rb
                    skorlar[b] = sk
                    skorlar[a] = skorlar.get(a, 100)

    kok = {k: bul(k) for k in keys}
    # Ürün ID: kök anahtar
    df["urun_id"] = df["sikistir"].map(kok)
    # Kullanıcının elle düzelttiği eşleştirmeler önceliklidir
    if kullanici:
        m = df["urun_adi_temiz"].map(kullanici)
        df["urun_id"] = np.where(m.notna() & (m != ""), m, df["urun_id"])

    # Kanonik ad: en çok ciro yapan yazım
    kan = (df.groupby(["urun_id", "urun_adi_temiz"])["ciro"].sum().reset_index()
           .sort_values("ciro", ascending=False).drop_duplicates("urun_id"))
    kan_ad = dict(zip(kan["urun_id"], kan["urun_adi_temiz"]))
    df["urun_adi"] = df["urun_id"].map(kan_ad)

    # Birleştirme tablosu: sadece birden fazla yazımı olan ürünler + kullanıcı dosyasındakiler
    b = (df.groupby(["urun_adi_temiz", "urun_id", "urun_adi"])
         .agg(ciro=("ciro", "sum"), ay_sayisi=("ay_no", "nunique")).reset_index())
    cok = b.groupby("urun_id")["urun_adi_temiz"].transform("nunique") > 1
    b = b[cok | b["urun_adi_temiz"].isin(kullanici.keys())].copy()
    b["yontem"] = np.where(b["urun_adi_temiz"].map(sikistir) == b["urun_id"], "tam/sade yazım farkı", "bulanık")
    b.loc[b["urun_adi_temiz"].isin(kullanici.keys()), "yontem"] = "kullanıcı"
    b["benzerlik"] = b["urun_adi_temiz"].map(lambda x: skorlar.get(sikistir(x), 100)).round(1)
    b = b.rename(columns={"urun_adi_temiz": "ham_ad", "urun_adi": "birlesik_ad"})
    b = b.sort_values(["birlesik_ad", "ciro"], ascending=[True, False])
    b["duzeltme_urun_id"] = b["ham_ad"].map(kullanici).fillna("")
    b[["ham_ad", "urun_id", "birlesik_ad", "yontem", "benzerlik", "ay_sayisi", "ciro", "duzeltme_urun_id"]].to_csv(
        yol, index=False, encoding="utf-8-sig")
    return df


def birlestir_aylik(df):
    """Ürün × ay: aynı ay içinde birden çok satır (farklı fiyat/maliyet) varsa toplanır.
    Ayın birim maliyeti = o ayın toplam maliyeti / o ayın adedi (adet ağırlıklı ortalama)."""
    g = df.groupby(["ay_no", "ay", "gun_sayisi", "urun_id", "urun_adi"], as_index=False).agg(
        adet=("adet", "sum"), ciro=("ciro", "sum"), maliyet=("maliyet", "sum"), kar=("kar", "sum"),
        satir_sayisi=("adet", "size"), sifir_maliyetli_satir=("f_sifir_maliyet", "sum"),
        sifir_maliyetli_ciro=("ciro", lambda s: s[df.loc[s.index, "f_sifir_maliyet"]].sum()),
    )
    g["alis_birim_ay"] = np.where(g["adet"] > 0, g["maliyet"] / g["adet"].replace(0, np.nan), np.nan)
    g["satis_birim_ay"] = np.where(g["adet"] > 0, g["ciro"] / g["adet"].replace(0, np.nan), np.nan)
    return g


def main():
    C.ISLENMIS.mkdir(exist_ok=True)
    C.ESLESTIRME.mkdir(exist_ok=True)
    df, top = oku()
    df = temizle(df)
    df = urun_kimligi(df)
    aylik = birlestir_aylik(df)
    df.to_parquet(C.ISLENMIS / "satirlar.parquet", index=False)
    aylik.to_parquet(C.ISLENMIS / "satislar.parquet", index=False)
    aylik.to_csv(C.ISLENMIS / "satislar.csv", index=False, encoding="utf-8-sig")
    top.to_csv(C.ISLENMIS / "ham_toplamlar.csv", index=False, encoding="utf-8-sig")
    print(f"Satır: {len(df):,} | farklı yazım: {df['urun_adi_temiz'].nunique():,} | "
          f"ürün: {df['urun_id'].nunique():,} | ürün×ay: {len(aylik):,}")
    print(f"Toplam ciro: {df['ciro'].sum():,.2f} | kâr: {df['kar'].sum():,.2f}")


if __name__ == "__main__":
    main()
