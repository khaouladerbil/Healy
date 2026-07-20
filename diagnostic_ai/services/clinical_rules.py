# apps/chat/services/clinical_rules.py
# ═══════════════════════════════════════════════════════════════════
# CORRIGÉ :
# 1. CRITICAL_SYMPTOMS — ajout traductions FR/AR manquantes
#    (arrêt cardiaque sans accent, anaphylaxie AR, torsion testiculaire AR,
#     septicémie FR/AR, embolie AR, etc.)
# 2. MODERATE_SYMPTOMS — ajout traductions FR/AR manquantes
# 3. Aucune autre modification (apply_clinical_rules et le reste sont inchangés)
# ═══════════════════════════════════════════════════════════════════

import logging

logger = logging.getLogger(__name__)

# ============================================================
# 🔴 Système 3 niveaux d'alerte symptômes
# ============================================================

CRITICAL_SYMPTOMS = {
    # ── Cardiovasculaire ──────────────────────────────────────
    "chest pain", "douleur poitrine", "douleur thoracique",
    "left arm pain", "douleur bras gauche", "jaw pain", "douleur machoire",
    "cardiac arrest", "arrêt cardiaque",
    "arret cardiaque",                       # CORRIGÉ : sans accent
    "aortic dissection", "dissection aortique",
    "heart attack", "infarctus",
    # CORRIGÉ : traductions AR manquantes
    "توقف القلب",                           # arrêt cardiaque AR
    "نوبة قلبية",                           # crise cardiaque AR
    "ألم في الصدر",                         # douleur thoracique AR
    "ألم صدري",                             # douleur thoracique AR (variante)
    "تسلخ الشريان الأبهر",                   # dissection aortique AR

    # ── AVC / Neurologique urgent ─────────────────────────────
    "stroke", "avc", "accident vasculaire",
    "loss of consciousness", "perte de conscience", "unconscious", "inconscient",
    "sudden severe headache", "céphalée brutale", "thunderclap headache",
    "facial drooping", "paralysie faciale", "visage qui tombe", "bouche déviée",
    "visage tombé", "visage tombe", "visage est tombé", "côté du visage", "un côté du visage",
    "arm weakness sudden", "faiblesse soudaine", "faiblesse bras", "bras qui tombe",
    "speech difficulty", "difficulté à parler", "parole difficile", "trouble de la parole",
    "du mal à parler", "mal à parler", "mal a parler", "du mal a parler",
    "slurred speech", "parole bredouillante",
    "hémiplégie", "hemiplégie", "paralysie d'un côté", "paralysie côté",
    "engourdissement soudain", "numbness sudden",
    "confusion soudaine", "sudden confusion",
    "vision soudaine", "vision trouble soudain", "cécité soudaine",
    "seizure", "convulsion", "crise d'épilepsie",
    "neck stiffness fever", "raideur nuque fièvre",
    "meningitis", "méningite",
    # CORRIGÉ : traductions AR manquantes
    "سكتة دماغية",                          # AVC AR
    "فقدان الوعي",                          # perte de conscience AR
    "شلل في الوجه",                         # paralysie faciale AR
    "تشنج",                                # convulsion AR
    "شلل نصفي",                            # hémiplégie AR
    "صعوبة في الكلام",                      # difficulté à parler AR
    "التهاب السحايا",                       # méningite AR
    "تصلب الرقبة مع حمى",                   # raideur nuque + fièvre AR

    # ── Respiratoire ──────────────────────────────────────────
    "severe shortness of breath", "détresse respiratoire", "cannot breathe", "ne peut pas respirer",
    "choking", "étouffement",
    "pulmonary embolism", "embolie pulmonaire",
    # CORRIGÉ : traductions FR/AR manquantes
    "ne peut plus respirer",                  # variante FR
    "je ne respire plus",                     # variante FR
    "j'étouffe", "j etouffe",                # variante FR
    "ضيق تنفس شديد",                        # détresse respiratoire AR
    "لا أستطيع التنفس",                     # ne peut pas respirer AR
    "اختناق",                               # étouffement AR
    "انسداد رئوي",                           # embolie pulmonaire AR

    # ── Autre ─────────────────────────────────────────────────
    "severe bleeding", "saignement abondant", "hemorrhage", "hémorragie",
    "anaphylaxis", "anaphylaxie", "severe allergic reaction", "réaction allergique sévère",
    "suicidal", "suicidaire", "self harm", "automutilation",
    "sepsis", "choc septique", "septic shock",
    "testicular torsion", "torsion testiculaire",
    # CORRIGÉ : traductions FR/AR manquantes
    "choc anaphylactique",                    # FR variante
    "septicémie", "septicemie",               # FR variantes
    "صدمة تأقية",                            # anaphylaxie AR
    "حساسية شديدة",                          # réaction allergique sévère AR
    "نزيف حاد",                              # saignement abondant AR
    "تسمم الدم",                             # septicémie AR
    "التواء الخصية",                          # torsion testiculaire AR
    "انتحار",                                # suicidaire AR
    "إيذاء النفس",                           # automutilation AR
}

