"""Lecture d'un CV (PDF/DOCX) et extraction structurée du profil.

Règle d'honnêteté : on ne garde que ce qui est écrit dans le CV.

    python ai/cv_parser.py uploads/mon_cv.pdf
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

# Compétence -> façons de l'écrire (en minuscules, sans accents). À compléter !
SKILLS = {
    "Python": ["python"], "Java": ["java"], "JavaScript": ["javascript"],
    "C++": ["c++"], "C#": ["c#"], "PHP": ["php"], "HTML": ["html", "html5"],
    "CSS": ["css", "css3"], "SQL": ["sql"], "MySQL": ["mysql"],
    "PostgreSQL": ["postgresql", "postgres"], "MongoDB": ["mongodb"],
    "FastAPI": ["fastapi"], "Django": ["django"], "Flask": ["flask"],
    "React": ["react", "react.js", "reactjs"], "Node.js": ["node.js", "nodejs"],
    "Docker": ["docker"], "Git": ["git", "github", "gitlab"], "Linux": ["linux"],
    "Excel": ["excel"], "Power BI": ["power bi", "powerbi"], "Tableau": ["tableau software"],
    "Statistiques": ["statistiques", "statistics"],
    "Machine Learning": ["machine learning", "apprentissage automatique"],
    "Deep Learning": ["deep learning", "apprentissage profond"],
    "Pandas": ["pandas"], "NumPy": ["numpy"], "Scikit-learn": ["scikit-learn", "sklearn"],
    "TensorFlow": ["tensorflow"], "PyTorch": ["pytorch"],
    "Spring Boot": ["spring boot"], "Microservices": ["microservices"],
}

LANGUAGES = {
    "Arabe": ["arabe", "arabic"], "Français": ["francais", "french"],
    "Anglais": ["anglais", "english"], "Espagnol": ["espagnol", "spanish"],
    "Allemand": ["allemand", "german"], "Amazigh": ["amazigh", "tamazight"],
}

# Titres de rubriques d'un CV
SECTIONS = {
    "experiences": ["experience", "experiences", "experience professionnelle",
                    "experiences professionnelles", "stages", "work experience"],
    "formations": ["formation", "formations", "education", "diplomes",
                   "parcours academique", "etudes"],
    "autres": ["competences", "competences techniques", "skills", "langues",
               "languages", "projets", "projets academiques", "certifications",
               "centres d'interet", "loisirs", "profil", "contact"],
}


def normalize(text: str) -> str:
    """Minuscules et sans accents, pour comparer « Français » et « francais »."""
    text = unicodedata.normalize("NFKD", text.lower().replace("’", "'"))
    return "".join(c for c in text if not unicodedata.combining(c))


def contains(text: str, term: str) -> bool:
    """Cherche un mot entier : « java » ne doit pas matcher « javascript »."""
    return re.search(rf"(?<![\w+#]){re.escape(term)}(?![\w+#])", text) is not None


def ocr_pdf(path: str) -> str:
    """PDF scanné : chaque page devient une image, puis Tesseract lit le texte."""
    import io
    import os

    import pymupdf
    import pytesseract
    from PIL import Image

    # Sous Windows, indiquer où Tesseract est installé s'il n'est pas dans le PATH
    windows_exe = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    if os.path.exists(windows_exe):
        pytesseract.pytesseract.tesseract_cmd = windows_exe

    pages = []
    with pymupdf.open(path) as doc:
        for page in doc:
            png = page.get_pixmap(dpi=300).tobytes("png")
            pages.append(pytesseract.image_to_string(Image.open(io.BytesIO(png)), lang="fra+eng"))
    return "\n".join(pages)


def read_cv(path: str) -> str:
    """Retourne le texte brut d'un PDF ou DOCX (tableaux Word inclus)."""
    suffix = Path(path).suffix.lower()
    if suffix == ".pdf":
        from pypdf import PdfReader
        text = "\n".join(p.extract_text() or "" for p in PdfReader(path).pages)
        if len(text.strip()) < 50:  # presque pas de texte : PDF scanné
            text = ocr_pdf(path)
    elif suffix == ".docx":
        from docx import Document
        doc = Document(path)
        lines = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                lines.extend(cell.text for cell in row.cells)
        text = "\n".join(lines)
    else:
        raise ValueError("Formats acceptés : PDF ou DOCX")
    if not text.strip():
        raise ValueError("Aucun texte trouvé, même avec l'OCR : scan illisible ?")
    return text


def split_sections(text: str) -> dict:
    """Range chaque ligne sous la dernière rubrique rencontrée."""
    sections = {"experiences": [], "formations": [], "autres": []}
    current = "autres"
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        title = normalize(line).strip(" :-•|")
        found = next((k for k, titles in SECTIONS.items() if title in titles), None)
        if found:
            current = found
        else:
            sections[current].append(line)
    return sections


def find_terms(text: str, dictionary: dict) -> list:
    norm = normalize(text)
    return [name for name, aliases in dictionary.items()
            if any(contains(norm, alias) for alias in aliases)]


def parse_cv(text: str) -> dict:
    sections = split_sections(text)
    return {
        "competences": find_terms(text, SKILLS),
        "experiences": sections["experiences"],
        "formations": sections["formations"],
        "langues": find_terms(text, LANGUAGES),
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage : python ai/cv_parser.py chemin/vers/cv.pdf")
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(parse_cv(read_cv(sys.argv[1])), ensure_ascii=False, indent=2))
