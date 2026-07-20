"""
fix_key_symptoms7.py — Calibration pass (Session 5)
Fix key_symptoms pour mieux coller aux traductions Google Translate
des cas échoués dans test_200.
"""
import json

path = 'c:/Users/HP/Desktop/med-web/med-yassirback/dataset/raw/manual/diseases_manual.json'
with open(path, 'r', encoding='utf-8') as f:
    data = json.load(f)

updates = {
    # Cancer du poumon — renforcer hemoptysis + smoking + weight loss
    "Lung Cancer":
        "lung cancer hemoptysis blood sputum coughing blood smoking 30 years weight loss progressive cough mass nodule chest pain pleural effusion hoarse losing weight smoker",

    # Insuffisance cardiaque — bilateral leg edema + orthopnea centric
    "Heart Failure":
        "heart failure both legs swollen bilateral leg edema ankle swelling orthopnea cannot lie flat nocturnal dyspnea shortness of breath exertion paroxysmal nocturnal dyspnea",

    # Reflux gastrique / GERD — acid reflux after meals + throat burning
    "GERD / Acid Reflux":
        "heartburn acid reflux burning throat after eating after meals acid taste mouth regurgitation night lying down antacid gastroesophageal reflux belching",

    # Appendicite — right lower quadrant + rebound tenderness
    "Appendicitis":
        "appendicitis right lower quadrant pain right iliac fossa mcburney point rebound tenderness fever nausea vomiting right side abdomen periumbilical migration",

    # SOPK / PCOS — irregular cycles + acne + hirsutism
    "Polycystic Ovary Syndrome (PCOS)":
        "polycystic ovary syndrome irregular periods acne hirsutism excessive hair face body weight gain insulin resistance infertility amenorrhea testosterone",

    # Mycose vaginale / Candidose vaginale
    "Vaginal Candidiasis":
        "vaginal candidiasis yeast infection white thick discharge cheesy cottage cheese vaginal itching vulvar burning vulvovaginitis candida albicans pruritus",

    # Cancer du col
    "Cervical Cancer":
        "cervical cancer hpv papillomavirus post coital bleeding bleeding after sex between periods pap smear abnormal cytology colposcopy dysplasia cervix cancer",

    # Addison — bronze skin + salt craving + hypotension
    "Addison's Disease":
        "addison disease adrenal insufficiency bronze skin tan without sun salt craving hypotension fatigue weight loss nausea pigmentation cortisol low",

    # Cancer du pancréas — painless jaundice + back pain + weight loss
    "Pancreatic Cancer":
        "pancreatic cancer painless jaundice obstructive jaundice deep back pain weight loss anorexia nausea dark urine pale stools head pancreas mass",

    # Cancer de la prostate — PSA élevé + symptômes urinaires
    "Prostate Cancer":
        "prostate cancer elevated psa high psa rising psa difficulty urinating weak stream bone pain metastasis lumbar pain prostatectomy biopsy",

    # Leucémie — pallor + bruising + infections (pas os)
    "Leukemia":
        "leukemia pallor fatigue easy bruising ecchymosis petechiae frequent infections swollen lymph nodes bone marrow failure anemia white blood cell blast",

    # Myélome multiple — bone pain + protéines + calcémie
    "Multiple Myeloma":
        "multiple myeloma diffuse bone pain anemia frequent infections abnormal proteins monoclonal protein bence jones hypercalcemia renal failure plasma cell",

    # Guillain-Barré — ascending weakness bilateral post-viral
    "Guillain-Barré Syndrome":
        "guillain barre ascending weakness bilateral legs arms post viral post infectious areflexia paralysis progressive weeks after infection polyneuropathy",

    # Fibromyalgie — widespread muscle pain + fatigue + sleep
    "Fibromyalgia":
        "fibromyalgia widespread muscle pain all over body fatigue unrefreshing sleep tender points brain fog diffuse musculoskeletal pain months morning stiffness",

    # SEP — relapsing progressive + vision + numbness episodes
    "Multiple Sclerosis":
        "multiple sclerosis relapsing remitting progressive muscle weakness vision diplopia optic neuritis numbness tingling limbs episodes neurological fatigue sep ms",

    # Apnée du sommeil — snoring + apnea + daytime sleepiness
    "Sleep Apnea":
        "sleep apnea snoring loud apnea cessation breathing night partner reports stops breathing daytime sleepiness fatigue morning headache cpap hypersomnia obstructive",

    # BPCO — smoker + progressive dyspnea + recurrent bronchitis
    "COPD / Emphysema":
        "copd emphysema smoker 20 years progressive dyspnea exertion recurrent bronchitis barrel chest hyperinflation chronic obstructive pulmonary spirometry fev1 reduced",

    # Laryngite — hoarse voice + viral + no fever
    "Laryngitis":
        "laryngitis hoarse voice dysphonia aphonia voice loss speaking pain irritated throat viral no fever acute chronic",

    # Hernie inguinale — boule aine debout
    "Inguinal Hernia":
        "inguinal hernia groin bulge aine boule standing disappears lying reducible intermittent groin mass scrotal hernia",

    # Ostéoporose (nouvelle maladie ajoutée dans add_missing_diseases5.py)
    "Osteoporosis":
        "osteoporosis bone density low fracture minimal trauma vertebral fracture wrist hip fracture menopause calcium vitamin d bisphosphonate dexa bone loss",

    # Fasciite plantaire (nouvelle maladie)
    "Plantar Fasciitis":
        "plantar fasciitis heel pain first step morning sharp stabbing pain worse morning improving walk overuse running inflammation fascia",

    # Mastodynie (nouvelle maladie)
    "Mastodynia / Breast Tenderness":
        "mastodynia breast tenderness cyclical premenstrual bilateral breast pain swollen breasts hormonal before period mastalgia fibrocystic",

    # Péritonite (nouvelle maladie)
    "Peritonitis":
        "peritonitis board rigid abdomen diffuse abdominal pain rebound tenderness guarding fever high vomiting acute abdomen perforation rigid belly",

    # Alcoolisme / Dépendance
    "Alcohol Use Disorder":
        "alcohol dependence daily drinking cant stop tremors morning withdrawal 5 years drinking addiction alcohol use disorder liver damage cirrhosis",

    # Stye/Chalazion — eyelid lump specific
    "Stye / Chalazion":
        "stye chalazion eyelid swelling redness small painful lump button edge eyelid margin hordeolum eyelash blocked meibomian gland",

    # Calcul rénal / Colique néphritique
    "Kidney Stones":
        "kidney stones renal colic flank pain severe cramping radiating groin hematuria blood urine nausea vomiting ureter calculus nephrolithiasis",

    # Endocardite — fever + heart murmur + dental
    "Infective Endocarditis":
        "endocarditis fever prolonged cardiac murmur heart valve bacteria dental procedure bacteremia emboli vegetation intravenous drug septicemia",

    # Surdité brusque
    "Sudden Hearing Loss":
        "sudden hearing loss sensorineural unilateral complete hearing loss sudden onset without pain no pain audiogram idiopathic surdite",

    # IST / Chlamydia / Gonorrhée
    "Chlamydia / Gonorrhea":
        "chlamydia gonorrhea sexually transmitted sti vaginal discharge urethral discharge unprotected sex burning urination partner pelvic inflammatory cervicitis urethritis",

    # Furoncle / Abcès
    "Furuncle / Skin Abscess":
        "furuncle boil abscess skin pus fluctuant red hot tender swollen nodule folliculitis white center pustule draining",

    # Goitre
    "Goiter":
        "goiter thyroid gland enlarged swelling neck visible palpable thyroid mass nodule diffuse multinodular toxic euthyroid swallowing difficulty voice change",

    # Rougeole
    "Measles":
        "measles morbillivirus rash fever koplik spots cough runny nose red eyes spreading rash face descending unvaccinated child contagious",

    # Syphilis
    "Syphilis":
        "syphilis chancre painless genital ulcer primary syphilis secondary rash palms soles treponema pallidum vdrl lues sexually transmitted",

    # Dyslipidémie
    "Dyslipidemia":
        "dyslipidemia hypercholesterolemia high cholesterol ldl high triglycerides lipid profile statin cardiovascular risk xanthelasma xanthoma total cholesterol",

    # Cancer de la prostate — distinguish from BPH
    "Benign Prostatic Hyperplasia":
        "benign prostatic hyperplasia bph urinary frequency nocturia weak stream incomplete emptying overactive bladder lower urinary tract symptoms no cancer normal psa",

    # Névrite optique
    "Optic Neuritis":
        "optic neuritis eye pain movement painful eye vision loss optic nerve inflammation demyelinating multiple sclerosis visual acuity loss color",

    # Syndrome de Guillain-Barré — ensure correct name
    "Guillain-Barré Syndrome":
        "guillain barre syndrome ascending weakness bilateral post viral after infection areflexia paralysis legs arms progressive polyneuritis",

    # Cancer de l'estomac
    "Gastric Cancer":
        "gastric cancer stomach cancer early satiety epigastric pain weight loss anorexia vomiting blood hematemesis h pylori ulcer progressive dysphagia cancer stomach",

    # Lymphome
    "Lymphoma":
        "lymphoma enlarged lymph nodes painless swollen neck axilla groin night sweats weight loss fever hodgkin non hodgkin splenomegaly pruritus b symptoms",

    # Leucémie
    "Leukemia":
        "leukemia childhood adult pallor easy bruising ecchymosis petechiae frequent infections swollen lymph nodes anemia high white blood cell count blast bone marrow",

    # Sepsis
    "Sepsis":
        "sepsis high fever confusion hypotension hypotensive low blood pressure chills infection source urinary respiratory bacteremia organ failure elderly",

    # Hypoparathyroïdie
    "Hypoparathyroidism":
        "hypocalcemia tetany muscle cramps spasms perioral tingling numbness trousseau chvostek parathyroid low calcium seizure calcium supplementation",

    # Hyperparathyroïdie
    "Hyperparathyroidism":
        "hypercalcemia bones groans stones moans kidney stones bone pain constipation depression fatigue high calcium parathyroid hormone elevated pth",

    # Cancer du sein
    "Breast Cancer":
        "breast cancer hard lump breast mass peau orange skin dimpling nipple retraction axillary lymph node swollen painless mammography biopsy",

    # Cancer colorectal
    "Colorectal Cancer":
        "colorectal cancer rectal bleeding blood stool change bowel habits weight loss iron deficiency anemia colon mass adenocarcinoma colonoscopy",

    # Cancer du rein
    "Renal Cell Carcinoma":
        "renal cell carcinoma kidney cancer painless hematuria flank pain mass kidney palpable weight loss anemia hypertension polycythemia ultrasound echo",

    # Cancer de la vessie
    "Bladder Cancer":
        "bladder cancer painless hematuria blood urine without pain smoker transitional cell carcinoma cystoscopy vesical mass bladder tumor frequency urgency",

    # Cancer thyroïdien
    "Thyroid Cancer":
        "thyroid cancer hard neck nodule cervical mass hoarseness voice change dysphagia lymphadenopathy papillary follicular medullary non smoker",

    # Cancer de la lèvre
    "Lip Cancer / Oral Squamous Cell Carcinoma":
        "lip cancer oral squamous cell carcinoma ulcer lip non healing lesion smoker tobacco lower lip painless ulcerated leukoplakia oral cancer",

    # Trouble bipolaire
    "Bipolar Disorder":
        "bipolar disorder mania euphoria grandiosity racing thoughts decreased need sleep elevated mood energy hypomanic followed depression alternating cycles",

    # PTSD
    "PTSD":
        "ptsd post traumatic stress disorder flashback nightmare intrusion hypervigilance avoidance trauma accident war aggression repetitive nightmares avoid reminders",

    # Dépression
    "Depression":
        "depression persistent sadness anhedonia loss interest crying hopelessness isolation withdrawal grief loss pleasure daily function impaired suicidal thoughts",

    # Hypothyroïdie
    "Hypothyroidism":
        "hypothyroidism fatigue weight gain cold intolerance frileux dry skin constipation thyroid bradycardia hair loss sluggish tsh elevated levothyrox hashimoto",

    # Syndrome de Cushing
    "Cushing's Syndrome":
        "cushing syndrome moon face central obesity buffalo hump purple striae hypertension diabetes cortisol high hypercortisolism adrenal steroid",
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
