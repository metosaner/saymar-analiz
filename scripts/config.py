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
VARSAYILAN_SEZON = "kis"   # 09_MAL_ALIM_LISTESI.xlsx içinde açılır listeden değiştirilebilir

# ABC / XYZ eşikleri
ABC_A = 0.80
ABC_B = 0.95
XYZ_X = 0.25
XYZ_Y = 0.50

# Ölü / yavaş stok
OLU_STOK_TOPLAM_ADET = 10      # 8,5 ayda bu adetten az satanlar
OLU_STOK_SON_AY_SAYISI = 3     # son 3 ayda (Tem, Ağu, Eyl) hiç satmayanlar
# "Az Satanlar: Ne Yapmalı?" karar eşikleri (yalnızca para değil: temel ürün, sezon, yeni ürün de dikkate alınır)
PREMIUM_KAR = 5000             # toplam kârı bu TL'den fazla olan az satan ürün -> rafta 1-2 adet tutulur
PREMIUM_FIYAT = 1500           # birim satış fiyatı bu TL'den yüksek alkol / puro / parfüm -> vitrin ürünü
RAKIP_BIRAKTI_ADET = 30        # en az bu kadar satıp sonra duran ürün -> "rakip bırakmış, talep var"
RAKIP_BIRAKTI_AY = 4           # ya da en az bu kadar ay satmış olan
SIFIR_MALIYET_PAY = 0.5        # cirosunun yarısından fazlası alış fiyatı 0 girilmiş satırlardan gelen ürün
# Rafta mutlaka bulunması gereken ürün tipleri (alt grup ya da "alt grup|tür")
TEMEL_URUN = ["Kedi Maması", "Köpek Maması", "Kedi Kumu & Aksesuar", "Sağlık & İlk Yardım", "Kadın Hijyeni",
              "Bebek Bakımı|Bebek bezi", "Bebek Bakımı|Islak mendil", "Cinsel Sağlık|Prezervatif", "Ağız & Diş Bakımı",
              "Pil / Elektronik|Pil", "Pil / Elektronik|Şarj kablosu / Adaptör", "Çakmak / Aksesuar|Çakmak",
              "Kâğıt Ürünler / Folyo|Tuvalet kağıdı", "Kâğıt Ürünler / Folyo|Kağıt havlu / Peçete", "Çöp Poşeti",
              "Güneş Bakımı|Güneş kremi / sprey (SPF)", "Güneş Bakımı|Sinek kovucu", "Böcek İlacı", "Bulaşık", "Çamaşır",
              "Makarna / Pirinç / Bakliyat / Un|Un / Maya / Pasta malz.", "Konserve / Sos / Yağ / Baharat|Baharat / Tuz",
              "Konserve / Sos / Yağ / Baharat|Sıvı yağ / Zeytinyağı", "Süt", "Yumurta", "Ekmek / Unlu Mamul|Ekmek / Tost ekmeği",
              "Tıraş & Ağda|Tıraş bıçağı", "Deodorant & Parfüm|Deodorant / Roll-on", "Saç Bakımı|Şampuan", "Duş & Sabun", "Buz", "Su"]

# Bulanık ürün adı eşleştirme eşiği (0-100)
BULANIK_ESIK = 94

# Şüpheli satır eşikleri
ASIRI_MARJ = 0.90

ANA_BOLUMLER = [
    ("ALKOL", "01_ALKOL.xlsx"),
    ("TÜTÜN VE AKSESUAR", "02_TUTUN.xlsx"),
    ("ALKOLSÜZ İÇECEK", "03_ALKOLSUZ_ICECEK.xlsx"),
    ("GIDA", "04_GIDA.xlsx"),
    ("EVCİL HAYVAN", "05_EVCIL_HAYVAN.xlsx"),
    ("TEMİZLİK VE EV", "06_TEMIZLIK_EV.xlsx"),
    ("KİŞİSEL BAKIM", "07_KISISEL_BAKIM.xlsx"),
    ("DİĞER / TATİL", "08_DIGER.xlsx"),
]
