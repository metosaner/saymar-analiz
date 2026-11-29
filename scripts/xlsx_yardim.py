"""Excel yazımı için ortak yardımcılar (xlsxwriter).

- Her tablo bir Excel "Tablo" nesnesidir: kendi filtre düğmeleri ve zebra satırları olur,
  kullanıcı adete/kâra göre yeniden sıralayabilir.
- Marj, markup, pay %, ortalama fiyat gibi türetilmiş kolonlar Excel formülüdür.
- İlk 3 satır yeşil, son 3 satır kırmızı (ciroya göre, koşullu biçimlendirme -> sıralama değişse de doğru kalır).
"""
import math
import re

import numpy as np
import pandas as pd
import xlsxwriter
from xlsxwriter.utility import xl_col_to_name, xl_rowcol_to_cell

FONT = "Arial"
KOYU = "#1F3864"
ACIK = "#D9E1F2"
YESIL = "#C6EFCE"
KIRMIZI = "#FFC7CE"

TR_ASCII = str.maketrans({"ı": "i", "İ": "I", "ş": "s", "Ş": "S", "ğ": "g", "Ğ": "G", "ü": "u", "Ü": "U",
                          "ö": "o", "Ö": "O", "ç": "c", "Ç": "C", "â": "a", "–": "-", "—": "-"})


def guvenli_ad(ad, kullanilan=None, maks=31):
    s = str(ad).translate(TR_ASCII)
    s = re.sub(r"[\[\]\:\*\?\/\\]", "-", s)
    s = re.sub(r"\s+", " ", s).strip(" '")
    s = s[:maks].strip()
    if kullanilan is not None:
        base, i = s, 2
        while s.upper() in kullanilan:
            suf = f" {i}"
            s = base[:maks - len(suf)] + suf
            i += 1
        kullanilan.add(s.upper())
    return s


def ref(sheet, cell="A1"):
    return f"'{sheet}'!{cell}"


