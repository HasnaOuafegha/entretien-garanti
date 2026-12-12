"""Évaluation : qualité de l'extraction et comparaison des méthodes de matching.

    python ai/evaluate.py uploads/eval/annotations.json

Format (annotations faites à la main par toi) :
[{"cv": "cv01.pdf", "competences": ["Python", "SQL"], "offres_pertinentes": ["R001", "R002"]}]
Les CV sont dans le même dossier que le fichier.
"""
import json
import sys
from pathlib import Path

from cv_parser import normalize, parse_cv, read_cv
from matching import load_jobs_csv, rank_jobs

K = 5


def main(path: Path) -> None:
    cases = json.loads(path.read_text(encoding="utf-8-sig"))
    jobs = load_jobs_csv()
    tp = fp = fn = 0
    methods = {m: [] for m in ("competences", "tfidf", "hybride",
                              "embeddings", "hybride_embeddings")}

    for case in cases:
        text = read_cv(str(path.parent / case["cv"]))
        found = {normalize(s) for s in parse_cv(text)["competences"]}
        truth = {normalize(s) for s in case["competences"]}
        tp += len(found & truth)   # bien trouvées
        fp += len(found - truth)   # trouvées à tort
        fn += len(truth - found)   # oubliées

        relevant = set(case["offres_pertinentes"])
        for method, values in methods.items():
            top = rank_jobs(text, jobs, method)[:K]
            values.append(sum(r["job"]["job_id"] in relevant for r in top) / K)

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
    print(f"Extraction des compétences : précision={precision:.2f} rappel={recall:.2f} F1={f1:.2f}")
    for method, values in methods.items():
        print(f"Precision@{K} {method:18s}: {sum(values) / len(values):.2f}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage : python ai/evaluate.py uploads/eval/annotations.json")
    main(Path(sys.argv[1]))
