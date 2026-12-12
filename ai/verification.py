"""Signale un CV suspect. Ce n'est PAS une preuve de fraude : un humain décide.

    python ai/verification.py uploads/mon_cv.pdf
"""
import re
import sys
from datetime import date

from cv_parser import SKILLS, normalize, parse_cv, read_cv

INJECTIONS = [r"ignore (all |the )?(previous|above) instructions",
              r"ignore[zr]? les instructions", r"classe[zr]? ce (cv|candidat) en premier",
              r"give this (cv|candidate) (the )?(highest|maximum) score"]


def check_cv(text: str) -> dict:
    norm = normalize(text)
    profile = parse_cv(text)
    alerts = []  # (points, raison)

    if not re.search(r"[\w.+-]+@[\w-]+\.\w+", text):
        alerts.append((1, "Aucune adresse e-mail"))
    if not profile["experiences"] and not profile["formations"]:
        alerts.append((2, "Ni rubrique expérience ni formation (est-ce bien un CV ?)"))
    if any(re.search(p, norm) for p in INJECTIONS):
        alerts.append((3, "Texte qui tente de manipuler une IA"))

    # Bourrage de mots-clés : la même compétence répétée de nombreuses fois
    for name, aliases in SKILLS.items():
        n = sum(len(re.findall(rf"(?<![\w+#]){re.escape(a)}(?![\w+#])", norm)) for a in aliases)
        if n > 8:
            alerts.append((2, f"« {name} » répété {n} fois"))
    if len(profile["competences"]) > 20 and len(profile["experiences"]) < 3:
        alerts.append((2, "Beaucoup de compétences mais presque aucune expérience"))

    # Dates impossibles dans les expériences
    for line in profile["experiences"]:
        for start, end in re.findall(r"\b((?:19|20)\d{2})\s*[-–]\s*((?:19|20)\d{2})\b", line):
            if int(start) > int(end) or int(start) > date.today().year:
                alerts.append((2, f"Dates incohérentes : {start}-{end}"))

    points = sum(p for p, _ in alerts)
    level = "suspect" if points >= 3 else "à vérifier" if points else "rien à signaler"
    return {"niveau": level, "points": points, "raisons": [r for _, r in alerts]}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage : python ai/verification.py chemin/vers/cv.pdf")
    sys.stdout.reconfigure(encoding="utf-8")
    print(check_cv(read_cv(sys.argv[1])))
