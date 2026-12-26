/* ================= ASİSTAN =================
   Kurallı, internetsiz çalışan soru-cevap. Her cevap uygulamadaki veriden hesaplanır;
   veride olmayan bir şey sorulursa "veride yok" der, tahmin uydurmaz. */

const AY_KOK = ["ocak", "subat", "mart", "nisan", "mayis", "haziran", "temmuz", "agustos", "eylul", "ekim", "kasim", "aralik"];
const AY_KISA_N = ["oca", "sub", "mar", "nis", "may", "haz", "tem", "agu", "eyl", "eki", "kas", "ara"];
const DURAK = new Set(("karli kazandiran kar kari karlilik marj mi mı miyiz misin midir alalim almali alayim alsak alinir alinmali deger az satanlar ne kadar kac tane adet adedi satildi satilmis satti sattik sattin satis satisi satislari satislar satmis satiyor satan satilan satildigi satilan " +
  "mi mu mı mü misin midir nedir nasil hangi hangisi en cok az fazla iyi kotu yakin yakindaki siradaki sonraki gelecek onumuzdeki ilk " +
  "kampanya kampanyasi kampanyalar kampanyalari indirim promosyon fiyat fiyati fiyatlari fiyatlar kaca kac para tl lira raf olmali olsun " +
  "siparis siparisi siparisler stok alalim almali almaliyiz alayim alim miktar miktari oneri onerisi onerin oner ver goster soyle anlat bana bize bu " +
  "ay ayi ayda aylik ayinda yil yilda yillik toplam ciro cirosu cirolar kar kari karlar orani marj marji ile ve veya da de ta te ki icin gore hakkinda bilgi " +
  "urun urunu urunler urunleri marka markasi markalar markalari grup grubu gruplar kategori kategorisi daha var lazim gerek rakip rakibin saymar bizim " +
  "olarak mevcut ise peki acaba lutfen merhaba selam tesekkurler sagol hangileri ilgili ne zaman zaman gun gunu gunler bayram bayrami tatil ozel " +
  "nerede nereden sayfa sayfasi git ac kapat yap yapalim yapmali yapmaliyiz olur ortalama gunluk kac tl liste listesi listele say sayisi cesit cesidi").split(" "));
const ALT_TAKMA = { viski: "Viski", whisky: "Viski", raki: "Rakı", bira: "Bira", beer: "Bira", votka: "Votka", vodka: "Votka", cin: "Cin", gin: "Cin",
  rom: "Rom", tekila: "Tekila / Mezcal", likor: "Likör", sampanya: "Köpüklü / Şampanya", kopuklu: "Köpüklü / Şampanya", prosecco: "Köpüklü / Şampanya",
  konyak: "Konyak / Brendi", zivania: "Zivania / Yerel", kokteyl: "Hazır Kokteyl / RTD / Cider", cider: "Hazır Kokteyl / RTD / Cider",
  terea: "Isıtılmış Tütün (Terea/Heets)", iqos: "Isıtılmış Tütün (Terea/Heets)", sigara: "Sigara", puro: "Puro / Sigarillo", cakmak: "Çakmak / Aksesuar",
  su: "Su", soda: "Soda / Maden Suyu", maden: "Soda / Maden Suyu", kola: "Gazlı İçecek", gazli: "Gazlı İçecek", enerji: "Enerji İçeceği",
  meyve: "Meyve / Sebze", buz: "Buz", hellim: "Hellim", peynir: "Peynir", cikolata: "Çikolata / Şekerleme", seker: "Çikolata / Şekerleme",
  cips: "Atıştırmalık – Cips", kuruyemis: "Atıştırmalık – Kuruyemiş", ekmek: "Ekmek / Unlu Mamul", dondurma: "Dondurma", kahve: "Kahve", cay: "Çay",
  biskuvi: "Bisküvi / Kraker", sut: "Süt", yogurt: "Yoğurt / Tatlı", ayran: "Ayran / Kefir", kefir: "Ayran / Kefir", yumurta: "Yumurta",
  sarkuteri: "Şarküteri", sucuk: "Şarküteri", et: "Et / Tavuk / Balık", tavuk: "Et / Tavuk / Balık", tereyagi: "Tereyağı / Margarin",
  makarna: "Makarna / Pirinç / Bakliyat / Un", pirinc: "Makarna / Pirinç / Bakliyat / Un", deterjan: "Çamaşır", camasir: "Çamaşır", bulasik: "Bulaşık",
  gunes: "Güneş Bakımı", sampuan: "Saç Bakımı", dus: "Duş & Sabun", sabun: "Duş & Sabun", krem: "Cilt & Yüz Bakımı", deodorant: "Deodorant & Parfüm", parfum: "Deodorant & Parfüm",
  plaj: "Plaj, Seyahat & Giyim", terlik: "Plaj, Seyahat & Giyim", magnet: "Hediyelik / Hatıra", hediyelik: "Hediyelik / Hatıra", pil: "Pil / Elektronik",
  kedi: "Kedi Maması", cat: "Kedi Maması", kopek: "Köpek Maması", dog: "Köpek Maması", kum: "Kedi Kumu & Aksesuar", mama: "Kedi Maması",
  prezervatif: "Cinsel Sağlık", kondom: "Cinsel Sağlık", sac: "Saç Bakımı", cilt: "Cilt & Yüz Bakımı", makyaj: "Makyaj & Tırnak", ped: "Kadın Hijyeni",
  bebek: "Bebek Bakımı", bez: "Bebek Bakımı", tiras: "Tıraş & Ağda", dis: "Ağız & Diş Bakımı", macun: "Ağız & Diş Bakımı", sarj: "Pil / Elektronik",
  sigara: "Sigara", puro: "Puro / Sigarillo", cakmak: "Çakmak / Aksesuar", soda: "Soda / Maden Suyu", kola: "Gazlı İçecek", enerji: "Enerji İçeceği",
  water: "Su", juice: "Meyve Suyu & Nektar", meyvesuyu: "Meyve Suyu & Nektar", baharat: "Konserve / Sos / Yağ / Baharat", yag: "Konserve / Sos / Yağ / Baharat",
  dondurulmus: "Dondurulmuş Gıda", recel: "Kahvaltılık (bal, reçel, zeytin, helva)", bal: "Kahvaltılık (bal, reçel, zeytin, helva)", zeytin: "Kahvaltılık (bal, reçel, zeytin, helva)" };
