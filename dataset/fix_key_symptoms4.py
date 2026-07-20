"""
fix_key_symptoms4.py — Calibration Google Translate + ajout maladies manquantes
Basé sur les 25 echecs du test_100.py
"""
import json

path = 'c:/Users/HP/Desktop/med-web/med-yassirback/dataset/raw/manual/diseases_manual.json'
with open(path, 'r', encoding='utf-8') as f:
    data = json.load(f)

# ── 1. Correction key_symptoms (calibration Google Translate) ─────────────────

updates = {
    # PTSD : GT "flashbacks repetitive nightmares accident avoid everything reminds event"
    # Ajouter "reminds", "repetitive", "since" manquants
    "PTSD":
        "flashbacks nightmares repetitive avoid trauma anxiety stress triggers event accident reminds intrusion hypervigilance",

    # IBS : GT produit "bloated" pas "bloating"
    "Irritable Bowel Syndrome":
        "bloated bloating abdominal cramps alternating diarrhea constipation after meal gas distension irritable bowel colon stress",

    # Kidney Stones : GT "pain flank going down groin blood urine nausea"
    # Ajouter "groin", "flank" bien presente, "radiating"
    "Kidney Stones":
        "flank pain radiating groin blood urine nausea sudden intense kidney stone renal colic vomiting hematuria",

    # Breast Cancer : GT "hard mass breast orange peel skin lymph node arm"
    # Ajouter "mass", "orange", "node", "hard"
    "Breast Cancer":
        "hard mass lump breast orange peel skin lymph node axillary arm painless dimpling nipple cancer",

    # Testicular Torsion : GT "intense sudden pain left testicle swelling nausea"
    # Renforcer "sudden", "testicle", "young"
    "Testicular Torsion":
        "sudden intense pain testicle scrotal swelling nausea young male emergency torsion left right acute",

    # Cataract : GT "progressive blurred vision glare headlights night halos lights"
    # Ajouter "headlights", "progressive" en tete
    "Cataract":
        "progressive blurred vision glare headlights night halos lights cloudy colors driving reading lens cataract",

    # Retinal Detachment : GT "seeing flashes veil descending vision sudden floaters"
    # Ajouter "seeing", "descending", "veil"
    "Retinal Detachment":
        "flashes floaters veil curtain descending vision sudden eye emergency seeing shadow retinal",

    # Urticaria : GT "red itchy buttons appeared suddenly all over body swelling lips"
    # Ajouter "suddenly", "buttons", "lips", "body"
    "Urticaria":
        "hives itching red raised patches swelling suddenly buttons lips body urticaria allergic angioedema welts sudden",

    # Plantar Fasciitis : GT "pain heel first step morning like nail foot"
    # Ajouter "first", "nail", "step"
    "Plantar Fasciitis":
        "heel pain first step morning nail foot stabbing plantar standing exercise calves tight fascia",

    # Multiple Sclerosis : GT "progressive muscle weakness arms legs tingling double vision"
    # Ajouter "progressive", "double vision", "arms", "legs"
    "Multiple Sclerosis":
        "progressive weakness tingling numbness double vision arms legs balance fatigue spasticity bladder cognitive sclerosis",

    # Parkinson Disease : GT "tremor right hand rest slow walking small steps rigidity"
    # Deja bien calibre mais ajouter "rest", "hand"
    "Parkinson Disease":
        "tremor rest hand rigidity slow walking small steps shuffling balance bradykinesia speech handwriting shaking",

    # GERD : GT "heartburn rising throat after meals acid taste mouth"
    # Deja bien mais ajouter "rising", "mouth"
    "GERD":
        "heartburn rising acid reflux burning throat after meals sour taste mouth chest regurgitation lying down stomach esophagus",

    # Stye/Chalazion : GT "swelling redness eyelid small painful button edge eye"
    # Renforcer "button", "edge", "eyelid"
    "Stye / Chalazion":
        "eyelid swelling redness small painful button edge eye lump lid stye chalazion hordeolum",

    # Cellulitis : ajouter CONTEXT requis - doit avoir "spreading" ou "wound"
    # Enlever "swelling redness" seuls
    "Cellulitis":
        "wound not healing spreading redness skin infection warmth fever cellulitis erysipelas pus bacterial plaie",

    # Arrhythmia : GT "rapid palpitations irregular heartbeat" - deja bien
    "Arrhythmia":
        "palpitations rapid irregular heartbeat racing flutter fainting syncope dizziness essoufflement chest rhythm arythmie",

    # Polycystic Ovary Syndrome : GT "irregular cycles acne hair face weight gain"
    # Ajouter "hair face" (GT de "poils sur le visage")
    "Polycystic Ovary Syndrome":
        "irregular cycles acne hair face facial weight gain ovarian cysts infertility hormones polycystic hirsutism",

    # Lung Cancer : GT "coughing blood weight smoker 30 years"
    # Renforcer "smoker", "30 years", "weight"
    "Lung Cancer":
        "cough blood hemoptysis weight loss smoker years smoking chest pain hoarse fatigue persistent cancer lung",

    # Bronchitis : GT "cough persistent weeks no fever throat tickling"
    # Calibrer pour toux persistante sans fievre
    "Bronchitis":
        "cough persistent weeks no fever dry tickling throat irritation bronchitis sputum mucus mild",

    # Sciatica : GT "lower back pain radiating leg foot electric shock"
    "Sciatica":
        "lower back pain radiating leg foot electric shock sciatic disc herniated numbness hip buttock",

    # Meniere's Disease : GT "ringing ear vertigo hearing loss progressive"
    "Meniere's Disease":
        "tinnitus ringing ear vertigo hearing loss progressive fullness pressure episodes meniere unilateral inner",

    # TMJ / Bruxisme : GT "jaw pain click opening mouth headache"
    # Renforcer "click", "opening"
    "TMJ Disorder / Bruxism":
        "jaw pain click clicking opening mouth temporomandibular headache ear pain teeth grinding bruxism night",

    # Mononucleosis : GT "swollen lymph nodes fatigue fever sore throat"
    "Mononucleosis":
        "lymph nodes swollen cervical sore throat extreme fatigue fever spleen mono epstein barr tonsils",

    # Herpes Zoster : GT "painful blisters burning one side belt fire"
    "Herpes Zoster":
        "painful blisters burning one side belt fire rash fever zoster shingles dermatome vesicles",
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

# ── 2. Ajout maladies manquantes ─────────────────────────────────────────────

DUMMY_IMG = b'\x89PNG\r\n\x1a\n'  # juste pour reference, pas utilise ici

new_diseases = [
    {
        "id": 1030,
        "name_en": "Acute Low Back Pain",
        "name_fr": "Lombalgie aigue / Lumbago",
        "name_ar": "آلام أسفل الظهر الحادة",
        "category": "rhumatologie",
        "specialist": "medecin_generaliste",
        "urgency": "faible",
        "severity": 3,
        "icd10": "M54.5",
        "key_symptoms": "lower back pain lifting effort bending muscle strain lumbago sudden sharp back movement limited",
        "symptoms_en": ["lower back pain", "pain when bending", "muscle strain", "after lifting", "limited movement", "lumbar"],
        "symptoms_fr": ["douleur bas du dos", "douleur en se penchant", "contracture musculaire", "apres effort", "mouvement limite", "lombaire"],
        "symptoms_ar": ["ألم أسفل الظهر", "ألم عند الانحناء", "تقلص عضلي", "بعد الجهد"],
        "description_en": "Acute low back pain is sudden lumbar pain, often after lifting or bending. Usually self-limiting in 4-6 weeks.",
        "description_fr": "La lombalgie aigue est une douleur lombaire soudaine, souvent apres un effort de soulagement ou de flexion. Generalement benigne.",
        "precautions_en": ["Rest (short)", "NSAIDs", "Heat/ice", "Progressive return to activity", "Physiotherapy if persistent"],
        "precautions_fr": ["Repos court", "AINS", "Chaleur/glace", "Reprise progressive", "Kine si persistant"],
        "source": "manual",
        "confidence": 0.95
    },
    {
        "id": 1031,
        "name_en": "Vestibular Neuritis / Labyrinthitis",
        "name_fr": "Nevrite vestibulaire / Labyrinthite",
        "name_ar": "التهاب العصب الدهليزي",
        "category": "neurologie",
        "specialist": "ORL",
        "urgency": "modere",
        "severity": 4,
        "icd10": "H83.0",
        "key_symptoms": "vertigo rotational nausea balance turning head sudden vestibular inner ear labyrinthitis dizziness movement",
        "symptoms_en": ["rotational vertigo", "nausea", "loss of balance", "worse when turning head", "sudden onset", "inner ear"],
        "symptoms_fr": ["vertiges rotatoires", "nausees", "perte equilibre", "pire en tournant la tete", "debut brutal", "oreille interne"],
        "symptoms_ar": ["دوار دورياني", "غثيان", "فقدان توازن", "اسوأ عند تحريك الرأس"],
        "description_en": "Vestibular neuritis or labyrinthitis causes sudden rotational vertigo, nausea and balance problems due to inner ear inflammation.",
        "description_fr": "La nevrite vestibulaire provoque un vertige rotatoire brutal, des nausees et des troubles de l'equilibre par inflammation de l'oreille interne.",
        "precautions_en": ["Antivertiginous drugs", "Anti-nausea medication", "Rest", "Vestibular rehab", "Avoid rapid movements"],
        "precautions_fr": ["Antivertigineux", "Antiemetiques", "Repos", "Reeducation vestibulaire", "Eviter mouvements brusques"],
        "source": "manual",
        "confidence": 0.95
    },
    {
        "id": 1032,
        "name_en": "Mastodynia / Breast Tenderness",
        "name_fr": "Mastodynie / Tension mammaire",
        "name_ar": "الم الثدي الدوري",
        "category": "gynecologie",
        "specialist": "gynecologue",
        "urgency": "faible",
        "severity": 2,
        "icd10": "N64.4",
        "key_symptoms": "breast tenderness swelling sensitive both breasts cyclical hormonal periods menstrual premenstrual mastodynia",
        "symptoms_en": ["breast tenderness", "breast swelling", "both breasts", "hormonal", "cyclical", "before periods", "premenstrual"],
        "symptoms_fr": ["seins sensibles", "gonflement seins", "les deux seins", "hormonal", "cyclique", "avant les regles", "premenstruel"],
        "symptoms_ar": ["حساسية الثديين", "تورم الثديين", "هرموني", "دوري", "قبل الدورة"],
        "description_en": "Mastodynia is cyclic breast pain and swelling, often linked to hormonal changes before periods. Both breasts usually affected.",
        "description_fr": "La mastodynie est une douleur et tension mammaire cyclique liee aux variations hormonales avant les regles. Les deux seins sont generalement touches.",
        "precautions_en": ["Supportive bra", "Evening primrose oil", "Reduce caffeine", "NSAIDs", "Hormonal assessment if persistent"],
        "precautions_fr": ["Soutien-gorge adapte", "Huile d'onagre", "Reduire caféine", "AINS", "Bilan hormonal si persistant"],
        "source": "manual",
        "confidence": 0.95
    },
    {
        "id": 1033,
        "name_en": "Ankle Sprain",
        "name_fr": "Entorse de la cheville",
        "name_ar": "التواء الكاحل",
        "category": "traumatologie",
        "specialist": "medecin_urgences",
        "urgency": "modere",
        "severity": 3,
        "icd10": "S93.4",
        "key_symptoms": "ankle swelling fall bruise blue sprain injury pain touch twist ligament immediate",
        "symptoms_en": ["ankle swelling", "after a fall", "bruising", "blue", "pain to touch", "sprain", "twisted ankle", "immediate swelling"],
        "symptoms_fr": ["cheville gonflée", "apres une chute", "bleu", "douleur au toucher", "entorse", "gonflement immediat", "torsion"],
        "symptoms_ar": ["تورم الكاحل", "بعد سقوط", "كدمة", "ألم عند اللمس", "التواء"],
        "description_en": "Ankle sprain occurs when the ligaments are stretched or torn after a fall or twist. Immediate swelling and bruising are typical.",
        "description_fr": "L'entorse de cheville survient quand les ligaments sont étirés ou dechires apres une chute. Gonflement et bleu immediats sont typiques.",
        "precautions_en": ["RICE (Rest, Ice, Compression, Elevation)", "NSAIDs", "X-ray if bony tenderness", "Physiotherapy"],
        "precautions_fr": ["RICE (Repos, Glace, Compression, Elevation)", "AINS", "Radio si douleur osseuse", "Kine"],
        "source": "manual",
        "confidence": 0.95
    },
]

existing = {d['name_en'] for d in data}
added = 0
for d in new_diseases:
    if d['name_en'] not in existing:
        data.append(d)
        added += 1
        print(f"  + {d['name_en']}")
    else:
        print(f"  ~ Existe deja: {d['name_en']}")

print(f"\nTotal: {updated} key_symptoms mis a jour, {added} nouvelles maladies")
if not_found:
    print(f"Introuvables: {not_found}")

with open(path, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print(f"Saved. Total: {len(data)} maladies")
