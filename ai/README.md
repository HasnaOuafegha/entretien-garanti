# Module IA et CV (tâche 2)

## Ce que fait le module
`CV (PDF/DOCX) -> texte -> profil -> vérification -> score par offre + explication`

| Fichier | Rôle |
|---|---|
| `cv_parser.py` | Lecture PDF/DOCX (OCR si scan), extraction : compétences, expériences, formations, langues |
| `verification.py` | Signale un CV suspect (ne rejette jamais tout seul) |
| `matching.py` | Score 0-100 : compétences, TF-IDF, embeddings |
| `evaluate.py` | Précision, rappel, F1, Precision@5 |
| `api_client.py` | Relie le module au backend |

## Étapes réalisées
1. Lecture du texte (pypdf, python-docx), OCR avec Tesseract pour les scans.
2. Extraction par dictionnaire et titres de rubriques : rien n'est inventé.
3. Vérification du CV par des règles.
4. Matching : couverture des compétences, TF-IDF + similarité cosinus, embeddings multilingues. Méthodes hybrides : 60 % compétences, 40 % texte.
5. Script d'évaluation et lien avec l'API.

## Installation (à la racine du projet)
    pip install -r backend/requirements.txt -r ai/requirements.txt
Scans seulement : installer Tesseract avec les langues `fra` et `eng`.

## Utilisation
    python ai/cv_parser.py uploads/mon_cv.pdf
    python ai/verification.py uploads/mon_cv.pdf
    python ai/matching.py uploads/mon_cv.pdf hybride
    python ai/evaluate.py uploads/eval/annotations.json
    python ai/api_client.py email@example.com

## Utiliser le module dans votre code
```python
import sys
sys.path.append("ai")  # depuis la racine du projet
from cv_parser import read_cv, parse_cv
from verification import check_cv
from matching import rank_jobs, load_jobs_csv

texte = read_cv("uploads/mon_cv.pdf")
profil = parse_cv(texte)   # competences, experiences, formations, langues
alerte = check_cv(texte)   # niveau, points, raisons
resultats = rank_jobs(texte, load_jobs_csv(), method="hybride")
# chaque résultat : job, score, explanation
# explanation : competences_communes, competences_manquantes,
#               couverture_competences, similarite_texte, methode
```
Méthodes : `competences`, `tfidf`, `hybride`, `embeddings`, `hybride_embeddings`.

## Membre 3 : offres et lettres
- Chaque offre doit avoir `title`, `description` et `required_skills` (séparées par des virgules).
- Ajouter les compétences nouvelles dans `SKILLS` (`cv_parser.py`).
- Pour la lettre : utiliser le texte du CV et `competences_communes`. Ne jamais présenter une compétence manquante comme acquise.
- `api_client.py` crée la candidature sans lettre : l'ajouter avec `PUT /applications/{id}` (champ `cover_letter`).
- Si `data/jobs.csv` change, mettre à jour les codes dans `annotations.json`.

## Membre 4 : interface et Docker
- Inscription : envoyer `accepte_conditions: true`. Après connexion : en-tête `Authorization: Bearer <token>`.
- Afficher `score`, `match_explanation` et les `raisons` de `check_cv`.
- Faire relire le profil extrait par le candidat, puis valider la lettre (`POST /applications/{id}/validate`).
- Tableau de bord : `GET /dashboard/`.
- Docker : installer `ai/requirements.txt` et Tesseract. Le modèle d'embeddings se télécharge au premier lancement (internet nécessaire).

## Résultats des tests
| Extraction (3 CV fictifs) | Précision | Rappel | F1 |
|---|---|---|---|
| Avant correction du dictionnaire | 1,00 | 0,88 | 0,94 |
| Après correction | 1,00 | 1,00 | 1,00 |

Precision@5 : 0,40 pour les 5 méthodes (maximum possible avec ce corrigé).
Liaison avec le backend (PostgreSQL) : CV envoyé, profil et candidature avec score enregistrés.
Un faux CV répétant « python » 30 fois est signalé « suspect ».

## Limites et travail restant
- Testé avec peu de CV, simples pour la plupart ; les 3 CV d'évaluation ont servi à corriger le dictionnaire.
- Évaluation sur 10 à 15 CV variés à faire ; les poids et seuils sont des choix de départ.
- L'upload du backend n'utilise pas l'OCR et ignore les tableaux Word (à voir avec le membre 1).
- L'OCR n'a pas été testé sur le PC du projet.
- L'extraction dépend du dictionnaire et des titres de rubriques.
