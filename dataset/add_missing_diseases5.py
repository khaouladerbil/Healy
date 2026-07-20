"""
add_missing_diseases5.py — Batch 5 : 6 maladies manquantes (test_200 failures)
- Plantar Fasciitis (Fasciite plantaire)
- Mastodynia / Breast Tenderness (Mastodynie / Tension mammaire)
- Peritonitis (Péritonite)
- Osteoporosis (Ostéoporose)
- Alcohol Use Disorder (Alcoolisme / Dépendance à l'alcool) — si absent
- Vaginal Candidiasis check / fix
"""
import json

path = 'c:/Users/HP/Desktop/med-web/med-yassirback/dataset/raw/manual/diseases_manual.json'
with open(path, 'r', encoding='utf-8') as f:
    data = json.load(f)

existing = {d['name_en'] for d in data}

new_diseases = [
    {
        "name_en": "Plantar Fasciitis",
        "name_fr": "Fasciite plantaire",
        "key_symptoms": "plantar fasciitis heel pain first step morning sharp stabbing pain sole foot arch walk running overuse",
        "type": "disease",
        "specialty": "orthopedics",
        "urgency": "low"
    },
    {
        "name_en": "Mastodynia / Breast Tenderness",
        "name_fr": "Mastodynie / Tension mammaire",
        "key_symptoms": "breast pain tenderness cyclical premenstrual swollen breasts hormonal bilateral breast discomfort mastalgia",
        "type": "disease",
        "specialty": "gynecology",
        "urgency": "low"
    },
    {
        "name_en": "Peritonitis",
        "name_fr": "Péritonite",
        "key_symptoms": "peritonitis board rigid abdomen diffuse abdominal pain guarding rebound tenderness fever sepsis acute abdomen perforation",
        "type": "disease",
        "specialty": "surgery",
        "urgency": "critical"
    },
    {
        "name_en": "Osteoporosis",
        "name_fr": "Ostéoporose",
        "key_symptoms": "osteoporosis bone density fracture minimal trauma vertebral fracture wrist fracture hip fracture menopause calcium bisphosphonate dexa scan",
        "type": "disease",
        "specialty": "rheumatology",
        "urgency": "low"
    },
    {
        "name_en": "Alcohol Use Disorder",
        "name_fr": "Alcoolisme / Dépendance à l'alcool",
        "key_symptoms": "alcohol dependence drink daily tremors morning withdrawal cant stop drinking addiction cirrhosis liver damage drunk alcohol use disorder",
        "type": "disease",
        "specialty": "psychiatry",
        "urgency": "moderate"
    },
    {
        "name_en": "Fatty Liver Disease",
        "name_fr": "Stéatose hépatique / NAFLD",
        "key_symptoms": "fatty liver steatosis nafld nash right upper quadrant discomfort overweight diabetes elevated liver enzymes transaminases echography",
        "type": "disease",
        "specialty": "gastroenterology",
        "urgency": "low"
    },
    {
        "name_en": "Pericardial Effusion",
        "name_fr": "Épanchement péricardique",
        "key_symptoms": "pericardial effusion fluid around heart tamponade dyspnea muffled heart sounds jugular distension paradoxical pulse echo",
        "type": "disease",
        "specialty": "cardiology",
        "urgency": "moderate"
    },
    {
        "name_en": "Ovarian Torsion",
        "name_fr": "Torsion ovarienne",
        "key_symptoms": "ovarian torsion sudden pelvic pain vomiting nausea emergency unilateral severe twisting ovary",
        "type": "disease",
        "specialty": "gynecology",
        "urgency": "critical"
    },
]

added = 0
skipped = 0
for d in new_diseases:
    if d['name_en'] in existing:
        print(f"  ~ Existe deja: {d['name_en']}")
        skipped += 1
    else:
        data.append(d)
        print(f"  + {d['name_en']}")
        added += 1

print(f"\nTotal: {added} ajoutees, {skipped} ignorees")

with open(path, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print(f"Saved. Total: {len(data)} maladies")
