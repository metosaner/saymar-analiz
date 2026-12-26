"""Adım 2: Her ürünü Ana Bölüm → Alt Grup → Marka'ya ata; hacim/paket/ambalaj çıkar.

Çıktı: eslestirme/kategori_eslestirme.csv
  Kolonlar: urun_id, urun_adi, marka, ana_bolum, alt_grup, guven, hacim_gramaj, paket, toplam_ciro, eslesen_kural, kaynak

KULLANICI DÜZELTMESİ: Bu dosyayı Excel'de açıp marka / ana_bolum / alt_grup kolonlarını değiştirin,
kaydedin (CSV UTF-8) ve `python scripts/run_all.py` çalıştırın. Değiştirdiğiniz satırlar korunur
(pipeline bir önceki otomatik değerleri eslestirme/.kategori_otomatik.csv içinde saklar ve farkı
"kullanıcı düzeltmesi" olarak tanır).
"""
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
from detay import detay
from kurallar import MARKALAR, GENEL_KELIMELER, anahtar, hacim_cikar, paket_cikar, siniflandir

SINIFSIZ = ("DİĞER / TATİL", "Sınıflandırılamayan")
_MARKA_RX = [(re.compile(r if r.startswith("^") else r"\b(?:" + r + ")"), m) for r, m in MARKALAR]

# ---- Türkçe büyük/küçük harf ----
def tr_title(s: str) -> str:
    out = []
    for w in str(s).split():
        if re.search(r"[İŞĞÜÖÇışğüöç]", w):      # Türkçe yazılmış kelime: I -> ı
            lw = w.replace("I", "ı").replace("İ", "i").lower()
        else:                                    # ASCII yazılmış (çoğu yabancı marka): I -> i
            lw = w.lower()
        if lw:
            f = lw[0]
            f = "İ" if f == "i" else ("I" if f == "ı" else f.upper())
            out.append(f + lw[1:])
    return " ".join(out)


def marka_bul(ad: str, ana: str, alt: str) -> str:
    k = anahtar(ad)
    for rx, m in _MARKA_RX:
        if rx.search(k):
            return m
    if alt == "Meyve / Sebze" and re.search(r"\bKG$|ADET$", k):
        return "Açık ürün (markasız)"
    kelimeler = [w for w in re.split(r"[\s\-\.\,/\(\)]+", str(ad)) if w]
    for w in kelimeler:
        wk = anahtar(w)
        if wk in GENEL_KELIMELER or re.fullmatch(r"[\d\W]+", wk) or len(wk) < 2:
            continue
        return tr_title(w)
    return "Markasız"


# ---- Alkol için ek kırılımlar ----
VISKI_ALT = [
    ("Amerikan (Bourbon/Tennessee)", r"JACK|JIM BEAM|MAKER|WILD TURKEY|BULLEIT|WOODFORD|FOUR ROSES|BUFFALO|KNOB|"
     r"EVAN WILLIAMS|BASIL|ELIJAH|BOURBON|TENNESSEE|OLD FORESTER|GENTLEMAN JACK|NUCKY|OLD VIRGINA"),
    ("İrlanda", r"JAMESON|BUSHMILLS|TULLAMORE|TEELING|POWERS|REDBREAST|SLANE|IRISH|CONNEMARA|WRITERS|IRISHMAN|"
     r"PADDY|DRUMSHANBO"),
    ("Japon", r"HIBIKI|SUNTORY|NIKKA|YAMAZAKI|HAKUSHU|TOKI|CHITA|JAPANESE|UMIKI"),
    ("Kanada", r"CROWN ROYAL|CANADIAN|BLACK VELVET"),
]
YERLI_BIRA = r"EFES|TUBORG|CARLSBERG|BOMONTI|MILLER|MGD|BECK|\bKEO\b|BELFAST|MARMARA|GARAGE|XT TAVA|EP KASA|LEON"
YERLI_SARAP = (r"SARAFIN|SUVLA|KAVAKLIDERE|DOLUCA|SEVILEN|PAMUKKALE|KAYRA|VINKARA|CHAMLIJA|BUZBAG|URLA|CORVUS|"
               r"TURASAN|KOCABAG|ANGORA|\bLAL\b|YAKUT|DIKMEN|KARASAKIZ|KALECIK|OKUZGOZU|BOGAZKERE|NARINCE|"
               r"\bEMIR\b|PAPASKARASI|KTIMA|ZAMBARTAS|VASA|TSIAKKAS|KYPEROUNDA|VLASSIDES|ETKO|SODAP|\bKEO\b|"
               r"BEYLERBEYI|BLUSH|CASTEL VAR|LIKYA|ARCADIA|SELENDI|GORDION|MOZAIK|TELLI|TERRA|ISABEY")


