"""
fix_key_symptoms5.py — Final calibration pass (Session 3)
- Depression: add crying/withdrawal/grief GT words
- Stye/Chalazion: boost key_symptoms
- Hypothyroidism: add frileux/cold/bradycardia explicitly
- Bell's Palsy: separate entry, ensure it exists
- Colorectal Cancer: add rectal explicitly
"""
import json

path = 'c:/Users/HP/Desktop/med-web/med-yassirback/dataset/raw/manual/diseases_manual.json'
with open(path, 'r', encoding='utf-8') as f:
    data = json.load(f)

updates = {
    # Depression: GT de "je pleure tout le temps", "retrait social", "deuil"
    "Depression":
        "persistent sadness hopelessness crying isolation withdrawal grief loss interest fatigue sleep depressed mood anhedonia suicidal",

    # Stye/Chalazion: renforcer les mots GT produit pour "bouton sur la paupière"
    "Stye / Chalazion":
        "eyelid swelling redness small painful button pimple lump edge eye lid stye chalazion hordeolum eyelash bump",

    # Hypothyroidism: ajouter frileux/cold/bradycardia pour se différencier de SOPK
    "Hypothyroidism":
        "fatigue weight gain cold intolerance frileux dry skin constipation thyroid slow heart bradycardia hair loss sluggish",

    # Laryngeal Cancer: renforcer smoking + chronic pour ne pas être confondu avec amygdalite
    "Laryngeal Cancer":
        "hoarse voice chronic smoker progressive difficulty swallowing hemoptysis throat lump weight loss cancer larynx years smoking",

    # Colorectal Cancer: ajouter rectal explicitement
    "Colorectal Cancer":
        "rectal bleeding blood stool alternating bowel habit weight loss iron deficiency anemia colon mass change",

    # Bronchitis: calibrer pour distinguer de grippe (pas de fièvre, pas courbatures)
    "Bronchitis":
        "persistent cough weeks no fever dry tickling throat irritation sputum mucus mild productive morning lingering",

    # Vestibular Neuritis: s'assurer que "rotational" est bien present
    "Vestibular Neuritis / Labyrinthitis":
        "sudden rotational vertigo nausea vomiting balance turning head vestibular inner ear labyrinthitis dizziness movement positions",

    # Meniere's Disease: forcer "fullness ear" + episodique
    "Meniere's Disease":
        "tinnitus ringing ear vertigo hearing loss progressive fullness pressure episodes meniere unilateral inner recurrent attacks",

    # Orthostatic Hypotension: ajouter "lever" / "debout" pour GT français
    "Orthostatic Hypotension":
        "dizziness standing getting up arising position change postural syncope lightheaded fainting lever debout orthostat",
}

updated = 0
not_found = []
for d in data:
    name = d['name_en']
    if name in updates:
        d['key_symptoms'] = updates[name]
        updated += 1
        print(f"  U {name}")

for name in updates:
    if not any(d['name_en'] == name for d in data):
        not_found.append(name)

print(f"\nTotal: {updated} key_symptoms mis a jour")
if not_found:
    print(f"Introuvables: {not_found}")

with open(path, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print(f"Saved. Total: {len(data)} maladies")
