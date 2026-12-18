#!/usr/bin/env bash
set -euo pipefail
cd /opt/assayer-enterprise

if ! grep -q tesseract backend/Dockerfile; then
  cp backend/Dockerfile backend/Dockerfile.bak-ocr
  sed -i 's/postgresql-client \&\&/postgresql-client tesseract-ocr tesseract-ocr-eng \&\&/' backend/Dockerfile
fi
grep -q tesseract backend/Dockerfile || { echo "Dockerfile edit failed"; exit 1; }

if ! grep -q pytesseract backend/requirements.txt; then
  cp backend/requirements.txt backend/requirements.txt.bak-ocr
  printf '\npytesseract>=0.3.10\npypdfium2>=4.30.0\nPillow>=10.0.0\n' >> backend/requirements.txt
fi

python3 - <<'EOF'
p = "backend/app/routes/assay.py"
s = open(p).read()
if "def ocr_pdf" in s:
    print("assay.py already patched")
else:
    open(p + ".bak-ocr", "w").write(s)
    old = '''        reader = PdfReader(io.BytesIO(data))
        return "\\n".join(
            page.extract_text() or "" for page in reader.pages
        )
'''
    new = '''        reader = PdfReader(io.BytesIO(data))
        text = "\\n".join(
            page.extract_text() or "" for page in reader.pages
        )
        if len(substantive_lines(text)) >= MIN_LINES:
            return text
        return ocr_pdf(data)
'''
    assert old in s, "PDF branch not found"
    s = s.replace(old, new)
    helper = '''MAX_OCR_PAGES = 30


def ocr_pdf(data: bytes) -> str:
    import pypdfium2 as pdfium
    import pytesseract

    pdf = pdfium.PdfDocument(data)
    try:
        try:
            pdf.init_forms()
        except Exception:
            pass
        if len(pdf) > MAX_OCR_PAGES:
            raise HTTPException(
                status_code=413,
                detail=f"Scanned PDFs are limited to {MAX_OCR_PAGES} pages.",
            )
        parts = []
        for index in range(len(pdf)):
            image = pdf[index].render(scale=3).to_pil()
            parts.append(pytesseract.image_to_string(image, config="--psm 6"))
        return "\\n".join(parts)
    finally:
        pdf.close()


def extract_text('''
    s = s.replace("def extract_text(", helper, 1)
    open(p, "w").write(s)
    print("assay.py patched")
EOF
python3 -m py_compile backend/app/routes/assay.py && echo "syntax OK"

echo "--- tmpfs check ---"
if grep -n "tmpfs" docker-compose.yml; then
  echo "tmpfs already present: confirm /tmp is listed under the api service"
else
  echo "No tmpfs yet: add under the api service in docker-compose.yml:"
  echo "    tmpfs:"
  echo "      - /tmp"
fi

docker compose up -d --build api worker
sleep 5
docker exec assayer-api tesseract --version | head -1
docker exec assayer-api df -h /tmp | tail -1
