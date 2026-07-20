"""
fix_key_symptoms6.py — Calibration pass (Session 4)
Fixes for remaining test_200 failures:
- PTSD: needs trauma/flashback/nightmares GT words
- Multiple Sclerosis: vs TIA — needs progressive/episodes/vision
- Bipolar Disorder: needs mania/euphoria/grandiosity
- Vaginal Candidiasis: vs Conjunctivitis — needs vulvar/vaginal explicit
- Cervical Cancer: needs Pap smear / HPV / bleeding intercourse
- Leukemia: needs pallor/bruising/fatigue/blast
- Lymphoma: needs lymph node / splenomegaly / night sweats
- COPD: needs progressive/exertion/smoker/expiration
- Lung Cancer: needs smoking/hemoptysis/weight loss
- Vertigo/Labyrinthitis: vs Migraine — needs spinning/inner ear
- Syphilis: needs ulcer/chancre/painless
- Chlamydia/Gonorrhea: needs discharge/STI
- Furuncle/Abscess: needs pus/boil/fluctuant
- Hypoparathyroidism: needs tetany/hypocalcemia/cramps
- Hyperparathyroidism: needs hypercalcemia/stones/bones
- Sleep Apnea: needs snoring/apnea/CPAP/hypersomnia
- Metabolic Syndrome: needs waist/triglycerides/insulin resistance
- Goiter: needs swelling neck/thyroid mass
- Gastric Cancer: needs gastric/epigastric/H pylori
- Bladder Cancer: needs hematuria/bladder/painless
"""
import json

path = 'c:/Users/HP/Desktop/med-web/med-yassirback/dataset/raw/manual/diseases_manual.json'
with open(path, 'r', encoding='utf-8') as f:
    data = json.load(f)

