# inject_manual_to_chroma.py
# Injecte directement les maladies du dataset manuel dans ChromaDB
# Beaucoup plus rapide que de relancer build_dataset.py complet
# Usage: python inject_manual_to_chroma.py

import json
import os
import chromadb
from sentence_transformers import SentenceTransformer

MANUAL_JSON  = r"C:\Users\HP\Desktop\med-web\med-yassirback\dataset\raw\manual\diseases_manual.json"
CHROMA_PATH  = r"C:\Users\HP\Desktop\med-web\med-yassirback\chroma_db"
MODEL_NAME   = "intfloat/multilingual-e5-large"
COLLECTION   = "medical_common"

import sys; sys.stdout.reconfigure(encoding='utf-8')
print("=" * 60)
print("  Injection maladies manuelles -> ChromaDB")
print("=" * 60)

print("\n[1/4] Chargement du modèle d'embedding...")
model = SentenceTransformer(MODEL_NAME)

print("[2/4] Connexion ChromaDB...")
client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = client.get_or_create_collection(
    name=COLLECTION,
    metadata={"hnsw:space": "cosine"}
)

print(f"      Collection '{COLLECTION}' — {collection.count()} docs existants")

print("[3/4] Chargement dataset manuel...")
with open(MANUAL_JSON, "r", encoding="utf-8") as f:
    diseases = json.load(f)

print(f"      {len(diseases)} maladies dans le dataset manuel")

print("[4/4] Injection dans ChromaDB...")

added = updated = skipped = 0

for d in diseases:
    name_en = d.get("name_en", "").strip()
    name_fr = d.get("name_fr", "").strip()
    name_ar = d.get("name_ar", "").strip()

    if not name_en:
        skipped += 1
        continue

    # Construire le texte d'index (multilingue, très détaillé)
    symptoms_en = " ".join(d.get("symptoms_en", []))
    symptoms_fr = " ".join(d.get("symptoms_fr", []))
    key_symptoms = d.get("key_symptoms", "")
    description_en = d.get("description_en", "")
    description_fr = d.get("description_fr", "")

    index_text = (
        f"query: {name_en} {name_fr}. "
        f"Key symptoms: {key_symptoms}. "
        f"{description_en} {description_fr}. "
        f"EN: {symptoms_en}. FR: {symptoms_fr}."
    )

    # ID unique basé sur le nom
    doc_id = f"manual_{name_en.lower().replace(' ', '_').replace('/', '_')}"

    # Métadonnées
    metadata = {
        "name_en":      name_en,
        "name_fr":      name_fr,
        "name_ar":      name_ar,
        "category":     d.get("category", "général"),
        "specialist":   d.get("specialist", "médecin_généraliste"),
        "urgency":      d.get("urgency", "modéré"),
        "severity":     float(d.get("severity", 3)),
        "icd10":        d.get("icd10", ""),
        "key_symptoms":   key_symptoms,
        "symptoms_en":    symptoms_en[:400],
        "symptoms_fr":    symptoms_fr[:400],
        "description_en": description_en[:300],
        "description_fr": description_fr[:300],
        "source":         "manual_inject",
        "confidence":     0.95,
    }

    # Embedding
    embedding = model.encode(index_text, normalize_embeddings=True).tolist()

    # Vérifier si le doc existe déjà
    existing = collection.get(ids=[doc_id])
    if existing and existing["ids"]:
        collection.update(ids=[doc_id], embeddings=[embedding],
                          metadatas=[metadata], documents=[index_text])
        updated += 1
        print(f"  U {name_en} ({name_fr})")
    else:
        collection.add(ids=[doc_id], embeddings=[embedding],
                       metadatas=[metadata], documents=[index_text])
        added += 1
        print(f"  + {name_en} ({name_fr})")

print(f"\n{'='*60}")
print(f"  Résultat: {added} ajoutées, {updated} mises à jour, {skipped} ignorées")
print(f"  Total ChromaDB: {collection.count()} documents")
print(f"{'='*60}")
print("\nDone! Redémarre le serveur Django pour prendre en compte les changements.")
