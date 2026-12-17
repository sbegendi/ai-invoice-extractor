# Extraction prompt

Sent to Claude together with the invoice PDF as a `document` content block.
The prompt is in Turkish because the invoices are Turkish.

```
Bu PDF faturadan bilgileri çıkar ve SADECE JSON döndür, başka hiçbir metin yazma.

Şema:
{
  "tedarikci": string,
  "fatura_no": string,
  "tarih": "YYYY-MM-DD",
  "santiye": string | null,
  "kalemler": [
    { "ad": string, "miktar": number, "birim": string,
      "birim_fiyat": number, "tutar": number, "santiye": string | null }
  ],
  "ara_toplam": number,
  "iskonto": number,
  "kdv": number,
  "genel_toplam": number
}

Kurallar:
- Tutarları sayı olarak yaz (1.234,56 TL → 1234.56).
- Faturada şantiye/proje adı kalem bazında geçiyorsa her kaleme yaz.
- İskonto yoksa 0 yaz.
- Faturada olmayan bir bilgiyi uydurma; null bırak.
```

English summary: extract supplier, invoice number, date, site, line items, subtotal,
discount, VAT and grand total as JSON only; numbers as plain decimals; never invent
missing fields.
