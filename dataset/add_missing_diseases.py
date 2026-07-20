"""
Ajoute Arythmie, Rhinite allergique, Goutte, Mononucléose au dataset manuel
"""
import json

path = 'c:/Users/HP/Desktop/med-web/med-yassirback/dataset/raw/manual/diseases_manual.json'
with open(path, 'r', encoding='utf-8') as f:
    data = json.load(f)

existing = {d['name_en'] for d in data}

new_diseases = [
    {
        "id": 1001,
        "name_en": "Arrhythmia",
        "name_fr": "Arythmie cardiaque",
        "name_ar": "اضطراب نظم القلب",
        "category": "cardiologie",
        "specialist": "cardiologue",
        "urgency": "urgent",
        "severity": 7,
        "icd10": "I49.9",
        "key_symptoms": "palpitations irregular heartbeat rapid pulse racing heart flutter dizziness fainting chest breathless",
        "symptoms_en": ["palpitations", "irregular heartbeat", "rapid pulse", "racing heart", "dizziness", "fainting", "chest discomfort", "shortness of breath", "fatigue"],
        "symptoms_fr": ["palpitations", "rythme cardiaque irrégulier", "pouls rapide", "cœur qui s'emballe", "vertiges", "syncope", "gêne thoracique", "essoufflement", "fatigue"],
        "symptoms_ar": ["خفقان القلب", "عدم انتظام ضربات القلب", "نبض سريع", "دوخة", "إغماء"],
        "description_en": "Arrhythmia is an irregular heart rhythm — too fast, too slow, or erratic. Can cause palpitations, dizziness, and fainting.",
        "description_fr": "Trouble du rythme cardiaque : le cœur bat trop vite, trop lentement ou de façon irrégulière. Peut provoquer palpitations, vertiges et syncope.",
        "precautions_en": ["Avoid caffeine and stimulants", "Monitor heart rate", "Take prescribed medications", "Avoid intense exertion"],
        "precautions_fr": ["Éviter caféine et stimulants", "Surveiller le pouls", "Prendre les médicaments prescrits", "Éviter l'effort intense"],
        "source": "manual",
        "confidence": 0.95
    },
    {
        "id": 1002,
        "name_en": "Allergic Rhinitis",
        "name_fr": "Rhinite allergique",
        "name_ar": "التهاب الأنف التحسسي",
        "category": "allergologie",
        "specialist": "allergologue",
        "urgency": "faible",
        "severity": 2,
        "icd10": "J30.1",
        "key_symptoms": "sneezing runny nose itchy eyes watery nasal congestion allergy pollen dust no fever stuffy",
        "symptoms_en": ["sneezing", "runny nose", "itchy eyes", "watery eyes", "nasal congestion", "itchy throat", "no fever", "allergy"],
        "symptoms_fr": ["éternuements", "nez qui coule", "yeux qui piquent", "yeux larmoyants", "nez bouché", "démangeaisons gorge", "sans fièvre", "allergie"],
        "symptoms_ar": ["عطاس", "سيلان الأنف", "حكة في العيون", "احتقان أنفي", "حساسية"],
        "description_en": "Allergic rhinitis (hay fever) causes nasal symptoms triggered by allergens like pollen, dust, or pet dander. No fever.",
        "description_fr": "La rhinite allergique (rhume des foins) provoque des symptômes nasaux déclenchés par des allergènes : pollen, poussière, animaux. Pas de fièvre.",
        "precautions_en": ["Avoid known allergens", "Use antihistamines", "Keep windows closed during pollen season", "Use air purifiers"],
        "precautions_fr": ["Éviter les allergènes", "Utiliser des antihistaminiques", "Garder les fenêtres fermées en saison pollinique"],
        "source": "manual",
        "confidence": 0.95
    },
    {
        "id": 1003,
        "name_en": "Gout",
        "name_fr": "Goutte",
        "name_ar": "النقرس",
        "category": "rhumatologie",
        "specialist": "rhumatologue",
        "urgency": "modéré",
        "severity": 5,
        "icd10": "M10.9",
        "key_symptoms": "big toe joint red swollen hot painful gout uric acid sudden attack night ankle",
        "symptoms_en": ["big toe pain", "joint redness", "swelling", "extreme tenderness", "warmth", "sudden onset", "night pain", "uric acid"],
        "symptoms_fr": ["douleur gros orteil", "rougeur articulaire", "gonflement", "sensibilité extrême", "chaleur", "début soudain", "douleur nocturne", "acide urique"],
        "symptoms_ar": ["ألم إبهام القدم", "احمرار المفصل", "تورم", "ألم شديد مفاجئ"],
        "description_en": "Gout is a form of arthritis caused by uric acid crystal deposits in joints. Classically affects the big toe with sudden, intense pain, redness and swelling.",
        "description_fr": "La goutte est une arthrite due aux cristaux d'acide urique dans les articulations. Classiquement : douleur intense et soudaine au gros orteil, rouge, gonflé, chaud.",
        "precautions_en": ["Avoid purine-rich foods (red meat, seafood)", "Limit alcohol", "Stay hydrated", "Take anti-inflammatory medications"],
        "precautions_fr": ["Éviter aliments riches en purines (viande rouge, fruits de mer)", "Limiter l'alcool", "Bien s'hydrater"],
        "source": "manual",
        "confidence": 0.95
    },
    {
        "id": 1004,
        "name_en": "Mononucleosis",
        "name_fr": "Mononucléose infectieuse",
        "name_ar": "كثرة الوحيدات العدوائية",
        "category": "infectiologie",
        "specialist": "médecin_généraliste",
        "urgency": "modéré",
        "severity": 5,
        "icd10": "B27.0",
        "key_symptoms": "lymph nodes swollen cervical sore throat fatigue extreme fever spleen mono epstein barr tonsils",
        "symptoms_en": ["swollen lymph nodes", "sore throat", "extreme fatigue", "fever", "enlarged spleen", "tonsillitis", "headache", "loss of appetite"],
        "symptoms_fr": ["ganglions cervicaux gonflés", "mal de gorge", "fatigue extrême", "fièvre", "rate gonflée", "angine", "maux de tête", "perte d'appétit"],
        "symptoms_ar": ["تضخم الغدد الليمفاوية", "التهاب الحلق", "تعب شديد", "حمى", "تضخم الطحال"],
        "description_en": "Infectious mononucleosis (kissing disease) is caused by Epstein-Barr virus. Main symptoms: very swollen cervical lymph nodes, extreme fatigue, high fever, severe sore throat.",
        "description_fr": "La mononucléose infectieuse (maladie du baiser) est due au virus Epstein-Barr. Symptômes : ganglions cervicaux très gonflés, fatigue intense, forte fièvre, angine sévère.",
        "precautions_en": ["Rest", "Avoid contact sports (spleen risk)", "Stay hydrated", "Avoid alcohol"],
        "precautions_fr": ["Repos", "Éviter les sports de contact (risque rate)", "S'hydrater", "Éviter l'alcool"],
        "source": "manual",
        "confidence": 0.95
    },
]

added = 0
for d in new_diseases:
    if d['name_en'] not in existing:
        data.append(d)
        added += 1
        print(f"  + Added: {d['name_en']}")
    else:
        print(f"  ~ Already exists: {d['name_en']}")

print(f"\nTotal added: {added} | Total in dataset: {len(data)}")

with open(path, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print("Saved.")
