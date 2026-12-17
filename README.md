# AI Invoice Extractor (n8n + Claude)

Turns supplier PDF invoices into validated, per-line database rows for construction-site
cost tracking. Built as a prototype for the accounting team at an engineering company,
where invoices were typed into Excel by hand.

```
PDF upload ──► n8n Form Trigger ──► Extract from File (base64)
                                          │
                                          ▼
                         HTTP Request → Claude API (PDF as document block)
                                          │  JSON: supplier, lines, totals
                                          ▼
                         Code node: re-check arithmetic ──► OK / KONTROL ET
                                          │
                                          ▼
                         Supabase (Postgres): one row per invoice line
```

## What it does

1. A user uploads a PDF invoice through an n8n form.
2. Claude reads the PDF directly (no separate OCR step) and returns structured JSON:
   supplier, invoice number, date, construction site, line items, subtotal, discount, VAT, total.
3. A deterministic code step re-checks the numbers: the line items must add up to the subtotal,
   and subtotal − discount + VAT must equal the grand total.
4. Every line item is written to Postgres with a flag: `OK`, or `KONTROL ET` ("check this")
   when the numbers don't reconcile, so a person reviews it instead of a wrong figure slipping
   into cost reports.

## Design decisions

- **The model extracts, arithmetic decides.** LLM output is never trusted for totals; a few lines
  of plain code catch misread digits and missed lines.
- **Per-line rows, not per-invoice.** One invoice can cover several sites, and cost reports are
  per site, so each line carries its own site.
- **Haiku, not a larger model.** Extraction from a clean PDF is simple; cost per invoice matters
  more than depth of reasoning.
- **Test data only.** The three sample invoices are synthetic, watermarked `TEST BELGESİ`, and
  cover a discount, two sites on one invoice and mixed VAT rates (10% + 20%).

## What broke along the way

- **n8n's built-in Anthropic node** rejected a `thinking` setting for the model I used; I replaced
  it with a plain HTTP Request node so I control the exact request body.
- **Responses with a thinking block**: the code first assumed `content[0]` was the text; it now
  selects the block whose `type` is `text`.
- **Google Sheets as the sink**: OAuth setup was fragile, and a spreadsheet makes it too easy to
  edit extracted values with no trace of what the model returned. Moved to Postgres (Supabase).
- **Supabase "permission denied"**: the new table needed explicit grants for `service_role`
  (see `sql/schema.sql`).

## Repository

| Path | |
|---|---|
| `n8n/parse_and_validate.js` | The n8n Code node (parsing + validation) |
| `n8n/workflow.json` | Exported workflow (credentials are not included in n8n exports) |
| `prompts/extraction_prompt.md` | The extraction prompt |
| `sql/schema.sql` | Target table and grants |
| `cli/extract_invoice.py` | Same pipeline as a standalone script, no n8n needed |
| `cli/test_validate.py` | Tests for the validation logic (`python -m pytest cli/`) |
| `samples/` | Synthetic test invoices and the script that generates them |

## Run the CLI

```bash
export ANTHROPIC_API_KEY=...        # never commit this
python cli/extract_invoice.py samples/TEST-2_Deneme-Yapi-Market.pdf
python -m pytest cli/
```

## Status

Prototype, tested on synthetic invoices. Next steps: e-mail trigger for invoices that arrive by
mail, an error notification when a run fails, and linking flagged invoices to the internal
ticketing system so accounting gets a task instead of a spreadsheet flag.

---

*Türkçe özet:* PDF faturaları Claude ile okuyup kalem bazında veritabanına yazan, toplamları kodla
doğrulayıp tutmayanları "KONTROL ET" olarak işaretleyen n8n otomasyonu. Örnek faturalar tamamen
kurgusaldır.
