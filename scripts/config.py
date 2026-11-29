"""SAYMAR rakip analizi — ayarlar.

Bu dosyadaki değerleri değiştirip `python scripts/run_all.py` ile tüm raporları yenileyebilirsiniz.
"""
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
HAM = KOK / "ham_veri"
ISLENMIS = KOK / "islenmis"
ESLESTIRME = KOK / "eslestirme"
CIKTI = KOK / "cikti"

MARKET_ADI = "SAYMAR"
PARA_BIRIMI = "TL"

# Dosya adı -> (ay sırası, ay adı, gün sayısı)
# Raporlar aylık özet; gün bazında tarih yok. Gün sayıları takvimden alındı.
# Ocak: rakip "Ocak başında" açıldı, kesin açılış günü veride yok -> 31 gün varsayıldı.
# Eylül: "EYLUL_YARIM" dosyası -> 1-15 Eylül (15 gün) varsayıldı.
AYLAR = {
    "OCAK_2026.xlsx": (1, "Ocak", 31),
    "SUBAT_2026.xlsx": (2, "Şubat", 28),
    "MART_2026.xlsx": (3, "Mart", 31),
    "NI_SAN_2026.xlsx": (4, "Nisan", 30),
    "MAYIS_2026.xlsx": (5, "Mayıs", 31),
    "HAZI_RAN_2026.xlsx": (6, "Haziran", 30),
    "TEMMUZ_2026.xlsx": (7, "Temmuz", 31),
    "AGUSTOS_2026.xlsx": (8, "Ağustos", 31),
    "EYLUL_YARIM_2026.xlsx": (9, "Eylül (1-15)", 15),
}

# Mal alım önerisi parametreleri (Bölüm 5.8)
TEDARIK_SURESI_GUN = 7
EMNIYET_KATSAYISI = 1.5
ILK_AY_ORANI = 0.65          # Rakip satışının %65'i ile başla (öneri %60-70)
SIPARIS_GUN = 30             # Aylık öneri = günlük ortalama x 30

# Sezonlar: öneri hangi ayların günlük ortalamasından hesaplansın?
# Veride Ekim-Aralık yok. Aralık/Ocak/Şubat açılışı için en yakın veri "kis" (Ocak-Mart).
SEZONLAR = {"kis": [1, 2, 3], "bahar": [4, 5], "yaz": [6, 7, 8, 9]}
VARSAYILAN_SEZON = "kis"   # 08_MAL_ALIM_LISTESI.xlsx içinde açılır listeden değiştirilebilir

# ABC / XYZ eşikleri
ABC_A = 0.80
ABC_B = 0.95
XYZ_X = 0.25
XYZ_Y = 0.50

# Ölü / yavaş stok
OLU_STOK_TOPLAM_ADET = 10      # 8,5 ayda bu adetten az satanlar
OLU_STOK_SON_AY_SAYISI = 3     # son 3 ayda (Tem, Ağu, Eyl) hiç satmayanlar

# Bulanık ürün adı eşleştirme eşiği (0-100)
BULANIK_ESIK = 94

# Şüpheli satır eşikleri
ASIRI_MARJ = 0.90

ANA_BOLUMLER = [
    ("ALKOL", "01_ALKOL.xlsx"),
    ("TÜTÜN VE AKSESUAR", "02_TUTUN.xlsx"),
    ("ALKOLSÜZ İÇECEK", "03_ALKOLSUZ_ICECEK.xlsx"),
    ("GIDA", "04_GIDA.xlsx"),
    ("TEMİZLİK VE EV", "05_TEMIZLIK_EV.xlsx"),
    ("KİŞİSEL BAKIM", "06_KISISEL_BAKIM.xlsx"),
    ("DİĞER / TATİL", "07_DIGER.xlsx"),
]