MODERATE_SYMPTOMS = {
    # ── Existants ─────────────────────────────────────────────
    "high fever", "forte fièvre", "fièvre élevée", "fievre elevee",
    "persistent vomiting", "vomissements persistants",
    "severe pain", "douleur intense", "douleur sévère", "douleur severe",
    "blood in stool", "sang dans les selles", "selles sanglantes",
    "blood in urine", "sang dans les urines",
    "difficulty breathing", "difficulté à respirer", "essoufflement sévère",
    "swollen limb", "membre gonflé", "gonflement jambe",
    "persistent dizziness", "vertiges persistants",
    "chest tightness", "oppression thoracique",
    "severe abdominal pain", "douleur abdominale sévère",
    "sudden weight loss", "perte de poids soudaine",
    "chronic cough blood", "toux avec sang",
    "high blood pressure symptoms", "crise hypertensive",
    # CORRIGÉ : traductions FR/AR manquantes
    "fièvre 40", "fievre 40",                # seuil fièvre spécifique FR
    "je vomis du sang", "vomissement de sang", # hématémèse FR courant
    "sang dans mes selles",                    # variante FR patient
    "sang quand j'urine",                      # variante FR patient
    "mal de tête violent", "mal de tete violent", # céphalée sévère FR
    "douleur insupportable",                   # variante FR
    "حمى شديدة",                               # forte fièvre AR
    "حمى مرتفعة",                              # fièvre élevée AR
    "قيء مستمر",                               # vomissements persistants AR
    "ألم شديد",                                # douleur intense AR
    "دم في البراز",                             # sang dans les selles AR
    "دم في البول",                              # sang dans les urines AR
    "صعوبة في التنفس",                          # difficulté à respirer AR
    "تورم في الساق",                            # gonflement jambe AR
    "دوخة مستمرة",                              # vertiges persistants AR
    "ضيق في الصدر",                             # oppression thoracique AR
    "ألم بطني شديد",                            # douleur abdominale sévère AR
    "فقدان وزن مفاجئ",                          # perte de poids soudaine AR
    "سعال مع دم",                               # toux avec sang AR
}

ALERT_MESSAGES = {
    "critical": {
        "fr": "🚨 URGENCE MÉDICALE — Appelez le 15 (SAMU) ou le 112, ou rendez-vous AUX URGENCES IMMÉDIATEMENT. N'attendez pas.",
        "en": "🚨 MEDICAL EMERGENCY — Call emergency services immediately or go to the ER. Do not wait.",
        "ar": "🚨 حالة طوارئ طبية — اتصل بالإسعاف فوراً أو توجه إلى قسم الطوارئ. لا تنتظر.",
        "icon": "🔴",
        "color": "red",
    },
    "moderate": {
        "fr": "⚠️ Consultez un médecin dans les 24 à 48 heures. Si vos symptômes s'aggravent, allez aux urgences.",
        "en": "⚠️ See a doctor within 24–48 hours. If symptoms worsen, go to the ER.",
        "ar": "⚠️ استشر طبيباً خلال 24 إلى 48 ساعة. إذا تفاقمت الأعراض، توجه إلى الطوارئ.",
        "icon": "🟠",
        "color": "orange",
    },
    "low": {
        "fr": "ℹ️ Vous pouvez surveiller vos symptômes à domicile. Consultez un médecin si ça ne s'améliore pas sous 3–5 jours.",
        "en": "ℹ️ You can monitor your symptoms at home. See a doctor if no improvement within 3–5 days.",
        "ar": "ℹ️ يمكنك مراقبة أعراضك في المنزل. استشر طبيباً إذا لم تتحسن خلال 3-5 أيام.",
        "icon": "🟢",
        "color": "green",
    },
}