def alt_alt_grup(ad, ana, alt):
    k = anahtar(ad)
    if alt == "Viski":
        for isim, rx in VISKI_ALT:
            if re.search(rx, k):
                return isim
        return "Scotch / Diğer"
    if alt == "Bira":
        return "Yerli üretim / lisans" if re.search(YERLI_BIRA, k) else "İthal"
    if alt.startswith("Şarap") or alt == "Köpüklü / Şampanya":
        return "Yerli (Türkiye/Kıbrıs)" if re.search(YERLI_SARAP, k) else "İthal"
    return ""


def ambalaj(ad, alt):
    k = anahtar(ad)
    if re.search(r"KUTU|\bCAN\b|TENEKE|\bKTU\b", k):
        return "Kutu"
    if re.search(r"SISE|BOTTLE|\bCAM\b|TOMBUL|\bSS\b(?=.*CL)", k):
        return "Şişe"
    if alt == "Bira":
        return "Belirsiz (adda yazmıyor)"
    return ""


def hacim_sinifi(ml):
    if ml is None or (isinstance(ml, float) and np.isnan(ml)):
        return "Belirsiz"
    if ml <= 100:
        return "Minyatür (≤10cl)"
    if ml <= 250:
        return "20-25cl"
    if ml <= 400:
        return "35cl"
    if ml <= 600:
        return "50cl"
    if ml <= 800:
        return "70-75cl"
    if ml <= 1100:
        return "1L"
    return "1L üstü (1.5L+)"


