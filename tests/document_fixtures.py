"""Synthetic source and expected output are fixed before PDF generation."""
from pathlib import Path

PYTHON = 'def answer():\n    return "IRIS" + str(42)\n\nprint(answer())\n'
TSX = 'export function Card() {\n    return <div className="card">42</div>;\n}\n'
CSS = '.card { color: #123456; }\n'
FILES = {"main.py": PYTHON, "Card.tsx": TSX, "style.css": CSS}


def project_pdf(path: Path):
    import pymupdf
    pages = ["프로그램 7-5\nmain.py\n" + PYTHON, "Card.tsx\n" + TSX.splitlines()[0],
             "Card.tsx\n" + "\n".join(TSX.splitlines()[1:]), "style.css\n" + CSS]
    with pymupdf.open() as doc:
        for text in pages:
            page = doc.new_page()
            page.insert_text((40, 40), text, fontname="korea", fontsize=12)
        doc.save(path)
    return path