def check_symptom_alert(symptoms_fr: str, symptoms_en: str) -> dict:
    """
    Analyse les symptômes bruts et retourne le niveau d'alerte + message.
    À appeler AVANT le pipeline RAG/IA.

    Retourne:
    {
        "level": "critical" | "moderate" | "low",
        "message_fr": str,
        "message_en": str,
        "icon": str,
        "color": str,
        "matched_symptoms": list[str],
        "block_ai": False,
    }
    """
    symptoms_combined = (symptoms_fr + " " + symptoms_en).lower()

    # 🔴 Vérifier symptômes critiques
    matched_critical = [s for s in CRITICAL_SYMPTOMS if s in symptoms_combined]
    if matched_critical:
        logger.warning("Symptômes critiques détectés: %s", matched_critical)
        return {
            "level": "critical",
            "message_fr": ALERT_MESSAGES["critical"]["fr"],
            "message_en": ALERT_MESSAGES["critical"]["en"],
            "icon": ALERT_MESSAGES["critical"]["icon"],
            "color": ALERT_MESSAGES["critical"]["color"],
            "matched_symptoms": matched_critical,
            "block_ai": False,
        }

    # 🟠 Vérifier symptômes modérés
    matched_moderate = [s for s in MODERATE_SYMPTOMS if s in symptoms_combined]
    if matched_moderate:
        logger.info("Symptômes modérés détectés: %s", matched_moderate)
        return {
            "level": "moderate",
            "message_fr": ALERT_MESSAGES["moderate"]["fr"],
            "message_en": ALERT_MESSAGES["moderate"]["en"],
            "icon": ALERT_MESSAGES["moderate"]["icon"],
            "color": ALERT_MESSAGES["moderate"]["color"],
            "matched_symptoms": matched_moderate,
            "block_ai": False,
        }

    # 🟢 Bénin
    return {
        "level": "low",
        "message_fr": ALERT_MESSAGES["low"]["fr"],
        "message_en": ALERT_MESSAGES["low"]["en"],
        "icon": ALERT_MESSAGES["low"]["icon"],
        "color": ALERT_MESSAGES["low"]["color"],
        "matched_symptoms": [],
        "block_ai": False,
    }


def format_alert_for_response(alert: dict, lang: str = "fr") -> str:
    """
    Formate le message d'alerte à injecter EN TÊTE de la réponse de l'IA.
    """
    if lang == "ar":
        msg = alert.get("message_ar", alert.get("message_fr", ""))
    elif lang == "en":
        msg = alert["message_en"]
    else:
        msg = alert["message_fr"]

    level = alert["level"]

    if level == "critical":
        separator = "=" * 50
        return f"{separator}\n{msg}\n{separator}"
    elif level == "moderate":
        return f"{msg}"
    else:
        return f"{msg}"


# ============================================================
# Code existant — inchangé
# ============================================================

