/* ================= EK: Excel / PDF, sepet, rehber, asistan =================
   Bu blok uygulama_sablon.html içindeki basla(V) fonksiyonunun içine eklenir;
   U, V, D, AY, AYT, GUN, ara(), norm(), TL() gibi tanımları kullanır. */

/* ---------- Ortak: dosya kaydet ---------- */
let INDIRME = null;            // claude.ai sayfasında "downloads" yeteneği
if (MOD === "artifact" && window.claude && window.claude.use) {
  window.claude.use("downloads").then(d => { INDIRME = d; }).catch(() => {});
}
async function dosyaKaydet(ad, blob) {
  if (MOD === "artifact") {
    if (!INDIRME) { bildir("Bu görünümde dosya indirilemiyor. Sayfayı tarayıcıda açın ya da bilgisayardaki dosyayı kullanın."); return false; }
    try { await INDIRME.save({ filename: ad, data: blob }); bildir(`${ad} hazır.`); return true; }
    catch (e) {
      const k = e && e.code;
      if (k === "declined") bildir("İndirme iptal edildi.");
      else if (k === "rate_limited") bildir("Az önce bir indirme açıldı. Birkaç saniye sonra tekrar deneyin.");
      else if (k === "host_unavailable") bildir("Bu uygulama dosya kaydedemiyor. Sayfayı tarayıcıda ya da bilgisayarda açın.");
      else bildir("Dosya indirilemedi. Bilgisayardaki dosyayı kullanın.");
      return false;
    }
  }
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = ad;
  document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 800);
  bildir(`${ad} indirildi.`); return true;
}
const bugunMetni = () => new Date().toLocaleDateString("tr-TR", { day: "numeric", month: "long", year: "numeric" });
const dosyaAdi = (b, uz) => "SAYMAR_" + norm(b).replace(/\s+/g, "_").slice(0, 40) + "_" + new Date().toISOString().slice(0, 10) + "." + uz;
function filtreMetni() {
  const p = [`Dönem: ${ayMetni()}`];
  if (D.ana) p.push(`Bölüm: ${D.ana}`); if (D.alt) p.push(`Grup: ${D.alt}`); if (D.marka) p.push(`Marka: ${D.marka}`);
  if (D.sorgu) p.push(`Arama: "${D.sorgu}"`); return p.join(" · ");
}

