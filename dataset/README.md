# dataset

Dossier contenant les scripts de construction et de traitement du dataset médical utilisé par le module de diagnostic IA.

## Rôle

Ce dossier regroupe tous les scripts Python permettant de :
- Collecter et agréger des données médicales depuis différentes sources (Hugging Face, Kaggle, MedQuad, ICD-10, MedlinePlus)
- Nettoyer et normaliser les données (maladies, symptômes, spécialistes)
- Injecter les données dans ChromaDB pour la recherche vectorielle RAG
- Vérifier la qualité et la couverture du dataset

## Structure

```
dataset/
├── raw/                    # Données brutes téléchargées (non committées)
│   ├── huggingface/
│   ├── kaggle/
│   ├── icd10/
│   ├── medquad/
│   └── manual/
├── processed/              # Données transformées (non committées)
│   ├── diseases.json       # Dataset final des maladies
│   └── specialists.json    # Mapping maladies → spécialistes
├── training/               # Scripts d'ingestion dans ChromaDB
│   ├── ingest_to_chroma.py
│   ├── clean_dataset.py
│   └── test_reliability.py
├── build_dataset.py        # Script principal de construction
├── inject_manual_to_chroma.py
└── generate_icd10.py
```

## Utilisation

```bash
# Construire le dataset depuis les sources brutes
python dataset/build_dataset.py

# Injecter dans ChromaDB
python dataset/training/ingest_to_chroma.py

# Tester la fiabilité
python dataset/training/test_reliability.py
```

> Les dossiers `raw/` et `processed/` sont dans le `.gitignore` car trop volumineux.