STRICT_DISEASES = {
    "cholera":            ["watery diarrhea", "rice water stool", "severe dehydration"],
    "plague":             ["buboes", "swollen lymph", "rodent"],
    "rabies":             ["animal bite", "hydrophobia", "paralysis"],
    "ebola":              ["hemorrhage", "bleeding", "ebola"],
    "typhoid":            ["rose spots", "sustained fever", "contaminated water"],
    "malaria":            ["cyclical fever", "chills", "mosquito", "tropical"],
    "yellow fever":       ["jaundice", "hemorrhage", "tropical travel"],
    "hiv":                ["immunodeficiency", "opportunistic infection", "chronic weight loss"],
    "aids":               ["immunodeficiency", "opportunistic infection", "chronic weight loss"],
    "tuberculosis":       ["chronic cough", "night sweats weight loss", "hemoptysis tuberculosis", "contact tuberculosis", "tb contact", "toux chronique mois", "semaines de toux"],
    "leprosy":            ["skin lesion numb", "nerve damage"],
    "syphilis":           ["chancre", "sexually transmitted"],
    "meningitis":         [
        "neck stiffness", "stiff neck", "nuchal rigidity",
        "nuque", "raideur nuque", "photophobia",
        "severe headache", "meningococcal", "meningitis",
        "neck stiff", "sensitivity light", "light sensitivity",
        "headache fever rash", "rash fever",
        "rash", "petechial", "purpura",
    ],
    "encephalitis":       ["confusion", "seizure", "altered consciousness"],
    "tetanus":            ["muscle spasm", "lockjaw", "trismus"],
    "leukemia":           ["bone marrow", "abnormal blood"],
    "lymphoma":           ["lymph node swelling chronic", "night sweats weight loss"],
    "brain tumor":        ["progressive headache", "vision loss", "seizure"],
    "heart attack":       [
        "chest pain radiating", "arm pain", "jaw chest",
        "myocardial", "infarction", "douleur poitrine irradie",
        "left arm", "bras gauche", "irradie bras",
        "crushing chest", "douleur poitrine bras",
        "arm jaw", "chest arm", "poitrine bras",
    ],
    "infarction":         [
        "chest pain radiating", "arm pain", "myocardial",
        "heart attack", "left arm", "bras gauche",
    ],
    "lupus":              ["butterfly rash", "photosensitivity"],
    "multiple sclerosis": ["vision loss", "numbness progressive", "weakness progressive"],
    "schizophrenia":      ["hallucination", "delusion", "psychosis"],
    "bipolar":            ["mania", "extreme mood", "psychosis"],
    "tourette":           ["tic", "vocal tic", "motor tic"],
    "cystic fibrosis":    ["chronic lung infection", "digestive enzyme", "genetic"],
    "tietze":             ["chest", "rib", "sternum", "costal", "poitrine", "côte", "cote", "thorax", "sternal"],
    "costochondritis":    ["chest", "rib", "sternum", "costal", "poitrine", "côte", "cote", "thorax"],
    "costochondrite":     ["chest", "rib", "sternum", "costal", "poitrine", "côte", "cote", "thorax"],
    "pericarditis":       ["chest pain", "palpitations", "cardiac", "poitrine", "coeur", "thorax"],
    "pleuritis":          ["chest", "breathing", "pleurisy", "poitrine", "thorax", "respiration"],
    "pleurisy":           ["chest", "breathing", "pleurisy", "poitrine", "thorax", "respiration"],
    "bell palsy":         ["facial paralysis", "facial drooping", "paralysis", "paralysie", "visage", "facial", "drooping", "seventh nerve"],
    "bell's palsy":       ["facial paralysis", "facial drooping", "paralysis", "paralysie", "visage", "facial", "drooping"],
    "multiple myeloma":   ["bone pain", "douleur osseuse", "back pain", "anemia", "weight loss", "myeloma"],
}

STRICT_CONTEXT_BOOSTS = {
    "meningitis": {
        "rash":       0.15,
        "petechial":  0.20,
        "purpura":    0.20,
        "photophobia": 0.10,
        "neck stiff": 0.10,
        "raideur":    0.10,
    },
}