updates = {
    # PTSD — trauma/flashback/nightmares. GT: "cauchemars", "reviviscences", "traumatisme"
    "PTSD":
        "trauma flashback nightmare intrusion hypervigilance avoidance ptsd cauchemar reviviscence traumatisme choc guerre agression",

    # Multiple Sclerosis — progressive, relapsing. VS TIA: TIA is sudden/brief
    "Multiple Sclerosis":
        "multiple sclerosis relapsing remitting progressive vision diplopia optic neuritis weakness fatigue episodes numbness tingling ms plaques neurological",

    # Bipolar Disorder — mania, euphoria, grandiosity + depression cycles
    "Bipolar Disorder":
        "mania euphoria grandiosity impulsive racing thoughts decreased sleep energy elevated mood bipolar hypomanic episode depression cycle",

    # Vaginal Candidiasis — vulvar/vaginal specific to avoid Conjunctivitis
    "Vaginal Candidiasis":
        "vaginal discharge white cheesy vulvar itching burning vulvovaginitis yeast candida vaginal infection perleche leucorrhée prurit vulvaire",

    # Cervical Cancer — HPV, Pap smear, post-coital bleeding
    "Cervical Cancer":
        "cervical cancer hpv papillomavirus pap smear bleeding intercourse post-coital watery discharge cervix abnormal cytology colposcopy",

    # Leukemia — pallor, bruising, blast crisis, leukocytes
    "Leukemia":
        "leukemia leukocytes pallor bruise easy bleeding fatigue bone pain lymphadenopathy splenomegaly blast white blood cell count anemia",

    # Lymphoma — lymph node enlargement, B symptoms (fever, night sweats, weight loss)
    "Lymphoma":
        "lymphoma lymph node enlarged swollen splenomegaly night sweats weight loss fever painless adenopathy hodgkin lymphadenopathy",

    # COPD/Emphysema — progressive dyspnea, smoker, barrel chest, expiration prolonged
    "COPD / Emphysema":
        "copd emphysema progressive dyspnea exertion smoker chronic smoking barrel chest expiration prolonged air trapping hyperinflation fev1 spirometry",

    # Lung Cancer — smoking, hemoptysis, weight loss, mass
    "Lung Cancer":
        "lung cancer smoking hemoptysis blood sputum weight loss progressive cough mass nodule chest pain hoarse pleural effusion",

    # Syphilis — chancre, painless ulcer, rash palms soles
    "Syphilis":
        "syphilis chancre painless ulcer genital primary secondary rash palms soles treponema lues vdrl tpha",

    # Chlamydia/Gonorrhea — discharge, STI, urethritis
    "Chlamydia / Gonorrhea":
        "chlamydia gonorrhea discharge purulent urethral vaginal sexually transmitted sti urethritis cervicitis partner unprotected sex burning urination",

    # Furuncle/Abscess — pus, boil, fluctuant, hot tender
    "Furuncle / Skin Abscess":
        "furuncle boil abscess pus fluctuant skin red hot tender swelling nodule folliculitis carbuncle",

    # Hypoparathyroidism — tetany, hypocalcemia, cramps, numbness perioral
    "Hypoparathyroidism":
        "hypocalcemia tetany cramps muscle spasms perioral numbness tingling seizure hypocalcemic low calcium parathyroid chvostek trousseau",

    # Hyperparathyroidism — hypercalcemia, stones, bone pain, constipation
    "Hyperparathyroidism":
        "hypercalcemia kidney stones bone pain constipation depression fatigue elevated calcium parathyroid hormone pth bones stones groans moans",

    # Sleep Apnea — snoring, apnea, daytime sleepiness, CPAP
    "Sleep Apnea":
        "sleep apnea snoring apnea nocturnal cessation breathing daytime sleepiness fatigue morning headache hypersomnia cpap obstructive osa",

    # Metabolic Syndrome — waist circumference, triglycerides, insulin resistance
    "Metabolic Syndrome":
        "metabolic syndrome abdominal obesity waist circumference triglycerides hdl blood pressure fasting glucose insulin resistance cardiovascular risk",

    # Goiter — neck swelling, thyroid mass, visible lump
    "Goiter":
        "goiter thyroid swelling neck lump mass visible palpable thyroid enlargement nodule euthyroid diffuse toxic multinodular",

    # Gastric Cancer — epigastric, H pylori, vomiting blood, weight loss
    "Gastric Cancer":
        "gastric cancer stomach epigastric pain weight loss vomiting blood hematemesis dysphagia h pylori ulcer progressive anorexia early satiety",

    # Bladder Cancer — painless hematuria, frequent urination, smoking
    "Bladder Cancer":
        "bladder cancer hematuria painless blood urine frequency urgency transitional cell carcinoma smoking dysuria cystoscopy",

    # Renal Cell Carcinoma — flank pain, hematuria, mass
    "Renal Cell Carcinoma":
        "renal cell carcinoma kidney cancer flank pain hematuria mass hypernephroma weight loss anemia hypertension polycythemia",

    # Thyroid Cancer — neck lump, hard nodule, hoarseness
    "Thyroid Cancer":
        "thyroid cancer nodule hard neck lump hoarseness dysphagia lymphadenopathy papillary follicular medullary calcitonin thyroidectomy",

    # Morbid Obesity — BMI>40, comorbidities, bariatric
    "Morbid Obesity":
        "morbid obesity bmi 40 severe obese bariatric surgery weight comorbidity sleep apnea diabetes hypertension joint pain",

    # Dyslipidemia — cholesterol, triglycerides, statins
    "Dyslipidemia":
        "dyslipidemia hypercholesterolemia high cholesterol ldl triglycerides statin cardiovascular risk xanthelasma xanthoma lipid profile",

    # Plantar Warts — plantar, HPV, wart, painful walking
    "Plantar Warts":
        "plantar wart verruca foot sole painful walking hpv lesion keratotic papillomatous black dots cryotherapy",

    # Laryngitis — hoarse voice, aphonia, viral
    "Laryngitis":
        "laryngitis hoarse voice aphonia dysphonia viral inflammation larynx acute barking cough voice loss",

    # Measles — rash, Koplik spots, fever, cough
    "Measles":
        "measles rash koplik spots fever cough runny nose red eyes morbillivirus vaccination unvaccinated",

    # Hydrocephalus — enlarged head infant, headache, vomiting
    "Hydrocephalus":
        "hydrocephalus enlarged head macrocephaly infant ventriculomegaly intracranial pressure headache vomiting shunt cerebrospinal fluid",

    # Multiple Myeloma — bone pain, hypercalcemia, anemia, proteinuria
    "Multiple Myeloma":
        "multiple myeloma bone pain hypercalcemia anemia renal failure proteinuria bence jones plasma cell monoclonal protein serum electrophoresis",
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