/* ---------- Sayfaya göre dışa aktarılacak veri ---------- */
// tablo: {ad, kolonlar:[{b, t}], satirlar:[[...]]}; t: metin | tl | tl2 | adet | yuzde | sayi
const K_ = (b, t = "metin") => ({ b, t });
const toplamA = (u, k) => u[k].reduce((a, b) => a + b, 0);
function disaVeri() {
  const s = D.sayfa;
  if (s === "anasayfa") {
    const L = filtreli(); const top = { c: 0, k: 0, a: 0 }; L.forEach(u => { top.c += u._ciro; top.k += u._kar; top.a += u._adet; });
    const aylik = AY.map((_, m) => L.reduce((x, u) => x + u.ciro[m], 0));
    const bol = {}; L.forEach(u => { const k = D.ana ? u.alt : u.ana; bol[k] = (bol[k] || 0) + u._ciro; });
    return { baslik: "Genel Özet", aciklama: "Rakip marketin satış özeti", grafik: true, tablolar: [
      { ad: "Özet", kolonlar: [K_("Gösterge"), K_("Değer", "sayi")], satirlar: [["Toplam ciro (TL)", Math.round(top.c)], ["Brüt kâr (TL)", Math.round(top.k)], ["Kâr oranı (%)", top.c ? Math.round(top.k / top.c * 1000) / 10 : 0], ["Satılan adet", Math.round(top.a)]] },
      { ad: "Aylık ciro", kolonlar: [K_("Ay"), K_("Ciro", "tl"), K_("Gün"), K_("Günlük ortalama", "tl")], satirlar: AY.map((a, m) => [AYT[m] + (m === 8 ? " (1-15)" : ""), aylik[m], GUN[m], aylik[m] / GUN[m]]) },
      { ad: D.ana ? "Gruplar" : "Bölümler", kolonlar: [K_(D.ana ? "Grup" : "Bölüm"), K_("Ciro", "tl"), K_("Pay", "yuzde")], satirlar: Object.entries(bol).sort((a, b) => b[1] - a[1]).map(([k, v]) => [k, v, top.c ? v / top.c : 0]) },
      { ad: "En çok satan 20", kolonlar: [K_("Sıra"), K_("Ürün"), K_("Grup"), K_("Adet", "adet"), K_("Ciro", "tl"), K_("Kâr", "tl")], satirlar: [...L].sort((a, b) => b._ciro - a._ciro).slice(0, 20).map((u, i) => [i + 1, u.ad, u.alt, u._adet, u._ciro, u._kar]) },
    ] };
  }
  if (s === "urunler") {
    const L = aramaSonucu().liste;
    return { baslik: "Ürünler ve Satışlar", aciklama: `${L.length} ürün`, tablolar: [{ ad: "Ürünler", kolonlar: [K_("Ürün"), K_("Marka"), K_("Bölüm"), K_("Grup"), K_("Hacim"), K_("Adet", "adet"), K_("Ciro", "tl"), K_("Kâr", "tl"), K_("Kâr oranı", "yuzde"), K_("Önem")],
      satirlar: L.map(u => [u.ad, u.marka, u.ana, u.alt, u.hacim, u._adet, u._ciro, u._kar, isNaN(u._oran) ? "" : u._oran, ABC_AD[u.abc] || u.abc]) },
      { ad: "Aylar (adet)", kolonlar: [K_("Ürün"), ...AY.map(a => K_(a, "adet"))], satirlar: L.map(u => [u.ad, ...u.adet]) },
      { ad: "Aylar (ciro)", kolonlar: [K_("Ürün"), ...AY.map(a => K_(a, "tl"))], satirlar: L.map(u => [u.ad, ...u.ciro]) }], pdfIlk: 1 };
  }
  if (s === "markalar") {
    const mm = new Map(); filtreli().forEach(u => { const m = mm.get(u.marka) || { ad: u.marka, a: 0, c: 0, k: 0, n: 0 }; m.a += u._adet; m.c += u._ciro; m.k += u._kar; if (u._adet > 0) m.n++; mm.set(u.marka, m); });
    const L = [...mm.values()].filter(m => m.c > 0).sort((a, b) => b.c - a.c); const top = L.reduce((a, b) => a + b.c, 0);
    const t = [{ ad: "Markalar", kolonlar: [K_("Sıra"), K_("Marka"), K_("Ürün sayısı"), K_("Adet", "adet"), K_("Ciro", "tl"), K_("Pay", "yuzde"), K_("Kâr", "tl"), K_("Kâr oranı", "yuzde")], satirlar: L.map((m, i) => [i + 1, m.ad, m.n, m.a, m.c, m.c / top, m.k, m.c ? m.k / m.c : ""]) }];
    if (D.marka) t.push({ ad: D.marka + " ürünleri", kolonlar: [K_("Ürün"), K_("Grup"), K_("Adet", "adet"), K_("Ciro", "tl"), K_("Kâr", "tl")], satirlar: filtreli().filter(u => u.marka === D.marka && u._adet > 0).sort((a, b) => b._ciro - a._ciro).map(u => [u.ad, u.alt, u._adet, u._ciro, u._kar]) });
    return { baslik: "Markalar", aciklama: `${L.length} marka`, grafik: true, tablolar: t };
  }
  if (s === "enler") {
    const L = filtreli().filter(u => u._adet > 0); const k = D.olcu; const ad = { _ciro: "Ciro", _adet: "Adet", _kar: "Kâr" }[k]; const tt = k === "_adet" ? "adet" : "tl";
    const sr = [...L].sort((a, b) => b[k] - a[k]);
    const az = [...L].filter(u => u.abc !== "A" && u._ciro > 0).sort((a, b) => a[k] - b[k]).slice(0, 50);
    const grp = new Map(); L.forEach(u => grp.set(u.alt, (grp.get(u.alt) || 0) + Math.max(u[k], 0)));
    return { baslik: "En Çok ve En Az Satanlar", aciklama: `Ölçü: ${ad}`, grafik: true, tablolar: [
      { ad: "En çok satan 50", kolonlar: [K_("Sıra"), K_("Ürün"), K_("Grup"), K_(ad, tt)], satirlar: sr.slice(0, 50).map((u, i) => [i + 1, u.ad, u.alt, u[k]]) },
      { ad: "En az satan 50", kolonlar: [K_("Sıra"), K_("Ürün"), K_("Grup"), K_(ad, tt)], satirlar: az.map((u, i) => [i + 1, u.ad, u.alt, u[k]]) },
      { ad: "Gruplar", kolonlar: [K_("Grup"), K_(ad, tt)], satirlar: [...grp.entries()].sort((a, b) => b[1] - a[1]) }] };
  }
  if (s === "takvim") {
    return { baslik: "Kampanya Takvimi", aciklama: "Aralık 2026 – Kasım 2027. Tütün ürünlerinde kampanya yapılmaz (KKTC 44/2008).", tablolar: [
      { ad: "Kampanyalar", kolonlar: [K_("Başlangıç"), K_("Bitiş"), K_("Kampanya"), K_("Ürünler"), K_("Ne yapılacak"), K_("Neden"), K_("Dikkat"), K_("Öncelik"), K_("Dayanak")],
        satirlar: V.kampanya.map(k => [tarih(k.bas).toLocaleDateString("tr-TR"), tarih(k.bit).toLocaleDateString("tr-TR"), k.ad, k.urun, k.tip, k.neden, k.risk, k.onc, k.day === "araştırma" ? "Araştırma" : "Veri"]) },
      { ad: "Özel günler", kolonlar: [K_("Tarih"), K_("Gün")], satirlar: V.gunler.map(g => [tarih(g.t).toLocaleDateString("tr-TR"), g.ad]) }] };
  }
  if (s === "fiyat") {
    let L = filtreli().filter(u => V.fiyat[u.id]); if (D.sorgu) L = ara(D.sorgu, L).liste; else L.sort((a, b) => toplamA(b, "ciro") - toplamA(a, "ciro"));
    return { baslik: "Fiyat Önerileri", aciklama: "Önerilen raf fiyatları (KDV dahil, TL); ikinci sayfada KDV hariç. KDV oranları: " + (Object.keys(KDV_AYAR).length ? "kullanıcının girdiği + varsayılan" : "varsayılan, doğrulanmadı (temel gıda %5, diğer %16)") + ". Tütün: rakibin güncel fiyatı.", tablolar: [
      { ad: "Fiyat önerileri", kolonlar: [K_("Ürün"), K_("Marka"), K_("Grup"), K_("Rol"), K_("Rakip son fiyat", "tl2"), K_("Son alış", "tl2"), ...V.plan.map(p => K_(p, "tl2"))],
        satirlar: L.map(u => { const f = V.fiyat[u.id]; return [u.ad, u.marka, u.alt, ROL_AD[f.rol], f.son_s, f.son_a, ...f.f]; }) },
      { ad: "KDV hariç fiyatlar", kolonlar: [K_("Ürün"), K_("Grup"), K_("KDV %"), ...V.plan.map(p => K_(p, "tl2"))],
        satirlar: L.map(u => [u.ad, u.alt, kdvOran(u), ...V.fiyat[u.id].f.map(x => kdvHaric(x, u))]) },
      { ad: "Tahmini kâr oranı", kolonlar: [K_("Ürün"), ...V.plan.map(p => K_(p, "yuzde"))], satirlar: L.map(u => [u.ad, ...V.fiyat[u.id].mj.map(x => x == null ? "" : x)]) }], pdfIlk: 2, pdfYatay: true };
  }
  if (s === "siparis") {
    const plan = siparisFiltreli();
    return { baslik: "Sipariş Planı", aciklama: "100 ürün için ay ay önerilen sipariş adedi (ilk aylar rakibin %65'i, sonra %80'i, sonra tamamı).", tablolar: [
      { ad: "Sipariş planı (adet)", kolonlar: [K_("Ürün"), K_("Grup"), ...V.plan.map(p => K_(p, "adet"))], satirlar: plan.map(p => { const u = UID.get(p.id); return [u.ad, u.alt, ...p.q]; }) },
      { ad: "Ne yapmalı", kolonlar: [K_("Ürün"), ...V.plan.map(p => K_(p)), K_("Öneri")], satirlar: plan.map(p => [UID.get(p.id).ad, ...p.act, p.txt]) }], pdfYatay: true };
  }
  if (s === "almayin") {
    let L = filtreli().filter(u => u.karar && (!D.karar || u.karar === D.karar)); if (D.sorgu) L = ara(D.sorgu, L).liste;
    L = L.slice().sort((a, b) => V.kararlar.indexOf(a.karar) - V.kararlar.indexOf(b.karar));
    const ey = k => V.kararEylem[V.kararlar.indexOf(k)] || "";
    return { baslik: "Az Satanlar - Ne Yapmalı", aciklama: "Rakipte az satan ürünler ve her biri için karar", tablolar: [{ ad: "Az Satanlar", kolonlar: [K_("Ürün"), K_("Karar"), K_("Ne yapmalı"), K_("Grup"), K_("Tür"), K_("Toplam adet", "adet"), K_("Ciro", "tl"), K_("Kâr", "tl"), K_("Neden")], satirlar: L.map(u => [u.ad, u.karar, ey(u.karar), u.alt, u.tur, toplamA(u, "adet"), toplamA(u, "ciro"), toplamA(u, "kar"), u.olu]) }] };
  }
  if (s === "sepet") {
    const S = sepetListe();
    return { baslik: "Sipariş Listesi", aciklama: `${S.length} ürün · hazırlanma: ${bugunMetni()}`, tablolar: [{ ad: "Sipariş listesi", kolonlar: [K_("Sıra"), K_("Ürün"), K_("Marka"), K_("Grup"), K_("Sipariş adedi", "adet"), K_("Birim alış", "tl2"), K_("Tutar", "tl"), K_("Önerilen raf fiyatı", "tl2"), K_("Not")],
      satirlar: [...S.map((x, i) => [i + 1, x.u.ad, x.u.marka, x.u.alt, x.adet, x.alis, x.adet * (x.alis || 0), x.raf, x.not || ""]), ["", "TOPLAM", "", "", S.reduce((a, x) => a + x.adet, 0), "", S.reduce((a, x) => a + x.adet * (x.alis || 0), 0), "", ""]] }] };
  }
  return null;
}

