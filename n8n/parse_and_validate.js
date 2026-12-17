// n8n "Code" node — runs after the HTTP Request node that calls the Claude API.
//
// 1. Takes the text block from Claude's response (the response may also contain
//    a thinking block, so we pick the block whose type is "text").
// 2. Parses the JSON the model was asked to return.
// 3. Re-checks the arithmetic deterministically. The model extracts; it does
//    not get the final word on totals:
//      - sum of line items  == subtotal (ara_toplam)
//      - subtotal - discount + VAT == grand total (genel_toplam)
// 4. Emits one item per invoice line, tagged "OK" or "KONTROL ET" (check this),
//    so a person reviews mismatches instead of them being written silently.

const TOLERANCE = 0.05; // TRY; allows for rounding on the printed invoice

const res = $input.first().json;
const textBlock = (res.content || []).find((b) => b.type === 'text');
if (!textBlock) {
  throw new Error('Claude response has no text block');
}

const data = JSON.parse(textBlock.text.replace(/```json|```/g, '').trim());

const lineTotal = data.kalemler.reduce((sum, k) => sum + Number(k.tutar), 0);

data.kontrol = {
  kalem_toplami: Math.round(lineTotal * 100) / 100,
  ara_toplam_tutuyor: Math.abs(lineTotal - data.ara_toplam) < TOLERANCE,
  genel_toplam_tutuyor:
    Math.abs(data.ara_toplam - (data.iskonto || 0) + data.kdv - data.genel_toplam) < TOLERANCE,
};

const ok = data.kontrol.ara_toplam_tutuyor && data.kontrol.genel_toplam_tutuyor;

return data.kalemler.map((k) => ({
  json: {
    fatura_no: data.fatura_no,
    tarih: data.tarih,
    tedarikci: data.tedarikci,
    santiye: k.santiye || data.santiye,
    kalem: k.ad,
    miktar: k.miktar,
    birim: k.birim,
    birim_fiyat: k.birim_fiyat,
    tutar: k.tutar,
    genel_toplam: data.genel_toplam,
    kontrol: ok ? 'OK' : 'KONTROL ET',
  },
}));