COMMON_DISEASES = [
    "influenza", "grippe", "flu",
    "cold", "rhume", "rhinopharyngitis",
    "bronchitis", "bronchite",
    "pneumonia", "pneumonie",
    "covid", "coronavirus",
    "gastroenteritis", "gastro",
    "sinusitis", "sinusite",
    "tonsillitis", "angine", "pharyngitis",
    "otitis", "otite",
    "urinary tract", "cystitis",
    "migraine", "headache",
    "hypertension",
    "diabetes",
    "anemia", "anemie",
    "anxiety", "anxiete",
    "depression",
    "dermatitis", "eczema", "psoriasis",
    "allergy", "allergie",
    "asthma", "asthme",
    "gastritis", "gastrite",
    "conjunctivitis",
    "herpes", "chickenpox", "varicelle",
    "measles", "rougeole",
    "fungal", "candida",
    "hypothyroidism", "hyperthyroidism",
    "arthritis", "back pain",
    "insomnia", "fatigue",
    "vitamin deficiency", "iron deficiency",
    "appendicitis", "appendicite",
    "dental", "toothache", "caries", "gingivitis", "periodontitis", "pulpitis",
    "dental abscess", "temporomandibular",
    "parkinson", "alzheimer",
    "epilepsy", "epilepsie",
    "hepatitis", "hepatite",
    "pancreatitis",
    "kidney stones", "calculs",
    "bell palsy", "bell's palsy", "facial palsy", "facial nerve palsy",
    "multiple myeloma", "myeloma",
    "orthostatic hypotension", "hypotension orthostatique",
    "restless legs", "jambes sans repos",
    # Traumatismes musculo-squelettiques
    "sprain", "ankle sprain", "ankle injury", "ligament injury",
    "fracture", "bone fracture",
    "contusion", "bruise",
    "musculoskeletal", "orthopedic", "orthopaedic",
    "entorse", "foulure",
    "dislocation",
    # Cardiologie / rythmologie
    "arrhythmia", "arythmie", "tachycardia", "tachycardie",
    "atrial fibrillation", "fibrillation", "palpitation",
    "heart failure", "insuffisance cardiaque",
    "angina", "angine de poitrine",
    "coronary", "coronaire",
    # Psychiatrie / neuropsychologie
    "ptsd", "post traumatic", "post-traumatic", "stress post",
    "panic disorder", "trouble panique", "panic attack",
    "burnout", "épuisement professionnel",
    "insomnia", "trouble du sommeil", "sleep disorder",
    # Oncologie courante
    "lung cancer", "cancer poumon", "cancer bronchique",
    "breast cancer", "cancer sein",
    "colorectal cancer", "cancer colorectal", "colon cancer",
    "melanoma", "mélanome",
    # Rhumatologie / métabolique
    "gout", "goutte",
    "fibromyalgia", "fibromyalgie",
    # Gynécologie
    "polycystic ovary", "pcos", "sopk", "syndrome ovaires polykystiques",
    "endometriosis", "endométriose",
    "menopause", "ménopause",
    # Infectieux courant
    "mononucleosis", "mononucléose", "epstein barr", "ebv",
    "zona", "herpes zoster", "shingles",
    # Ophtalmologie
    "cataract", "cataracte",
    "glaucoma", "glaucome",
    "retinal detachment", "décollement rétine",
    # Urologie
    "kidney stones", "calculs rénaux", "lithiase",
    "prostate", "bph",
    # Vasculaire
    "deep vein thrombosis", "thrombose veineuse", "dvt", "phlébite",
    "varicose veins", "varices",
    "pulmonary embolism", "embolie pulmonaire",
    "pericarditis", "péricardite",
    "angina pectoris", "angine de poitrine",
    # Gastro-entérologie
    "gerd", "reflux", "heartburn", "reflux gastrique", "ogo", "oesophage",
    "irritable bowel", "ibs", "colon irritable", "côlon irritable",
    "celiac", "coeliac", "gluten", "maladie coeliaque",
    "peptic ulcer", "ulcère", "ulcer gastrique",
    "hemorrhoids", "hémorroïdes", "rectal bleeding",
    # Neurologie / ORL
    "meniere", "ménière", "tinnitus",
    "cervical radiculopathy", "cervicalgie", "cervical disc",
    "tmj", "bruxism", "bruxisme", "jaw pain",
    # Psychiatrie
    "ocd", "obsessive compulsive", "toc", "trouble obsessionnel",
    # Dermatologie
    "vitiligo",
    "alopecia", "pelade", "hair loss",
    "stye", "chalazion", "orgelet",
    "conjunctivitis", "conjonctivite",
    "cellulitis", "cellulite infectieuse", "erysipelas", "erysipele",
    # Infectieux
    "scarlet fever", "scarlatine", "rheumatic fever",
    "otitis", "otite", "ear infection",
    # Rhumatologie / Musculo
    "osteoarthritis", "arthrose",
    "shoulder tendinitis", "tendinite", "rotator cuff", "tendinopathy",
    # Urologie / Gynéco
    "prostatitis", "prostatite",
    "testicular torsion", "torsion testiculaire",
    # Oncologie ORL
    "laryngeal cancer", "cancer larynx", "throat cancer",
    # Respiratoire
    "copd", "emphysema", "emphysème", "pulmonary fibrosis", "fibrose pulmonaire",
    "laryngitis", "laryngite",
    "bronchiectasis", "dilatation des bronches",
    "pleural effusion", "épanchement pleural",
    # Neurologie / Infectieux
    "guillain", "polyneuritis", "ascending paralysis",
    "endocarditis", "endocardite",
    # Cardiologie
    "aortic stenosis", "rétrécissement aortique", "coronary artery disease", "coronaropathie",
    # Rénale / Hépato
    "chronic kidney disease", "insuffisance rénale chronique", "cirrhosis", "cirrhose",
    # Hématologie
    "iron deficiency anemia", "anémie ferriprive", "vitamin b12 deficiency", "carence b12",
    # Psychiatrie supplémentaire
    "generalized anxiety", "trouble anxieux généralisé",
    # Dermatologie
    "contact dermatitis", "dermatite de contact",
    # AVC hémorragique
    "hemorrhagic stroke", "avc hémorragique",
    # Ostéo
    "osteoporosis", "ostéoporose",
    # Gynéco/musculo
    "plantar fasciitis", "fasciite plantaire",
    "mastodynia", "breast tenderness", "tension mammaire",
    # Abdominal
    "peritonitis", "péritonite",
    # Hépatique
    "fatty liver", "stéatose hépatique", "nafld",
    # Cardiovasculaire / vasculaire
    "aortic dissection", "dissection aortique",
    # Gastro-entérologie
    "crohn", "ulcerative colitis", "colite ulcéreuse", "colite ulcerative",
    "intestinal obstruction", "occlusion intestinale",
    "diverticulitis", "diverticulite",
    "inguinal hernia", "hernie inguinale", "hernie",
    "gastric cancer", "cancer gastrique", "cancer estomac",
    # Neurologie
    "trigeminal neuralgia", "névralgie trijumeau",
    "tia", "transient ischemic", "ait ", "accident ischémique transitoire",
    "hydrocephalus", "hydrocéphalie",
    "optic neuritis", "névrite optique",
    # Psychiatrie / addictions
    "bipolar", "bipolaire",
    "bulimia", "boulimie",
    "alcohol use disorder", "alcoolisme", "alcoolo",
    # Dermatologie / infectieux cutané
    "rosacea", "rosacée",
    "tinea capitis", "teigne",
    "furuncle", "furoncle", "skin abscess", "abcès cutané", "abscess",
    "plantar wart", "verrues plantaires",
    "syphilis",
    "chlamydia", "gonorrhea", "gonorrhée", "ist ",
    # Rhumatologie / musculo
    "ankylosing spondylitis", "spondylarthrite",
    "septic arthritis", "arthrite septique",
    # Urologie / gynéco
    "urinary incontinence", "incontinence urinaire",
    "ovarian cyst", "kyste ovarien",
    "vaginal candidiasis", "mycose vaginale",
    "cervical cancer", "cancer col",
    # Ophtalmologie / ORL
    "macular degeneration", "dmla", "dégénérescence maculaire",
    "sudden hearing loss", "surdité brutale",
    "goiter", "goitre",
    # Endocrinologie / métabolique
    "metabolic syndrome", "syndrome métabolique",
    "dyslipidemia", "dyslipidémie", "hypercholestérolémie",
    "morbid obesity", "obésité morbide",
    "hypoparathyroidism", "hypoparathyroïdie",
    "hyperparathyroidism", "hyperparathyroïdie",
    "cushing", "addison",
    # Infectieux systémique
    "sepsis", "septicémie",
    "lyme", "maladie de lyme",
    "hiv", "aids", "vih", "sida",
    "measles", "rougeole",
    # Oncologie
    "leukemia", "leucémie",
    "lymphoma", "lymphome",
    "pancreatic cancer", "cancer pancréas",
    "renal cell carcinoma", "cancer rein",
    "bladder cancer", "cancer vessie",
    "thyroid cancer", "cancer thyroïdien",
    "lip cancer", "oral squamous", "cancer lèvre", "carcinome épidermoïde",
    "prostate cancer", "cancer prostate",
]

