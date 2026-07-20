# diagnostic_ai

Module Django de diagnostic médical assisté par IA — le cœur intelligent de la plateforme Healy.

## Rôle

Ce module implémente un pipeline RAG (Retrieval-Augmented Generation) pour :
- Analyser les symptômes décrits par un patient
- Rechercher les maladies les plus probables via ChromaDB (base vectorielle)
- Générer une réponse médicale enrichie via Google Gemini
- Recommander les spécialistes médicaux appropriés
- Évaluer le niveau d'urgence de la situation

## Architecture

```
diagnostic_ai/
├── infrastructure/
│   ├── embeddings/         # Génération d'embeddings texte
│   └── vector_db/          # Interface ChromaDB
├── services/
│   ├── rag_service.py          # Pipeline RAG principal
│   ├── chroma_service.py       # Recherche vectorielle
│   ├── gemini_service.py       # Appels à l'API Gemini
│   ├── reranker.py             # Re-classement des résultats
│   ├── scoring.py              # Scoring des maladies candidates
│   ├── clinical_rules.py       # Règles cliniques de validation
│   ├── urgency_service.py      # Évaluation du niveau d'urgence
│   ├── doctor_recommender.py   # Recommandation de spécialiste
│   ├── medical_validator.py    # Validation médicale des résultats
│   └── cache_service.py        # Cache des requêtes fréquentes
├── models.py               # Modèle DiagnosticSession (historique)
├── views.py                # Endpoint REST du diagnostic
├── serializers.py
└── urls.py
```

## Pipeline de diagnostic

1. Le patient décrit ses symptômes en langage naturel
2. Les symptômes sont encodés en vecteurs (embeddings)
3. ChromaDB recherche les maladies les plus similaires
4. Un reranker affine le classement
5. Les règles cliniques valident la cohérence médicale
6. Gemini génère une explication claire et des recommandations
7. Le niveau d'urgence est calculé
8. Le spécialiste approprié est recommandé

## Endpoints

- `POST /api/diagnostic/` — lancer un diagnostic IA
- `GET /api/diagnostic/history/` — historique des diagnostics du patient

## Variables d'environnement requises

```env
GEMINI_API_KEY=your-google-gemini-api-key
```