/* ---------- Excel (.xlsx) ---------- */
const XFMT = { tl: '#,##0 "TL"', tl2: '#,##0.00 "TL"', adet: '#,##0.##', yuzde: '0.0%', sayi: '#,##0.##' };
async function excelIndir() {
  const v = disaVeri(); if (!v) { bildir("Bu sayfada indirilecek tablo yok."); return; }
  if (!window.XLSX) { bildir("Excel aracı yüklenemedi. İnternet bağlantınızı kontrol edip sayfayı yenileyin."); return; }
  const wb = XLSX.utils.book_new();
  const bilgi = [["SAYMAR — " + v.baslik], [v.aciklama || ""], [filtreMetni()], ["Hazırlanma tarihi: " + bugunMetni()], ["Veri: rakip market satışları, Ocak – 15 Eylül 2026. Tutarlar TL, KDV dahil."]];
  const ws0 = XLSX.utils.aoa_to_sheet(bilgi); ws0["!cols"] = [{ wch: 110 }]; XLSX.utils.book_append_sheet(wb, ws0, "Bilgi");
  const kullanilan = new Set(["Bilgi"]);
  for (const t of v.tablolar) {
    const aoa = [t.kolonlar.map(k => k.b), ...t.satirlar.map(r => r.map(x => (x === null || x === undefined || (typeof x === "number" && !isFinite(x))) ? "" : x))];
    const ws = XLSX.utils.aoa_to_sheet(aoa);
    const enGenis = t.kolonlar.map((k, j) => Math.min(60, Math.max(String(k.b).length + 2, ...aoa.slice(1, 300).map(r => String(r[j] ?? "").length + 1))));
    ws["!cols"] = enGenis.map(w => ({ wch: Math.max(8, w) }));
    t.kolonlar.forEach((k, j) => { const f = XFMT[k.t]; if (!f) return; for (let i = 1; i < aoa.length; i++) { const ref = XLSX.utils.encode_cell({ r: i, c: j }); if (ws[ref] && ws[ref].t === "n") ws[ref].z = f; } });
    ws["!autofilter"] = { ref: XLSX.utils.encode_range({ s: { r: 0, c: 0 }, e: { r: Math.max(aoa.length - 1, 1), c: t.kolonlar.length - 1 } }) };
    ws["!freeze"] = { xSplit: 0, ySplit: 1 };
    let ad = t.ad.replace(/[\\\/\?\*\[\]:]/g, "-").slice(0, 31); let n = 2; while (kullanilan.has(ad)) ad = (t.ad.slice(0, 28) + " " + n++);
    kullanilan.add(ad); XLSX.utils.book_append_sheet(wb, ws, ad);
  }
  const buf = XLSX.write(wb, { bookType: "xlsx", type: "array", compression: true });
  await dosyaKaydet(dosyaAdi(v.baslik, "xlsx"), new Blob([buf], { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" }));
}

/* ---------- PDF ---------- */
let FONT_HAZIR = null;
function ab2b64(buf) { let s = ""; const b = new Uint8Array(buf); for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000)); return btoa(s); }
async function pdfFontlari() {
  if (FONT_HAZIR) return FONT_HAZIR;
  FONT_HAZIR = (async () => {
    if (typeof FONT_R !== "undefined" && FONT_R) return { r: FONT_R, b: FONT_B };
    const [r, b] = await Promise.all(["inter-regular.ttf", "inter-bold.ttf"].map(f => fetch(f).then(x => { if (!x.ok) throw 0; return x.arrayBuffer(); })));
    return { r: ab2b64(r), b: ab2b64(b) };
  })(); return FONT_HAZIR;
}
function pdfDeger(x, t) {
  if (x === "" || x === null || x === undefined) return "";
  if (typeof x !== "number") return String(x);
  if (t === "tl") return nf0.format(Math.round(x)) + " TL"; if (t === "tl2") return nf2.format(x) + " TL";
  if (t === "yuzde") return "%" + nf1.format(x * 100); if (t === "adet") return Math.abs(x) < 10 && x % 1 ? nf1.format(x) : nf0.format(Math.round(x));
  return Math.abs(x) % 1 ? nf2.format(x) : nf0.format(x);
}
function svgPng(svg, genislik) {
  return new Promise(res => {
    try {
      const vb = svg.viewBox.baseVal; const w = vb && vb.width ? vb.width : svg.clientWidth || 600; const h = vb && vb.height ? vb.height : svg.clientHeight || 300;
      const k = svg.cloneNode(true); k.setAttribute("xmlns", "http://www.w3.org/2000/svg"); k.setAttribute("width", w); k.setAttribute("height", h);
      k.setAttribute("font-family", "Helvetica, Arial, sans-serif"); k.querySelectorAll("[data-ip]").forEach(e => e.removeAttribute("data-ip"));
      const url = URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(k)], { type: "image/svg+xml" }));
      const img = new Image(); img.onload = () => { const c = document.createElement("canvas"); const o = 2; c.width = w * o; c.height = h * o; const g = c.getContext("2d"); g.fillStyle = "#fffdf8"; g.fillRect(0, 0, c.width, c.height); g.drawImage(img, 0, 0, c.width, c.height); URL.revokeObjectURL(url); res({ data: c.toDataURL("image/jpeg", 0.92), w, h }); };
      img.onerror = () => { URL.revokeObjectURL(url); res(null); }; img.src = url;
    } catch (e) { res(null); }
  });
}
async function pdfIndir() {
  const v = disaVeri(); if (!v) { bildir("Bu sayfada indirilecek tablo yok."); return; }
  if (!window.jspdf || !window.jspdf.jsPDF) { bildir("PDF aracı yüklenemedi. İnternet bağlantınızı kontrol edip sayfayı yenileyin."); return; }
  bildir("PDF hazırlanıyor…");
  let font = null; try { font = await pdfFontlari(); } catch (e) { font = null; }
  const yatay = v.pdfYatay || v.tablolar.some(t => t.kolonlar.length > 7);
  const doc = new window.jspdf.jsPDF({ orientation: yatay ? "landscape" : "portrait", unit: "pt", format: "a4" });
  const F = font ? "Inter" : "helvetica";
  if (font) { doc.addFileToVFS("Inter-R.ttf", font.r); doc.addFont("Inter-R.ttf", "Inter", "normal"); doc.addFileToVFS("Inter-B.ttf", font.b); doc.addFont("Inter-B.ttf", "Inter", "bold"); }
  const W = doc.internal.pageSize.getWidth(), H = doc.internal.pageSize.getHeight(), M = 36;
  const metin = s => font ? s : String(s).replace(/[ıİşŞğĞ]/g, c => ({ ı: "i", İ: "I", ş: "s", Ş: "S", ğ: "g", Ğ: "G" }[c]));
  doc.setFillColor(20, 67, 47); doc.rect(0, 0, W, 64, "F");
  doc.setTextColor(251, 248, 241); doc.setFont(F, "bold"); doc.setFontSize(19); doc.text(metin("SAYMAR — " + v.baslik), M, 34);
  doc.setFont(F, "normal"); doc.setFontSize(9.5); doc.text(metin("Hazırlanma: " + bugunMetni() + "  ·  Rakip satışları, Ocak – 15 Eylül 2026  ·  TL, KDV dahil"), M, 52);
  doc.setTextColor(29, 42, 35); let y = 84;
  doc.setFontSize(10.5); doc.text(doc.splitTextToSize(metin((v.aciklama ? v.aciklama + "  ·  " : "") + filtreMetni()), W - 2 * M), M, y); y += 22;
  if (v.grafik) {
    const svgler = [...document.querySelectorAll("#icerik .grafik svg")].slice(0, 2);
    for (const svg of svgler) {
      const p = await svgPng(svg); if (!p) continue;
      const gw = Math.min(W - 2 * M, p.w > p.h * 1.5 ? W - 2 * M : 260); const gh = gw * p.h / p.w;
      if (y + gh > H - 50) { doc.addPage(); y = M; }
      doc.addImage(p.data, "JPEG", M, y, gw, gh);
      const lej = svg.closest(".pasta-izgara") ? [...svg.closest(".pasta-izgara").querySelectorAll(".lejant li")].map(li => [...li.querySelectorAll("span")].map(x => x.textContent.trim()).join(" — ")) : [];
      if (lej.length) { doc.setFontSize(9.5); let yy = y + 10; lej.forEach(l => { doc.text(metin("• " + l), M + gw + 18, yy); yy += 14; }); }
      y += gh + 18;
    }
  }
  const SINIR = 1500;
  const tablolar = v.pdfIlk ? v.tablolar.slice(0, v.pdfIlk) : v.tablolar;
  for (const t of tablolar) {
    if (y > H - 90) { doc.addPage(); y = M; }
    doc.setFont(F, "bold"); doc.setFontSize(12.5); doc.setTextColor(20, 67, 47); doc.text(metin(t.ad), M, y); y += 8;
    const govde = t.satirlar.slice(0, SINIR).map(r => r.map((x, j) => metin(pdfDeger(x, t.kolonlar[j] && t.kolonlar[j].t))));
    doc.autoTable({ startY: y, head: [t.kolonlar.map(k => metin(k.b))], body: govde, margin: { left: M, right: M },
      styles: { font: F, fontSize: t.kolonlar.length > 12 ? 6.5 : 8.5, cellPadding: 3.5, textColor: [29, 42, 35], lineColor: [228, 221, 204], lineWidth: 0.4, overflow: "linebreak" },
      headStyles: { fillColor: [27, 90, 64], textColor: [255, 255, 255], fontStyle: "bold" }, alternateRowStyles: { fillColor: [251, 248, 241] },
      columnStyles: Object.fromEntries(t.kolonlar.map((k, j) => [j, { halign: k.t === "metin" ? "left" : "right" }])) });
    y = doc.lastAutoTable.finalY + 22;
    if (t.satirlar.length > SINIR) { doc.setFont(F, "normal"); doc.setFontSize(9); doc.setTextColor(91, 106, 97); doc.text(metin(`Not: Bu tabloda ${t.satirlar.length} satır var; PDF'te ilk ${SINIR} satır gösterildi. Tamamı için Excel'i indirin.`), M, y); y += 18; }
  }
  if (v.pdfIlk && v.tablolar.length > v.pdfIlk) { doc.setFont(F, "normal"); doc.setFontSize(9); doc.setTextColor(91, 106, 97); doc.text(metin("Ay ay ayrıntılar Excel dosyasında."), M, Math.min(y, H - 40)); }
  const n = doc.getNumberOfPages();
  for (let i = 1; i <= n; i++) { doc.setPage(i); doc.setFont(F, "normal"); doc.setFontSize(8.5); doc.setTextColor(138, 149, 142); doc.text(metin(`SAYMAR Satış Paneli · sayfa ${i} / ${n}`), W - M, H - 18, { align: "right" }); }
  await dosyaKaydet(dosyaAdi(v.baslik, "pdf"), doc.output("blob"));
}
function indirDugmeleri() {
  return `<span class="satir" style="gap:8px"><button class="dugme ikincil" data-indir="xlsx">${ikon("indir")} Excel indir</button><button class="dugme ikincil" data-indir="pdf">${ikon("pdf")} PDF indir</button></span>`;
}
document.addEventListener("click", e => { const b = e.target.closest("[data-indir]"); if (!b) return; if (b.dataset.indir === "xlsx") excelIndir(); else pdfIndir(); });