class Kitap:
    def __init__(self, yol):
        self.yol = yol
        self.wb = xlsxwriter.Workbook(str(yol), {"nan_inf_to_errors": False, "strings_to_numbers": False,
                                                  "strings_to_urls": False})
        self.wb.set_properties({"title": "SAYMAR rakip satış analizi", "author": "SAYMAR analiz pipeline"})
        self.kullanilan = set()
        self._tablo_say = 0
        self.f = {}
        self._formatlar()

    def _formatlar(self):
        b = {"font_name": FONT, "font_size": 10}
        W = self.wb.add_format
        self.f["normal"] = W(b)
        self.f["baslik"] = W({**b, "bold": True, "font_size": 16, "font_color": KOYU})
        self.f["altbaslik"] = W({**b, "bold": True, "font_size": 12, "font_color": KOYU})
        self.f["blok"] = W({**b, "bold": True, "font_size": 11, "font_color": "#FFFFFF", "bg_color": KOYU})
        self.f["aciklama"] = W({**b, "italic": True, "font_color": "#595959", "text_wrap": False})
        self.f["metin_wrap"] = W({**b, "text_wrap": True, "valign": "top"})
        self.f["link"] = W({**b, "font_color": "#0563C1", "underline": 1})
        self.f["link_b"] = W({**b, "font_color": "#0563C1", "underline": 1, "bold": True})
        self.f["uyari"] = W({**b, "bold": True, "font_color": "#9C0006", "bg_color": "#FFEB9C", "text_wrap": True,
                             "valign": "top", "border": 1})
        self.f["tl"] = W({**b, "num_format": '#,##0 "TL";-#,##0 "TL";"-"'})
        self.f["tl2"] = W({**b, "num_format": '#,##0.00 "TL";-#,##0.00 "TL";"-"'})
        self.f["adet"] = W({**b, "num_format": '#,##0;-#,##0;"-"'})
        self.f["adet1"] = W({**b, "num_format": '#,##0.0;-#,##0.0;"-"'})
        self.f["ondalik"] = W({**b, "num_format": '0.00'})
        self.f["yuzde"] = W({**b, "num_format": '0.0%;-0.0%;"-"'})
        self.f["tam"] = W({**b, "num_format": '0'})
        self.f["metin"] = W(b)
        self.f["endeks"] = W({**b, "num_format": '0.00', "align": "center"})
        self.f["yesil"] = W({"bg_color": YESIL, "font_color": "#006100"})
        self.f["kirmizi"] = W({"bg_color": KIRMIZI, "font_color": "#9C0006"})
        self.f["koyu_yesil"] = W({"bold": True, "bg_color": "#A9D08E"})
        self.f["kutu_etiket"] = W({**b, "bold": True, "font_color": "#FFFFFF", "bg_color": KOYU, "align": "center",
                                   "border": 1})
        self.f["kutu_tl"] = W({**b, "bold": True, "font_size": 12, "align": "center", "border": 1,
                               "bg_color": ACIK, "num_format": '#,##0 "TL"'})
        self.f["kutu_yuzde"] = W({**b, "bold": True, "font_size": 12, "align": "center", "border": 1,
                                  "bg_color": ACIK, "num_format": '0.0%'})
        self.f["kutu_adet"] = W({**b, "bold": True, "font_size": 12, "align": "center", "border": 1,
                                 "bg_color": ACIK, "num_format": '#,##0'})
        self.f["param"] = W({**b, "bold": True, "bg_color": "#FFFF00", "font_color": "#0000FF", "border": 1})
        self.f["param_y"] = W({**b, "bold": True, "bg_color": "#FFFF00", "font_color": "#0000FF", "border": 1,
                               "num_format": "0%"})
        self.f["tablo_baslik"] = W({**b, "bold": True, "text_wrap": True, "valign": "vcenter", "font_color": "#FFFFFF",
                                    "bg_color": KOYU, "border": 1, "border_color": "#FFFFFF"})
        self.f["ay_baslik"] = W({**b, "bold": True, "bg_color": ACIK, "align": "center", "border": 1})

    # ------------------------------------------------------------------
    def sayfa(self, ad, geri=None, tab_renk=None):
        ad = guvenli_ad(ad, self.kullanilan)
        ws = self.wb.add_worksheet(ad)
        ws.hide_gridlines(2)
        ws.set_zoom(90)
        ws.set_column(0, 0, 3)
        if tab_renk:
            ws.set_tab_color(tab_renk)
        if geri:
            metin, hedef = geri
            ws.write_url(0, 0, hedef, self.f["link_b"], string=metin)
        ws.adi = ad
        return ws

    def blok_baslik(self, ws, r, c, metin, genislik=8, aciklama=None):
        ws.merge_range(r, c, r, c + genislik - 1, metin, self.f["blok"])
        if aciklama:
            ws.write(r + 1, c, aciklama, self.f["aciklama"])
            return r + 2
        return r + 1

    def tablo(self, ws, r, c, df, kolonlar, ad=None, renk_kolon=None, ilk_son=True, toplam=False,
              stil="Table Style Light 9", dondur=False):
        """df'i Excel tablosu olarak yazar.

        kolonlar: liste; her eleman dict:
          {"b": başlık, "k": df kolonu | None, "f": format anahtarı, "w": genişlik,
           "formul": lambda ctx -> excel formülü (satır bazında; {r} ve kolon harfleri ctx'ten)}
        Döner: (son satır indeksi, {başlık: kolon harfi}, ilk veri satırı, son veri satırı)
        """
        n = len(df)
        harf = {k["b"]: xl_col_to_name(c + i) for i, k in enumerate(kolonlar)}
        r0 = r + 1                      # ilk veri satırı (0 tabanlı)
        r1 = r + max(n, 1)              # son veri satırı
        cols = []
        veri = []
        for i, k in enumerate(kolonlar):
            fmt = self.f.get(k.get("f", "normal"))
            spec = {"header": k["b"], "format": fmt, "header_format": self.f["tablo_baslik"]}
            if k.get("formul"):
                # satır-bağımsız formül: {r} -> Excel satır numarası
                spec["formula"] = None
            cols.append(spec)
        for j in range(max(n, 1)):
            row = []
            for i, k in enumerate(kolonlar):
                if n == 0:
                    row.append("" if i else "(veri yok)")
                    continue
                if k.get("formul"):
                    row.append(None)
                else:
                    v = df.iloc[j][k["k"]] if k["k"] in df.columns else ""
                    row.append(_temiz(v))
            veri.append(row)
        self._tablo_say += 1
        tad = ad or f"T{self._tablo_say}"
        tad = re.sub(r"[^A-Za-z0-9_]", "_", tad.translate(TR_ASCII))
        if not re.match(r"[A-Za-z_]", tad):
            tad = "T_" + tad
        tad = f"{tad}_{self._tablo_say}"
        for spec in cols:
            spec.pop("formula", None)
        ws.add_table(r, c, r1, c + len(kolonlar) - 1,
                     {"data": veri, "columns": cols, "style": stil, "name": tad[:250],
                      "autofilter": True, "total_row": False})
        # Formülleri hücre hücre yaz (satır numarası gerçek)
        if n:
            ctx = {"harf": harf, "r0": r0 + 1, "r1": r1 + 1}
            for i, k in enumerate(kolonlar):
                if k.get("formul"):
                    fmt = self.f.get(k.get("f", "normal"))
                    for j in range(n):
                        er = r0 + j + 1  # Excel satır no
                        ws.write_formula(r0 + j, c + i, k["formul"](ctx, er), fmt)
        # Kolon genişliği: aynı kolondaki tablolar birbirini ezmesin -> şimdiye kadarki en geniş değer
        if not hasattr(ws, "_genislik"):
            ws._genislik = {}
        for i, k in enumerate(kolonlar):
            w = k.get("w") or 10
            fmt_k = k.get("f", "")
            if fmt_k in ("tl", "kutu_tl"):
                w = max(w, 14)
            w = max(w, min(len(str(k["b"])) * 0.55 + 2, 18))
            col = c + i
            if w > ws._genislik.get(col, 0):
                ws._genislik[col] = w
                ws.set_column(col, col, w)
        ws.set_row(r, 30)
        # İlk 3 yeşil / son 3 kırmızı (renk_kolon değerine göre, tüm satır)
        if ilk_son and renk_kolon and n >= 4:
            L = harf[renk_kolon]
            rng = f"{L}${r0+1}:{L}${r1+1}"
            tam = (r0, c, r1, c + len(kolonlar) - 1)
            ws.conditional_format(*tam, {"type": "formula",
                                         "criteria": f"=${L}{r0+1}>=LARGE(${L}${r0+1}:${L}${r1+1},3)",
                                         "format": self.f["yesil"]})
            if n >= 7:
                ws.conditional_format(*tam, {"type": "formula",
                                             "criteria": f"=${L}{r0+1}<=SMALL(${L}${r0+1}:${L}${r1+1},3)",
                                             "format": self.f["kirmizi"]})
        if dondur:
            ws.freeze_panes(r + 1, 0)
        return r1 + 1, harf, r0 + 1, r1 + 1

    def kpi(self, ws, r, c, etiketler):
        """etiketler: [(etiket, formül_veya_değer, format)] -> yan yana kutucuklar (2 kolon genişliğinde)."""
        for i, (et, val, fmt) in enumerate(etiketler):
            cc = c + i * 2
            ws.merge_range(r, cc, r, cc + 1, et, self.f["kutu_etiket"])
            if isinstance(val, str) and val.startswith("="):
                ws.merge_range(r + 1, cc, r + 1, cc + 1, "", self.f[fmt])
                ws.write_formula(r + 1, cc, val, self.f[fmt])
            else:
                ws.merge_range(r + 1, cc, r + 1, cc + 1, _temiz(val), self.f[fmt])
        return r + 2

    def kapat(self):
        self.wb.close()