const ANA_TAKMA = { alkol: "ALKOL", icki: "ALKOL", tutun: "TÜTÜN VE AKSESUAR", gida: "GIDA", yiyecek: "GIDA", icecek: "ALKOLSÜZ İÇECEK", alkolsuz: "ALKOLSÜZ İÇECEK",
  temizlik: "TEMİZLİK VE EV", kisisel: "KİŞİSEL BAKIM", bakim: "KİŞİSEL BAKIM", tatil: "DİĞER / TATİL", evcil: "EVCİL HAYVAN", hayvan: "EVCİL HAYVAN", pet: "EVCİL HAYVAN" };
const SAYFA_TAKMA = [["fiyat", "fiyat", "Fiyat Önerileri"], ["siparis", "siparis", "Sipariş Planı"], ["kampanya", "takvim", "Kampanya Takvimi"], ["takvim", "takvim", "Kampanya Takvimi"],
  ["marka", "markalar", "Markalar"], ["almayin", "almayin", "Az Satanlar: Ne Yapmalı?"], ["az satan", "almayin", "Az Satanlar: Ne Yapmalı?"], ["olu stok", "almayin", "Az Satanlar: Ne Yapmalı?"], ["sepet", "sepet", "Sipariş Listesi"], ["liste", "sepet", "Sipariş Listesi"],
  ["en cok", "enler", "En Çok / En Az Satanlar"], ["urun", "urunler", "Ürün Ara ve Satışlar"], ["arama", "urunler", "Ürün Ara ve Satışlar"], ["excel", null, "Excel"], ["pdf", null, "PDF"], ["yardim", "yardim", "Nasıl Kullanılır?"]];
const MARKA_N = new Map(); V.markalar.forEach(m => { const n = norm(m); if (n.length >= 2 && !MARKA_N.has(n)) MARKA_N.set(n, m); });
const BAGLAM = { varlik: null };

function aylariBul(q) {
  const ay = new Set(); const kel = q.split(" ");
  kel.forEach(w => { AY_KOK.forEach((k, i) => { if (w.startsWith(k)) ay.add(i); }); const j = AY_KISA_N.indexOf(w); if (j >= 0 && w !== "mar" && w !== "may") ay.add(j); });
  const bugun = new Date();
  if (/\bbu ay\b/.test(q)) ay.add(bugun.getMonth());
  if (/\b(gelecek|sonraki|onumuzdeki|onumuzdeki) ay\b/.test(q)) ay.add((bugun.getMonth() + 1) % 12);
  if (/\bgecen ay\b/.test(q)) ay.add((bugun.getMonth() + 11) % 12);
  if (/\byaz\b|\byazin\b/.test(q)) [5, 6, 7, 8].forEach(m => ay.add(m));
  if (/\bkis\b|\bkisin\b/.test(q)) [0, 1, 2].forEach(m => ay.add(m));
  return [...ay].sort((a, b) => a - b);
}
function kalanMetin(q) { return q.split(" ").filter(w => w && !DURAK.has(w) && !AY_KOK.some(k => w.startsWith(k)) && !AY_KISA_N.includes(w) && !/^(yaz|yazin|kis|kisin)$/.test(w) && !/^\d{4}$/.test(w)).join(" "); }

function varlikCoz(metin) {
  const t = norm(metin).trim(); if (!t || !/[a-z]{2,}/.test(t)) return null;   // sadece sayı/tek harf: varlık değil
  const kel = t.split(" ");
  const harfli = kel.filter(w => /[a-z]/.test(w));
  const kok = w => ALT_TAKMA[w] ? w : (w.replace(/(deki|daki|teki|taki|nde|nda|de|da|te|ta|nin|nun|in|un|yi|yu|ya|ye|si|su|i|u)$/, "") || w);
  if (harfli.length === 1 && kel.every(w => /[a-z]/.test(w) || /^\d{1,2}$/.test(w)) && ALT_TAKMA[kok(harfli[0])]) return { tur: "alt", deger: ALT_TAKMA[kok(harfli[0])] };
  const anaAd = [...new Set(Object.values(ANA_TAKMA))].find(a => { const n = norm(a).replace(/[^a-z ]/g, " ").replace(/\s+/g, " ").trim(); return n === t || (harfli.length >= 2 && n.startsWith(t)); });
  if (anaAd) return { tur: "ana", deger: anaAd };
  if (harfli.length >= 2 && harfli.length <= 3 && kel.every(w => /[a-z]/.test(w) || /^\d{1,2}$/.test(w))) {   // "kedi maması", "kadın hijyeni" gibi grup adları
    const es = V.altlar.find(a => { const p = norm(a).split(" "); return harfli.every(w => p.some(x => x.startsWith(w.slice(0, Math.max(3, w.length - 3))))); });
    if (es && harfli.length >= 2) return { tur: "alt", deger: es };
  }
  if (kel.length <= 2) {
    const tek = kel.find(w => ALT_TAKMA[w]); const alt = tek && ALT_TAKMA[tek];
    if (alt && kel.length === 1) return { tur: "alt", deger: alt };
    if (/^sarap/.test(t)) return { tur: "altlar", deger: V.altlar.filter(a => a.startsWith("Şarap")), ad: "Şarap" };
    const an = kel.length === 1 && ANA_TAKMA[kel[0]]; if (an) return { tur: "ana", deger: an };
    const altTam = V.altlar.find(a => norm(a) === t); if (altTam) return { tur: "alt", deger: altTam };
  }
  if (MARKA_N.has(t) && !/\d/.test(t)) return { tur: "marka", deger: MARKA_N.get(t) };
  const sonuc = ara(t, U.filter(u => toplamA(u, "ciro") > 0)).liste;
  if (!sonuc.length) { const tek = kel.find(w => ALT_TAKMA[w]); if (tek) return { tur: "alt", deger: ALT_TAKMA[tek] }; return null; }
  // Sadece marka adı yazılmışsa (rakam yok, tüm sonuçlar aynı markadan) marka olarak cevapla
  const ilkMarka = sonuc[0].marka; const markaN = norm(ilkMarka);
  if (!/\d/.test(t) && (markaN === t || markaN.startsWith(t) || t.startsWith(markaN)) && kel.length <= 2 && sonuc.slice(0, 5).every(u => u.marka === ilkMarka) && sonuc.length > 1)
    return { tur: "marka", deger: ilkMarka, alternatif: sonuc.slice(0, 4) };
  const sirali = sonuc.slice(0, 30).sort((a, b) => aramaPuani(b, t.split(" ").map(x => [x])) - aramaPuani(a, t.split(" ").map(x => [x])) || toplamA(b, "ciro") - toplamA(a, "ciro"));
  return { tur: "urun", deger: sirali[0], alternatif: sirali.slice(1, 5) };
}
function varlikAdi(v) { return v.tur === "urun" ? baslikHarf(v.deger.ad) : v.tur === "altlar" ? v.ad : v.tur === "ana" ? v.deger.toLocaleLowerCase("tr-TR").replace(/(^|[\s\/])(\S)/g, (m, a, b) => a + b.toLocaleUpperCase("tr-TR")) : v.deger; }
function varlikUrunleri(v) {
  if (!v) return U;
  if (v.tur === "urun") return [v.deger]; if (v.tur === "marka") return U.filter(u => u.marka === v.deger);
  if (v.tur === "alt") return U.filter(u => u.alt === v.deger); if (v.tur === "altlar") return U.filter(u => v.deger.includes(u.alt)); return U.filter(u => u.ana === v.deger);
}
const ayListesiMetni = aylar => aylar.length === 0 || aylar.length >= 9 ? "Ocak – 15 Eylül 2026" : aylar.map(m => AYT[m] + (m === 8 ? " (1-15)" : "")).join(", ") + " 2026";
function topla(liste, aylar) { const r = { a: 0, c: 0, k: 0 }; liste.forEach(u => aylar.forEach(m => { r.a += u.adet[m]; r.c += u.ciro[m]; r.k += u.kar[m]; })); return r; }
const btn = (et, act) => `<button class="bot-btn" data-act="${esc(act)}">${esc(et)}</button>`;
const SATIS_AYLAR = [0, 1, 2, 3, 4, 5, 6, 7, 8];