/* ---------- Sipariş sepeti ---------- */
const SEPET = new Map();   // id -> {adet, not}
try { const s = JSON.parse(localStorage.getItem("saymar_sepet") || "[]"); s.forEach(([id, v]) => { if (UID.has(id)) SEPET.set(id, v); }); } catch (e) {}
function sepetKaydet() { try { localStorage.setItem("saymar_sepet", JSON.stringify([...SEPET.entries()])); } catch (e) {} menuCiz(); }
function planAyIndex(tarihObj) { // tarih -> plan ayı (0 = Aralık 2026 … 11 = Kasım 2027)
  const d = tarihObj || new Date(); const k = (d.getFullYear() - 2026) * 12 + d.getMonth() - 11; return Math.max(0, Math.min(11, k)); }
function onerilenAdet(u) {
  const p = V.siparis.find(x => x.id === u.id); const i = planAyIndex(new Date(new Date().getFullYear(), new Date().getMonth() + 1, 1));
  if (p) return p.q[i];
  const gk = (u.adet[0] + u.adet[1] + u.adet[2]) / (GUN[0] + GUN[1] + GUN[2]);          // kış (Ocak–Mart) günlük ortalama
  return Math.max(1, Math.ceil((gk * 30 + gk * 7 * 1.5) * 0.65));
}
function sepeteEkle(id) { const u = UID.get(id); if (!u) return; if (!SEPET.has(id)) SEPET.set(id, { adet: onerilenAdet(u), not: "" }); sepetKaydet(); bildir(`${baslikHarf(u.ad)} sipariş listesine eklendi.`); }
function sepetListe() { return [...SEPET.entries()].map(([id, v]) => { const u = UID.get(id); const f = V.fiyat[id]; const n = u.adet.reduce((a, b) => a + b, 0);
  const sonAlis = f && f.son_a ? f.son_a : (() => { for (let m = 8; m >= 0; m--) if (u.adet[m] > 0 && u.mal[m] > 0) return u.mal[m] / u.adet[m]; return null; })();
  return { u, adet: v.adet, not: v.not, alis: sonAlis, raf: f ? f.f[planAyIndex()] : null, oneri: onerilenAdet(u), toplamAdet: n }; }); }