DISEASE_URGENCY_TIER = {
    "parkinson":              "low",
    "tremor":                 "low",
    "alzheimer":              "low",
    "multiple sclerosis":     "moderate",
    "epilepsy":               "moderate",
    "heart attack":           "critical",
    "infarction":             "critical",
    "myocardial infarction":  "critical",
    "sudden cardiac arrest":  "critical",
    "pulmonary embolism":     "critical",
    "aortic dissection":      "critical",
    "meningitis":             "critical",
    "encephalitis":           "critical",
    "sepsis":                 "critical",
    "ebola":                  "critical",
    "rabies":                 "critical",
    "tuberculosis":           "moderate",
    "pneumonia":              "moderate",
    "appendicitis":           "high",
    "cholecystitis":          "moderate",
    "gastroparesis":          "low",
    "gastroenteritis":        "moderate",
    "pancreatitis":           "high",
    "migraine":               "low",
    "diabetes":               "low",
    "hypertension":           "low",
    "anxiety":                "low",
    "depression":             "low",
    "asthma":                 "moderate",
    "back pain":              "low",
    "insomnia":               "low",
    "arthritis":              "low",
    "celiac disease":         "low",
    "irritable bowel":        "low",
}


def get_urgency_tier(name_en: str, name_fr: str = "") -> str | None:
    name = (name_en + " " + name_fr).lower()
    for key, tier in DISEASE_URGENCY_TIER.items():
        if key in name:
            return tier
    return None