/* ---------- Cevaplayıcılar ---------- */
function cSatis(v, aylar) {
  const veriAy = aylar.filter(m => m <= 8); const yok = aylar.filter(m => m > 8);
  if (aylar.length && !veriAy.length) return `${v ? "<b>" + esc(varlikAdi(v)) + "</b>: " : ""}<b>${esc(AYT.concat(["Ekim", "Kasım", "Aralık"])[yok[0]])}</b> ayı için satış verisi yok. Veri Ocak – 15 Eylül 2026 arasını kapsıyor. Bu ay için tahmin istiyorsanız <b>Sipariş Planı</b>'na bakın.<br>${btn("Sipariş planı", "git:siparis")}`;
  const A = veriAy.length ? veriAy : SATIS_AYLAR; const L = varlikUrunleri(v); const t = topla(L, A);
  const gun = A.reduce((s, m) => s + GUN[m], 0);
  const aylik = SATIS_AYLAR.map(m => L.reduce((s, u) => s + u.adet[m], 0) / GUN[m]); const zirve = aylik.indexOf(Math.max(...aylik));
  let h = `<b>${esc(varlikAdi(v))}</b>${v.tur === "urun" ? ` <span class="kucuk">(${esc(v.deger.alt)})</span>` : v.tur === "marka" ? ` <span class="kucuk">(${esc([...new Set(L.map(u => u.alt))].slice(0, 3).join(", "))})</span>` : ""} — <b>${esc(ayListesiMetni(A))}</b>:<ul>
    <li>Satılan: <b>${SAY(t.a)} adet</b> (günde ortalama ${SAY(t.a / gun)})</li><li>Ciro: <b>${TL(t.c)}</b></li><li>Brüt kâr: <b>${TL(t.k)}</b> (kâr oranı ${YUZ(t.c ? t.k / t.c : NaN)})</li>`;
  if (A.length > 1) h += `<li>En çok sattığı ay: <b>${AYT[zirve]}</b> (günde ${SAY(aylik[zirve])} adet)</li>`;
  if (v.tur === "urun") {
    const u = v.deger; const grup = U.filter(x => x.alt === u.alt).map(x => ({ x, c: A.reduce((s, m) => s + x.ciro[m], 0) })).sort((a, b) => b.c - a.c);
    h += `<li>${esc(u.alt)} grubunda ciroya göre <b>${grup.findIndex(g => g.x === u) + 1}.</b> sırada (${grup.length} ürün)</li>`;
    if (u.karar) h += `<li style="color:var(--kiremit)">Az satan ürün — karar: <b>${esc(u.karar)}</b>. ${esc(u.olu)}</li>`;
  } else {
    const ilk = [...L].map(u => ({ u, c: A.reduce((s, m) => s + u.ciro[m], 0) })).filter(x => x.c > 0).sort((a, b) => b.c - a.c).slice(0, 3);
    h += `<li>${v.tur === "marka" ? "Ürün sayısı" : "Satılan ürün çeşidi"}: <b>${L.filter(u => A.some(m => u.adet[m] > 0)).length}</b></li><li>En çok satanlar: ${ilk.map(x => `<button class="baglanti" data-urun="${esc(x.u.id)}">${esc(baslikHarf(x.u.ad))}</button> (${TL(x.c)})`).join(", ")}</li>`;
  }
  if (yok.length) h += `<li class="kucuk">${yok.map(m => AYT.concat(["Ekim", "Kasım", "Aralık"])[m]).join(", ")} için veri yok.</li>`;
  h += `</ul>`;
  if (v.tur === "urun") h += btn("Ürünü aç", "urun:" + v.deger.id) + btn("Fiyat önerisi", "sor:" + baslikHarf(v.deger.ad) + " fiyatı") + btn("Sipariş listesine ekle", "sepet:" + v.deger.id);
  else h += btn("Listede göster", "filtre:" + v.tur + ":" + (Array.isArray(v.deger) ? "" : v.deger));
  if (v.alternatif && v.alternatif.length && v.tur === "urun") h += `<div class="kucuk" style="margin-top:8px">Başka bir ürünü mü kastettiniz? ${v.alternatif.map(u => btn(baslikHarf(u.ad), "sor:" + baslikHarf(u.ad) + " ne kadar satıldı")).join("")}</div>`;
  return h;
}
function planIndexAy(m) { return m === 11 ? 0 : m + 1; }   // takvim ayı (0=Ocak) -> plan sütunu (0=Aralık 2026)
function enIyiUrun(v) { return varlikUrunleri(v).filter(u => V.fiyat[u.id]).sort((a, b) => toplamA(b, "ciro") - toplamA(a, "ciro"))[0]; }
function cFiyat(v, aylar) {
  if (v && v.tur !== "urun") { const u = enIyiUrun(v); if (u) { const digerleri = varlikUrunleri(v).filter(x => V.fiyat[x.id] && x !== u).sort((a, b) => toplamA(b, "ciro") - toplamA(a, "ciro")).slice(0, 4);
    return `${esc(varlikAdi(v))} içinde en çok satan ürün için cevaplıyorum.<br>` + cFiyat({ tur: "urun", deger: u }, aylar) + (digerleri.length ? `<div class="kucuk" style="margin-top:8px">Diğerleri: ${digerleri.map(x => btn(baslikHarf(x.ad), "sor:" + baslikHarf(x.ad) + " fiyatı")).join("")}</div>` : ""); } }
  if (!v || v.tur !== "urun") return v ? `Fiyat önerisi ürün bazında. <b>${esc(varlikAdi(v))}</b> içinden bir ürün yazın (ör. “${esc(baslikHarf((varlikUrunleri(v).sort((a, b) => toplamA(b, "ciro") - toplamA(a, "ciro"))[0] || {}).ad || "Chivas Regal 12"))} fiyatı”).<br>${btn("Fiyat Önerileri sayfası", "git:fiyat")}` : `Hangi ürünün fiyatını soruyorsunuz? Örnek: “Hellim fiyatı aralıkta ne olmalı?”`;
  const u = v.deger; const f = V.fiyat[u.id];
  const son = (() => { for (let m = 8; m >= 0; m--) if (u.adet[m] > 0) return { m, s: u.ciro[m] / u.adet[m], a: u.mal[m] > 0 ? u.mal[m] / u.adet[m] : null }; return null; })();
  if (!f) return `<b>${esc(baslikHarf(u.ad))}</b> için fiyat önerisi yok: ürün çok az sattığı için öneri listesine alınmadı.${son ? ` Rakibin son satış fiyatı (${AYT[son.m]}): <b>${TL2(son.s)}</b>.` : ""}<br>${btn("Ürünü aç", "urun:" + u.id)}`;
  const idx = aylar.length ? [...new Set(aylar.map(planIndexAy))] : [planAyIndex(new Date(new Date().getFullYear(), new Date().getMonth() + 1, 1)), planAyIndex(new Date(new Date().getFullYear(), new Date().getMonth() + 2, 1)), planAyIndex(new Date(new Date().getFullYear(), new Date().getMonth() + 3, 1))];
  let h = `<b>${esc(baslikHarf(u.ad))}</b> — önerilen raf fiyatı (KDV dahil):<ul>${[...new Set(idx)].map(i => `<li>${esc(V.plan[i])}: <b>${TL2(f.f[i])}</b> <span class="kucuk">(KDV hariç ${TL2(kdvHaric(f.f[i], u))}, KDV %${nf1.format(kdvOran(u))}; tahmini kâr ${YUZ(f.mj[i])}${(() => { const tm = TA[i].ay; return tm <= 8 && f.rk[tm] != null ? `, rakip 2026 aynı ay ${TL2(f.rk[tm])}` : ""; })()})</span></li>`).join("")}</ul>
    Rakibin son fiyatı <b>${TL2(f.son_s)}</b>, son alış fiyatı ${TL2(f.son_a)}. Ürün tipi: <b>${ROL_AD[f.rol]}</b>. ${esc(rolAciklama(f.rol))}<br>`;
  return h + btn("Fiyat Önerileri sayfası", "fiyat:" + u.id) + btn("Sipariş listesine ekle", "sepet:" + u.id);
}
function cSiparis(v, aylar) {
  if (v && v.tur === "marka") { const u = varlikUrunleri(v).sort((a, b) => toplamA(b, "ciro") - toplamA(a, "ciro"))[0]; if (u) return `${esc(varlikAdi(v))} markasında en çok satan ürün için cevaplıyorum.<br>` + cSiparis({ tur: "urun", deger: u }, aylar); }
  if (!v || v.tur !== "urun") {
    const L = V.siparis.filter(p => !v || varlikUrunleri(v).some(u => u.id === p.id)); const i = aylar.length ? planIndexAy(aylar[0]) : planAyIndex(new Date(new Date().getFullYear(), new Date().getMonth() + 1, 1));
    const art = L.filter(p => p.act[i].startsWith("ARTIR")).slice(0, 8), az = L.filter(p => p.act[i].startsWith("AZALT")).slice(0, 8);
    const buyuk = [...L].sort((a, b) => b.q[i] - a.q[i]).slice(0, 6);
    return `<b>${esc(V.plan[i])}</b> için sipariş önerisi${v ? ` (${esc(varlikAdi(v))})` : ""}:<br>${art.length ? `<b>Artırılacaklar:</b> ${art.map(p => `<button class="baglanti" data-urun="${esc(p.id)}">${esc(baslikHarf(UID.get(p.id).ad))}</button> (${p.act[i].replace("ARTIR ", "+")})`).join(", ")}<br>` : ""}${az.length ? `<b>Azaltılacaklar:</b> ${az.map(p => `<button class="baglanti" data-urun="${esc(p.id)}">${esc(baslikHarf(UID.get(p.id).ad))}</button> (${p.act[i].replace("AZALT ", "−")})`).join(", ")}<br>` : ""}${!art.length && !az.length ? "Bu ay için büyük bir artış ya da azalış önerilmiyor; geçen ayla aynı miktarda devam edin.<br>" : ""}<b>Bu ay en çok sipariş edilecekler:</b> ${buyuk.map(p => `<button class="baglanti" data-urun="${esc(p.id)}">${esc(baslikHarf(UID.get(p.id).ad))}</button> (${nf0.format(p.q[i])} adet)`).join(", ")}<br>${btn("Sipariş planını aç", "git:siparis")}`;
  }
  const u = v.deger; const p = V.siparis.find(x => x.id === u.id);
  if (p) { const idx = aylar.length ? aylar.map(planIndexAy) : [0, 1, 2, 3].map(k => (planAyIndex(new Date(new Date().getFullYear(), new Date().getMonth() + 1, 1)) + k) % 12);
    return `<b>${esc(baslikHarf(u.ad))}</b> sipariş planı:<ul>${[...new Set(idx)].map(i => `<li>${esc(V.plan[i])}: <b>${nf0.format(p.q[i])} adet</b> <span class="kucuk">${esc(p.act[i] === "Aynı" ? "(aynı)" : "(" + p.act[i].toLowerCase() + ")")}${p.src[i] === "tahmin" ? " · tahmin" : ""}</span></li>`).join("")}</ul>${esc(p.txt)}<br>${btn("Sipariş listesine ekle", "sepet:" + u.id)}${btn("Sipariş planını aç", "git:siparis")}`; }
  const g = (m0, m1) => { let a = 0, d = 0; for (let m = m0; m <= m1; m++) { a += u.adet[m]; d += GUN[m]; } return a / d; };
  const kis = g(0, 2), yaz = g(5, 8); const oner = x => Math.ceil((x * 30 + x * 7 * 1.5) * 0.65);
  return `<b>${esc(baslikHarf(u.ad))}</b> 100 ürünlük sipariş planında yok; rakibin satışından hesap:<ul><li>Kış (Ocak–Mart) günlük ${SAY(kis)} adet → aylık sipariş önerisi <b>${nf0.format(oner(kis))} adet</b></li><li>Yaz (Haziran–Eylül) günlük ${SAY(yaz)} adet → aylık sipariş önerisi <b>${nf0.format(oner(yaz))} adet</b></li></ul><span class="kucuk">Hesap: günlük × 30 gün + 7 günlük emniyet stoku × 1,5, rakibin %65'i (yeni mağaza).</span>${u.olu ? `<br><b style="color:var(--kiremit)">Dikkat:</b> az satan ürün (${esc(u.olu)}).` : ""}<br>${btn("Sipariş listesine ekle", "sepet:" + u.id)}`;
}
function cKampanya(q, v, aylar) {
  const bugun = new Date(); bugun.setHours(0, 0, 0, 0);
  const kart = k => `<div class="bot-kart"><b>${esc(k.ad)}</b><br><span class="kucuk">${tarihAraligi(k)} · öncelik ${esc(k.onc)}</span><br>${esc(k.tip)}<br><span class="kucuk">Ürünler: ${esc(k.urun)}</span><br>${btn("Ayrıntı", "kampanya:" + V.kampanya.indexOf(k))}</div>`;
  if (v && v.tur !== "ana") {
    const anahtar = (v.tur === "urun" ? [norm(v.deger.marka), norm(v.deger.alt).split(" ")[0]] : v.tur === "marka" ? [norm(v.deger)] : [norm(varlikAdi(v)).split(" ")[0]]).filter(Boolean);
    const L = V.kampanya.filter(k => anahtar.some(a => norm(k.urun + " " + k.ad + " " + k.tip).includes(a)));
    if (v.tur === "urun" && v.deger.ana === "TÜTÜN VE AKSESUAR" || v.tur === "alt" && /Tütün|Sigara|Puro|Terea/.test(v.deger)) return `Tütün ürünlerinde kampanya, indirim ve hediye <b>yapılamaz</b> (KKTC 44/2008 sayılı yasa). Fiyatı rakiple aynı tutun.`;
    if (L.length) return `<b>${esc(varlikAdi(v))}</b> ile ilgili kampanyalar:${L.map(kart).join("")}`;
  }
  if (aylar.length) {
    const L = V.kampanya.filter(k => aylar.some(m => { const yil = m === 11 ? 2026 : 2027; const a0 = new Date(yil, m, 1), a1 = new Date(yil, m + 1, 0); return tarih(k.bas) <= a1 && tarih(k.bit) >= a0; }));
    return L.length ? `${aylar.map(m => AYT.concat(["Ekim", "Kasım", "Aralık"])[m]).join(", ")} kampanyaları:${L.map(kart).join("")}` : `Bu ay için kampanya önerisi yok.<br>${btn("Takvimi aç", "git:takvim")}`;
  }
  const sirada = V.kampanya.filter(k => tarih(k.bit) >= bugun).sort((a, b) => tarih(a.bas) - tarih(b.bas));
  if (!sirada.length) return "Takvimdeki tüm kampanyaların tarihi geçmiş.";
  const devam = sirada.filter(k => tarih(k.bas) <= bugun);
  const ilk = sirada[0]; const gunKaldi = Math.round((tarih(ilk.bas) - bugun) / 864e5);
  return `${devam.length ? "Şu an devam eden: " : `En yakın kampanya <b>${gunKaldi} gün</b> sonra başlıyor:`}${(devam.length ? devam : [ilk]).map(kart).join("")}${sirada[devam.length ? devam.length : 1] ? `Sonraki: <b>${esc(sirada[devam.length ? devam.length : 1].ad)}</b> (${tarihAraligi(sirada[devam.length ? devam.length : 1])})<br>` : ""}${btn("Kampanya takvimi", "git:takvim")}`;
}
function cOzelGun() {
  const bugun = new Date(); bugun.setHours(0, 0, 0, 0); const L = V.gunler.filter(g => tarih(g.t) >= bugun).slice(0, 6);
  return `Yaklaşan özel günler:<ul>${L.map(g => `<li><b>${tarih(g.t).toLocaleDateString("tr-TR", { day: "numeric", month: "long", year: "numeric" })}</b> — ${esc(g.ad)}</li>`).join("")}</ul><span class="kucuk">2027 dini bayram ve Paskalya tarihleri yaklaşıktır.</span><br>${btn("Kampanya takvimi", "git:takvim")}`;
}
function cEnler(q, v, aylar, enAz) {
  const A = aylar.filter(m => m <= 8).length ? aylar.filter(m => m <= 8) : SATIS_AYLAR;
  const olcu = /\bkar orani\b|\bmarj/.test(q) ? "oran" : /\bkar\b|\bkari\b|karli/.test(q) ? "k" : /\badet\b|\btane\b|\bkac\b/.test(q) ? "a" : "c";
  const n = Math.min(20, +((q.match(/\b(\d{1,2})\b/) || [])[1]) || 5);
  const markaBazli = /\bmarka/.test(q) && (!v || v.tur !== "marka");
  const kapsam = v && v.tur === "urun" ? { tur: "marka", deger: v.deger.marka } : v; if (kapsam !== v) v = kapsam;
  let L = varlikUrunleri(kapsam);
  let satir;
  if (markaBazli) { const mm = new Map(); L.forEach(u => { const x = mm.get(u.marka) || { ad: u.marka, a: 0, c: 0, k: 0 }; A.forEach(m => { x.a += u.adet[m]; x.c += u.ciro[m]; x.k += u.kar[m]; }); mm.set(u.marka, x); });
    satir = [...mm.values()].filter(x => x.c > 0); }
  else satir = L.map(u => { const x = { u, ad: baslikHarf(u.ad), a: 0, c: 0, k: 0 }; A.forEach(m => { x.a += u.adet[m]; x.c += u.ciro[m]; x.k += u.kar[m]; }); return x; }).filter(x => x.c > 0 && (!enAz || x.u.abc !== "A"));
  satir.forEach(x => x.oran = x.c ? x.k / x.c : 0);
  if (olcu === "oran") satir = satir.filter(x => x.c >= 20000);
  satir.sort((a, b) => enAz ? a[olcu] - b[olcu] : b[olcu] - a[olcu]);
  const fmt = x => olcu === "a" ? SAY(x.a) + " adet" : olcu === "k" ? TL(x.k) : olcu === "oran" ? YUZ(x.oran) : TL(x.c);
  const olcuAd = { a: "adet", k: "brüt kâr", oran: "kâr oranı", c: "ciro" }[olcu];
  return `${enAz ? "En az" : "En çok"} satan ${n} ${markaBazli ? "marka" : "ürün"} — ${olcuAd}, ${esc(ayListesiMetni(A))}${v && v.tur !== "urun" ? ", " + esc(varlikAdi(v)) : ""}:<ol>${satir.slice(0, n).map(x => `<li>${x.u ? `<button class="baglanti" data-urun="${esc(x.u.id)}">${esc(x.ad)}</button>` : esc(x.ad)} — <b>${fmt(x)}</b></li>`).join("")}</ol>${olcu === "oran" ? '<span class="kucuk">Kâr oranında cirosu 20.000 TL altındaki ürünler sayılmadı.</span><br>' : ""}${enAz ? '<span class="kucuk">“Çok önemli” (A) sınıfı ürünler bu listeye alınmadı.</span><br>' : ""}${btn("En Çok / En Az sayfası", "git:enler")}`;
}
function cKarsilastir(parca, aylar) {
  const vs = parca.map(p => varlikCoz(kalanMetin(norm(p)))).filter(Boolean); if (vs.length < 2) return null;
  const A = aylar.filter(m => m <= 8).length ? aylar.filter(m => m <= 8) : SATIS_AYLAR;
  const t = vs.map(v => ({ v, ...topla(varlikUrunleri(v), A) }));
  const kazan = (k) => t[0][k] >= t[1][k] ? 0 : 1;
  return `<b>Karşılaştırma</b> — ${esc(ayListesiMetni(A))}<div class="tablo-kutu" style="margin:8px 0"><table><thead><tr><th></th>${t.map(x => `<th>${esc(varlikAdi(x.v))}</th>`).join("")}</tr></thead><tbody>
    <tr><td>Adet</td>${t.map((x, i) => `<td class="sayi">${i === kazan("a") ? "<b>" : ""}${SAY(x.a)}${i === kazan("a") ? "</b>" : ""}</td>`).join("")}</tr>
    <tr><td>Ciro</td>${t.map((x, i) => `<td class="sayi">${i === kazan("c") ? "<b>" : ""}${TL(x.c)}${i === kazan("c") ? "</b>" : ""}</td>`).join("")}</tr>
    <tr><td>Kâr</td>${t.map((x, i) => `<td class="sayi">${i === kazan("k") ? "<b>" : ""}${TL(x.k)}${i === kazan("k") ? "</b>" : ""}</td>`).join("")}</tr>
    <tr><td>Kâr oranı</td>${t.map(x => `<td class="sayi">${YUZ(x.c ? x.k / x.c : NaN)}</td>`).join("")}</tr></tbody></table></div>
    Ciroda <b>${esc(varlikAdi(t[kazan("c")].v))}</b> önde (${TL(Math.abs(t[0].c - t[1].c))} fark).`;
}
function cGenel(aylar) {
  const A = aylar.filter(m => m <= 8).length ? aylar.filter(m => m <= 8) : SATIS_AYLAR; const t = topla(U, A);
  const ay = SATIS_AYLAR.map(m => U.reduce((s, u) => s + u.ciro[m], 0) / GUN[m]); const z = ay.indexOf(Math.max(...ay)), d = ay.indexOf(Math.min(...ay));
  return `Rakip mağaza — <b>${esc(ayListesiMetni(A))}</b>:<ul><li>Ciro: <b>${TL(t.c)}</b></li><li>Brüt kâr: <b>${TL(t.k)}</b> (kâr oranı ${YUZ(t.k / t.c)})</li><li>Satılan adet: <b>${SAY(t.a)}</b></li><li>En yoğun ay: <b>${AYT[z]}</b> (günde ${TL(ay[z])}); en sakin ay: <b>${AYT[d]}</b> (günde ${TL(ay[d])})</li></ul>${btn("Ana sayfa", "git:anasayfa")}`;
}
function cAlmayin(v) {
  const ey = k => V.kararEylem[V.kararlar.indexOf(k)] || "";
  if (v && v.tur === "urun") { const u = v.deger;
    if (u.karar) return `<b>${esc(baslikHarf(u.ad))}</b> az satan ürünlerden. Karar: <b>${esc(u.karar)}</b> — ${esc(ey(u.karar))}<br><span style="font-size:12px">${esc(u.olu)}</span><br>${btn("Ürünü aç", "urun:" + u.id)}`;
    return `<b>${esc(baslikHarf(u.ad))}</b> az satan ürünlerden <b>değil</b>; 9 ayda ${SAY(toplamA(u, "adet"))} adet sattı. Normal alın.<br>${btn("Ürünü aç", "urun:" + u.id)}`; }
  const L = varlikUrunleri(v).filter(u => u.karar); const say = {};
  if (v && L.length && L.length <= 6) return `${esc(varlikAdi(v))} içinde az satan ürünler ve kararları:<ul>${L.map(u => `<li><b>${esc(baslikHarf(u.ad))}</b>: <b>${esc(u.karar)}</b> — ${esc(ey(u.karar))} <span style="font-size:12px">(${esc(u.olu)})</span></li>`).join("")}</ul>` +
    (varlikUrunleri(v).length > L.length ? `Diğer ${nf0.format(varlikUrunleri(v).length - L.length)} ürün normal satıyor.<br>` : "") + btn("Az Satanlar sayfasını aç", "git:almayin"); L.forEach(u => say[u.karar] = (say[u.karar] || 0) + 1);
  const al = L.filter(u => u.karar === "Almayın");
  return `${v ? esc(varlikAdi(v)) + " içinde " : ""}az satan <b>${nf0.format(L.length)}</b> ürün var:<ul>${V.kararlar.filter(k => say[k]).map(k => `<li><b>${esc(k)}</b>: ${nf0.format(say[k])} ürün — ${esc(ey(k))}</li>`).join("")}</ul>` +
    (al.length ? `Almayın örnekleri: ${al.slice(0, 5).map(u => esc(baslikHarf(u.ad))).join(", ")}.<br>` : "") + btn("Az Satanlar sayfasını aç", "git:almayin");
}
function cSayfa(q) {
  for (const [k, sayfa, ad] of SAYFA_TAKMA) if (q.includes(k)) {
    if (!sayfa) return `Her sayfanın sağ üstünde <b>Excel indir</b> ve <b>PDF indir</b> düğmeleri var. O sayfadaki tablo (seçtiğiniz filtrelerle) indirilir. Sipariş listesi için önce ürünleri <b>Sipariş Listesi</b>'ne ekleyin.<br>${btn("Sipariş Listesi", "git:sepet")}`;
    return `<b>${esc(ad)}</b> sayfasını açabilirim.<br>${btn(ad + " sayfasına git", "git:" + sayfa)}`; }
  return null;
}
function cYardim() {
  return `Size şu konularda yardımcı olabilirim:<ul><li>Satışlar: “Chivas 12 ne kadar satıldı?”, “Ağustosta bira cirosu”</li><li>En çoklar: “En çok satan 10 viski”, “En kârlı 5 ürün”</li><li>Fiyat: “Hellim aralıkta kaça satılmalı?”</li><li>Sipariş: “Ocakta neyin siparişini artıralım?”, “Corona kaç tane alalım?”</li><li>Kampanya: “En yakın kampanya ne?”, “Mart kampanyaları”</li><li>Karşılaştırma: “Efes mi Carlsberg mi daha çok satıyor?”</li><li>Liste: “Almayın listesinde ne var?”</li></ul>`;
}

