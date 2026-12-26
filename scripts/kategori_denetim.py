"""Kategori denetimi: isimle çelişen sınıflandırmaları bulur.

Kullanım:  python scripts/kategori_denetim.py          -> özet + şüpheli listeler (ekrana)
Kontrol raporu da bu modülün denetle() fonksiyonunu kullanır. Her kontrol "sıfır şüpheli" hedefler;
gerçekten doğru olup kontrolü tetikleyen ürünler eslestirme/elle_kategori.csv ile onaylanır (kaynak = elle).
"""
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
from kurallar import anahtar

HACIM = r"\d ?(CL|ML|LT|LTR|L)\b|\b(100|70|75|50|35|20)\b|\bCL\b|%"
KONTROLLER = [
    ("Alkol grubunda ama gramla satılıyor (çikolata olabilir)",
     lambda d: (d.ana_bolum == "ALKOL") & d.a.str.contains(r"\d ?(GR|G|KG)\b") & ~d.a.str.contains(r"\d ?(CL|ML|LT|L)\b")),
    ("Evcil hayvan kelimesi var ama Evcil Hayvan bölümünde değil",
     lambda d: (d.ana_bolum != "EVCİL HAYVAN") & d.a.str.contains(r"DOG ?FOOD|CAT FOOD|KEDI MAMA|KOPEK MAMA|PUPPY|KITTEN|KEDI KUMU|\bPAW\b|PAWPAW")),
    ("Meyve / Sebze grubunda işlenmiş ürün izi",
     lambda d: (d.alt_grup == "Meyve / Sebze") & d.a.str.contains(r"\d ?(ML|CL|LT)\b|\bCAN\b|JEL|AROMA|SUYU|NEKTAR|CIPS|LOKUM|RECEL")),
    ("Et / Tavuk / Balık grubunda mama, sos ya da çorba izi",
     lambda d: (d.alt_grup == "Et / Tavuk / Balık") & d.a.str.contains(r"FOOD|MAMA|\bDOG|\bCAT\b|SOS\b|CORBA|NOODLE|CIPS")),
    ("Su / içecek grubunda alkol izi",
     lambda d: (d.ana_bolum == "ALKOLSÜZ İÇECEK") & d.a.str.contains(r"WHISK|VODKA|VOTKA|\bRAKI|\bGIN\b|LIKOR|LIQUEUR|\bBIRA|BEER|WINE|SARAP|%[1-9]\d?\b(?!0)")),
    ("Alkol grubunda alkolsüz içecek izi",
     lambda d: (d.ana_bolum == "ALKOL") & d.a.str.contains(r"\bSU\b|MADEN SUYU|SODA\b") & ~d.a.str.contains(r"ALKOLSUZ BIRA|NO ALKOL")),
    ("Kişisel bakımda gıda izi",
     lambda d: (d.ana_bolum == "KİŞİSEL BAKIM") & d.a.str.contains(r"CIKOLATA|CHOCOLATE|BISKUVI|\bCIPS|PEYNIR|\bSUT\b") & ~d.a.str.contains(r"KORUYUCU SUT|VUCUT SUT|BODY MILK|SOLAIRE")),
]


def yukle():
    k = pd.read_parquet(C.ISLENMIS / "urun_boyutlari.parquet")
    k["a"] = k["urun_adi"].map(anahtar)
    return k


def marka_tutarsiz(k, en_az=3):
    """Bir markanın ürünlerinin çoğu bir gruptaysa, başka bölümde kalanları listeler."""
    rows = []
    for m, g in k[k.marka.notna()].groupby("marka"):
        if len(g) < en_az or m in ("Açık ürün (markasız)", "Markasız"):
            continue
        ana = g.ana_bolum.value_counts()
        if ana.iloc[0] / len(g) < 0.7:
            continue
        aykiri = g[g.ana_bolum != ana.index[0]]
        for _, r in aykiri.iterrows():
            rows.append((m, ana.index[0], r.urun_adi, r.ana_bolum, r.alt_grup, r.toplam_ciro))
    return pd.DataFrame(rows, columns=["marka", "markanın_bölümü", "urun_adi", "ana_bolum", "alt_grup", "toplam_ciro"])


def denetle(k=None):
    k = yukle() if k is None else k
    onayli = k["kaynak"].isin(["elle", "kullanici"]) if "kaynak" in k.columns else False
    sonuc = []
    for ad, f in KONTROLLER:
        m = f(k) & ~onayli
        sonuc.append((ad, k[m].sort_values("toplam_ciro", ascending=False)))
    return sonuc


if __name__ == "__main__":
    k = yukle()
    for ad, d in denetle(k):
        print(f"\n== {ad}: {len(d)}")
        if len(d):
            print(d[["urun_adi", "ana_bolum", "alt_grup", "toplam_ciro"]].head(30).to_string(index=False))
    mt = marka_tutarsiz(k)
    print(f"\n== Markası başka bölümde olanlar: {len(mt)}")
    print(mt.sort_values("toplam_ciro", ascending=False).head(60).to_string(index=False))
