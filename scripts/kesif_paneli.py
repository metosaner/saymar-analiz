"""Adım 5: PyGWalker sürükle-bırak keşif paneli -> cikti/kesif_paneli.html (internetsiz açılır)."""
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C


def main():
    # PyGWalker'ı içe aktarmadan önce "offline" ayarı: hiçbir veri/istek dışarı gönderilmez
    import json
    import os
    try:
        from appdirs import user_config_dir
        d = user_config_dir("pygwalker"); os.makedirs(d, exist_ok=True)
        yol = os.path.join(d, "config.json")
        cfg = json.load(open(yol)) if os.path.exists(yol) else {}
        cfg["privacy"] = "offline"
        json.dump(cfg, open(yol, "w"))
    except Exception:
        pass
    import pygwalker as pyg
    sat = pd.read_parquet(C.ISLENMIS / "satislar.parquet")
    dim = pd.read_parquet(C.ISLENMIS / "urun_boyutlari.parquet")[
        ["urun_id", "ana_bolum", "alt_grup", "marka", "hacim_gramaj"]]
    df = sat.merge(dim, on="urun_id", how="left")
    df["ay"] = df["ay_no"].map(lambda a: f"{a:02d}-{df.loc[df['ay_no'] == a, 'ay'].iloc[0]}")
    df["marj"] = (df["kar"] / df["ciro"]).where(df["ciro"] != 0)
    df["gunluk_adet"] = df["adet"] / df["gun_sayisi"]
    out = df[["ay", "ana_bolum", "alt_grup", "marka", "urun_adi", "hacim_gramaj", "adet", "ciro", "maliyet", "kar",
              "marj", "gunluk_adet"]].copy()
    out = out.rename(columns={"ay": "Ay", "ana_bolum": "Ana Bölüm", "alt_grup": "Alt Grup", "marka": "Marka",
                              "urun_adi": "Ürün", "hacim_gramaj": "Hacim/Gramaj", "adet": "Adet", "ciro": "Ciro",
                              "maliyet": "Maliyet", "kar": "Kâr", "marj": "Marj", "gunluk_adet": "Günlük Adet"})
    for c in ["Ciro", "Maliyet", "Kâr"]:
        out[c] = out[c].round(2)
    out["Marj"] = out["Marj"].round(4)
    out["Günlük Adet"] = out["Günlük Adet"].round(3)
    html = pyg.to_html(out, appearance="light", default_tab="vis")
    yol = C.CIKTI / "kesif_paneli.html"
    yol.write_text(html, encoding="utf-8")
    harici = sorted(set(re.findall(r'<script[^>]+src="(https?://[^"]+)"', html)))
    print(f"kesif_paneli.html: {len(out):,} satır, {yol.stat().st_size/1e6:.1f} MB, harici script: {harici or 'yok'}")


if __name__ == "__main__":
    main()