/* ---------- Ana yönlendirici ---------- */
function asistanCevap(soruHam) {
  const q = " " + norm(soruHam) + " "; const qq = q.trim();
  if (!qq) return cYardim();
  if (/^(merhaba|selam|iyi gunler|gunaydin)\b/.test(qq) && qq.split(" ").length <= 3) return "Merhaba! Rakip marketin satışları, fiyat önerileri, sipariş planı ve kampanyalar hakkında sorabilirsiniz.<br>" + cYardim();
  if (/\b(tesekkur|sagol|eyvallah)/.test(qq)) return "Rica ederim. Başka bir sorunuz olursa buradayım.";
  if (/\b(ne yapabilirsin|yardim|neler sorabilirim|nasil kullan)/.test(qq)) return cYardim();
  const aylar = aylariBul(qq);
  // Karşılaştırma
  const kp = qq.split(/\s(?:mi|mı|mu|mü|ile|veya|vs|yoksa|karsi)\s/).filter(s => kalanMetin(s).trim());
  if (kp.length === 2 && /\b(mi|mı|mu|mü|ile|veya|vs|yoksa|karsilastir|karsi)\b/.test(qq) && !/\bkampanya/.test(qq)) { const c = cKarsilastir(kp, aylar); if (c) return c; }
  const kalan = kalanMetin(qq);
  let v = kalan ? varlikCoz(kalan) : null;
  const takip = !v && BAGLAM.varlik && (/\b(peki|onun|bunun|onu|bunu|ayni|o urun)\b/.test(qq) || (qq.split(" ").length <= 2 && /\b(fiyat|fiyati|siparis|kampanya|kar|kari)\b/.test(qq)));
  if (takip) v = BAGLAM.varlik;
  if (v) BAGLAM.varlik = v;
  const yon = /\b(nerede|nereden|hangi sayfa|sayfasi|sayfasina|ac|git|goster)\b/.test(qq) && !v;
  if (yon) { const s = cSayfa(qq); if (s) return s; }
  if (/\b(bayram|tatil|ozel gun|paskalya|noel|yilbasi|ramazan)/.test(qq) && !/\bkampanya/.test(qq)) return cOzelGun();
  if (/\b(kampanya|indirim|promosyon)/.test(qq)) return cKampanya(qq, v, aylar);
  if (/\bkdv\b/.test(qq) && (!v || /oran/.test(qq))) return `Önerilen fiyatlar <b>KDV dahildir</b>. Fiyat Önerileri sayfasında her ürünün <b>KDV hariç</b> fiyatı da yazar. ${kdvDurumMetni()} Oranları Fiyat Önerileri sayfasındaki <b>⚙ KDV oranlarını ayarla</b> düğmesinden değiştirebilirsiniz.<br>${btn("Fiyat Önerileri", "git:fiyat")}`;
  if (/\b(fiyat|kaca|kac para|kac tl|kac lira|ne kadara|raf fiyat|kdv)/.test(qq)) return cFiyat(v, aylar);
  const almaSorusu = /\b(alalim mi|almali mi|almali miyiz|alayim mi|alsak mi|alinir mi|alinmali mi|almaya deger|az sat)/.test(qq);
  if (almaSorusu && v && (v.tur !== "urun" || v.deger.karar)) { const L = v.tur === "urun" ? [v.deger] : varlikUrunleri(v); if (v.tur === "urun" || L.some(u => u.karar)) return cAlmayin(v); }
  if (/\b(siparis|alalim|almali|stok|kac tane al|ne kadar al|artir|azalt)/.test(qq)) return cSiparis(v, aylar);
  if (/\b(almayin|olu stok|almamali|alinmamali|az satan|alalim mi|almali miyiz|alayim mi|almali mi)/.test(qq)) return cAlmayin(v);
  if (/\ben (az|kotu|dusuk)\b/.test(qq)) return cEnler(qq, v, aylar, true);
  if (/\ben (cok|fazla|iyi|populer|yuksek|karli|kazandiran)\b|\blider\b|\bilk \d+\b/.test(qq)) return cEnler(qq + (/karli|kazandiran/.test(qq) ? " kar" : ""), v, aylar, false);
  if (/\bhangi ay/.test(qq) && v) return cSatis(v, []);
  if (v) return cSatis(v, aylar);
  if (/\b(toplam|magaza|genel|ciro|kar|satis|ne kadar)\b/.test(qq)) return cGenel(aylar);
  const s = cSayfa(qq); if (s) return s;
  return `Bu soruyu anlayamadım. Ürün, marka ya da grup adını ve ne öğrenmek istediğinizi yazın. Örneğin: “Jameson ne kadar satıldı?”, “Bira fiyatı”, “En yakın kampanya”.<br>${cYardim()}`;
}