document.addEventListener("click", e => { const b = e.target.closest("[data-sepet]"); if (!b) return; e.stopPropagation(); sepeteEkle(b.dataset.sepet); });
function sSepet() {
  const S = sepetListe(); const top = S.reduce((a, x) => a + x.adet * (x.alis || 0), 0);
  I().innerHTML = `<div class="baslik"><div><h1>Sipariş Listesi</h1><p class="alt-yazi">Satın almak istediğiniz ürünleri buraya toplayın, adetleri düzenleyin, Excel ya da PDF olarak indirip tedarikçiye gönderin.</p></div>${S.length ? indirDugmeleri() : ""}</div>
   ${rehber("sepet")}
   ${S.length ? `<div class="izgara g4" style="margin-bottom:18px">${kpi("Ürün", nf0.format(S.length), "listede")}${kpi("Toplam adet", nf0.format(S.reduce((a, x) => a + x.adet, 0)), "")}${kpi("Tahmini tutar", TL(top), "rakibin son alış fiyatıyla")}${kpi("Hazırlanma", bugunMetni(), "")}</div>
   <div class="tablo-kutu"><table><thead><tr><th>Ürün</th><th>Grup</th><th class="sayi">Önerilen</th><th class="sayi">Sipariş adedi</th><th class="sayi">Birim alış</th><th class="sayi">Tutar</th><th class="sayi">Raf fiyatı</th><th>Not</th><th></th></tr></thead><tbody>
   ${S.map(x => `<tr><td><button class="baglanti" data-urun="${esc(x.u.id)}">${esc(baslikHarf(x.u.ad))}</button></td><td class="kucuk">${esc(x.u.alt)}</td><td class="sayi kucuk">${nf0.format(x.oneri)}</td>
     <td class="sayi"><input class="adet-gir" type="number" min="0" step="1" value="${x.adet}" data-sadet="${esc(x.u.id)}" aria-label="Sipariş adedi"></td><td class="sayi">${TL2(x.alis)}</td><td class="sayi"><b>${TL(x.adet * (x.alis || 0))}</b></td><td class="sayi kucuk">${TL2(x.raf)}</td>
     <td><input class="not-gir" value="${esc(x.not || "")}" data-snot="${esc(x.u.id)}" placeholder="Not" aria-label="Not"></td><td><button class="dugme ikincil kucuk-d" data-sil="${esc(x.u.id)}">Çıkar</button></td></tr>`).join("")}
   </tbody></table></div><div class="satir" style="margin-top:14px;justify-content:space-between"><span class="kucuk">"Önerilen" adet: sipariş planından gelecek ay, plan dışındaki ürünlerde kış ortalaması × 30 gün + emniyet stoku, rakibin %65'i.</span><button class="dugme ikincil" id="sepetBosalt">Listeyi boşalt</button></div>`
   : `<div class="kart bos-durum"><p style="font-size:18px;margin:0 0 8px"><b>Liste boş.</b></p><p>Bir ürünü açıp <b>“Sipariş listesine ekle”</b>ye basın ya da Fiyat Önerileri / Sipariş Planı sayfalarındaki <b>+</b> düğmesini kullanın.</p><div class="hizli" style="max-width:560px;margin:14px auto 0"><button onclick="git('siparis')">${ikon("siparis")} Sipariş planına git</button><button onclick="git('urunler')">${ikon("urunler")} Ürün ara</button></div></div>`}`;
  document.querySelectorAll("[data-sadet]").forEach(i => i.onchange = () => { const v = SEPET.get(i.dataset.sadet); v.adet = Math.max(0, Math.round(+i.value || 0)); sepetKaydet(); sSepet(); });
  document.querySelectorAll("[data-snot]").forEach(i => i.onchange = () => { const v = SEPET.get(i.dataset.snot); v.not = i.value; sepetKaydet(); });
  document.querySelectorAll("[data-sil]").forEach(b => b.onclick = () => { SEPET.delete(b.dataset.sil); sepetKaydet(); sSepet(); });
  const bo = document.getElementById("sepetBosalt"); if (bo) { let onay = false; bo.onclick = () => { if (!onay) { onay = true; bo.textContent = "Emin misiniz? Tekrar basın"; setTimeout(() => { onay = false; bo.textContent = "Listeyi boşalt"; }, 3000); return; } SEPET.clear(); sepetKaydet(); sSepet(); }; }
}
document.addEventListener("click", e => { const b = e.target.closest("[data-urun]"); if (b) { e.preventDefault(); urunAc(b.dataset.urun); } });

/* ---------- Sayfa rehberleri (yönlendirme) ---------- */
const REHBER = {
  anasayfa: ["Yukarıdan ay seçin: rakamlar ve grafikler o aya göre değişir.", "Bir ürüne tıklayınca ay ay ayrıntısı açılır.", "Sorunuz mu var? Sağ alttaki <b>Asistan</b>'a yazın: “Chivas 12 ne kadar satıldı?”"],
  urunler: ["Arama kutusuna ürünün bir kısmını yazın (ör. <b>hellim</b>, <b>viski 70</b>). Yanlış yazarsanız doğrusunu önerir.", "Başlıklara basarak sıralayın (ciro, adet, kâr).", "Ürüne tıklayın → <b>Sipariş listesine ekle</b>."],
  markalar: ["Bir markaya tıklayın: ay ay satışı ve ürünleri açılır.", "Grup seçerek sadece o gruptaki markaları görün (ör. Grup: Viski)."],
  enler: ["Üstten ölçüyü seçin: <b>Ciro</b>, <b>Adet</b> ya da <b>Kâr</b>.", "En az satanlar listesi: bunları az alın ya da hiç almayın."],
  takvim: ["Ay düğmeleriyle ilerleyin; kampanyaya tıklayınca ne yapılacağı açılır.", "<b>Tüm yıl</b> düğmesi bütün kampanyaları tek çizelgede gösterir.", "Tütünde kampanya yapılmaz (yasa)."],
  fiyat: ["Üstten ayı seçin; tabloda o ay için önerilen raf fiyatı görünür.", "<b>Müşteri çeken</b> ürünler rakipten biraz ucuz, <b>Kârlı/turist</b> ürünler yazın biraz pahalı önerildi.", "<b>+</b> düğmesi ürünü sipariş listesine ekler."],
  siparis: ["Kutudaki sayı o ay verilecek sipariş adedidir. Yeşil ▲ artırın, kırmızı ▼ azaltın.", "Artışa bir ay önce, ayın ikinci yarısında başlayın.", "<b>+</b> ile ürünü sipariş listesine ekleyin; listeyi Excel/PDF indirip tedarikçiye gönderin."],
  almayin: ["Az satan ürünleri 7 karara ayırdık: Premium/vitrin (pahalı ama kâr bırakıyor, rafta 1 tane), Rakip bırakmış, Yeni ürün, Sezonluk, Temel ürün (markette olmalı), Fiyat verisi eksik ve Almayın.", "Sadece kırmızı \"Almayın\" kartındakileri ilk alımda almayın. Diğerlerinin her birinin yapılacak işi kartta yazıyor."],
  sepet: ["Adetleri değiştirin, not yazın; liste bu cihazda saklanır.", "<b>Excel indir</b> ya da <b>PDF indir</b> ile tedarikçiye gönderin."],
};
function rehber(k) { const r = REHBER[k]; if (!r) return "";
  return `<details class="rehber" ${D.rehberAcik !== false ? "open" : ""}><summary>${ikon("yardim")} Bu sayfada ne yapabilirim?</summary><ul>${r.map(x => `<li>${x}</li>`).join("")}</ul></details>`; }
document.addEventListener("toggle", e => { if (e.target.classList && e.target.classList.contains("rehber")) D.rehberAcik = e.target.open; }, true);

/* ================= KDV HARİÇ FİYAT =================
   Önerilen fiyatlar KDV dahildir. KDV oranı grup (alt grup) bazında tutulur.
   Varsayılan oranlar resmi kaynaktan DOĞRULANMADI; kullanıcı panelden değiştirebilir (bu bilgisayarda saklanır). */
const KDV_ANAHTAR = "saymar_kdv_v1";
const KDV_TEMEL = new Set(["Ekmek / Unlu Mamul", "Süt", "Peynir", "Hellim", "Yumurta", "Et / Tavuk / Balık", "Meyve / Sebze",
  "Makarna / Pirinç / Bakliyat / Un", "Yoğurt / Tatlı", "Ayran / Kefir", "Tereyağı / Margarin", "Bebek Maması"]);
const KDV_GENEL = 16, KDV_INDIRIMLI = 5;
let KDV_AYAR = (() => { try { return JSON.parse(localStorage.getItem(KDV_ANAHTAR) || "{}") || {}; } catch (e) { return {}; } })();
function kdvVarsayilan(alt) { return KDV_TEMEL.has(alt) ? KDV_INDIRIMLI : KDV_GENEL; }
function kdvOran(u) { const v = KDV_AYAR[u.alt]; return v != null && v !== "" && isFinite(+v) ? +v : kdvVarsayilan(u.alt); }
function kdvHaric(fiyat, u) { return fiyat == null || !isFinite(fiyat) ? null : Math.round(fiyat / (1 + kdvOran(u) / 100) * 100) / 100; }
function kdvKaynak(u) { return KDV_AYAR[u.alt] != null && KDV_AYAR[u.alt] !== "" ? "(sizin girdiğiniz)" : "(varsayılan, doğrulanmadı)"; }
function kdvDurumMetni() {
  const n = Object.keys(KDV_AYAR).filter(k => KDV_AYAR[k] !== "").length;
  return n ? `Sizin girdiğiniz oran: <b>${n} grup</b>. Diğer gruplarda varsayılan oran kullanılıyor.`
    : `<b>Dikkat:</b> Oranlar henüz doğrulanmadı. Varsayılan: temel gıda (ekmek, süt, peynir, et, meyve-sebze, makarna/un…) %${KDV_INDIRIMLI}, diğer her şey %${KDV_GENEL}. Muhasebenizden kesin oranları alıp buradan girin.`;
}
function kdvAyarAc() {
  const gruplar = {}; U.forEach(u => { (gruplar[u.ana] = gruplar[u.ana] || new Set()).add(u.alt); });
  const anaSira = Object.keys(gruplar).sort((a, b) => a.localeCompare(b, "tr"));
  pencereAc(`<h1 style="padding-right:50px">KDV oranları</h1>
   <p class="alt-yazi">Her grubun KDV oranını yazın. Boş bırakılan grup varsayılan oranı kullanır. Bu bilgisayarda saklanır; tüm fiyat sayfaları hemen güncellenir.</p>
   <div class="bilgi" style="margin:10px 0">Varsayılanlar resmi kaynaktan doğrulanmadı: temel gıda %${KDV_INDIRIMLI}, diğerleri %${KDV_GENEL}. Kesin oranları muhasebeden alın.</div>
   <div class="satir" style="gap:8px;margin-bottom:12px"><span class="etiket">Bir bölümün tamamına:</span>
     <select id="kdvTopluAna">${anaSira.map(a => `<option>${esc(a)}</option>`).join("")}</select>
     <input id="kdvTopluOran" type="number" min="0" max="100" step="0.5" placeholder="%" style="width:80px"> <button class="dugme ikincil" id="kdvTopluUygula">Uygula</button></div>
   <div id="kdvListe" style="max-height:55vh;overflow:auto">${anaSira.map(a => `<h3 style="margin:14px 0 6px">${esc(a)}</h3>` +
     [...gruplar[a]].sort((x, y) => x.localeCompare(y, "tr")).map(alt => `<div class="satir" style="justify-content:space-between;border-bottom:1px solid var(--cizgi,#e8e1cf);padding:5px 0">
       <span>${esc(alt)}</span><span><input type="number" min="0" max="100" step="0.5" data-kdv-alt="${esc(alt)}" value="${KDV_AYAR[alt] ?? ""}" placeholder="${kdvVarsayilan(alt)}" style="width:80px"> %</span></div>`).join("")).join("")}</div>
   <div class="satir" style="gap:8px;margin-top:14px"><button class="dugme" id="kdvKaydet">Kaydet</button><button class="dugme ikincil" id="kdvSifirla">Hepsini varsayılana döndür</button></div>`);
  document.getElementById("kdvTopluUygula").onclick = () => { const a = document.getElementById("kdvTopluAna").value, o = document.getElementById("kdvTopluOran").value;
    document.querySelectorAll("[data-kdv-alt]").forEach(i => { if ([...gruplar[a]].includes(i.dataset.kdvAlt)) i.value = o; }); };
  document.getElementById("kdvKaydet").onclick = () => { const yeni = {};
    document.querySelectorAll("[data-kdv-alt]").forEach(i => { if (i.value !== "" && isFinite(+i.value) && +i.value >= 0 && +i.value <= 100) yeni[i.dataset.kdvAlt] = +i.value; });
    KDV_AYAR = yeni; try { localStorage.setItem(KDV_ANAHTAR, JSON.stringify(yeni)); } catch (e) {}
    pencereKapat(); ciz(); bildir("KDV oranları kaydedildi."); };
  document.getElementById("kdvSifirla").onclick = () => { if (!confirm("Girdiğiniz tüm KDV oranları silinsin mi?")) return;
    KDV_AYAR = {}; try { localStorage.removeItem(KDV_ANAHTAR); } catch (e) {} pencereKapat(); ciz(); bildir("Varsayılan oranlara dönüldü."); };
}

/* ================= KATEGORİ DÜZELT =================
   Yanlış gruptaki ürün panelden düzeltilir. Düzeltme bu bilgisayarda saklanır ve hemen uygulanır.
   "Düzeltmeleri indir" ile CSV alınır; bu dosya eslestirme/kullanici_duzeltmeleri.csv olarak konunca
   raporlar da (Excel) aynı düzeltmeyle üretilir. */
function araDizini(u) { u.ara = " " + norm([u.ad, u.marka, u.alt, u.ana, u.tur, u.hacim].join(" ")) + " "; u.kelime = new Set(u.ara.trim().split(" ")); }
function kategoriDuzeltAc(id) {
  const u = UID.get(id); if (!u) return;
  const altAna = {}; U.forEach(x => { altAna[x.alt] = x.ana; });
  const analar = [...new Set(U.map(x => x.ana))].sort((a, b) => a.localeCompare(b, "tr"));
  const altlarOf = a => Object.keys(altAna).filter(k => altAna[k] === a).sort((x, y) => x.localeCompare(y, "tr"));
  const turlerOf = alt => [...new Set(U.filter(x => x.alt === alt && x.tur).map(x => x.tur))].sort((x, y) => x.localeCompare(y, "tr"));
  pencereAc(`<h1 style="padding-right:50px">Kategori düzelt</h1><p class="alt-yazi"><b>${esc(baslikHarf(u.ad))}</b> · ${esc(u.marka)}</p>
   <p class="kucuk">Sistemin verdiği: ${esc(u.ilk.ana)} › ${esc(u.ilk.alt)}${u.ilk.tur ? " › " + esc(u.ilk.tur) : ""}</p>
   <div style="display:grid;gap:10px;margin-top:12px;max-width:520px">
    <label>Bölüm<br><select id="kdA" style="width:100%">${analar.map(a => `<option ${a === u.ana ? "selected" : ""}>${esc(a)}</option>`).join("")}</select></label>
    <label>Grup<br><select id="kdG" style="width:100%"></select></label>
    <label>Tür (isteğe bağlı; listeden seçin ya da yeni yazın)<br><input id="kdT" list="kdTL" style="width:100%" value="${esc(u.tur || "")}"><datalist id="kdTL"></datalist></label>
   </div>
   <div class="satir" style="gap:8px;margin-top:16px"><button class="dugme" id="kdKaydet">Kaydet</button>${u.duz ? '<button class="dugme ikincil" id="kdGeri">Sistemin verdiğine dön</button>' : ""}<button class="dugme ikincil" onclick="urunAc('${esc(u.id).replace(/'/g, "\\'")}')">Vazgeç</button></div>
   <p class="kucuk" style="margin-top:12px">Düzeltme bu bilgisayarda saklanır. Excel raporlarına da geçmesi için "Nasıl Kullanılır?" sayfasından <b>Düzeltmeleri indir</b> deyip dosyayı gönderin.</p>`);
  const sA = document.getElementById("kdA"), sG = document.getElementById("kdG"), dl = document.getElementById("kdTL");
  const gDoldur = () => { const l = altlarOf(sA.value); sG.innerHTML = l.map(g => `<option ${g === u.alt ? "selected" : ""}>${esc(g)}</option>`).join(""); tDoldur(); };
  const tDoldur = () => { dl.innerHTML = turlerOf(sG.value).map(t => `<option value="${esc(t)}">`).join(""); };
  sA.onchange = gDoldur; sG.onchange = () => { document.getElementById("kdT").value = ""; tDoldur(); }; gDoldur();
  document.getElementById("kdKaydet").onclick = () => {
    const d = { ana: sA.value, alt: sG.value, tur: document.getElementById("kdT").value.trim() };
    const o = kduzOku();
    if (d.ana === u.ilk.ana && d.alt === u.ilk.alt && d.tur === (u.ilk.tur || "")) delete o[u.id];
    else o[u.id] = { ...d, ad: u.ad, tarih: new Date().toISOString().slice(0, 10) };
    if (!kduzYaz(o)) { bildir("Bu tarayıcı düzeltmeyi saklayamıyor (gizli pencere olabilir)."); }
    Object.assign(u, d); u.duz = !!o[u.id]; araDizini(u); ciz(); urunAc(u.id); bildir("Kategori kaydedildi.");
  };
  const g = document.getElementById("kdGeri"); if (g) g.onclick = () => { const o = kduzOku(); delete o[u.id]; kduzYaz(o);
    Object.assign(u, u.ilk); u.duz = false; araDizini(u); ciz(); urunAc(u.id); bildir("Sistemin verdiği kategoriye dönüldü."); };
}
function duzeltmeKarti() {
  const o = kduzOku(); const L = Object.keys(o).map(id => [UID.get(id), o[id]]).filter(x => x[0]);
  return `<div class="kart" style="margin-top:18px"><h2>✎ Kategori düzeltmelerim (${L.length})</h2>
   <p class="kucuk">Bir ürünün grubu yanlışsa ürüne tıklayın → <b>Kategori düzelt</b>. Düzeltmeler bu bilgisayarda saklanır.
   Excel raporlarına da geçmesi için dosyayı indirip gönderin (dosya, analiz klasöründe <b>eslestirme/kullanici_duzeltmeleri.csv</b> olarak kullanılır).</p>
   ${L.length ? `<div class="tablo-kutu"><table><thead><tr><th>Ürün</th><th>Sistemin verdiği</th><th>Sizin düzeltmeniz</th><th>Tarih</th></tr></thead><tbody>${L.map(([u, d]) =>
     `<tr class="tik" data-id="${esc(u.id)}"><td>${esc(baslikHarf(u.ad))}</td><td class="kucuk">${esc(u.ilk.alt)}${u.ilk.tur ? " › " + esc(u.ilk.tur) : ""}</td><td><b>${esc(d.alt)}</b>${d.tur ? " › " + esc(d.tur) : ""}</td><td class="kucuk">${esc(d.tarih || "")}</td></tr>`).join("")}</tbody></table></div>
   <div class="satir" style="gap:8px;margin-top:10px"><button class="dugme" onclick="duzeltmeIndir()">Düzeltmeleri indir (CSV)</button><button class="dugme ikincil" onclick="duzeltmeTemizle()">Hepsini sil</button></div>` : '<p class="kucuk">Henüz düzeltme yok.</p>'}</div>`;
}
function duzeltmeIndir() {
  const o = kduzOku(); const h = v => { const s = String(v ?? ""); return /[,"\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
  const satir = [["urun_id", "urun_adi", "ana_bolum", "alt_grup", "tur", "tarih"], ...Object.keys(o).map(id => [id, o[id].ad || (UID.get(id) || {}).ad || "", o[id].ana, o[id].alt, o[id].tur || "", o[id].tarih || ""])];
  dosyaKaydet("kullanici_duzeltmeleri.csv", new Blob(["\ufeff" + satir.map(r => r.map(h).join(",")).join("\r\n")], { type: "text/csv;charset=utf-8" }));
}
function duzeltmeTemizle() { if (!confirm("Tüm kategori düzeltmeleriniz silinsin mi?")) return; kduzYaz({});
  U.forEach(u => { if (u.duz) { Object.assign(u, u.ilk); u.duz = false; araDizini(u); } }); ciz(); bildir("Düzeltmeler silindi."); }
Object.assign(window, { kdvAyarAc, kategoriDuzeltAc, duzeltmeIndir, duzeltmeTemizle });