def is_common_disease(name_en: str, name_fr: str) -> bool:
    name = (name_en + " " + name_fr).lower()
    return any(common in name for common in COMMON_DISEASES)


def get_strict_rule(name_en: str, name_fr: str) -> list:
    name = (name_en + " " + name_fr).lower()
    for key, required in STRICT_DISEASES.items():
        if key in name:
            return required
    return []


def get_strict_key(name_en: str, name_fr: str) -> str | None:
    name = (name_en + " " + name_fr).lower()
    for key in STRICT_DISEASES:
        if key in name:
            return key
    return None


def symptom_match_score(symptoms: str, key_symptoms: str) -> float:
    if not key_symptoms:
        return 0.5
    patient_words = set(symptoms.lower().split())
    disease_words = set(key_symptoms.lower().replace(",", " ").split())
    if not disease_words:
        return 0.5
    common = patient_words.intersection(disease_words)
    return min(len(common) / len(disease_words), 1.0)


def _apply_context_boost(disease_key: str, symptoms: str, confidence: float) -> float:
    boosts = STRICT_CONTEXT_BOOSTS.get(disease_key, {})
    total_boost = 0.0
    for trigger, boost in boosts.items():
        if trigger in symptoms:
            total_boost += boost
    return min(round(confidence + total_boost, 2), 0.99)


def apply_clinical_rules(symptoms_fr: str, symptoms_en: str, diseases: list) -> list:
    symptoms_combined = (symptoms_fr + " " + symptoms_en).lower()
    filtered = []

    for disease in diseases:
        name_en      = disease.get("name_en", "")
        name_fr      = disease.get("name_fr", "")
        key_symptoms = disease.get("key_symptoms", "")
        confidence   = disease.get("confidence", 0)

        if is_common_disease(name_en, name_fr):
            match_score = symptom_match_score(symptoms_combined, key_symptoms)
            disease["confidence"] = round((confidence * 0.6) + (match_score * 0.4), 2)
            filtered.append(disease)
            logger.debug("Commune '%s' — conf: %.2f", name_en, disease["confidence"])
            continue

        strict_required = get_strict_rule(name_en, name_fr)
        if strict_required:
            has_required = any(req in symptoms_combined for req in strict_required)
            if has_required:
                strict_key = get_strict_key(name_en, name_fr)
                if strict_key:
                    disease["confidence"] = _apply_context_boost(
                        strict_key, symptoms_combined, confidence
                    )
                filtered.append(disease)
                logger.info("Stricte '%s' acceptee", name_en)
            else:
                logger.info("Stricte '%s' rejetee", name_en)
            continue

        match_score = symptom_match_score(symptoms_combined, key_symptoms)
        if match_score > 0.1 or (confidence > 0.82 and match_score > 0.03):
            disease["confidence"] = round((confidence * 0.5) + (match_score * 0.5), 2)
            filtered.append(disease)
            logger.debug("Autre '%s' — conf: %.2f", name_en, disease["confidence"])
        else:
            logger.info("Autre '%s' rejetee — match faible: %.2f", name_en, match_score)

    filtered.sort(key=lambda d: d.get("confidence", 0), reverse=True)

    if not filtered and diseases:
        logger.warning("Toutes filtrees — fallback symptom-aware")
        fallback = [d for d in diseases[:8] if symptom_match_score(symptoms_combined, d.get("key_symptoms", "")) > 0.05]
        filtered = fallback if fallback else diseases[:2]

    return filtered