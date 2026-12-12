"""Score de correspondance CV / offre (0 à 100) avec explication.

    python ai/matching.py uploads/mon_cv.pdf
"""
import csv
import sys
from functools import lru_cache
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from cv_parser import SKILLS, contains, normalize, parse_cv, read_cv

STOPWORDS = """a au aux avec ce ces dans de des du elle en et il je la le les leur
mais ne nous on ou par pas pour qu que qui sa se ses son sur un une vos votre vous
and the of to in for with""".split()

SKILL_WEIGHT = 0.6  # poids des compétences ; le reste va au texte (TF-IDF)


def job_skills(job: dict) -> list:
    raw = job.get("required_skills") or job.get("skills") or ""
    return [s.strip() for s in raw.split(",") if s.strip()]


def job_text(job: dict) -> str:
    return " ".join([job.get("title") or "", job.get("description") or "",
                     " ".join(job_skills(job))])


def text_similarities(cv_text: str, jobs: list) -> list:
    """Similarité cosinus entre le vecteur TF-IDF du CV et celui de chaque offre."""
    docs = [normalize(cv_text)] + [normalize(job_text(j)) for j in jobs]
    matrix = TfidfVectorizer(stop_words=STOPWORDS, ngram_range=(1, 2),
                             sublinear_tf=True).fit_transform(docs)
    return cosine_similarity(matrix[0:1], matrix[1:])[0]


MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"  # FR, AR, EN


@lru_cache(maxsize=1)
def load_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL)  # téléchargé au premier lancement


def embed(text: str):
    """Le modèle ne lit que des textes courts : on découpe, puis on moyenne."""
    words = text.split()
    chunks = [" ".join(words[i:i + 80]) for i in range(0, len(words), 80)] or [""]
    return load_model().encode(chunks, normalize_embeddings=True).mean(axis=0)


def embedding_similarities(cv_text: str, jobs: list) -> list:
    """Compare le sens des textes, même quand les mots sont différents."""
    vectors = [embed(job_text(j)) for j in jobs]
    sims = cosine_similarity([embed(cv_text)], vectors)[0]
    return [min(max(float(s), 0.0), 1.0) for s in sims]


def has_skill(skill: str, cv_text: str, profile_skills: set) -> bool:
    name = normalize(skill)
    aliases = next((a for k, a in SKILLS.items() if normalize(k) == name), [name])
    return name in profile_skills or any(contains(cv_text, a) for a in aliases)


def rank_jobs(cv_text: str, jobs: list, method: str = "hybride") -> list:
    """method : competences, tfidf, hybride, embeddings ou hybride_embeddings."""
    if not jobs:
        return []
    norm_cv = normalize(cv_text)
    profile = {normalize(s) for s in parse_cv(cv_text)["competences"]}
    similarities = (embedding_similarities if "embeddings" in method
                    else text_similarities)(cv_text, jobs)
    results = []
    for job, similarity in zip(jobs, similarities):
        required = job_skills(job)
        common = [s for s in required if has_skill(s, norm_cv, profile)]
        coverage = len(common) / len(required) if required else None

        if method in ("tfidf", "embeddings") or coverage is None:
            score = similarity
        elif method == "competences":
            score = coverage
        else:
            score = SKILL_WEIGHT * coverage + (1 - SKILL_WEIGHT) * similarity

        results.append({
            "job": job,
            "score": round(float(score) * 100, 1),
            "explanation": {
                "competences_communes": common,
                "competences_manquantes": [s for s in required if s not in common],
                "couverture_competences": None if coverage is None else round(coverage * 100, 1),
                "similarite_texte": round(float(similarity) * 100, 1),
                "methode": method,
            },
        })
    return sorted(results, key=lambda r: r["score"], reverse=True)


def load_jobs_csv(path=None) -> list:
    path = path or Path(__file__).resolve().parents[1] / "data" / "jobs.csv"
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit("Usage : python ai/matching.py chemin/vers/cv.pdf [methode]")
    method = sys.argv[2] if len(sys.argv) == 3 else "hybride"
    sys.stdout.reconfigure(encoding="utf-8")
    for r in rank_jobs(read_cv(sys.argv[1]), load_jobs_csv(), method)[:5]:
        e = r["explanation"]
        print(f"{r['score']:5.1f}  {r['job']['title']} ({r['job']['company']})")
        print(f"       communes  : {', '.join(e['competences_communes']) or '-'}")
        print(f"       manquantes: {', '.join(e['competences_manquantes']) or '-'}")