def otomatik(urunler: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in urunler.iterrows():
        ana, alt, guven, kural = siniflandir(r["urun_adi"])
        rows.append((r["urun_id"], ana, alt, guven, kural))
    s = pd.DataFrame(rows, columns=["urun_id", "ana_bolum", "alt_grup", "guven", "eslesen_kural"])
    s = urunler.merge(s, on="urun_id")
    # Yedek: kural tutmadıysa, aynı ilk kelimeyle başlayan diğer ürünlerin çoğunluk grubunu al (düşük güven)
    s["ilk"] = s["urun_adi"].map(lambda x: anahtar(x).split(" ")[0] if str(x).strip() else "")
    bilinen = s[s["ana_bolum"].notna()]
    cogunluk = {}
    for ilk, g in bilinen.groupby("ilk"):
        if len(g) >= 2:
            c = Counter(zip(g["ana_bolum"], g["alt_grup"])).most_common(1)[0]
            if c[1] / len(g) >= 0.6:
                cogunluk[ilk] = c[0]
    eksik = s["ana_bolum"].isna()
    gram_hacimsiz = lambda ad: bool(re.search(r"\d ?(GR|G|KG)\b", anahtar(ad))) and not re.search(r"\d ?(CL|ML|LT|L)\b", anahtar(ad))
    for i in s[eksik].index:
        ilk = s.at[i, "ilk"]
        if ilk in cogunluk and cogunluk[ilk][0] == "ALKOL" and gram_hacimsiz(s.at[i, "urun_adi"]):
            continue          # gramla satılan ürün çoğunluk yoluyla alkole atanmaz
        if ilk in cogunluk:
            s.at[i, "ana_bolum"], s.at[i, "alt_grup"] = cogunluk[ilk]
            s.at[i, "guven"] = "dusuk"
            s.at[i, "eslesen_kural"] = f"aynı marka çoğunluğu ({ilk})"
    eksik = s["ana_bolum"].isna()
    s.loc[eksik, "ana_bolum"], s.loc[eksik, "alt_grup"] = SINIFSIZ
    s.loc[eksik, "guven"] = "dusuk"
    s.loc[eksik, "eslesen_kural"] = "kural yok"
    s["marka"] = [marka_bul(a, b, c) for a, b, c in zip(s["urun_adi"], s["ana_bolum"], s["alt_grup"])]
    return s.drop(columns=["ilk"])


def marka_kanonik(df):
    """Yazım varyantı markaları birleştirir: Bıngo/Bingo (aynı anahtar), Perwol/Perwoll, Tursil/Tursılmatık (önek, ≥5 harf).
    Görünen ad: en çok ciro yapan yazım."""
    df = df.copy()
    df["_k"] = df["marka"].map(lambda x: re.sub(r"[^A-Z0-9]", "", anahtar(x)))
    ciro = df.groupby("_k")["toplam_ciro"].sum().sort_values(ascending=False)
    keys = sorted(ciro.index, key=len)
    hedef = {}
    for kk in keys:
        if kk in hedef:
            continue
        hedef[kk] = kk
        if len(kk) < 5:
            continue
        for k2 in keys:
            if k2 != kk and k2 not in hedef and k2.startswith(kk) and len(k2) - len(kk) <= 5:
                hedef[k2] = kk
    df["_k2"] = df["_k"].map(hedef)
    gor = (df.groupby(["_k2", "marka"])["toplam_ciro"].sum().reset_index()
           .sort_values("toplam_ciro", ascending=False).drop_duplicates("_k2"))
    gor = dict(zip(gor["_k2"], gor["marka"]))
    otomatik_mi = df.get("kaynak", "otomatik") != "kullanici"
    df.loc[otomatik_mi, "marka"] = df.loc[otomatik_mi, "_k2"].map(gor)
    return df.drop(columns=["_k", "_k2"])


def main():
    sat = pd.read_parquet(C.ISLENMIS / "satislar.parquet")
    urunler = (sat.groupby(["urun_id", "urun_adi"], as_index=False)["ciro"].sum()
               .rename(columns={"ciro": "toplam_ciro"}))
    oto = otomatik(urunler)
    duz_kol = ["marka", "ana_bolum", "alt_grup"]

    yol = C.ESLESTIRME / "kategori_eslestirme.csv"
    snap = C.ESLESTIRME / ".kategori_otomatik.csv"
    oto["kaynak"] = "otomatik"
    if yol.exists() and snap.exists():
        kul = pd.read_csv(yol, dtype=str).fillna("")
        onc = pd.read_csv(snap, dtype=str).fillna("")
        m = kul.merge(onc, on="urun_id", suffixes=("", "_oto"))
        degisen = m[(m["marka"] != m["marka_oto"]) | (m["ana_bolum"] != m["ana_bolum_oto"]) |
                    (m["alt_grup"] != m["alt_grup_oto"])]
        # önceki çalıştırmalarda zaten "kullanici" olarak işaretlenmiş satırlar da korunur
        onceki_kul = kul[kul.get("kaynak", "") == "kullanici"]
        koru = pd.concat([degisen[["urun_id"] + duz_kol + ["guven"]],
                          onceki_kul[["urun_id"] + duz_kol + ["guven"]]]).drop_duplicates("urun_id")
        if len(koru):
            oto = oto.set_index("urun_id")
            k = koru.set_index("urun_id")
            k = k[k.index.isin(oto.index)]
            for c in duz_kol:
                oto.loc[k.index, c] = k[c]
            oto.loc[k.index, "guven"] = "yuksek"
            oto.loc[k.index, "kaynak"] = "kullanici"
            oto = oto.reset_index()
            print(f"Kullanıcı düzeltmesi korundu: {len(k)} ürün")
    # Otomatik anlık görüntüyü (kullanıcı düzeltmesi uygulanmadan önceki değerler) sakla
    oto_saf = otomatik(urunler)
    oto_saf["kaynak"] = "otomatik"
    oto_saf = marka_kanonik(oto_saf)
    oto_saf[["urun_id"] + duz_kol].to_csv(snap, index=False, encoding="utf-8-sig")

    oto = marka_kanonik(oto)
    # Paneldeki "Kategori düzelt" ile indirilen dosya: her zaman en son ve en güçlü kural
    duz_yol = C.ESLESTIRME / "kullanici_duzeltmeleri.csv"
    duz_tur = {}
    if duz_yol.exists():
        d = pd.read_csv(duz_yol, dtype=str).fillna("")
        d = d[d["urun_id"].isin(oto["urun_id"])].drop_duplicates("urun_id", keep="last")
        gecerli = set(zip(oto["ana_bolum"], oto["alt_grup"]))
        hatali = d[~d.apply(lambda r: (r["ana_bolum"], r["alt_grup"]) in gecerli, axis=1)]
        if len(hatali):
            print(f"UYARI: {len(hatali)} düzeltmede bölüm/grup adı tanınmadı, atlandı: {', '.join(hatali['urun_id'].head(5))}")
        d = d.drop(hatali.index)
        oto = oto.set_index("urun_id")
        oto.loc[d["urun_id"], "ana_bolum"] = d["ana_bolum"].values
        oto.loc[d["urun_id"], "alt_grup"] = d["alt_grup"].values
        oto.loc[d["urun_id"], "guven"] = "yuksek"
        oto.loc[d["urun_id"], "kaynak"] = "kullanici"
        oto.loc[d["urun_id"], "eslesen_kural"] = "panel düzeltmesi"
        oto = oto.reset_index()
        duz_tur = {r["urun_id"]: r["tur"] for _, r in d.iterrows() if r.get("tur", "")}
        print(f"Panel düzeltmesi uygulandı: {len(d)} ürün")
    # Hacim / paket / ambalaj / alkol kırılımları
    h = oto["urun_adi"].map(lambda x: hacim_cikar(anahtar(x)))
    oto["hacim_gramaj"] = [x[0] or "" for x in h]
    oto["hacim_ml_g"] = [x[1] for x in h]
    oto["hacim_birim"] = [x[2] or "" for x in h]
    oto["paket"] = oto["urun_adi"].map(lambda x: paket_cikar(anahtar(x)))
    oto["ambalaj"] = [ambalaj(a, b) for a, b in zip(oto["urun_adi"], oto["alt_grup"])]
    oto["alt_alt_grup"] = [detay(anahtar(a), c, alt_alt_grup(a, b, c)) for a, b, c in zip(oto["urun_adi"], oto["ana_bolum"], oto["alt_grup"])]
    if duz_tur:
        oto["alt_alt_grup"] = [duz_tur.get(i, t) for i, t in zip(oto["urun_id"], oto["alt_alt_grup"])]
    oto["hacim_sinifi"] = [hacim_sinifi(v) if b == "ml" else "Belirsiz" for v, b in zip(oto["hacim_ml_g"], oto["hacim_birim"])]

    oto = oto.sort_values("toplam_ciro", ascending=False)
    cikti = ["urun_id", "urun_adi", "marka", "ana_bolum", "alt_grup", "guven", "hacim_gramaj", "paket",
             "toplam_ciro", "eslesen_kural", "kaynak"]
    oto[cikti].to_csv(yol, index=False, encoding="utf-8-sig")
    oto.to_parquet(C.ISLENMIS / "urun_boyutlari.parquet", index=False)
    top = oto["toplam_ciro"].sum()
    sinifsiz = oto.loc[oto["alt_grup"] == SINIFSIZ[1], "toplam_ciro"].sum()
    dusuk = oto.loc[oto["guven"] == "dusuk", "toplam_ciro"].sum()
    print(f"Ürün: {len(oto):,} | sınıflandırılamayan ciro payı: {sinifsiz/top:.2%} | düşük güven: {dusuk/top:.2%}")


if __name__ == "__main__":
    main()
