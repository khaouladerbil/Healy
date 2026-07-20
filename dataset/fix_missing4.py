import json

path = 'c:/Users/HP/Desktop/med-web/med-yassirback/dataset/raw/manual/diseases_manual.json'
with open(path, 'r', encoding='utf-8') as f:
    data = json.load(f)

updates = {
    'GERD': 'heartburn acid reflux burning throat after eating after meals acid taste mouth regurgitation night lying down antacid gastroesophageal reflux belching',
    'Polycystic Ovary Syndrome': 'polycystic ovary syndrome irregular periods acne hirsutism excessive hair face body weight gain insulin resistance infertility amenorrhea testosterone androgen',
}

updated = 0
for d in data:
    if d['name_en'] in updates:
        d['key_symptoms'] = updates[d['name_en']]
        print(f"  U {d['name_en']}")
        updated += 1

existing = {d['name_en'] for d in data}
new_diseases = [
    {
        'name_en': 'Guillain-Barre Syndrome',
        'name_fr': 'Syndrome de Guillain-Barré',
        'key_symptoms': 'guillain barre ascending weakness bilateral legs arms post viral post infectious areflexia paralysis polyneuropathy progressive after flu infection',
        'type': 'disease',
        'specialty': 'neurology',
        'urgency': 'critical'
    },
    {
        'name_en': 'Infective Endocarditis',
        'name_fr': 'Endocardite infectieuse',
        'key_symptoms': 'endocarditis fever prolonged cardiac murmur heart valve bacteria dental procedure bacteremia vegetation intravenous drug Osler nodes septicemia prolonged fever souffle cardiaque',
        'type': 'disease',
        'specialty': 'cardiology',
        'urgency': 'critical'
    },
    {
        'name_en': 'Aortic Stenosis',
        'name_fr': 'Rétrécissement aortique',
        'key_symptoms': 'aortic stenosis calcified valve syncope exertional dyspnea angina heart murmur elderly valve replacement systolic murmur',
        'type': 'disease',
        'specialty': 'cardiology',
        'urgency': 'moderate'
    },
    {
        'name_en': 'Bronchiectasis',
        'name_fr': 'Dilatation des bronches',
        'key_symptoms': 'bronchiectasis chronic productive cough abundant purulent sputum recurrent lung infections dilated bronchi ct scan hemoptysis daily cough',
        'type': 'disease',
        'specialty': 'pulmonology',
        'urgency': 'moderate'
    },
    {
        'name_en': 'Pleural Effusion',
        'name_fr': 'Épanchement pleural',
        'key_symptoms': 'pleural effusion fluid chest shortness of breath dullness percussion decreased breath sounds pleurisy thoracocentesis',
        'type': 'disease',
        'specialty': 'pulmonology',
        'urgency': 'moderate'
    },
    {
        'name_en': 'Coronary Artery Disease',
        'name_fr': 'Maladie coronarienne / Coronaropathie',
        'key_symptoms': 'coronary artery disease chest pain exertion angina ischemia atherosclerosis stent bypass cardiac catheterization ecg changes troponin',
        'type': 'disease',
        'specialty': 'cardiology',
        'urgency': 'moderate'
    },
    {
        'name_en': 'Chronic Kidney Disease',
        'name_fr': 'Insuffisance rénale chronique / IRC',
        'key_symptoms': 'chronic kidney disease renal failure creatinine elevated proteinuria anemia fatigue edema hypertension diabetes dialysis nephrology',
        'type': 'disease',
        'specialty': 'nephrology',
        'urgency': 'moderate'
    },
    {
        'name_en': 'Liver Cirrhosis',
        'name_fr': 'Cirrhose hépatique',
        'key_symptoms': 'liver cirrhosis alcohol hepatitis chronic liver disease ascites jaundice spider angioma varices portal hypertension encephalopathy',
        'type': 'disease',
        'specialty': 'gastroenterology',
        'urgency': 'moderate'
    },
    {
        'name_en': 'Iron Deficiency Anemia',
        'name_fr': 'Anémie ferriprive / Carence en fer',
        'key_symptoms': 'iron deficiency anemia pallor fatigue weakness palpitations ferritin low hemoglobin low pale conjunctiva shortness of breath women menstrual loss',
        'type': 'disease',
        'specialty': 'hematology',
        'urgency': 'low'
    },
    {
        'name_en': 'Vitamin B12 Deficiency',
        'name_fr': 'Carence en vitamine B12',
        'key_symptoms': 'vitamin b12 deficiency anemia megaloblastic numbness tingling neuropathy fatigue pallor glossitis vegetarian b12 injection neurological',
        'type': 'disease',
        'specialty': 'internal_medicine',
        'urgency': 'low'
    },
    {
        'name_en': 'Generalized Anxiety Disorder',
        'name_fr': 'Trouble anxieux généralisé (TAG)',
        'key_symptoms': 'generalized anxiety disorder constant worry excessive anxiety muscle tension concentration difficulty irritable sleep restlessness everyday anxiety',
        'type': 'disease',
        'specialty': 'psychiatry',
        'urgency': 'low'
    },
    {
        'name_en': 'Panic Disorder',
        'name_fr': 'Trouble panique',
        'key_symptoms': 'panic disorder panic attack sudden fear intense heart racing chest tightness fear of dying 20 minutes recurrent agoraphobia anticipatory anxiety',
        'type': 'disease',
        'specialty': 'psychiatry',
        'urgency': 'low'
    },
    {
        'name_en': 'Burnout',
        'name_fr': 'Burnout / Épuisement professionnel',
        'key_symptoms': 'burnout professional exhaustion work stress exhaustion depersonalization cynicism reduced accomplishment work overload emotional exhaustion',
        'type': 'disease',
        'specialty': 'psychiatry',
        'urgency': 'low'
    },
    {
        'name_en': 'Contact Dermatitis',
        'name_fr': 'Dermatite de contact / Eczéma de contact',
        'key_symptoms': 'contact dermatitis allergic rash itching erythema skin reaction allergen nickel latex soap detergent occupational localized redness vesicles',
        'type': 'disease',
        'specialty': 'dermatology',
        'urgency': 'low'
    },
    {
        'name_en': 'Hemorrhagic Stroke',
        'name_fr': 'AVC hémorragique',
        'key_symptoms': 'hemorrhagic stroke intracerebral bleeding sudden headache thunderclap loss consciousness hemiplegia subarachnoid hypertensive hemorrhage',
        'type': 'disease',
        'specialty': 'neurology',
        'urgency': 'critical'
    },
]

added = 0
for d in new_diseases:
    if d['name_en'] not in existing:
        data.append(d)
        print(f"  + {d['name_en']}")
        added += 1
    else:
        print(f"  ~ Existe deja: {d['name_en']}")

print(f"\nUpdated: {updated}, Added: {added}, Total: {len(data)}")
with open(path, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print("Saved.")
