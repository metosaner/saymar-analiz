"""Tüm pipeline'ı baştan sona çalıştırır:  python scripts/run_all.py

Sıra: veri hazırlama → sınıflandırma → analiz → Excel raporları → kampanya → formül hesaplama (LibreOffice)
      → keşif paneli (PyGWalker) → kontrol raporu.
Eşleştirme dosyalarını (eslestirme/*.csv) düzelttikten sonra bu komutla tüm raporlar yenilenir.
"""
import glob
import json
import os
import subprocess
import sys
import time
from pathlib import Path

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI))
import config as C

ADIMLAR = ["veri_hazirla", "siniflandir", "analiz", "rapor_excel", "kampanya", "uygulama"]


def recalc_yolu():
    adaylar = [os.environ.get("XLSX_RECALC", "")] + glob.glob("/root/.claude/skills/**/xlsx/scripts/recalc.py", recursive=True) \
        + glob.glob(str(Path.home() / ".claude/skills/**/xlsx/scripts/recalc.py"), recursive=True) \
        + glob.glob(str(C.KOK / ".agents/skills/xlsx/scripts/recalc.py")) + glob.glob(str(C.KOK / "skills/xlsx/scripts/recalc.py"))
    for a in adaylar:
        if a and Path(a).exists():
            return Path(a)
    return None


def calistir(modul):
    t = time.time()
    print(f"\n▶ {modul}")
    r = subprocess.run([sys.executable, "-W", "ignore", str(BURASI / f"{modul}.py")], cwd=C.KOK)
    if r.returncode != 0:
        raise SystemExit(f"✖ {modul} başarısız (çıkış kodu {r.returncode})")
    print(f"  ✓ {time.time()-t:.0f} sn")


def recalc():
    rc = recalc_yolu()
    print("\n▶ formül hesaplama (LibreOffice recalc)")
    if not rc:
        print("  ⚠ xlsx skill recalc.py bulunamadı; formüller Excel açılınca hesaplanır. "
              "(npx skills add https://github.com/anthropics/skills --skill xlsx  ya da XLSX_RECALC=/yol/recalc.py)")
        return
    for f in sorted(C.CIKTI.glob("*.xlsx")):
        r = subprocess.run([sys.executable, str(rc), str(f), "900"], cwd=rc.parent, capture_output=True, text=True)
        try:
            j = json.loads(r.stdout)
            durum = j.get("status", j.get("error"))
            print(f"  {f.name}: {durum} | formül {j.get('total_formulas', '?')} | hata {j.get('total_errors', '?')}")
            if j.get("total_errors"):
                print("    ", j.get("error_summary"))
        except Exception:
            print(f"  {f.name}: recalc çıktısı okunamadı: {r.stdout[-300:]} {r.stderr[-300:]}")


def main():
    t0 = time.time()
    for m in ADIMLAR:
        calistir(m)
    recalc()
    calistir("kesif_paneli")
    calistir("kontrol")
    print(f"\n✅ Bitti ({time.time()-t0:.0f} sn). Çıktılar: {C.CIKTI}")


if __name__ == "__main__":
    main()
