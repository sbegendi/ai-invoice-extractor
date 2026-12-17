from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import ParagraphStyle
from decimal import Decimal, ROUND_HALF_UP
import sys

pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))

OUT = sys.argv[1]

def tl(x):
    x = Decimal(x).quantize(Decimal("0.01"), ROUND_HALF_UP)
    s = f"{x:,.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") + " TL"

def st(size=9, bold=False, color=colors.black, align=0):
    return ParagraphStyle("s", fontName="DVB" if bold else "DV", fontSize=size, leading=size * 1.3,
                          textColor=color, alignment=align)

def watermark(c, doc):
    c.saveState()
    c.setFont("DVB", 60)
    c.setFillColor(colors.Color(0.85, 0.1, 0.1, alpha=0.12))
    c.translate(A4[0] / 2, A4[1] / 2)
    c.rotate(35)
    c.drawCentredString(0, 0, "TEST BELGESİ")
    c.restoreState()
    c.setFont("DV", 7)
    c.setFillColor(colors.red)
    c.drawCentredString(A4[0] / 2, 10 * mm,
                        "KURGUSALDIR — n8n otomasyon testi için üretilmiştir. Geçerli bir fatura değildir; firma ve kişiler gerçek değildir.")


def build(fn, seller, inv_no, date, note, items, discount_pct=0, header_color="#1f4e79", layout="classic"):
    doc = SimpleDocTemplate(f"{OUT}/{fn}", pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=20 * mm)
    hc = colors.HexColor(header_color)
    el = []

    seller_block = [Paragraph(seller["name"], st(13, True, hc)),
                    Paragraph(seller["addr"], st(8)),
                    Paragraph(f"Vergi Dairesi: {seller['vd']}  ·  VKN: {seller['vkn']}", st(8)),
                    Paragraph(f"Tel: {seller['tel']}  ·  {seller['mail']}", st(8))]
    title_block = [Paragraph("FATURA", st(18, True, hc, 2)),
                   Paragraph(f"Fatura No: <b>{inv_no}</b>", st(9, False, colors.black, 2)),
                   Paragraph(f"Tarih: {date}", st(9, False, colors.black, 2)),
                   Paragraph("Senaryo: TEMELFATURA", st(8, False, colors.grey, 2))]
    if layout == "classic":
        top = Table([[seller_block, title_block]], colWidths=[110 * mm, 64 * mm])
    else:
        top = Table([[title_block, seller_block]], colWidths=[64 * mm, 110 * mm])
    top.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    el += [top, Spacer(1, 6 * mm)]

    buyer = Table([[Paragraph("<b>SAYIN</b>", st(8, True, hc))],
                   [Paragraph("Örnek Yapı Mühendislik A.Ş. (TEST ALICI)", st(10, True))],
                   [Paragraph("Deneme Mah. Test Sk. No:1, Kadıköy / İstanbul", st(8))],
                   [Paragraph("VKN: 0000000000", st(8))]], colWidths=[174 * mm])
    buyer.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.5, hc),
                               ("LEFTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 2)]))
    el += [buyer, Spacer(1, 5 * mm)]

    head = ["No", "Malzeme / Hizmet", "Miktar", "Birim", "Birim Fiyat", "KDV %", "Tutar"]
    rows = [[Paragraph(h, st(8, True, colors.white)) for h in head]]
    sub = Decimal(0)
    vat_by_rate = {}
    for i, (name, qty, unit, price, vat) in enumerate(items, 1):
        amt = Decimal(str(qty)) * Decimal(str(price))
        sub += amt
        vat_by_rate[vat] = vat_by_rate.get(vat, Decimal(0)) + amt
        rows.append([Paragraph(str(i), st(8)), Paragraph(name, st(8)),
                     Paragraph((f"{qty:,}".replace(",", "X").replace(".", ",").replace("X", ".")), st(8, align=2)), Paragraph(unit, st(8)),
                     Paragraph(tl(price), st(8, align=2)), Paragraph(f"%{vat}", st(8, align=1)),
                     Paragraph(tl(amt), st(8, align=2))])
    t = Table(rows, colWidths=[10 * mm, 62 * mm, 18 * mm, 14 * mm, 26 * mm, 14 * mm, 30 * mm], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), hc),
                           ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f6fa")]),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    el += [t, Spacer(1, 4 * mm)]

    disc = (sub * Decimal(discount_pct) / 100).quantize(Decimal("0.01"), ROUND_HALF_UP)
    tot_rows = [["Mal / Hizmet Toplam Tutarı", tl(sub)]]
    if discount_pct:
        tot_rows.append([f"İskonto (%{discount_pct})", "-" + tl(disc)])
    vat_total = Decimal(0)
    factor = (sub - disc) / sub
    for rate, base in sorted(vat_by_rate.items()):
        v = (base * factor * Decimal(rate) / 100).quantize(Decimal("0.01"), ROUND_HALF_UP)
        vat_total += v
        tot_rows.append([f"Hesaplanan KDV (%{rate})", tl(v)])
    grand = sub - disc + vat_total
    tot_rows.append(["Vergiler Dahil Toplam", tl(grand)])
    tot_rows.append(["Ödenecek Tutar", tl(grand)])
    tt = Table([[Paragraph(a, st(9, i >= len(tot_rows) - 1)), Paragraph(b, st(9, i >= len(tot_rows) - 1, align=2))]
                for i, (a, b) in enumerate(tot_rows)], colWidths=[50 * mm, 34 * mm], hAlign="RIGHT")
    tt.setStyle(TableStyle([("LINEABOVE", (0, -2), (-1, -2), 0.6, hc), ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#e8eef5"))]))
    el += [tt, Spacer(1, 6 * mm)]

    el += [Paragraph("<b>Not:</b> " + note, st(8)), Spacer(1, 2 * mm),
           Paragraph("Ödeme: Fatura tarihinden itibaren 30 gün. IBAN: TR00 0000 0000 0000 0000 0000 00 (TEST)", st(8, color=colors.grey))]
    doc.build(el, onFirstPage=watermark, onLaterPages=watermark)
    return f"{fn}: ara toplam {tl(sub)}, iskonto {tl(disc)}, KDV {tl(vat_total)}, genel toplam {tl(grand)}"


summ = []
summ.append(build(
    "TEST-1_Ornek-Kablo.pdf",
    dict(name="Örnek Kablo ve Elektrik Malz. Ltd. Şti.", addr="Test OSB 3. Cad. No:12, Tuzla / İstanbul",
         vd="Deneme VD", vkn="1111111111", tel="0216 000 00 01", mail="satis@ornek-kablo.test"),
    "OKE2026000000101", "18.11.2026",
    "Şantiye: Kartal Konut Projesi (TEST). Sevk irsaliye no: IRS-55021.",
    [("NYM 3x2,5 mm² Kablo", 500, "m", 28.40, 20),
     ("NYY 4x16 mm² Yeraltı Kablosu", 120, "m", 412.75, 20),
     ("Sıva Altı Buat 70 mm", 200, "adet", 6.90, 20),
     ("Otomat Sigorta C16 1P", 48, "adet", 118.00, 20)],
))
summ.append(build(
    "TEST-2_Deneme-Yapi-Market.pdf",
    dict(name="Deneme Yapı Market A.Ş.", addr="Kurgusal Bulvarı No:88, Gebze / Kocaeli",
         vd="Örnek VD", vkn="2222222222", tel="0262 000 00 02", mail="fatura@deneme-yapi.test"),
    "DYM2026000003487", "21.11.2026",
    "Bu fatura iki şantiyeye ait malzemeleri içerir: 1–2. kalemler Kartal Konut (TEST), 3–5. kalemler Ataşehir Ofis (TEST).",
    [("Portland Çimento CEM I 42,5 R (50 kg)", 180, "torba", 245.00, 20),
     ("İnşaat Demiri Ø12 B420C", 2.4, "ton", 26850.00, 20),
     ("Alçıpan 12,5 mm Standart Levha", 140, "adet", 189.50, 20),
     ("Profil C50 (3 m)", 260, "adet", 74.20, 20),
     ("İş Güvenliği Baret (Beyaz)", 25, "adet", 165.00, 20)],
    discount_pct=5, header_color="#7a3e00", layout="flipped",
))
summ.append(build(
    "TEST-3_Kurgu-Lojistik.pdf",
    dict(name="Kurgu Lojistik ve Vinç Hizmetleri Ltd. Şti.", addr="Hayali Sk. No:7, Esenyurt / İstanbul",
         vd="Test VD", vkn="3333333333", tel="0212 000 00 03", mail="muhasebe@kurgu-lojistik.test"),
    "KLV2026000000077", "25.11.2026",
    "Şantiye: Ataşehir Ofis (TEST). Hizmet dönemi: 17–21 Kasım 2026.",
    [("Mobil Vinç Kiralama (50 ton) – Günlük", 3, "gün", 18500.00, 20),
     ("Malzeme Nakliyesi Tuzla → Ataşehir", 4, "sefer", 3250.00, 20),
     ("Operatör Fazla Mesai", 6, "saat", 950.00, 20),
     ("Teknik Şartname Kitapçığı (basılı)", 2, "adet", 400.00, 10)],
    header_color="#2e6b30",
))
print("\n".join(summ))
