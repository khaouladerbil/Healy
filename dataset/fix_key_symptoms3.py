"""
fix_key_symptoms3.py — Corrections ciblées basées sur les traductions Google Translate réelles
"""
import json

path = 'c:/Users/HP/Desktop/med-web/med-yassirback/dataset/raw/manual/diseases_manual.json'
with open(path, 'r', encoding='utf-8') as f:
    data = json.load(f)

updates = {
    # PTSD : Google Translate produit "I jump" (pas "startle") pour "je sursaute"
    # "nightmares" ✓, "flashbacks" ✓, "avoid" ✓, "jump" (nouveau)
    "PTSD":
        "flashbacks nightmares jump avoid trauma anxiety stress intrusion triggers event accident",

    # Panic Disorder : "dying" (pas "death") pour "impression de mourir"
    # "palpitations" ✓, "fear" ✓, "sudden" ✓, "attack" ✓
    "Panic Disorder":
        "panic fear sudden attack palpitations sweating trembling dizziness dying intense recurring anxiety",

    # Arrhythmia : "rapid palpitations" ✓, "dizziness" ✓ — renforcer la distinction
    "Arrhythmia":
        "palpitations rapid irregular heartbeat racing flutter fainting syncope dizziness chest rhythm",

    # Allergic Rhinitis : "sneezing" ✓, "itchy" ✓, "no fever" — Google Translate: "no fever"
    "Allergic Rhinitis":
        "sneezing runny itchy watery nasal congestion allergy pollen dust no fever eyes throat",

    # SOPK : Google Translate: "irregular cycles acne excessive facial hair weight gain"
    # Ajouter mots TRÈS spécifiques au SOPK vs Diabète
    "Polycystic Ovary Syndrome":
        "irregular cycles acne facial hair weight gain ovarian cysts infertility hormones polycystic hirsutism",

    # Gout : Google Translate: "big toe red swollen hot painful sudden night"
    "Gout":
        "big toe joint red swollen hot painful sudden night attack uric gout ankle crystal",

    # Mononucleosis : "swollen lymph nodes cervical" ✓, "extreme fatigue" ✓
    "Mononucleosis":
        "lymph nodes swollen cervical sore throat extreme fatigue fever spleen mono epstein tonsils",

    # Fibromyalgia : "widespread pain muscle fatigue sleep tender" — garder cohérent
    "Fibromyalgia":
        "widespread pain muscle fatigue sleep tender fog concentration stiffness headaches chronic diffuse",

    # Lung Cancer : "smoker" cle pour distinguer de TB/Pneumonie
    "Lung Cancer":
        "cough blood hemoptysis chest pain weight loss smoker hoarse fatigue persistent cancer",

    # Cataract : "blurred cloudy vision" ✓ — renforcer mots visuels
    "Cataract":
        "blurred cloudy vision glare halos colors night driving progressive double reading lens",

    # Insomnia : distinguer de Fibromyalgie — focus sur le sommeil pur
    "Insomnia":
        "sleep falling asleep staying asleep waking early insomnia fatigue concentration tired bed",

    # Sleep Apnea
    "Sleep Apnea":
        "snoring breathing pauses sleepiness morning headache fatigue dry mouth apnea night gasping",

    # Burnout — "exhaustion work cynicism"
    "Burnout":
        "exhaustion work fatigue cynicism performance isolation inefficiency emotional detachment burnout",
}

updated = 0
not_found = []
for d in data:
    name = d['name_en']
    if name in updates:
        d['key_symptoms'] = updates[name]
        updated += 1
        print(f"  ✓ {name}")

for name in updates:
    if not any(d['name_en'] == name for d in data):
        not_found.append(name)

print(f"\nTotal: {updated} mis à jour")
if not_found:
    print(f"Introuvables: {not_found}")

with open(path, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print("Saved.")