def _temiz(v):
    if v is None:
        return ""
    if isinstance(v, (float, np.floating)):
        if math.isnan(v) or math.isinf(v):
            return ""
        return float(v)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (pd.Timestamp,)):
        return str(v.date())
    return v


# ---- Sık kullanılan formül kolon tanımları ----
def f_bol(pay, payda, yuzde=True):
    return lambda ctx, r: f'=IF(N({ctx["harf"][payda]}{r})=0,"",{ctx["harf"][pay]}{r}/{ctx["harf"][payda]}{r})'


def f_pay(kolon):
    """Tablo içindeki toplam içinde pay."""
    return lambda ctx, r: (f'=IF(SUM({ctx["harf"][kolon]}${ctx["r0"]}:{ctx["harf"][kolon]}${ctx["r1"]})=0,"",'
                           f'{ctx["harf"][kolon]}{r}/SUM({ctx["harf"][kolon]}${ctx["r0"]}:{ctx["harf"][kolon]}${ctx["r1"]}))')


def f_pay_grup(kolon, grup_kolon):
    """Aynı tablo içinde, grup kolonundaki değere göre (SUMIF) pay."""
    def fn(ctx, r):
        h = ctx["harf"]; a, b = ctx["r0"], ctx["r1"]
        rngk = f'{h[kolon]}${a}:{h[kolon]}${b}'
        rngg = f'{h[grup_kolon]}${a}:{h[grup_kolon]}${b}'
        return f'=IF(SUMIF({rngg},{h[grup_kolon]}{r},{rngk})=0,"",{h[kolon]}{r}/SUMIF({rngg},{h[grup_kolon]}{r},{rngk}))'
    return fn


def f_gunluk(kolon, gun_ref="ToplamGun"):
    return lambda ctx, r: f'={ctx["harf"][kolon]}{r}/{gun_ref}'
