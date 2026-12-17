"""Same pipeline as the n8n workflow, as a small CLI.

    export ANTHROPIC_API_KEY=...
    python cli/extract_invoice.py samples/TEST-2_Deneme-Yapi-Market.pdf

Sends the PDF to Claude, parses the JSON it returns, then re-checks the totals
with plain arithmetic. Exit code 0 = totals match, 2 = needs human review.
"""
from __future__ import annotations

import base64
import json
import os
import re
import sys
from pathlib import Path
from urllib import request

MODEL = os.environ.get("INVOICE_MODEL", "claude-haiku-5-5")
TOLERANCE = 0.05
PROMPT = (Path(__file__).resolve().parent.parent / "prompts" / "extraction_prompt.md").read_text(encoding="utf-8")
PROMPT = PROMPT.split("```")[1].strip()  # the prompt block inside the markdown file


def call_claude(pdf_path: Path, api_key: str) -> str:
    body = {
        "model": MODEL,
        "max_tokens": 3000,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "document", "source": {
                    "type": "base64", "media_type": "application/pdf",
                    "data": base64.b64encode(pdf_path.read_bytes()).decode()}},
                {"type": "text", "text": PROMPT},
            ],
        }],
    }
    req = request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(body).encode(),
        headers={"x-api-key": api_key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"},
    )
    with request.urlopen(req, timeout=120) as r:
        res = json.load(r)
    text = next((b["text"] for b in res.get("content", []) if b.get("type") == "text"), None)
    if text is None:
        raise RuntimeError("Claude response has no text block")
    return text


def parse(text: str) -> dict:
    return json.loads(re.sub(r"```json|```", "", text).strip())


def validate(data: dict) -> dict:
    """Deterministic checks — the model extracts, arithmetic decides."""
    line_total = round(sum(float(k["tutar"]) for k in data["kalemler"]), 2)
    subtotal_ok = abs(line_total - float(data["ara_toplam"])) < TOLERANCE
    expected_total = float(data["ara_toplam"]) - float(data.get("iskonto") or 0) + float(data["kdv"])
    total_ok = abs(expected_total - float(data["genel_toplam"])) < TOLERANCE
    return {
        "kalem_toplami": line_total,
        "ara_toplam_tutuyor": subtotal_ok,
        "genel_toplam_tutuyor": total_ok,
        "durum": "OK" if subtotal_ok and total_ok else "KONTROL ET",
    }


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("ANTHROPIC_API_KEY is not set", file=sys.stderr)
        return 1
    data = parse(call_claude(Path(sys.argv[1]), api_key))
    check = validate(data)
    print(f"{data['tedarikci']} · {data['fatura_no']} · {data['tarih']}")
    for k in data["kalemler"]:
        print(f"  {k['ad'][:40]:40} {k['miktar']:>8} {k['birim']:6} {float(k['tutar']):>12,.2f}")
    print(f"  genel toplam: {float(data['genel_toplam']):,.2f}  →  {check['durum']}")
    return 0 if check["durum"] == "OK" else 2


if __name__ == "__main__":
    sys.exit(main())