/* ---------- Arayüz ---------- */
const ORNEK = {
  anasayfa: ["Chivas 12 ne kadar satıldı?", "En yakın kampanya ne?", "Ağustosta en çok satan 5 ürün", "Toplam ciro ne kadar?"],
  urunler: ["Hellim ne kadar satıldı?", "En çok satan 10 viski", "Efes mi Carlsberg mi daha çok satıyor?"],
  markalar: ["En çok satan 10 marka", "Jack Daniel's ne kadar sattı?", "Viskide en çok satan marka"],
  enler: ["En kârlı 10 ürün", "En az satan 5 cips", "Temmuzda en çok satan 5 ürün"],
  takvim: ["En yakın kampanya ne?", "Mart kampanyaları", "Yaklaşan bayramlar", "Rakı kampanyası var mı?"],
  fiyat: ["Hellim aralıkta kaça satılmalı?", "Chivas 12 fiyatı", "Cemer su 1.5 fiyatı"],
  siparis: ["Ocakta neyin siparişini artıralım?", "Corona kaç tane alalım?", "Haziranda neyi artıralım?"],
  almayin: ["Az satanlarda ne var?", "Clase Azul alalım mı?", "Viskide az satanlar", "Köpek maması alalım mı?"],
  sepet: ["Corona kaç tane alalım?", "Ocakta neyin siparişini artıralım?"],
  yardim: ["Neler sorabilirim?", "Excel nasıl indirilir?"],
};
function asistanKur() {
  const d = document.createElement("div"); d.id = "asistan";
  d.innerHTML = `<button id="botAc" class="bot-ac" aria-label="Asistanı aç"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a8 8 0 0 1-11.8 7L4 20l1.1-4.6A8 8 0 1 1 21 12z"/><path d="M8.5 11h.01M12 11h.01M15.5 11h.01"/></svg><span>Asistan</span></button>
    <section id="botPanel" class="bot-panel" hidden aria-label="SAYMAR Asistan"><header><div><b>SAYMAR Asistan</b><small>Cevaplar uygulamadaki veriden hesaplanır</small></div><button id="botKapat" aria-label="Kapat">×</button></header>
    <div id="botMesaj" class="bot-mesaj" aria-live="polite"></div><div id="botOrnek" class="bot-ornek"></div>
    <form id="botForm"><input id="botGir" autocomplete="off" placeholder="Sorunuzu yazın… (ör. chivas 12 ne kadar satıldı)" aria-label="Soru"><button type="submit" aria-label="Gönder">➤</button></form></section>`;
  document.body.appendChild(d);
  const panel = document.getElementById("botPanel"), msj = document.getElementById("botMesaj"), gir = document.getElementById("botGir");
  const ekle = (html, kim) => { const b = document.createElement("div"); b.className = "bot-balon " + kim; b.innerHTML = html; msj.appendChild(b); msj.scrollTop = kim === "bot" ? Math.max(0, b.offsetTop - 60) : msj.scrollHeight; };
  const ornekCiz = () => { document.getElementById("botOrnek").innerHTML = (ORNEK[D.sayfa] || ORNEK.anasayfa).map(o => `<button class="cip" data-sor="${esc(o)}">${esc(o)}</button>`).join(""); };
  const sor = s => { if (!s.trim()) return; ekle(esc(s), "ben"); let c; try { c = asistanCevap(s); } catch (e) { c = "Bu soruyu cevaplarken bir sorun oluştu. Farklı kelimelerle tekrar deneyin."; } setTimeout(() => ekle(c, "bot"), 120); };
  window.asistanSor = s => { panel.hidden = false; document.getElementById("botAc").hidden = true; ornekCiz(); sor(s); };
  document.getElementById("botAc").onclick = () => { panel.hidden = false; document.getElementById("botAc").hidden = true; ornekCiz(); if (!msj.children.length) ekle(`Merhaba! Ben SAYMAR Asistan. Ürün satışları, fiyat önerileri, sipariş planı ve kampanyalar hakkında sorun; cevabı verilerden hesaplarım.<br><span class="kucuk">Aşağıdaki örneklerden birine dokunabilirsiniz.</span>`, "bot"); setTimeout(() => gir.focus(), 50); };
  document.getElementById("botKapat").onclick = () => { panel.hidden = true; document.getElementById("botAc").hidden = false; };
  document.getElementById("botForm").onsubmit = e => { e.preventDefault(); const s = gir.value; gir.value = ""; sor(s); };
  d.addEventListener("click", e => {
    const o = e.target.closest("[data-sor]"); if (o) { sor(o.dataset.sor); return; }
    const b = e.target.closest("[data-act]"); if (!b) return; const [tur, ...r] = b.dataset.act.split(":"); const deger = r.join(":");
    if (tur === "git") { git(deger); ornekCiz(); }
    else if (tur === "urun") urunAc(deger);
    else if (tur === "sepet") sepeteEkle(deger);
    else if (tur === "kampanya") kampanyaAc(+deger);
    else if (tur === "sor") sor(deger);
    else if (tur === "fiyat") { D.sorgu = baslikHarf(UID.get(deger).ad); git("fiyat"); }
    else if (tur === "filtre") { const [ft, fv] = [r[0], r.slice(1).join(":")]; D.ana = D.alt = D.marka = ""; D.sorgu = ""; if (ft === "alt") { D.alt = fv; D.ana = (U.find(u => u.alt === fv) || {}).ana || ""; } else if (ft === "marka") D.marka = fv; else if (ft === "ana") D.ana = fv; git("urunler"); }
  });
}
