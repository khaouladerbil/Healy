"""
fix_key_symptoms2.py — Corrige les key_symptoms pour les cas échoués au test
"""
import json

path = 'c:/Users/HP/Desktop/med-web/med-yassirback/dataset/raw/manual/diseases_manual.json'
with open(path, 'r', encoding='utf-8') as f:
    data = json.load(f)

updates = {
    # PTSD — Google Translate produit ces mots exacts depuis le français
    "PTSD":
        "flashbacks nightmares startle avoid trauma anxiety stress hypervigilance intrusion triggers",

    # Panic Disorder — distinguer de l'infarctus : "fear" "panic" "sudden" clés
    "Panic Disorder":
        "panic fear sudden palpitations sweating trembling dizziness dying breathless attack recurring",

    # Arrhythmia — palpitations rapides, irrégulières
    "Arrhythmia":
        "palpitations irregular heartbeat rapid pulse racing heart flutter dizziness fainting chest",

    # Allergic Rhinitis — distinguer de la grippe : pas de fièvre, éternuements, yeux
    "Allergic Rhinitis":
        "sneezing runny nose itchy eyes watery nasal congestion allergy pollen dust no fever",

    # Gout — orteil rouge gonflé, uric acid
    "Gout":
        "big toe joint red swollen hot painful gout uric acid sudden night attack",

    # Mononucleosis — ganglions cervicaux, fièvre, fatigue extrême
    "Mononucleosis":
        "lymph nodes swollen cervical throat fatigue extreme fever sore throat spleen mono epstein",

    # PCOS / SOPK — cycles irréguliers, acné, pilosité
    "Polycystic Ovary Syndrome":
        "irregular periods acne hirsutism hair face weight gain ovarian cysts infertility hormones",

    # Fibromyalgia — douleurs diffuses + fatigue + sommeil
    "Fibromyalgia":
        "widespread pain muscle fatigue sleep tender points fog concentration stiffness headaches",

    # Lung Cancer — fumeur, hémoptysie
    "Lung Cancer":
        "cough blood hemoptysis chest pain weight loss smoker hoarse fatigue persistent cough",

    # Cataract — vision floue progressive
    "Cataract":
        "blurred cloudy vision glare halos colors night driving double reading progressive",

    # Mononculeosis — si elle existe sous autre nom
    "Infectious Mononucleosis":
        "lymph nodes swollen cervical throat fatigue extreme fever sore throat spleen mono epstein",
}

updated = 0
not_found = []
for d in data:
    name = d['name_en']
    if name in updates:
        d['key_symptoms'] = updates[name]
        updated += 1
        print(f"  ✓ Updated: {name}")

for name in updates:
    if not any(d['name_en'] == name for d in data):
        not_found.append(name)

print(f"\nTotal updated: {updated}")
if not_found:
    print(f"Not found in dataset: {not_found}")

with open(path, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print("Saved.")
