"""Adım 6: Kampanya stratejisi -> cikti/10_KAMPANYA_STRATEJISI.md ve cikti/10_KAMPANYA_TAKVIMI.xlsx

Veriden gelen bilgi (sezon endeksi, trafik/kâr ürünleri, somut ürün adları) her çalıştırmada yeniden hesaplanır.
Dış araştırma (takvim, mevzuat, iklim) aşağıdaki sabitlerde tutulur ve kaynak listesi md dosyasının sonundadır.
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
from xlsx_yardim import Kitap

AYLAR_TAM = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]

KAYNAKLAR = [
    ("2026 Ramazan ve Kurban Bayramı tarihleri (Türkiye takvimi; KKTC aynı dini takvimi izler)", "https://www.isbank.com.tr/blog/2026-resmi-tatiller-takvimi"),
    ("2026 resmi tatil takvimi", "https://www.ntv.com.tr/turkiye/galeri-2026-resmi-tatil-takvimi-belli-oldu-yeni-yilda-calisanlar-kac-gun-tatil-yapacak-1702725"),
    ("Batı ve Ortodoks Paskalyası 2026 (5 ve 12 Nisan)", "https://greekcitytimes.com/2026/02/24/orthodox-easter-2026-date-lent-holy-week-dates/"),
    ("Paskalya tarihleri farkı", "https://history.com/articles/easter-orthodox-easter-differences"),
    ("KKTC 44/2008 Tütün Ürünlerinin Zararlarından Korunma ve Denetim Yasası (Resmi Gazete, 16 Ekim 2008)", "https://basimevi.gov.ct.tr/Portals/6/2008/182.pdf?ver=2021-04-03-144848-443"),
    ("KKTC 44/2008 yasa metni (Sağlık Bakanlığı)", "http://gmdh.gov.ct.tr/Documents/Kanunlar/44-2008_Tutun_Urunlerinin_Zararlarindan_Korunma_ve_Denetim_Yasasi.pdf"),
    ("KKTC'de seçim dönemi alkol satış yasağı örneği", "https://www.ntv.com.tr/dunya/kktcde-cumhurbaskani-secimi-yasaklari-basladi,PghrUr8sNEmTSrTunpMBuQ"),
    ("Long Beach / İskele alıcı profili (Rus, Ukraynalı, İranlı, İsrailli)", "https://cyprus-mail.com/2023/08/27/property-sales-in-north-going-unchecked"),
    ("İskele/Trikomo'da Rus yatırımı ve yerleşimi", "https://cyprus-mail.com/2023/11/16/north-the-new-limassol-awash-with-russian-money"),
    ("Kuzey Kıbrıs'ta yabancıya mülk satış kuralları (2024)", "https://www.al-monitor.com/originals/2024/04/northern-cyprus-tightens-property-sales-rules-amid-influx-russian-money"),
    ("KKTC Merkez Bankası bülteni 2025 Q2 (Nisan-Haziran yolcu sayıları)", "https://kktcmerkezbankasi.org/sites/default/files/yayinlar/bulten/B%C3%BClten%202025%20Q2_.pdf"),
    ("KKTC 2025 ilk 10 ay ziyaretçi sayısı", "https://www.haberler.com/ekonomi/kktc-basbakan-yardimcisi-ataoglu-2025-in-ilk-10-19295299-haberi/"),
    ("Gazimağusa iklim verileri", "https://en.climate-data.org/asia/cyprus/famagusta/famagusta-3770/"),
    ("Gazimağusa deniz suyu sıcaklığı", "https://www.seatemperatu.re/europe/cyprus/famagusta/when.html"),
    ("MEB 2025-2026 eğitim takvimi (yarıyıl 19-30 Ocak, ara tatil 16-20 Mart, yaz tatili 26 Haziran)", "https://www.ntv.com.tr/egitim/galeri-meb-takvim-2025-2026-yeni-egitim-ogretim-yili-ne-zaman-baslayacak-ilk-ara-tatil-tarihi,svQl0p6e7EyGRybvPKoAlw"),
    ("İngiltere okul tatilleri 2026-2027 (örnek konsey)", "https://www.dorsetcouncil.gov.uk/education-and-training/schools-and-learning/at-school/school-term-holiday-dates"),
    ("İngiltere okul tatilleri 2026-2027 (örnek konsey)", "https://www.stockport.gov.uk/school-term-dates/2026-to-2027-term-dates"),
]

IKLIM = {  # yaklaşık ortalama en yüksek hava / deniz sıcaklığı (°C) — climate-data.org, seatemperatu.re (yaklaşık)
    1: (17, 18), 2: (17, 17), 3: (19, 17), 4: (23, 18), 5: (27, 21), 6: (31, 24),
    7: (33, 27), 8: (33, 28), 9: (31, 27), 10: (27, 25), 11: (22, 22), 12: (18, 20)}

TAKVIM = {  # ay -> etkinlikler (dış araştırma; [D] = doğrulandı, [B] = bilgiye dayalı, resmi kaynaktan teyit edilmeli)
    1: ["1 Ocak Yılbaşı [B]", "7 Ocak Ortodoks Noeli (Rus/Ukraynalı sakinler) [B]", "TR yarıyıl tatili 19-30 Ocak [D]"],
    2: ["14 Şubat Sevgililer Günü [B]", "Ramazan başlangıcı ~18-19 Şubat 2026 [B]"],
    3: ["8 Mart Dünya Kadınlar Günü (Rus/Ukraynalı sakinler için çok önemli) [B]", "Ramazan Bayramı 20-22 Mart (arife 19 Mart) [D]",
        "TR 2. ara tatil 16-20 Mart [D]"],
    4: ["Batı Paskalyası 5 Nisan [D]", "Ortodoks Paskalyası 12 Nisan [D]", "23 Nisan [B]", "İngiltere Paskalya tatili (Nisan başı) [D]"],
    5: ["1 Mayıs [B]", "9 Mayıs Zafer Günü (Rus sakinler) [B]", "19 Mayıs [D]", "Kurban Bayramı 27-30 Mayıs (arife 26 Mayıs) [D]",
        "İngiltere yarı dönem tatili (Mayıs sonu) [D]"],
    6: ["12 Haziran Rusya Günü [B]", "TR okulları 26 Haziran'da kapanıyor [D]", "Deniz suyu 24°C+, yüzme sezonu tam açık [D]"],
    7: ["20 Temmuz Barış ve Özgürlük Bayramı (KKTC) [B]", "İngiltere yaz tatili ~22 Temmuz'da başlıyor [D]", "En sıcak dönem (33°C) [D]"],
    8: ["1 Ağustos Toplumsal Direniş Bayramı (KKTC) [B]", "24 Ağustos Ukrayna Bağımsızlık Günü [B]", "30 Ağustos [B]", "Zirve sezon [veri]"],
    9: ["Okulların açılması (TR/UK/RU) — aile turisti azalır, çiftler/emekliler gelir [B]", "Deniz hâlâ 27°C [D]"],
    10: ["29 Ekim Cumhuriyet Bayramı (TR) [B]", "İngiltere yarı dönem tatili 26-30 Ekim 2026 [D]", "Deniz 25°C — omuz sezonu [D]"],
    11: ["15 Kasım KKTC Cumhuriyet Bayramı [B]", "Black Friday (27 Kasım) [B]", "Düşük sezon, yerleşik sakin ağırlığı [B]"],
    12: ["25 Aralık Noel (İngiliz/Avrupalı sakinler) [B]", "31 Aralık Yılbaşı — yılın en büyük içki/şampanya gecesi [B]",
         "İngiltere Noel tatili ~18 Aralık'tan [D]"],
}


def yukle():
    with open(C.ISLENMIS / "analiz.pkl", "rb") as f:
        return pickle.load(f)


def en_iyi(M, alt, n=3, kol="ciro", ana=None):
    s = M[M["alt_grup"] == alt] if ana is None else M[(M["alt_grup"] == alt) & (M["ana_bolum"] == ana)]
    return ", ".join(s.nlargest(n, kol)["urun_adi"].str.title().tolist()) or "(veride yok)"


def endeks(R, alt, ay):
    se = R["sezon_alt"].reset_index()
    r = se[se["alt_grup"] == alt]
    if not len(r) or ay not in r.columns:
        return np.nan
    return float(r[ay].iloc[0])


def trafik_kar(R):
    M = R["urun"]
    m = M[(M["ana_bolum"] != "TÜTÜN VE AKSESUAR") & (M["satildigi_ay"] >= 6) & (M["sifir_maliyet_ciro"].fillna(0) == 0)]
    trafik = m[(m["marj"] < m["marj"].median()) & (m["ort_satis_fiyati"] < 150)].nlargest(15, "adet")
    kar = m[(m["marj"] >= 0.40) & (m["marj"] < 0.90)].nlargest(15, "kar")
    return trafik, kar


def satirlar(R):
    M = R["urun"]; e = lambda a, ay: endeks(R, a, ay)
    b = lambda a, n=3: en_iyi(M, a, n)
    S = []

    def ekle(ay, hafta, etk, urun, tip, gerekce, etki, oncelik, kaynak="veri + takvim"):
        S.append({"Ay": ay, "Hafta": hafta, "Etkinlik": etk, "Ürün/Grup": urun, "Kampanya tipi": tip, "Gerekçe": gerekce,
                  "Tahmini etki ve risk": etki, "Öncelik": oncelik, "Dayanak": kaynak})

    ekle("Ocak", "1. hafta", "Yılbaşı sonrası + Ortodoks Noeli (7 Ocak)", f"Votka ({b('Votka',2)}), köpüklü, çikolata kutuları",
         "Bundle: votka + meyve suyu/soda; çikolata kutusunda 2. üründe %15",
         f"Veride Ocak votka endeksi {e('Votka',1):.2f}, likör {e('Likör',1):.2f}; Rus/Ukraynalı sakinler 7 Ocak'ı kutlar.",
         "Kâr ürününe derin indirim yok; bundle ile sepet büyür. Risk düşük.", "Orta")
    ekle("Ocak", "3-4. hafta", "Düşük sezon — yerleşik sakin", f"Çay ({b('Çay',2)}), kahve, hellim, ekmek, süt",
         "Sadakat kartı: 10 alışverişte 1 ekmek/süt hediye; çayda 4 al 3 öde",
         f"Ocak-Mart tüm mağaza günlük cirosu yazın yarısından az; Çay endeksi Ocak {e('Çay',1):.2f}. Kışın müşteri yerleşik sakindir.",
         "Trafik ürünlerinde marj kaybı küçük (ekmek/süt marjı zaten düşük); müşteri alışkanlığı kazanılır.", "Yüksek")
    ekle("Şubat", "1-2. hafta", "14 Şubat Sevgililer Günü", f"Kırmızı şarap ({b('Şarap – Kırmızı',2)}), köpüklü, {b('Çikolata / Şekerleme',2)}",
         "Bundle: şarap + çikolata kutusu sabit fiyat; hediye paketi",
         f"Veride kırmızı şarap Şubat endeksi {e('Şarap – Kırmızı',2):.2f} (Ocak {e('Şarap – Kırmızı',1):.2f}) — Şubat'ta belirgin artış.",
         "Kampanya 1-13 Şubat; zirveden 1-2 hafta önce başlar. Şarapta marj %30 civarı, indirim %10'u geçmesin.", "Orta")
    ekle("Şubat", "3-4. hafta", "Ramazan başlangıcı (~18 Şubat)", f"Hurma, süt, yoğurt, ekmek, {b('Atıştırmalık – Kuruyemiş',2)}",
         "Ramazan sepeti (iftar paketi), kuruyemişte multibuy",
         f"Veride Mart her grupta dip (rakı Mart endeksi {e('Rakı',3):.2f}, viski {e('Viski',3):.2f}); alkol talebi Ramazan'da düşüyor, gıda tarafını öne çıkarın.",
         "Alkolde stok fazlası yapmayın; Mart alımlarını %30-40 azaltın.", "Orta")
    ekle("Mart", "1. hafta (1-7 Mart)", "8 Mart Dünya Kadınlar Günü", f"Köpüklü/prosecco ({b('Köpüklü / Şampanya',2)}), likör, çikolata, çiçek/hediyelik",
         "Bundle: prosecco + çikolata; kadın müşteriye küçük hediye (çikolata)",
         f"Veride köpüklü Mart endeksi {e('Köpüklü / Şampanya',3):.2f} (Şubat {e('Köpüklü / Şampanya',2):.2f}) — 8 Mart ile örtüşen sıçrama. "
         f"Likör Mart'ta yükselmiyor ({e('Likör',3):.2f}).",
         "Rus/Ukraynalı sakinler için yılın en önemli hediye günlerinden. Hafif indirim + bundle; risk düşük.", "Yüksek")
    ekle("Mart", "3. hafta", "Ramazan Bayramı (20-22 Mart) + TR ara tatil", f"Şekerleme/lokum, çikolata kutuları ({b('Çikolata / Şekerleme',2)}), kolonya, kahve",
         "Bayram şekeri/çikolata kutusunda multibuy; bayram sonrası (23 Mart+) alkol rafını tazeleyin",
         "Bayram ziyaretleri şeker/çikolata talebi yaratır; Türkiye'den bayram turisti gelir.",
         "Bayram sonrası alkol talebi hızla döner (Nisan rakı endeksi " f"{e('Rakı',4):.2f}).", "Orta")
    ekle("Mart", "4. hafta", "Paskalyaya hazırlık (Batı 5 Nisan, Ortodoks 12 Nisan)", f"Rakı ({b('Rakı',2)}), hellim, cin, çikolata yumurta",
         "Bundle: rakı + hellim / peynir; kırmızı yumurta ve çikolata yumurta standı",
         f"Veride Nisan sıçraması: rakı {e('Rakı',4):.2f}, hellim {e('Hellim',4):.2f}, cin {e('Cin',4):.2f}. Kampanya zirveden 1-2 hafta önce başlar.",
         "Rakı-hellim klasik eşleştirme (fiş verisi yok, mantıksal öneri). Rakıda %5-8'den fazla indirim yapmayın.", "Yüksek")
    ekle("Nisan", "1-2. hafta", "İki Paskalya + İngiltere Paskalya tatili + 23 Nisan", f"Viski ({b('Viski',2)}), cin, bira, şarap, çikolata",
         "Hafta sonu 'misafir sepeti': içki + atıştırmalık bundle",
         f"Veride Nisan viski endeksi {e('Viski',4):.2f}, cin {e('Cin',4):.2f}; ilk sezon açılış dalgası.", "Talep zaten yüksek: indirim yerine bundle.", "Yüksek")
    ekle("Nisan", "4. hafta", "Sezon öncesi (Mayıs-Haziran'a hazırlık)", f"Güneş kremi ({b('Güneş Bakımı',2)}), plaj ürünleri, su",
         "Erken sezon fiyatı: güneş kreminde 2. üründe %20",
         f"Güneş kremi endeksi Nisan {e('Güneş Bakımı',4):.2f} → Haziran {e('Güneş Bakımı',6):.2f} → Ağustos {e('Güneş Bakımı',8):.2f}. "
         "Zirveden önce müşteriyi SAYMAR'a alıştırın.", "Güneş kreminde marj ~%46; erken indirim kârı az etkiler.", "Orta")
    ekle("Mayıs", "1-2. hafta", "1 Mayıs, 9 Mayıs Zafer Günü (Rus sakinler), 19 Mayıs", f"Votka, bira ({b('Bira',2)}), mangal ürünleri, şarküteri",
         "Mangal paketi: bira + sucuk/şarküteri + kömür; bira multipack fiyatı",
         f"Veride Mayıs şarküteri endeksi {e('Şarküteri',5):.2f}, bira {e('Bira',5):.2f}; havalar 27°C'ye çıkıyor.",
         "Birada trafik ürünü indirimi (%5-10), şarküteride tam fiyat.", "Orta")
    ekle("Mayıs", "4. hafta", "Kurban Bayramı (27-30 Mayıs) — Türkiye'den bayram turisti", f"Rakı ({b('Rakı',2)}), hellim, meze, su",
         "Rakı + meze/hellim bundle; 5L su multibuy",
         "Bayram tatili TR'den kısa süreli turist getirir; Kurban'da et/mangal talebi artar.", "Talep artışı kısa süreli; stok fazlası yapmayın.", "Orta")
    ekle("Haziran", "1-2. hafta", "Yüksek sezon başlangıcı + TR okulları kapanıyor (26 Haziran) + 12 Haziran Rusya Günü",
         f"Su ({b('Su',2)}), bira, dondurma ({b('Dondurma',2)}), RTD", "Su ve birada multibuy (trafik), dondurmada 'kasa önü' teşhir",
         f"Veride su endeksi Mayıs {e('Su',5):.2f} → Temmuz {e('Su',7):.2f}; dondurma Haziran {e('Dondurma',6):.2f} → Temmuz {e('Dondurma',7):.2f}. "
         "Zirve Temmuz-Ağustos, kampanya Haziran'da başlamalı.", "Suda marj kaybı küçük tutar; müşteri trafiği kazanılır.", "Yüksek")
    ekle("Temmuz", "Tüm ay", "Zirve sezon + 20 Temmuz + İngiltere yaz tatili (~22 Temmuz)",
         f"Trafik: su, bira, buz, ekmek. Kâr: cips ({b('Atıştırmalık – Cips',2)}), plaj ürünleri, güneş kremi",
         "Trafik ürününde hafif indirim (%5), kâr ürününü bundle ile sat: 'Plaj paketi' (su + cips + güneş kremi)",
         f"Veride cips Temmuz endeksi {e('Atıştırmalık – Cips',7):.2f}, plaj ürünleri {e('Plaj, Seyahat & Giyim',7):.2f}, RTD {e('Hazır Kokteyl / RTD / Cider',7):.2f}.",
         "Zirvede derin indirim yok; stok tükenmesi en büyük risk (emniyet stoku yüksek tutulmalı).", "Yüksek")
    ekle("Ağustos", "Tüm ay", "En yüksek ay + 1 Ağustos + 24 Ağustos Ukrayna Bağımsızlık Günü",
         f"Viski ({b('Viski',2)}), cin, likör ({b('Likör',2)}), peynir, meyve",
         "Bundle: cin + tonik + buz; viski + buz. Kâr ürününde tam fiyat",
         f"Veride Ağustos likör endeksi {e('Likör',8):.2f}, cin {e('Cin',8):.2f}, peynir {e('Peynir',8):.2f}, meyve/sebze {e('Meyve / Sebze',8):.2f}.",
         "Mağaza kapasitesi ve stok kritik; kampanya stok devir hızını artırmak için, marj için değil.", "Yüksek")
    ekle("Eylül", "2-4. hafta", "Okullar açılıyor — aile azalır, çiftler/emekliler", f"Şarap (beyaz {e('Şarap – Beyaz',9):.2f} endeks), köpüklü, puro ({b('Puro / Sigarillo',1)} — kampanyasız)",
         "Şarap 'hafta sonu seçkisi' (3 al 2 öde, sadece belirli etiketler)",
         f"Veride Eylül (1-15) beyaz şarap {e('Şarap – Beyaz',9):.2f}, köpüklü {e('Köpüklü / Şampanya',9):.2f} — sezon sonu çift turist profili.",
         "Şarapta çok-al indirimi yavaş satanları eritir. Tütün ürünleri kampanyaya dahil edilmez (yasa).", "Orta")
    # Ekim-Aralık: veride yok, araştırmaya dayalı
    ekle("Ekim", "4. hafta", "İngiltere yarı dönem tatili (26-30 Ekim) + 29 Ekim", "Bira, şarap, atıştırmalık, İngiliz kahvaltılık ürünleri (PG Tips, McVitie's)",
         "İngiliz misafir sepeti: çay + bisküvi + süt bundle",
         "VERİDE YOK (Ekim verisi yok). Deniz 25°C, omuz sezonu; İngiltere tatili aileleri getirir. Veride PG Tips ve McVitie's ürünleri ilk sıralarda.",
         "Talep tahmini belirsiz; küçük ölçekte deneyin.", "Orta", "araştırma")
    ekle("Kasım", "2-4. hafta", "15 Kasım KKTC Cumhuriyet Bayramı + Black Friday (27 Kasım)", "Temizlik/kâğıt ürünleri, kahve, çay, konserve (stok ürünleri)",
         "'Kış stoku' multibuy: 4 al 3 öde; sadakat programı lansmanı",
         "VERİDE YOK. Düşük sezon; müşteri yerleşik sakin. Veride temizlik/kişisel bakım marjları %40 civarı; multibuy kârı taşır.",
         "Risk düşük; düşük sezonda sepet büyütme.", "Orta", "araştırma")
    ekle("Aralık", "2-3. hafta", "Noel (25 Aralık) — İngiliz/Avrupalı sakinler", f"Likör ({b('Likör',2)}), çikolata kutuları ({b('Çikolata / Şekerleme',2)}), şarap",
         "Hediye kutusu bundle: likör + çikolata; şarapta 6'lı karma kasa",
         "VERİDE YOK. Veride likör ve çikolata kutuları (Merci, Ferrero, After Eight) güçlü; Noel hediye sezonu.", "Hediye kutusu ekstra ciro; indirim %10 ile sınırlı.", "Yüksek", "araştırma")
    ekle("Aralık", "4. hafta (20-31 Aralık)", "Yılbaşı gecesi — yılın en büyük içki günü", f"Köpüklü/şampanya ({b('Köpüklü / Şampanya',2)}), votka, viski, buz, cips",
         "Kampanyayı 20 Aralık'ta başlatın: şampanya + çikolata, votka + meyve suyu bundle; buz ve cipste multibuy",
         "VERİDE YOK (Aralık yok). Rus/Ukraynalı sakinlerin en büyük bayramı Yılbaşı; zirveden 1 hafta önce başlayın.",
         "Stok tükenmesi en büyük risk; köpüklüyü erkenden stoklayın.", "Yüksek", "araştırma")
    return pd.DataFrame(S)


def md_yaz(R, df, trafik, kar):
    M = R["urun"]; gen = R["genel_ay"].set_index("ay_no")["gunluk_ciro"]
    L = []
    L.append("# SAYMAR — Kampanya Stratejisi (Ocak–Aralık)\n")
    L.append("> **Nasıl okunur?** Her öneri iki kaynağa dayanır: **[veri]** = rakibin Ocak–15 Eylül 2026 satışı; "
             "**[araştırma]** = takvim, mevzuat ve iklim bilgisi (kaynaklar en sonda). Ekim–Aralık için veri YOK; o aylar yalnızca araştırmaya dayanır.\n")
    L.append("## 1. Kısa özet\n")
    L.append(f"- **Sezon her şeyi belirliyor [veri]:** Mağazanın günlük cirosu Mart'ta {gen.get(3,0)/1e3:,.0f} bin TL, Ağustos'ta {gen.get(8,0)/1e3:,.0f} bin TL "
             f"(×{gen.get(8,0)/gen.get(3,1):.1f}). Kampanya takvimi bu dalgaya göre kuruldu.")
    L.append("- **Tütün kampanyalardan tamamen çıkarıldı [araştırma]:** KKTC 44/2008 sayılı *Tütün Ürünlerinin Zararlarından Korunma ve Denetim Yasası* "
             "reklam, teşhir, promosyon ve sponsorluğu yasaklıyor; tütün ürünleri hediye, eşantiyon veya promosyon olarak dağıtılamıyor. "
             "Terea, sigara ve puro cironun büyük kısmını yapsa da hiçbir indirim, bundle veya hediye önerisine dahil edilmedi.")
    L.append("- **Alkol [araştırma]:** KKTC'de alkolde indirimi yasaklayan bir düzenleme bu araştırmada bulunamadı (Türkiye'deki reklam yasağı ve 22:00-06:00 satış yasağı "
             "KKTC'de geçerli değil). Seçim dönemlerinde geçici satış yasağı uygulanıyor. **Öneri:** Alkol kampanyalarını raf içi fiyat etiketiyle yapın, "
             "dış reklamda içki görseli kullanmadan önce bir avukata danışın, 18 yaş altına satış ve gençlere yönelik iletişimden kaçının.")
    L.append("- **Kural:** Kampanya zirveden 1-2 hafta önce başlar; zirvede trafik ürünü hafif indirimli, kâr ürünü bundle ile satılır; düşük sezonda yerleşik sakinlere sadakat ve multibuy.")
    L.append("- **Sepet analizi yapılamadı [veri]:** Raporlar fiş bazında değil, aylık ürün toplamı. Hangi ürünlerin aynı fişte çıktığı bilinmiyor; "
             "aşağıdaki eşleştirmeler (rakı + hellim, bira + cips, viski + buz, cin + tonik) mantıksal önerilerdir.\n")
    L.append("## 2. Takvim ve bağlam [araştırma]\n")
    L.append("| Ay | Önemli günler | Hava / deniz (°C, yaklaşık) |")
    L.append("|---|---|---|")
    for a in range(1, 13):
        L.append(f"| {AYLAR_TAM[a-1]} | {'; '.join(TAKVIM[a])} | {IKLIM[a][0]} / {IKLIM[a][1]} |")
    L.append("\n[D] = arama ile doğrulandı. [B] = genel bilgi; KKTC Resmi Gazete'den teyit edilmeli (özellikle 20 Temmuz, 1 Ağustos, 15 Kasım KKTC bayramları ve "
             "Kurban Bayramı'nın KKTC'deki kesin başlangıç günü).\n")
    L.append("**Müşteri profili [araştırma]:** Long Beach/İskele'de yeni konut alıcılarının büyük bölümü yabancı; Türkiye vatandaşlarından sonra en büyük grup Ruslar, "
             "ardından İsrailli, Ukraynalı ve İranlı alıcılar. Bölgede tahminen ~50 bin kişi yaşıyor (turist hariç). Bu yüzden 8 Mart, 9 Mayıs, Ortodoks Paskalyası, "
             "7 Ocak ve Yılbaşı, Türk bayramları kadar önemli. Yazın İngiliz ve Türk turist, kışın yerleşik sakin ağırlıklı.\n")
    L.append("## 3. Veriden çıkarımlar [veri]\n")
    L.append("### 3.1 Sezon endeksi (1,00 = ortalama ay) — seçili alt gruplar\n")
    se = R["sezon_alt"].reset_index()
    sec = ["Rakı", "Viski", "Bira", "Likör", "Köpüklü / Şampanya", "Şarap – Kırmızı", "Su", "Dondurma", "Güneş Bakımı",
           "Plaj, Seyahat & Giyim", "Hellim", "Atıştırmalık – Cips", "Çikolata / Şekerleme", "Çay"]
    L.append("| Alt grup | " + " | ".join(["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl*"]) + " |")
    L.append("|---" * 10 + "|")
    for a in sec:
        r = se[se["alt_grup"] == a]
        if len(r):
            r = r.iloc[0]
            L.append(f"| {a} | " + " | ".join(f"{r[m]:.2f}" for m in R["AY_NO"]) + " |")
    L.append("\n*Eylül = 1-15 Eylül.\n")
    L.append("**Bayram ve etkinliklerle eşleşme:**")
    L.append(f"- **Mart'ta köpüklü şarap sıçramış** ({endeks(R,'Köpüklü / Şampanya',2):.2f} → {endeks(R,'Köpüklü / Şampanya',3):.2f}): 8 Mart Kadınlar Günü ile örtüşüyor. "
             f"Likör Mart'ta sıçramamış ({endeks(R,'Likör',3):.2f}).")
    L.append(f"- **Mart'ta neredeyse her grup dipte** (rakı {endeks(R,'Rakı',3):.2f}, viski {endeks(R,'Viski',3):.2f}, hellim {endeks(R,'Hellim',3):.2f}): "
             "Ramazan (~18 Şubat–19 Mart 2026) ve düşük sezonla örtüşüyor.")
    L.append(f"- **Nisan'da sıçrama** (rakı {endeks(R,'Rakı',4):.2f}, hellim {endeks(R,'Hellim',4):.2f}, cin {endeks(R,'Cin',4):.2f}): Ramazan Bayramı sonrası, "
             "Batı (5 Nisan) ve Ortodoks (12 Nisan) Paskalyası, İngiltere Paskalya tatili ve 23 Nisan.")
    L.append(f"- **Şubat'ta kırmızı şarap** {endeks(R,'Şarap – Kırmızı',2):.2f} (Ocak {endeks(R,'Şarap – Kırmızı',1):.2f}): Sevgililer Günü.")
    L.append(f"- **Yaz ürünleri kışın neredeyse sıfır:** dondurma Ocak {endeks(R,'Dondurma',1):.2f} / Ağustos {endeks(R,'Dondurma',8):.2f}; "
             f"güneş kremi Ocak {endeks(R,'Güneş Bakımı',1):.2f} / Ağustos {endeks(R,'Güneş Bakımı',8):.2f}. Bu ürünlerde kışın raf açmayın.")
    L.append(f"- **Kurban Bayramı (27-30 Mayıs):** Mayıs endeksleri belirgin bir sıçrama göstermiyor (rakı {endeks(R,'Rakı',5):.2f}); bayram etkisi sınırlı.\n")
    L.append("### 3.2 Trafik ürünleri (yüksek adet, ortalamanın altında marj) — kampanya yapılırsa müşteri çeker\n")
    L.append("| Ürün | Alt grup | Adet | Marj |"); L.append("|---|---|---|---|")
    for r in trafik.itertuples():
        L.append(f"| {r.urun_adi} | {r.alt_grup} | {r.adet:,.0f} | %{r.marj*100:.0f} |")
    L.append("\n### 3.3 Kâr ürünleri (yüksek marj, yüksek toplam kâr) — trafik ürünüyle birlikte satılmalı\n")
    L.append("| Ürün | Alt grup | Brüt kâr (TL) | Marj |"); L.append("|---|---|---|---|")
    for r in kar.itertuples():
        L.append(f"| {r.urun_adi} | {r.alt_grup} | {r.kar:,.0f} | %{r.marj*100:.0f} |")
    L.append("\n*(Tütün hariç; alış fiyatı 0 girilmiş ürünler ve %90 üstü marjlar dışarıda bırakıldı.)*\n")
    L.append("### 3.4 Birlikte satılabilecek ürünler (mantıksal — fiş verisi yok)\n")
    L.append(f"- Rakı + hellim / beyaz peynir / kavun: {en_iyi(M,'Rakı',2)} + {en_iyi(M,'Hellim',2)}")
    L.append(f"- Bira + cips / kuruyemiş: {en_iyi(M,'Bira',2)} + {en_iyi(M,'Atıştırmalık – Cips',2)}")
    L.append(f"- Viski + buz: {en_iyi(M,'Viski',2)} + {en_iyi(M,'Buz',1)}")
    L.append(f"- Cin + tonik + buz: {en_iyi(M,'Cin',2)} + {en_iyi(M,'Soda / Maden Suyu',2)}")
    L.append(f"- Köpüklü + çikolata kutusu: {en_iyi(M,'Köpüklü / Şampanya',2)} + {en_iyi(M,'Çikolata / Şekerleme',2)}")
    L.append(f"- Plaj paketi: su + güneş kremi + cips: {en_iyi(M,'Su',1)} + {en_iyi(M,'Güneş Bakımı',1)} + {en_iyi(M,'Atıştırmalık – Cips',1)}\n")
    L.append("## 4. Ay ay kampanya takvimi\n")
    for ay in AYLAR_TAM:
        s = df[df["Ay"] == ay]
        if not len(s):
            continue
        L.append(f"### {ay}" + (" — *veride yok, araştırmaya dayalı*" if ay in ("Ekim", "Kasım", "Aralık") else ""))
        for r in s.itertuples():
            L.append(f"- **{r.Hafta} · {r.Etkinlik}** — öncelik: {r.Öncelik}")
            L.append(f"  - **Ürün/grup:** {r._4}")
            L.append(f"  - **Kampanya tipi:** {r._5}")
            L.append(f"  - **Gerekçe:** {r.Gerekçe}")
            L.append(f"  - **Tahmini etki ve risk:** {r._7}")
        L.append("")
    L.append("## 5. Kampanya yapılmayacaklar\n")
    L.append("- **Tütün ürünleri** (Terea, sigara, puro, sarma tütün, IQOS cihazları): hiçbir indirim, bundle, hediye, teşhir kampanyası yok (KKTC 44/2008).")
    L.append("- **Zirvedeki kâr ürünleri:** Temmuz-Ağustos'ta viski, cin, likörde derin indirim yok; talep zaten yüksek.")
    L.append("- **Az satanlar** (00_ANA_RAPOR → OLU STOK): sadece 'Almayın' kararlı olanları baştan almayın; 'Premium / vitrin' ve 'Temel ürün' olanlar rafta 1-2 adet bulunsun.\n")
    L.append("## Kaynaklar\n")
    for t, u in KAYNAKLAR:
        L.append(f"- {t}: {u}")
    L.append("\nVeri kaynakları: `ham_veri/` (rakip satış raporları) → `cikti/00_ANA_RAPOR.xlsx` (SEZON ISI HARITASI, TOP 50 sayfaları).")
    (C.CIKTI / "10_KAMPANYA_STRATEJISI.md").write_text("\n".join(L), encoding="utf-8")


def xlsx_yaz(df):
    K = Kitap(C.CIKTI / "10_KAMPANYA_TAKVIMI.xlsx")
    ws = K.sayfa("KAMPANYA TAKVIMI", geri=("← 00_ANA_RAPOR", "external:00_ANA_RAPOR.xlsx#'ICINDEKILER'!A1"))
    ws.write(1, 1, "SAYMAR — Kampanya takvimi (Ocak–Aralık)", K.f["baslik"])
    ws.write(2, 1, "Ekim–Aralık satırları veride olmadığı için yalnızca araştırmaya dayanır ('Dayanak' kolonu). Tütün ürünleri kampanyalara dahil değildir (KKTC 44/2008). "
                   "Ayrıntı ve kaynaklar: 10_KAMPANYA_STRATEJISI.md", K.f["aciklama"])
    from rapor_excel import k
    kols = [k("Ay", "Ay", "metin", 9), k("Hafta", "Hafta", "metin", 14), k("Etkinlik", "Etkinlik", "metin_wrap", 34),
            k("Ürün/Grup", "Ürün/Grup", "metin_wrap", 42), k("Kampanya tipi", "Kampanya tipi", "metin_wrap", 36),
            k("Gerekçe", "Gerekçe", "metin_wrap", 60), k("Tahmini etki ve risk", "Tahmini etki ve risk", "metin_wrap", 40),
            k("Öncelik", "Öncelik", "metin", 9), k("Dayanak", "Dayanak", "metin", 14)]
    _, harf, a0, a1 = K.tablo(ws, 4, 1, df, kols, ad="Kampanya", ilk_son=False, dondur=True)
    for i in range(len(df)):
        ws.set_row(5 + i, 75)
    L = harf["Öncelik"]
    ws.conditional_format(f"{L}{a0}:{L}{a1}", {"type": "cell", "criteria": "==", "value": '"Yüksek"', "format": K.f["koyu_yesil"]})
    ws2 = K.sayfa("TAKVIM VE IKLIM", geri=("← Kampanya takvimi", "internal:'KAMPANYA TAKVIMI'!A1"))
    ws2.write(1, 1, "Önemli günler ve iklim (araştırma)", K.f["baslik"])
    t = pd.DataFrame([{"Ay": AYLAR_TAM[a - 1], "Önemli günler": "; ".join(TAKVIM[a]), "Hava max °C": IKLIM[a][0], "Deniz °C": IKLIM[a][1]}
                      for a in range(1, 13)])
    K.tablo(ws2, 3, 1, t, [k("Ay", "Ay", "metin", 10), k("Önemli günler", "Önemli günler", "metin_wrap", 110),
                           k("Hava max °C", "Hava max °C", "tam", 10), k("Deniz °C", "Deniz °C", "tam", 9)], ad="Takvim", ilk_son=False)
    for i in range(12):
        ws2.set_row(4 + i, 32)
    ws2.write(17, 1, "[D] doğrulandı, [B] genel bilgi — KKTC Resmi Gazete'den teyit edin. Sıcaklıklar yaklaşık (climate-data.org, seatemperatu.re).", K.f["aciklama"])
    K.kapat()


def main():
    R = yukle()
    df = satirlar(R)
    trafik, kar = trafik_kar(R)
    md_yaz(R, df, trafik, kar)
    xlsx_yaz(df)
    print(f"Kampanya: {len(df)} öneri -> 10_KAMPANYA_STRATEJISI.md, 10_KAMPANYA_TAKVIMI.xlsx")


if __name__ == "__main__":
    main()
