# apps/chat/services/scoring.py
# VERSION 3 — coefficient medical FR corrige
#   - Ajout mots medicaux FR manquants (convulsions, morsure, conscience...)
#   - Normalisation probabilites (font 100%)
#   - Filtre complications
#   - Logique medicale

import logging
logger = logging.getLogger(__name__)

MIN_CONFIDENCE_THRESHOLD = 0.35

MEDICAL_KEYWORDS = {
    # EN
    "fever","cough","pain","fatigue","nausea","vomiting","diarrhea",
    "headache","dizziness","weakness","swelling","rash","itching",
    "bleeding","shortness","breath","chest","throat","muscle","joint",
    "back","abdomen","stomach","skin","weight","appetite","sleep",
    "vision","hearing","urine","blood","heart","lung","liver","kidney",
    "tremor","seizure","confusion","memory","anxiety","mood","sweating",
    "chills","thirst","burning","stiffness","numbness","palpitation",
    "cramp","discharge","sore","tender","swollen","pale","yellow","dark",
    "frequent","chronic","acute","sudden","severe","mild","persistent",
    "convulsion","consciousness","unconscious","paralysis","tongue",
    "bite","twitching","spasm","rigidity","syncope","fainting",
    "toothache","dental","tooth","gum","cavity","abscess","caries",
    "earache","sore throat","runny nose","stuffy","congestion","sneeze",
    # FR
    "fièvre","fievre","toux","douleur","mal","fatigue","nausée","nausee",
    "vomissement","diarrhée","diarrhee","vertiges","faiblesse","gonflement",
    "démangeaison","saignement","essoufflement","gorge","poitrine","ventre",
    "peau","poids","urine","sang","frisson","sueur","brûlure","raideur",
    "engourdissement","convulsions","convulsion","morsure","conscience",
    "paralysie","fourmillements","palpitations","bouffees","tremblements",
    "nuque","crampe","gonfle","douleurs","symptome","symptomes",
    "fievre","tete","oeil","oreille","nez","gorge","ventre","dos",
    "jambe","bras","pied","main","doigt","genou","epaule","hanche",
    "respiration","souffle","coeur","poumon","foie","rein","estomac",
    "intestin","cerveau","nerf","muscle","os","articulation","peau",
    # AR — enrichi (était trop limité → coefficient 0.40 pour tous les arabophones)
    "حمى","تعب","سعال","ألم","غثيان","قيء","إسهال","صداع","دوخة",
    "ضعف","تورم","طفح","حكة","نزيف","ضيق","صدر","حلق","عضلة",
    "مفصل","ظهر","بطن","معدة","جلد","وزن","نوم","رؤية","سمع",
    "بول","دم","قلب","رئة","كبد","كلية","رعشة","تشنج","ارتباك",
    # AR supplémentaires manquants
    "ألم","مرض","أعراض","عرض","أعاني","أشعر","وجع","صداع","دوار",
    "إمساك","انتفاخ","حرقة","بلع","صوت","سمع","بصر","عين","أذن",
    "أنف","فم","لسان","أسنان","رقبة","كتف","ذراع","يد","إصبع",
    "ركبة","قدم","ساق","ورك","صدر","قلب","رئة","كبد","كلى","معدة",
    "أمعاء","جلد","شعر","عظم","مفصل","عصب","دم","بول","براز",
    "حرارة","برودة","عرق","قشعريرة","تعرق","رجفة","خدر","وخز",
    "تورم","احمرار","طفح","حكة","جرح","كدمة","حرق","نزيف","قيح",
    "سعال","بلغم","ضيق","لهاث","أزيز","بحة","التهاب","عدوى",
    "حساسية","سكر","ضغط","كوليسترول","أنيميا","فقر دم",
    "اكتئاب","قلق","توتر","أرق","نسيان","صرع","شلل","إغماء",
    "إسهال","غثيان","قيء","مغص","انتفاخ","حموضة","نزلة","أنفلونزا",
    "كورونا","تشنج","خفقان","دوخة","إعياء","هزال","شهية",
}

# Mots courts medicaux
SHORT_MEDICAL = {
    # EN
    "flu","ear","eye","gut","arm","leg","rib","jaw","dry","wet","hot","red",
    "fit","tic",
    # FR
    "mal","dos","nez","sang","toux","oeil","pus","gel","feu",
    "dent","gencive","carie","abces","oreille","gorge","nez",
    "yeux","oeil","larmes","vision","peau","rash",
    # AR
    "حمى","تعب","ألم","قيء",
}

# Termes medicaux FR specifiques pas detectes par MEDICAL_KEYWORDS
MEDICAL_KEYWORDS_FR_EXTRA = {
    "convulsions","convulsion","morsure","conscience","perte",
    "paralysie","paralysis","fourmillements","bouffees","tremblements",
    "raideur","nuque","crampes","gonfle","douleurs","symptomes",
    "saignements","brulures","demangeaisons","vertiges","malaise",
    "etourdissements","essoufflement","palpitations","sueurs",
    "frissons","fievre","nausees","vomissements","diarrhee",
    "constipation","ballonnements","reflux","brulure","ulcere",
    "eruption","plaques","demangeaison","gonflement","oedeme",
    "fatigue","asthenie","insomnie","anorexie","amaigrissement",
    "grossesse","menstruation","regles","menopause","impuissance",
    "dysurie","hematurie","pollakiurie","anurie","polyurie",
    "dysphagie","odynophagie","aphonie","dysphonie","toux",
    "larmoiements","sécrétions","secretions","ecoulement","yeux","larmes",
    "demangeaisons","ecoulements","conjonctivite","ophtalmique",
    "hemoptysie","epistaxis","otorrhee","otalgies","acouphenes",
    "diplopie","photophobie","phonophobie","photopsie","scotome",
    "ataxie","dysarthrie","dysphasie","aphasie","amnesia",
    "syncope","lipothymie","vertige","cephalee","migraine",
}


def is_medical_message(symptoms_en: str, symptoms_fr: str = "") -> float:
    """
    Detecte si le message contient des termes medicaux.
    Retourne un coefficient entre 0.0 et 1.0.
    """
    combined = (symptoms_en + " " + symptoms_fr).lower()
    words    = set(combined.split())

    # Compte mots medicaux principaux
    count = sum(1 for w in words if any(kw in w or w in kw for kw in MEDICAL_KEYWORDS))

    # Bonus pour termes medicaux FR specifiques
    fr_bonus = sum(1 for w in words if w in MEDICAL_KEYWORDS_FR_EXTRA)
    count += fr_bonus

    if count >= 3:   return 1.0
    elif count == 2: return 0.85
    elif count == 1: return 0.65
    else:            return 0.40


def _symptom_overlap(symptoms_en: str, key_symptoms: str) -> float:
    if not key_symptoms or not symptoms_en:
        return 0.0
    patient = {w for w in symptoms_en.lower().split() if len(w) >= 2}
    disease = {w for w in key_symptoms.lower().replace(",", " ").split() if len(w) >= 2}
    patient |= {w for w in symptoms_en.lower().split() if w in SHORT_MEDICAL}
    disease |= {w for w in key_symptoms.lower().split() if w in SHORT_MEDICAL}
    if not disease:
        return 0.0
    common  = patient & disease
    union   = patient | disease
    jaccard = len(common) / len(union) if union else 0
    overlap = len(common) / len(disease)
    return min(jaccard * 0.4 + overlap * 0.6, 1.0)


_FR_SYMPTOM_MAP = {
    "fièvre": "fever",   "fievre": "fever",
    "toux":   "cough",
    "douleur":"pain",    "douleurs":"pain",    "mal":"pain",
    "nausée": "nausea",  "nausee": "nausea",   "nausées":"nausea",
    "vomissement":"vomiting", "vomissements":"vomiting",
    "diarrhée":"diarrhea",   "diarrhee":"diarrhea",
    "fatigue":"fatigue",
    "gorge":  "throat",
    "tête":   "headache","tete":"headache",
    "essoufflement":"shortness",
    "dyspnée":"dyspnea", "dyspnee":"dyspnea",
    "éruption":"rash",   "eruption":"rash",    "rougeur":"rash",
    "gonflement":"swelling",
    "frisson":"chills",  "frissons":"chills",
    "sueur":  "sweating","sueurs":"sweating",
    "palpitation":"palpitation","palpitations":"palpitation",
    "vertige":"dizziness","vertiges":"dizziness",
    "faiblesse":"weakness",
    "saignement":"bleeding","saignements":"bleeding",
    "sang":   "blood",
    "poitrine":"chest",
    "démangeaison":"itching","demangeaison":"itching",
    "brûlure":"burning",  "brulure":"burning",
    "engourdissement":"numbness",
}

def _extract_negated_symptoms(symptoms_en: str, symptoms_fr: str = "") -> set:
    """
    Detects symptoms explicitly negated by the patient
    (e.g. 'pas de fièvre', 'sans toux', 'no fever').
    Returns a set of negated EN keyword tokens for comparison against key_symptoms.
    """
    import re as _re
    negated: set[str] = set()
    combined = (symptoms_en + " " + symptoms_fr).lower()

    patterns = [
        # French — capturer 1 mot clé après les articles/prepositions
        r"pas d[e']?\s+(?:la |le |les |d[ue'] |du |des )?(\w+)",
        r"sans\s+(?:la |le |les |d[ue'] |du |des |aucun[e]? )?(\w+)",
        r"aucun[e]?\s+(\w+)",
        r"ni\s+(\w+)",
        # English
        r"no\s+signs?\s+of\s+(\w+)",
        r"no\s+(\w+)",
        r"without\s+(?:any\s+)?(\w+)",
        r"not\s+(?:having\s+|with\s+)?(\w+)",
        r"don'?t\s+have\s+(\w+)",
    ]

    for pat in patterns:
        for m in _re.finditer(pat, combined):
            phrase = m.group(1).strip()
            for token in phrase.split():
                # map FR token → EN if possible
                en = _FR_SYMPTOM_MAP.get(token, token)
                negated.add(en)
                negated.add(token)

    return negated


def _urgency_score(urgency: str, severity: float) -> float:
    base = {"urgent": 1.0, "modéré": 0.6, "modere": 0.6, "faible": 0.3}.get(urgency, 0.5)
    if severity > 5:
        base = min(base + 0.2, 1.0)
    return base


def _medical_logic_score(disease: dict, symptoms_en: str, negated_symptoms: set = None) -> float:
    """
    Score base sur la logique medicale :
    +  symptome cle present          → +poids
    -  symptome cle absent           → -1.5
    -  symptome cle nie explicitement→ -4.0  (fort signal contre)
    -  symptome exclu present        → -3.0
    +  symptome optionnel            → +0.5
    """
    negated      = negated_symptoms or set()
    syms         = symptoms_en.lower()
    key_syms     = disease.get("key_symptoms_list") or []
    if not key_syms:
        raw = disease.get("key_symptoms", "") or ""
        key_syms = [s.strip() for s in raw.replace(",", " ").split() if s.strip()]
    optional_syms    = disease.get("optional_symptoms") or []
    exclude_syms_raw = disease.get("exclude_symptoms") or []
    if isinstance(exclude_syms_raw, str):
        exclude_syms_raw = [s.strip() for s in exclude_syms_raw.replace(",", " ").split() if s.strip()]
    exclude_syms = exclude_syms_raw
    weights      = disease.get("symptom_weights") or {}
    score        = 0.0

    for ks in key_syms:
        words = ks.lower().split()
        if any(word in negated for word in words):
            # Symptôme clé explicitement nié → pénalité forte (priorité sur la présence textuelle)
            score -= 4.0
        elif any(word in syms for word in words):
            score += weights.get(ks, 2)
        else:
            score -= 1.5

    for es in exclude_syms:
        if any(word in syms for word in es.lower().split()):
            score -= 3.0

    for os_ in optional_syms:
        if any(word in syms for word in os_.lower().split()):
            score += 0.5

    max_possible = sum(weights.get(k, 2) for k in key_syms) + len(optional_syms) * 0.5
    if max_possible > 0:
        score = score / max_possible
    return max(-1.0, min(1.0, score))


# Prévalence relative des maladies (source : données CDC/HAS/OMS).
# Valeur entre 0.7 (très rare) et 1.15 (très fréquente).
# Appliqué comme multiplicateur léger pour départager à score égal.
_PREVALENCE_BOOST: dict[str, float] = {
    # Très fréquentes
    "influenza":              1.15,
    "flu":                    1.15,
    "common cold":            1.15,
    "covid":                  1.12,
    "covid-19":               1.12,
    "hypertension":           1.12,
    "diabetes":               1.10,
    "gastroenteritis":        1.10,
    "urinary tract infection": 1.10,
    "anxiety":                1.08,
    "depression":             1.08,
    "back pain":              1.08,
    "migraine":               1.07,
    "allergic rhinitis":      1.07,
    "sinusitis":              1.07,
    "bronchitis":             1.06,
    "otitis media":           1.06,
    "tonsillitis":            1.05,
    "asthma":                 1.05,
    "pneumonia":              1.05,
    "conjunctivitis":         1.05,
    "eczema":                 1.04,
    "psoriasis":              1.03,
    "hypothyroidism":         1.03,
    "anemia":                 1.03,
    "rheumatoid arthritis":   1.02,
    "osteoarthritis":         1.06,  # Arthrose très fréquente (sujet âgé)
    "insomnia":               1.02,
    "plantar fasciitis":      1.04,
    "lumbago":                1.05,
    "low back pain":          1.05,
    # Reflux / digestif — plus commun que ses complications
    "heartburn":              1.08,
    "gastritis":              1.06,
    "peptic ulcer":           1.04,
    "gerd":                   1.08,
    "gastroesophageal reflux": 1.08,
    # Cancers fréquents — boost léger pour ne pas être sous-représentés
    "lung cancer":            1.05,
    "breast cancer":          1.05,
    "colorectal cancer":      1.05,
    "prostate cancer":        1.05,
    "bladder cancer":         1.04,
    "gastric cancer":         1.04,
    "stomach cancer":         1.04,
    "thyroid cancer":         1.04,
    "cervical cancer":        1.04,
    "leukemia":               1.03,
    "lymphoma":               1.03,
    "multiple myeloma":       1.02,  # WAS 0.35 — pénalité forte retirée!
    "pancreatic cancer":      1.03,
    "renal cell carcinoma":   1.02,
    # Maladies endocrines fréquentes
    "cushing":                1.03,
    "addison":                1.02,
    "dyslipidemia":           1.05,
    "dyslipidémie":           1.05,
    "hypercholesterol":       1.05,
    # Maladies cardiovasculaires communes
    "heart failure":          1.05,
    "heart attack":           1.05,
    "myocardial infarction":  1.05,
    "coronary artery":        1.04,
    "arrhythmia":             1.03,
    "atrial fibrillation":    1.03,
    # Maladies neurologiques communes
    "parkinson":              1.03,
    "multiple sclerosis":     1.02,
    "epilepsy":               1.03,
    # Rares → pénalité forte pour les écarter sauf contexte épidémique explicite
    "rabies":                 0.30,
    "ebola":                  0.25,
    "plague":                 0.25,
    "cholera":                0.30,
    "yellow fever":           0.30,
    "leprosy":                0.28,
    "tetanus":                0.35,
    "tularemia":              0.30,
    "mollaret meningitis":    0.32,
    "porphyria":              0.32,
    # Traumatismes musculo-squelettiques — très fréquents après chutes/chocs
    "ankle sprain":           1.15,
    "sprain":                 1.12,
    "fracture":               1.05,
    "contusion":              1.05,
    "ligament":               1.08,
    "musculoskeletal injury": 1.08,
    # Lombalgie et problèmes dos — très fréquents
    "lumbago":                1.10,
    "low back pain":          1.10,
    "lombalgie":              1.10,
    "back pain":              1.08,
    "plantar fasciitis":      1.05,
    "fasciite plantaire":     1.05,
    "achilles tendinitis":    1.03,
    # Complications / pathologies nécessitant investigation spécialisée
    "barrett esophagus":      0.35,
    "tracheobronchomalacia":  0.25,
    "swyer-james":            0.22,
    "parsonage turner":       0.28,
    "gastroparesis":          0.40,
    "silicosis":              0.30,
    "idiopathic pulmonary":   0.30,
    # Syndromes génétiques ultra-rares (dataset NIH)
    "ablepharon":             0.10,
    "abetalipoproteinemia":   0.10,
    "abruzzo":                0.10,
    "acanthosis nigricans muscle": 0.10,
    "filariasis":             0.20,
    "lymphatic filariasis":   0.20,
    "kienbock":               0.25,
    "avascular necrosis":     0.30,
    "osteonecrosis":          0.30,
    "mollaret":               0.25,
    "parsonage":              0.25,
    "tietze":                 0.45,
    # Maladies rares qui ne doivent pas apparaître sans contexte
    "mantle cell":            0.40,
    "mantle cell lymphoma":   0.40,
    "guillain":               0.90,  # Peut arriver (post-viral) mais rare
    "valley fever":           0.30,
    "coccidioid":             0.30,
}


def _prevalence_factor(name_en: str) -> float:
    name = name_en.lower()
    for key, factor in _PREVALENCE_BOOST.items():
        if key in name:
            return factor
    return 1.0


def compute_smart_score(
    disease:           dict,
    symptoms_en:       str,
    vector_score:      float,
    nih_valid:         bool,
    medical_coef:      float = 1.0,
    negated_symptoms:  set   = None,
) -> float:
    if medical_coef == 0.0:
        return 0.0

    score_vector   = vector_score * 0.30
    key_symptoms   = disease.get("key_symptoms", "")
    score_symptoms = _symptom_overlap(symptoms_en, key_symptoms) * 0.25
    score_nih      = (1.0 if nih_valid else 0.0) * 0.15
    urgency        = disease.get("urgency", "modéré").lower()
    severity       = float(disease.get("severity", "0") or 0)
    score_urgency  = _urgency_score(urgency, severity) * 0.10
    logic_score    = _medical_logic_score(disease, symptoms_en, negated_symptoms)
    score_logic    = ((logic_score + 1) / 2) * 0.20

    raw        = score_vector + score_symptoms + score_nih + score_urgency + score_logic
    prevalence = _prevalence_factor(disease.get("name_en", ""))
    final      = round(raw * medical_coef * prevalence, 3)

    logger.debug(
        "Score '%s': vec=%.2f symp=%.2f nih=%.2f urg=%.2f logic=%.2f coef=%.2f prev=%.2f → %.3f",
        disease.get("name_en", ""),
        score_vector, score_symptoms, score_nih, score_urgency, score_logic,
        medical_coef, prevalence, final
    )

    return min(final, 1.0)


def apply_smart_scoring(
    diseases:     list,
    symptoms_en:  str,
    nih_results:  dict = None,
    symptoms_fr:  str  = "",
) -> list:
    nih_results  = nih_results or {}
    medical_coef = is_medical_message(symptoms_en, symptoms_fr)
    logger.info("Coefficient medical: %.2f pour '%s'", medical_coef, symptoms_en[:50])

    # Noms qui sont des symptômes/non-maladies, jamais des diagnostics
    SYMPTOM_NAMES = {
        "fever", "headache", "pain", "fatigue", "nausea", "cough",
        "dizziness", "vomiting", "diarrhea", "rash", "itching",
        "weakness", "swelling", "bleeding", "shortness of breath",
        "flu shot", "vaccination", "cold and cough medicines",
        "chest pain", "chest injuries and disorders",
        "vital signs", "personal health records",
        "children's page", "health checkup", "healthy living",
        "dental health", "child dental health", "mental health",
        "health topics", "medical terms", "first aid",
        "orthodontia", "cosmetic dentistry",
        "oral hygiene", "preventive dentistry",
        "diet and nutrition", "exercise and fitness",
        # Pages génériques NIH (catégories, pas des maladies)
        "tooth disorders", "tooth disorder", "dental disorders", "throat disorders",
        "swallowing disorders", "mouth disorders", "nose injuries and disorders",
        "skin disorders", "eye disorders", "ear disorders", "bone disorders",
        "heart disorders", "lung disorders", "kidney disorders",
        "liver disorders", "stomach disorders", "bowel disorders",
        "joint disorders", "muscle disorders", "nerve disorders",
        "blood disorders", "immune disorders", "hormone disorders",
        "understanding medical research", "pinkeye",
        "jaw injuries and disorders", "nose injuries and disorders",
        "children's health",
        # Pages NIH pour tranches d'âge / populations
        "teen health", "teens", "teen page", "teenagers",
        "children's page", "kids page", "baby health",
        "men's health", "women's health", "senior health",
        "page pour adolescents", "santé des adolescents",
        # Pages info génériques
        "about", "overview", "introduction", "basics",
        # Pages contextuelles NIH non-pathologiques
        "family history", "international health", "homeless health concerns",
        "child care", "toddler health", "parenting",
        "sexually transmitted diseases",
        "mental disorders",
        "coping with disasters", "coping with chronic illness",
        # Catégories trop larges
        "health care", "healthcare", "medical care",
        "emergency care", "urgent care",
        # Symptômes / termes génériques capturés comme maladies
        "memory", "gas", "gas in the digestive tract",
        "short stature", "growth problems",
        "pain management",
        # Pages symptômes / situations génériques pas des maladies
        "falls", "fall prevention", "fall risk",
        # Pages aidants / support NIH
        "alzheimer's caregivers", "caregivers", "caregiver support",
        "cancer care", "palliative care",
        # Entrées NIH non-pathologiques avec key_symptoms copiées par erreur
        "fluid and electrolyte balance",
        "fluid and electrolytes",
        "electrolyte balance",
        # Traitements / thérapies / procédures (PAS des maladies)
        "hormone replacement therapy",
        "hrt",
        "bladder disorder",
        "bladder disorders",
        "bladder condition",
        "urological disorder",
        "urological disorders",
        "kidney disorder",
        "kidney disorders",
    }
    # Préfixes génériques (pages d'aide, guides, catégories)
    GENERIC_PREFIXES = (
        "coping with", "living with chronic", "what i need to know",
        "understanding ", "guide to ", "managing your ",
        "short stature",
        "colonic diseases", "colonic disease",
        "digestive diseases", "gastrointestinal diseases",
    )
    # Filtrer aussi les noms se terminant par des suffixes génériques NIH
    GENERIC_SUFFIXES = (
        " injuries and disorders", " injuries",
        " health topics", " problems",
        "'s page", " page",
        " caregivers", " caregiver",
        " information", " resources",
    )

    # Maladies nécessitant un contexte spécifique absent du message
    CONTEXT_REQUIRED = {
        # maladie : mots qui doivent être présents dans les symptômes
        # Valley Fever — requiert contexte géographique (désert américain)
        "valley fever":                 {"desert","southwest","california","arizona","coccidioid","endemic","travel","valley","dust"},
        "coccidioidomycosis":           {"desert","southwest","california","arizona","coccidioid","endemic","travel","valley","dust"},
        # COVID-19 — ne doit pas apparaître sans contexte pandémique/viral
        "covid-19":                     {"covid","corona","sars","pandemic","positif test","pcr","antigène","contagious","contagieu"},
        "covid":                        {"covid","corona","sars","pandemic","positif","pcr","antigène"},
        "coronavirus":                  {"covid","corona","sars","pandemic","positif","pcr"},
        # Épilepsie — requiert convulsion/crise/amnésie
        "epilepsy":                     {"seizure","convulsion","crise","épilepsie","epileps","unconscious","amnesia","fit","blackout","perte conscience","consciousness"},
        "épilepsie":                    {"seizure","convulsion","crise","épilepsie","epileps","unconscious"},
        # Asthme — requiert spécifiquement wheeze/sifflement (PAS juste "breath"/"bronch")
        # NOTE: "bronch" matchait BPCO, "breath" matchait Fibrose Pulmonaire → supprimés
        "asthma":                       {"wheeze","wheezing","sifflement","sifflant","oppression thoracique","asthm","inhaler","salbutamol","ventoline","bronchospasm","sibilant","respiration sifflante"},
        "asthme":                       {"wheeze","wheezing","sifflement","sifflant","oppression","asthm","inhaler","salbutamol","ventoline","sibilant"},
        # AVC/Stroke — requiert signes neurologiques focaux (pas juste vision)
        # NOTE: "speech" ne matchait pas "speaking"/"difficulty speaking" → ajout "speak","speaking"
        # NOTE: ajout "one side","d'un côté","numbness" pour couvrir engourdissement AVC
        "stroke":                       {"weakness one side","facial drooping","speech","speak","speaking","arm weak","paralysis","paralysie","slurred","hémiplégie","hemiplégie","motor","motoneuron","côté corps","bras qui tombe","one side","d'un côté","numbness","engourdissement","mouth drooping","bouche de travers","facial","visage"},
        "avc":                          {"weakness","facial","speech","speak","paralysis","paralysie","slurred","hémiplégie","côté","bras","engourdissement","un côté"},
        "cerebrovascular":              {"weakness","facial","speech","speak","paralysis","slurred","hémiplégie"},
        # Glaucome — requiert pression INTRAoculaire (PAS pression artérielle!)
        # NOTE: "pressure" seul matchait "tension 19/11" → remplacé par "intraocular"
        "glaucoma":                     {"intraocular","pression intraoculaire","optic nerve","champ visuel","visual field","tunnel vision","glaucome","tonometry","eye pressure","elevated iop","iop"},
        "glaucome":                     {"pressure","pression","intraocular","field","champ visuel","optic","glaucome"},
        # Pneumonie — requiert fièvre HAUTE (38+) + crachat/infection (pas BPCO/Fibrose chronique)
        # NOTE: "fever"/"fièvre" SEULS RETIRÉS (37.8°C sinusite passait!) → garder "38.","39.","40."
        # NOTE: "bronch" matchait BPCO → supprimé. NE PAS dupliquer cette clé!
        # NOTE: "38."/"febrile" RETIRÉS — matchaient cholécystite, pyélonéphrite, etc. sans toux!
        # Pneumonie doit avoir crachat/expectoration/consolidation OU pneumonia explicite
        "pneumonia":                    {"expectoration","crachat","sputum","productive cough","toux productive","consolidation","pneumonia","infection pulmonaire","lobar","opacité","infiltrat","chills cough","frissons toux","respiratory infection","chest infection"},
        "pneumonie":                    {"expectoration","crachat","sputum","toux productive","consolidation","pneumonie","opacité","infection pulmonaire","toux+fièvre","frissons toux"},
        # DVT — requiert jambe GONFLÉE + facteur de risque (pas juste "jambe")
        # NOTE: "faiblesse de la jambe" (SEP) matchait DVT via "jambe" → ajouter "swollen"/"enflé"/"gonfl"
        "deep vein thrombosis":         {"immobil","long flight","flight","vol","surgery","post-op","cancer","clot","thrombos","calf","mollet","prolonged","phlébite","dvt","varices","swollen leg","jambe enflée","gonfl","enflé","swelling","gonflement","oedème","edema"},
        "thrombose veineuse":           {"immobil","flight","vol","surgery","post-op","cancer","clot","thrombos","calf","mollet","dvt","phlébite","swollen","enflé","gonfl","jambe enflée"},
        # Pancréatite — requiert alcool/calcul + irradiant dos (PAS juste épigastrique)
        # NOTE: "épigastrique" SEUL RETIRÉ (cancer gastrique "satiété précoce + épigastrique" passait!)
        # Pancréatite = alcool/calcul + douleur irradiant dans le dos
        "pancreatitis":                 {"alcohol","alcool","beer","bière","gallstone","calcul biliaire","pancréatite","pancreatit","radiating back","irradiant dos","after drinking","après alcool","lipase","amylase","upper left","gauche haut"},
        "pancréatite":                  {"alcohol","alcool","beer","bière","gallstone","calcul","radiating back","irradiant dos","après alcool","lipase","amylase","pancréatite"},
        # Appendicite — requiert douleur DROITE abdominale (PAS juste vision/bras/sein droit)
        # NOTE: "droite"/"right" suffisent quand dans contexte abdominal (ventre droite = appendicite!)
        "appendicitis":                 {"right lower","lower right","bas droit","bas droite","fossa iliaque","iliac fossa","mcburney","right iliac","periumbilical","right side abdomen","appendic","ventre droit","côté droit ventre","right lower quadrant","rlq","fosse iliaque droite"},
        "appendicite":                  {"bas droit","bas droite","right lower","lower right","fossa iliaque","iliac fossa","mcburney","droit bas ventre","appendic","ventre droit","côté droit","fosse iliaque droite"},

        # NOTE: "period"/"règle"/"menstrual" SEULS RETIRÉS (cervical cancer "règles" passait!)
        # Endometriosis = douleurs PENDANT les règles + rapports douloureux + infertilité
        "endometriosis":                {"dysmenorrhea","dysménorrhée","règles douloureuses","painful period","painful periods","douleur règles","dyspareunia","douleur rapport","rapport douloureux","infertility","infertilité","endometrios","endométriose"},
        "neuroleptic malignant syndrome":{"antipsychotic","neuroleptic","drug","médicament","traitement","halopéridol","rispéridone","clozapine","olanzapine"},
        # Tuberculose — exige contexte chronique OU contact explicite
        "tuberculosis":                 {"chronic","chronique","weeks","semaines","months","mois","contact","exposition","exposed","hemoptysis","hémoptysie","tuberculosis","tb","bk","bacille"},
        # Hypertension — requiert TENSION ÉLEVÉE (PAS "pression au-dessus des yeux" ni "hypotension")
        # NOTE: "pression" matchait "pression oculaire" et "hypotension"! → RETIRÉ
        # NOTE: "tension" matchait "hypotension" (contient "tension")! → RETIRÉ
        # Maintenant : uniquement hypertension EXPLICITE ou valeurs élevées de TA
        "hypertension":                 {"hypertension","blood pressure","ta:","ta ","17/","18/","19/","16/","hypertensif","hypertensive","antihypertens","pressione alta","high blood","elevated pressure","pression artérielle"},
        "hypertensive":                 {"hypertension","blood pressure","hypertensif","hypertensive"},
        "arterial hypertension":        {"hypertension","blood pressure","hypertensif","hypertensive"},
        "hypertension artérielle":      {"hypertension","blood pressure","hypertensif","hypertensive","pression artérielle"},
        # Migraine — ne doit pas apparaître sans mention de céphalée/maux de tête
        # NOTE: "tête" seul trop large → "tourne la tête" (vertige) matchait!
        "migraine":                     {"headache","céphalée","mal de tête","mal à la tête","maux de tête","migraine","pulsatile","tête qui tourne","front","tempe","aura","pulsating","throbbing"},
        # Diabète — ne doit pas apparaître sans contexte glycémique/métabolique
        "diabetes type 2":              {"glucose","sugar","thirst","soif","urination","polyuria","glycémie","diabete","diabetes","insulin","urine fréquent","urines fréquent"},
        "diabetes mellitus type 2":     {"glucose","sugar","thirst","soif","urination","polyuria","glycémie","diabete","diabetes","insulin"},
        "diabetes mellitus":            {"glucose","sugar","thirst","soif","urination","polyuria","glycémie","diabete","diabetes","insulin","blood sugar"},
        "type 2 diabetes":              {"glucose","sugar","thirst","soif","urination","polyuria","glycémie","diabete","diabetes","insulin"},
        "diabète de type 2":            {"glucose","sugar","thirst","soif","urination","polyuria","glycémie","diabete","diabetes"},
        # Hépatite B/C — requiert hépatite VIRALE spécifique (PAS juste jaunisse)
        # NOTE: "jaunisse" seul matchait pour Cancer du pancréas (ictère obstructif) → ajouter "virus"/"hbv"
        # NOTE: "jaunisse" RETIRÉ de HepB/C → cancer du pancréas "jaunisse+dos" faisait gagner HepB!
        # Hépatite virale doit avoir marqueurs VIRAUX (virus/hbv/hcv/transaminases) OU contexte voyage
        "hepatitis b":                  {"hepatitis","hépatite","hbv","hcv","virus","antigen","anticorps","bilirubin","bilirubine","cirrhosis","cirrhose","hépatite b","hepatite b","transaminase","contact sanguin","blood contact","vaccine","vaccin"},
        "hepatitis c":                  {"hepatitis","hépatite","hcv","hbv","virus","cirrhosis","cirrhose","bilirubin","hépatite c","transaminase","contact sanguin","blood contact","drogue intraveineuse","iv drug"},
        "viral hepatitis":              {"hepatitis","hépatite","virus","hbv","hcv","bilirubin","hépatite virale","jaunisse","transaminase","jaundice"},
        "hépatite b":                   {"hépatite","hbv","hcv","virus","cirrhose","bilirubine","hépatite b","jaunisse","transaminases","urines foncées"},
        "dengue fever":                 {"tropical","dengue","mosquito","moustique","voyage","travel"},
        "malaria":                      {"tropical","malaria","paludisme","mosquito","moustique","voyage","travel","africa","afrique","mali","senegal","cameroun","ghana","nigeria","burkina","côte d'ivoire","congo","guinée","niger","togo","benin","returnin","retour","revien","coming back"},
        "lymphatic filariasis":         {"lymphedema","elephantiasis","tropical","filaria","swelling limb"},
        "parasites - lymphatic filariasis": {"lymphedema","elephantiasis","tropical","filaria"},
        "bird flu":                     {"bird","poultry","volaille","avian","poulet"},
        # Encéphalites / maladies neurologiques graves — requièrent signes neuro
        "herpes simplex encephalitis":  {"confusion","encephalitis","encéphalite","alteration","altered","consciousness","conscience","seizure","convulsion","focal","neurological","agitation","bizarre","hallucin","rigidity","nuchal","stiff neck"},
        "encephalitis":                 {"confusion","encephalitis","encéphalite","altered","consciousness","conscience","seizure","convulsion","focal","neurological","agitation"},
        "viral encephalitis":           {"confusion","encephalitis","encéphalite","altered","consciousness","seizure","convulsion","focal","neurological"},
        # NOTE: "nuque" seul trop large (furoncle sur la nuque matchait!) → "nuque raide"
        "bacterial meningitis":         {"stiff neck","stiff","nuchal","rigidity","photophobia","phonophobia","nuque raide","nuque raidie","raideur nuque","méningisme","meningism","meningit","neck stiff"},
        "meningitis":                   {"stiff neck","stiff","nuchal","rigidity","photophobia","phonophobia","nuque raide","raideur nuque","méningisme","meningism","meningit","neck stiff"},
        "rabies":                       {"bite","morsure","animal","chien","dog","cat","chat","hydrophobie","hydrophobia","aerophobia"},
        "tetanus":                      {"wound","plaie","blessure","cut","coupure","soil","terre","trismus","jaw","lockjaw","spasm","rigidity"},
        "botulism":                     {"food","aliment","conserve","canned","paralysis","descending","diplopia","dysphagia"},
        "leptospirosis":                {"water","eau","flood","inondation","rat","rodent","rongeur","jaundice","ictere","ictère","river","rivière"},
        "typhoid fever":                {"travel","voyage","contaminated","contaminé","water","eau","typhoid","typhoïde","enteric","abdomen rose"},
        "brucellosis":                  {"animal","livestock","bétail","cattle","sheep","mouton","goat","chèvre","unpasteurized","non pasteurisé","zoonose"},
        # Maladies thoraciques — requièrent symptômes chest/rib/sternum
        "tietze syndrome":              {"chest","rib","sternum","poitrine","côte","cote","thorax","costal","costochondral","sternal"},
        "syndrome de tietze":           {"chest","rib","sternum","poitrine","côte","cote","thorax","costal","costochondral","sternal"},
        "tietze's syndrome":            {"chest","rib","sternum","poitrine","côte","cote","thorax","costal","costochondral","sternal"},
        "costochondritis":              {"chest","rib","sternum","poitrine","côte","cote","thorax","costal"},
        "costochondrite":               {"chest","rib","sternum","poitrine","côte","cote","thorax","costal"},
        "pleuritis":                    {"chest","pleurisy","poitrine","thorax","breathing","respiration"},
        "pericarditis":                 {"chest","heart","palpitations","poitrine","coeur","thorax"},
        # Cancers/malignités — requièrent signaux d'alarme spécifiques
        "adenocarcinoma":               {"blood","bleeding","rectal","rectal bleeding","hematochezia","melena","weight loss","perte de poids","anorexia","anorexie","night sweats","sueurs nocturnes","mass","tumour","tumor"},
        "adenocarcinoma of the appendix": {"blood","bleeding","rectal","weight loss","perte de poids","anorexia","mass","tumour","tumor","appendix","appendice"},
        # NOTE: "weight loss"/"perte de poids" RETIRÉS (cancer pancréas "jaunisse+dos+poids" passait!)
        # Colorectal Cancer = saignement rectal / sang dans selles
        "colorectal cancer":            {"rectal","rectal bleeding","sang selles","blood stool","colon","colorectal","change bowel","alternance selles","fecal","fèces","colonoscopy","55 ans","60 ans","65 ans","hematochezia","melena"},
        "colon cancer":                 {"blood","bleeding","rectal","weight loss","perte de poids","anorexia","mass","tumour","tumor"},
        # Maladies chroniques musculo-squelettiques — requièrent douleurs DIFFUSES/PARTOUT
        # NOTE: "musculaire"/"muscles" RETIRÉS → Parkinson "rigidité musculaire" matchait!
        # Fibromyalgie = douleur DIFFUSE/PARTOUT/FOG (PAS rigidité focale d'un seul membre)
        "fibromyalgia":                 {"fibro","widespread pain","douleur diffuse","douleurs diffuses","diffus","tender point","fibromyalgia","fibromyalgie","all over body","all over pain","partout","brouillard","fog","non réparateur","everywhere","chronic pain everywhere"},
        "fibromyalgie":                 {"fibro","widespread pain","douleur diffuse","douleurs diffuses","diffus","tender point","fibromyalgie","partout","brouillard","non réparateur","tout le corps","partout corps"},
        # Maladies psychiatriques — requièrent contexte psychologique explicite
        # NOTE: "depuis 2 mois" (deuil) n'avait pas de mot-clé dépression → depression filtré, RA gagnait!
        "depression":                   {"sad","tristesse","dépression","depressed","hopeless","désespoir","mood","humeur","suicide","anxiety","angoisse","cry","pleure","deuil","grief","décès","deces","isolat","plus envie","no desire","idées noires","dark thoughts","plus de plaisir"},
        "anxiety disorder":             {"anxiety","angoisse","anxiété","panic","panique","worry","inquiétude","peur","fear","stress chronique"},
        # NOTE: Key "bipolar" ne matchait pas "Bipolar Disorder" (name_en)! → ajout des deux formes
        "bipolar":                      {"bipolar","manic","manie","mood swing","humeur","psychose","psychosis","épisode","episode","euphoria","euphorie","hypomani"},
        "bipolar disorder":             {"bipolar","manic","manie","mood swing","humeur","psychose","psychosis","épisode","episode","euphoria","euphorie","hypomani","grandiosity","grandiosité"},
        "trouble bipolaire":            {"bipolaire","manie","manique","euphorie","humeur","psychose","grandiose","épisode"},
        # Complications digestives — requièrent signes spécifiques de complication
        "barrett esophagus":            {"chronic","years","barrett","complication","endoscopy","biopsy","adenocarcinoma","long-standing","longstanding","dysplasia"},
        "esophageal cancer":            {"barrett","dysphagia","weight loss","chronic","bleeding","hematemesis","perte de poids"},
        "gastroparesis":                {"vomit","nausea after","delayed","fullness","diabet","post-surgery","post-op","bloating after eating","postprandial"},
        # Syndromes rares — requièrent terminologie spécifique
        "tracheobronchomalacia":        {"trachea","bronch","trachéo","collaps","stridor","strideur","tube","airway","voie aérienne"},
        "swyer-james syndrome":         {"xray","x-ray","radio","radiograph","lucency","hyperlucent","unilateral","lobe"},
        "parsonage turner syndrome":    {"shoulder","brachial","nerve","plexus","épaule","bras","arm pain sudden","after surgery","post-vaccine"},
        "short stature, hyperextensibility": {"growth","pediatric","genetic","chromosome","child","enfant","height","taille"},
        # Traumatismes — requièrent antécédent de choc/chute
        "concussion":           {"trauma","traumatism","hit","blow","fall","chute","coup","accident","head injury","blessure tête","collision","impact"},
        "traumatic brain injury":{"trauma","hit","blow","fall","chute","coup","accident","head injury","tbi","impact"},
        "subdural hematoma":    {"trauma","hit","blow","fall","chute","coup","accident","head injury","elderly","anticoagulant"},
        # Diverticulose/diverticulite — requiert signes spécifiques
        "diverticulosis and diverticulitis": {"diverticul","diverticulite","diverticulose","rectal bleed","blood stool","sang selles","colon left","left colon","colonoscopy","coloscopie","fever left","fièvre gauche"},
        "diverticulitis":                   {"diverticul","diverticulite","rectal bleed","blood stool","sang selles","fever","fièvre","rigidity","défense"},
        "diverticulosis":                   {"diverticul","diverticulose","colonoscopy","coloscopie","rectal bleed","blood stool","sang selles"},
        # Occlusion intestinale — requiert signes d'obstruction
        "intestinal obstruction":           {"obstruction","occlusion","bowel obstruction","blocked","no stool","pas de selles","cannot pass","absent bowel","distension","distended","vomit fecal","feculent","hernia","adherence","adhesion"},
        "small bowel obstruction":          {"obstruction","occlusion","blocked","no stool","cannot pass","absent bowel","distension","distended","vomit fecal","hernia","adhesion"},
        "large bowel obstruction":          {"obstruction","occlusion","blocked","no stool","cannot pass","absent bowel","distension","distended","vomit fecal","hernia","adhesion"},
        "bowel obstruction":                {"obstruction","occlusion","blocked","no stool","cannot pass","absent bowel","distension","distended","vomit fecal","hernia","adhesion"},
        # Insuffisance cardiaque — gonflement bilatéral chronique
        # NOTE: "les deux" matchait "les deux MAINS" (canal carpien!) → remplacé par "les deux jambes"/"chevilles"
        # NOTE: "both legs"/"bilateral" RETIRÉS — matchaient Guillain-Barré "ascending weakness both legs"!
        # Heart Failure = jambes GONFLÉES/ENFLÉES + orthopnée (pas juste "les deux jambes")
        "heart failure":                    {"orthopnea","orthopnée","paroxysmal nocturnal","jugular","jugulaire","oedème bilatéral","jambes enflées","swollen ankle","ankle swelling","les deux chevilles gonflées","les deux jambes gonflées","jambes gonflées","swollen legs","enflé","gonflé","gonflement jambes","ankle swollen","gonflées"},
        "congestive heart failure":         {"orthopnea","exertion dyspnea","dyspnea on exertion","jugular","oedème","jambes enflées","swollen","gonflé"},
        "heart failure with reduced":       {"orthopnea","exertion","oedème","jambes enflées","swollen"},
        "heart failure with preserved":     {"orthopnea","exertion","oedème","jambes enflées","swollen"},
        # Myélome multiple — ne se présente pas avec un trauma aigu
        "multiple myeloma":                 {"bone pain","douleur osseuse","back pain","anemia","anémie","weakness","weight loss","perte de poids","myeloma","myélome","calcium","protein","protéine","fatigue chronique","chronic fatigue","plasma"},
        # Maladies osseuses rares — requièrent imagerie/chronique, pas un trauma aigu
        "kienbock's disease":               {"wrist","poignet","carpal","lunate","mri","irm","imaging","chronic","avascular","necrosis","osteonecrosis"},
        "kienbock disease":                 {"wrist","poignet","carpal","lunate","mri","irm","chronic","avascular","necrosis"},
        "avascular necrosis":               {"mri","irm","imaging","chronic","avascular","necrosis","osteonecrosis","hip","hanche","femoral"},
        "osteonecrosis":                    {"mri","irm","imaging","chronic","avascular","necrosis","steroid","corticoid","hip","hanche"},
        # Entrées dataset avec key_symptoms corrompus — nécessitent contexte spécifique
        "waterhousefriderichsen syndrome":  {"meningococcal","meningococcemia","septicemia","sepsis","purpura","adrenal","hemorrhage"},
        "waterhouse-friderichsen syndrome": {"meningococcal","meningococcemia","septicemia","sepsis","purpura","adrenal","hemorrhage"},
        "waterhouse friderichsen syndrome": {"meningococcal","meningococcemia","septicemia","sepsis","purpura","adrenal","hemorrhage"},
        "vesicoureteral reflux":            {"urine","urinary","reflux","kidney","rein","ureter","bladder","vesico","hydronephrosis","recurrent uti","uti récidivant"},
        # Maladies infectieuses tropicales — requièrent contexte géographique/épidémique
        "yellow fever":                     {"tropical","fièvre jaune","yellow fever","mosquito","moustique","travel","voyage","jungle","africa","afrique","south america","vaccine","vaccin","endemic"},
        "anthrax":                          {"anthrax","charbon","animal","livestock","bétail","skin","cutaneous","inhalation","biological","bioterrorism","spore"},
        "leprosy":                          {"leprosy","lèpre","lepre","endemic","endémique","skin patch","patch","nerve","nerf","years","années","chronic","tropical"},
        "scurvy":                           {"vitamin c","vitamine c","scurvy","scorbut","malnutrition","diet","régime","sailor","mariner","deficiency","carence"},
        "leishmaniasis":                    {"tropical","sand fly","phlébotome","africa","afrique","asia","south america","skin ulcer","spleen","visceral","sandfly","endemic"},
        "trypanosomiasis":                  {"africa","sleeping sickness","trypanosomiase","tsetse","fly","mouche","endemic"},
        "chagas disease":                   {"south america","amérique du sud","latin","kissing bug","triatomine","chagas","endemic"},
        "typhus":                           {"louse","pou","tick","tique","flea","puce","epidemic","endemic","travel","voyage","crowded","surpeupl"},
        "relapsing fever":                  {"louse","pou","tick","tique","relapsing","rechute","travel","voyage","endemic","africa"},
        # Cardiologie — requièrent symptômes cardiaques spécifiques
        "endocarditis":                     {"heart","cardiac","valve","valvule","murmur","souffle","bacteria","bacteremia","iv drug","iv","bacterémie","emboli","embole","fever","dental","dentaire"},
        "myocarditis":                      {"heart","cardiac","chest pain","palpitations","coeur","inflammation","virus","post-viral","post-infectieux","myocarditis"},
        # Dissection aortique — doit avoir douleur DÉCHIRANTE (PAS juste soudaine/vol)
        # NOTE: "soudain" matchait pour Embolie pulmonaire "douleur soudaine" → retiré
        "aortic dissection":                {"tearing","déchirant","déchirure","déchirante","tearing pain","ripping","severe back sudden","irradiant dos","radiating back","aortic","dissect","marfan","dissection"},
        "pulmonary embolism":               {"clot","thrombose","dvt","thrombosis","deep vein","surgery","post-op","immobilisation","immobility","flight","hemoptysis","hémoptysie","long trip","cancer"},
        "cardiac tamponade":                {"pericardial","fluid","effusion","epanchement","jugular","jugulaire","hypotension","pressure","pressure equaliz"},
        # Hématologie/oncologie — requièrent signes systémiques d'alarme
        "leukemia":                         {"pallor","pâleur","anemia","anémie","bleeding","bruising","ecchymose","petechiae","pétéchies","weight loss","perte de poids","night sweats","sueurs nocturnes","lymph","ganglion"},
        # NOTE: "lymph" SEUL RETIRÉ (mononucléose "ganglions partout" → "lymph nodes everywhere" matchait!)
        # Lymphome = ganglions INDOLORES + symptômes B OU hodgkin explicite (pas fièvre+gorge aiguë)
        "lymphoma":                         {"ganglion indolore","painless lymph","ganglions multiples","multiple nodes","night sweats","sueurs nocturnes","pruritus","prurit","hodgkin","lymphoma","lymphome","splenomegaly","b symptoms","b-symptoms","multiple ganglion","bilateral lymph","axilla neck","ganglions indolores","painless node"},
        "aplastic anemia":                  {"bone marrow","moelle","pancytopenia","aplastic","infection","bleeding","bruising","ecchymose","fatigue chronique"},
        "multiple myeloma":                 {"bone pain","douleur osseuse","back pain","anemia","anémie","weakness","weight loss","calcium","protein","protéine","plasma"},
        # Gynécologie — requièrent contexte gynécologique
        "ovarian cyst":                     {"pelvic","pelvi","ovarian","ovaire","kyste","menstrual","période","period","gynéco","abdominal mass"},
        "ectopic pregnancy":                {"pregnancy","enceinte","grossesse","pelvic","pelvi","vaginal bleeding","tube","trompe","late period","retard"},
        "preeclampsia":                     {"pregnancy","enceinte","grossesse","blood pressure","hypertension","edema","oedème","protein","urine","semaine","trimestre"},
        "polycystic ovary syndrome":        {"menstrual","period","irrégulier","irregular","ovaire","ovary","acne","acné","hair","poil","hirsutism","weight","hormone"},
        # Pneumologie — requièrent tableau clinique spécifique
        "pulmonary fibrosis":               {"chronic","years","années","fibrosis","fibrose","progressive","worsening","breath","dyspnea","dry cough","toux sèche","clubbing","digital"},
        "sarcoidosis":                      {"lymph node","ganglion","bilateral","bilatéral","lung","poumon","eye","oeil","skin","hilar","paratracheal","erythema nodosum"},
        "goodpasture syndrome":             {"hemoptysis","hémoptysie","hematuria","hématurie","blood urine","blood cough","glomerulo","kidney","renal"},
        # Neurologie — requièrent signes neurologiques focaux
        "guillain-barre syndrome":          {"ascending","weakness","bilateral","bilatéral","paralysis","post-viral","post-infectieux","areflexia","reflexes"},
        "myasthenia gravis":                {"weakness","faiblesse","diplopia","ptosis","drooping","swallowing","dysphagia","dysarthria","muscle","fluctuating"},
        "als":                              {"motor","motoneurone","muscle weakness","fasciculation","atrophy","atrophie","progressive","speech","swallowing"},
        "amyotrophic lateral sclerosis":    {"motor","motoneurone","muscle weakness","fasciculation","atrophy","progressive","speech","swallowing"},
        # Rhumatologie — requièrent tableau auto-immun
        "lupus":                            {"butterfly rash","rash papillon","joint","articulaire","kidney","rein","photosensitivity","photosensibilité","malar","autoimmune","auto-immune","chronic"},
        "sjögren":                          {"dry eyes","yeux secs","dry mouth","bouche sèche","sicc","gland","autoimmune","parotid"},
        "scleroderma":                      {"skin hardening","skin tight","peau dure","peau tendue","raynaud","fingers","doigts","esophagus","dysphagia","autoimmune"},
        "vasculitis":                       {"vessel","vasculaire","inflammation","purpura","anca","biopsy","biopsi","kidney","renal","autoimmune"},

        # ── Grippe/Influenza — requiert courbatures/frissons (PAS fièvre seule)
        # NOTE: "pas de fièvre" → GT → "no fever" → "fever" substring match = bug!
        # On utilise courbatures/frissons qui sont moins souvent niés
        # NOTE: "38."/"39."/"40." RETIRÉS de grippe → angine/cholécystite/otite passaient via température!
        # Grippe doit avoir courbatures/frissons/myalgie (PAS juste fièvre)
        "influenza":                        {"courbatures","body ache","aching","myalgia","frissons","chills","muscle pain","douleurs musculaires","grippe","influenza"},
        "flu":                              {"courbatures","body ache","aching","myalgia","frissons","chills"},
        "grippe":                           {"courbatures","body ache","aching","frissons","chills","grippe","influenza","myalgie"},

        # ── GERD / Reflux gastrique — requiert brûlure + après repas (PAS juste gorge)
        "gerd / acid reflux":               {"heartburn","acid reflux","brûlure","burning throat","après repas","after meal","after eating","goût acide","acid taste","regurgitation","remonte","remonter","antacid","antiacide","reflux","gastroesophag"},
        "gerd":                             {"heartburn","acid reflux","brûlure","après repas","after meal","acid taste","regurgitation","remonte","reflux","gastroesophag"},
        "acid reflux":                      {"heartburn","acid","brûlure","after meal","après repas","acid taste","regurgitation","reflux"},
        "gastroesophageal reflux":          {"heartburn","acid","brûlure","after meal","après repas","acid taste","regurgitation","reflux","gastroesophag"},
        "reflux gastro-oesophagien":        {"brûlure","après repas","goût acide","remonte","reflux","antiacide","régurgitation"},

        # ── Gastroentérite — requiert intoxication/diarrhée+vomit (PAS juste "après repas")
        # NOTE: "repas"/"après le repas"/"after meal" RETIRÉS → GERD "brûlures après repas" passait!
        # Gastroentérite = intoxication alimentaire avec diarrhée/vomissements AIGUS
        "gastroenteritis":                  {"gastroent","intoxication","food poison","food poisoning","vomit","vomiting","diarrhea","diarrhée","nausea vomit","diarrhée+vomit","gastro","suspect meal","repas suspect","restaurant","mangé hier","eaten yesterday","j'ai mangé","contaminated"},
        "gastroentérite":                   {"gastroentérite","gastro","intoxication","vomit","diarrhée","diarrhea","repas suspect","mangé hier","contaminated"},
        "infectious gastroenteritis":       {"gastroent","intoxication","food poison","vomit","diarrhee","diarrhée"},
        "gastro":                           {"gastro","intoxication","vomit","diarrhée","diarrhea","repas suspect"},

        # ── Entorse cheville — requiert contexte traumatique
        # NOTE: ajout "ankle"/"cheville"/"gonfl"/"ecchymose" pour cas réels de chute+cheville
        # NOTE: "sport" SEUL RETIRÉ → tendinite achille "sportif" faisait matcher entorse!
        # Entorse = TRAUMA (torsion/chute/faux pas) + cheville (pas juste douleur talon sport)
        "ankle sprain":                     {"twist","twisted","rolled","sprain","entorse","faux pas","tordre","torsion","cheville","ankle","gonfl","ecchymose","bruise","chute+cheville","fall ankle","torsion cheville","twisted ankle","rolled ankle"},
        "entorse de cheville":              {"twist","twisted","rolled","sprain","entorse","faux pas","tordre","cheville","ankle","gonfl","ecchymose","torsion cheville"},
        "ankle injury":                     {"twist","twisted","rolled","sprain","entorse","tordre","ankle","cheville","trauma"},

        # ── Sciatique — requiert irradiation dans la jambe ───────────────────
        "sciatica":                         {"leg","jambe","foot","pied","radiating","irradiant","irradie","hip","hanche","sciatic","electric","down","buttock","fesse","thigh","cuisse","below knee"},
        "sciatique":                        {"leg","jambe","foot","pied","radiating","irradiant","irradie","hip","hanche","sciatic","electric","fesse","thigh","cuisse"},

        # ── Hypothyroïdie — requiert contexte thyroïdien/métabolique ─────────
        "hypothyroidism":                   {"thyroid","thyroïde","cold","frileux","tsh","hormone","thyroxine","hypothyroid","levothyrox","hashimoto","metabolism","bradycardia"},
        "hypothyroïdie":                    {"thyroid","thyroïde","cold","frileux","tsh","hormone","thyroxine","hypothyroid","levothyrox","hashimoto"},

        # ── Paralysie de Bell — requiert contexte FACIAL (PAS juste "bouche de travers" = AVC)
        # NOTE: "bouche" seul matchait AVC → doit require "face"/"facial"/"visage" + paralysie
        "bell's palsy":                     {"face","facial","visage","unilateral","unilatéral","eyelid","paupière","fermer l'œil","cannot close eye","bell palsy","facial palsy","facial nerve","one side face","côté visage"},
        "bell palsy":                       {"face","facial","visage","unilateral","unilatéral","eyelid","paupière","facial palsy","fermer l'œil","bell palsy","facial nerve"},
        "paralysie de bell":                {"face","facial","visage","unilateral","unilatéral","paupière","fermer l'œil","paralysie bell","nerf facial"},

        # ── Infection urinaire — requiert contexte urinaire SPÉCIFIQUE
        # NOTE: "brûlure" seul matchait pour reflux gastrique ("brûlures remontant gorge")!
        # Utiliser "burn urin" ou "dysuria" ou "brûlure urin"
        "urinary tract infection":          {"dysuria","dysurie","cloudy urine","urines trouble","urines malodor","pollakiurie","burning urin","brûlure urin","brûlure miction","douleur uriner","urinary burn","painful urin","fréquent uriner","urge to urin","urgency urin","cystite","cystitis"},
        "uti":                              {"dysuria","dysurie","cloudy","pollakiurie","cystite","burning urin","brûlure urin"},
        "cystitis":                         {"dysuria","dysurie","cloudy","pollakiurie","cystite","burning urin","brûlure urin"},
        "cystite":                          {"dysuria","dysurie","cloudy","pollakiurie","brûlure urin","burning urin"},
        # ── Prostatite — requiert inflammation/douleur prostatique AIGUË
        # NOTE: PSA seul matchait pour cancer prostate → Prostatite gagnait
        # NOTE: ajout "prostate douloureuse"/"brûlure pénis"/"difficulté vider" — les formes exactes du FR
        "prostatitis":                      {"prostate pain","prostate tenderness","painful prostate","prostate toucher","prostate douloureuse","discharge penis","pénis brûlure","brûlure pénis","burning penis","perineal pain","périnée douleur","prostatitis","prostatite","pelvic floor","plancher pelvien","painful ejaculation","prostate infection","prostate inflam"},
        "prostatite":                       {"prostate douleur","prostate douloureuse","toucher prostate","brûlure pénis","pénis brûlure","périnée douleur","prostatite","douleur périnéale","difficulté vider","prostate au toucher"},
        # ── Amygdalite/Tonsillite — requiert amygdale/pus/strep (PAS juste "gorge"/"throat")
        # NOTE: "blanc" seul matchait furoncle → retiré
        # NOTE: "throat"/"gorge" SEULS RETIRÉS → GERD "brûlures remontant vers la gorge" passait!
        # Doit avoir: amygdale/tonsil/strep/pus/angine OU gorge + fièvre haute ensemble
        # NOTE: "sore throat" SEUL RETIRÉ → cancer du larynx "mal de gorge" passait et tonsillite gagnait!
        # Tonsillite doit avoir amygdale/pus/gorge rouge/angine (pas juste "sore throat")
        "tonsillitis":                      {"tonsil","amygdale","pus","strep","angine","pharyngit","gorge rouge","gorge douloureuse","throat infection","tonsill","throat abscess","peritonsillar"},
        "angine":                           {"amygdale","tonsil","strep","pus","angine","gorge rouge","gorge douloureuse","pharyngit","tonsill"},

        # ── Hypotension orthostatique — requiert contexte debout/lever ───────
        "orthostatic hypotension":          {"standing","stand","debout","lever","getting up","arise","rise","position","upright","orthostat","postural","lors du lever"},
        "hypotension orthostatique":        {"standing","stand","debout","lever","getting up","arise","position","upright","orthostat","postural","lors du lever"},

        # ── Insomnie — requiert contexte de non-sommeil (PAS juste somnolence) ───────
        # NOTE: éviter que Sleep Apnea (somnolence diurne) soit identifiée comme Insomnie
        "insomnia":                         {"cannot sleep","insomnia","insomnie","réveil","wake up","difficulty sleeping","ne dors pas","ne peut pas dormir","sleep difficulty","trouble dormir","dors mal","wakening","waking","awake","3h du matin","sleepless","no sleep"},
        "insomnie":                         {"cannot sleep","insomnia","insomnie","réveil","trouble dormir","dors mal","ne dors pas","sleepless"},

        # ── Scarlatine — requiert scarlet/strep/tongue framboise (PAS juste fièvre)
        # NOTE: "fièvre"/"fever"/"rash"/"éruption" RETIRÉS (érysipèle 38.5 passait!)
        # Scarlatine doit avoir: scarlet/scarlatine OU strep OU tongue/langue framboise
        "scarlet fever":                    {"scarlet","scarlatine","strep","strawberry tongue","tongue framboise","langue framboise","scarlatiniforme","streptococcal","streptocoque","rash after sore throat","angine strep"},
        "scarlatine":                       {"scarlatine","strep","langue framboise","scarlatiniforme","streptocoque","streptococcal","angine strep"},

        # ── Bronchite — requiert toux PERSISTANTE/CHRONIQUE (PAS hemoptysis = Cancer poumon)
        # NOTE: "toux"/"chest"/"poitrine" SEULS RETIRÉS (cancer poumon "toux+sang+thoracique" passait!)
        # Bronchite = toux persistante sans sang, souvent chronique (semaines)
        # NOTE: "semaines"/"weeks" RETIRÉS — matchaient "3 semaines après angine" (rhumatisme) et "2 semaines" (Guillain) !
        "bronchitis":                       {"persistent cough","toux persistante","chronic cough","toux chronique","bronchit","toux depuis","cough since","productive cough","toux productive","toux grasse"},
        "bronchite":                        {"toux persistante","toux chronique","toux depuis","bronchite","toux productive","toux grasse"},

        # ── Polyarthrite rhumatoïde — requiert DOIGTS/POIGNETS symétriques (PAS hanche seule)
        # NOTE: "morning stiffness"/"raideur matinale" RETIRÉS (aussi présents dans Arthrose!)
        # RA = petites articulations symétriques: doigts, poignets, mains
        # OA = grosse articulation asymétrique: hanche, genou, 67 ans + usure radio
        # NOTE: "doigts"/"fingers" SEULS RETIRÉS → "fourmillements dans les doigts" (cervicalgie) faisait matcher RA!
        # RA = gonflement SYMÉTRIQUE des petites articulations (pas juste fourmillements)
        "rheumatoid arthritis":             {"poignet","wrist","symmetric","symetr","swollen joint","gonflement articulaire","synovial","rheumatoid","polyarthrit","mains gonflées","hands swollen","bilatéral doigts","bilateral fingers","swollen fingers","doigts gonflés"},
        "polyarthrite rhumatoïde":          {"poignet","mains","symétriq","gonflement","arthrite symétrique","polyarthrite","rheumatoid","bilateral hands","doigts gonflés"},

        # ── Angine de poitrine — requiert EFFORT + douleur thoracique (PAS juste chest)
        # NOTE: "chest"/"poitrine"/"thoracique" SEULS RETIRÉS (cancer poumon "douleur thoracique" passait!)
        # Angine = douleur à l'effort qui DISPARAÎT au repos → nécessite "exertion"/"effort"/"escalier"
        "angina pectoris":                  {"effort","exertion","escalier","stair","coronary","coronaire","ischemi","angina pectoris","à l'effort","upon exertion","when climbing","en montant","au repos disparaît","disappears rest"},
        "angine de poitrine":               {"effort","exertion","escalier","coronaire","ischémie","angine de poitrine","à l'effort","en montant"},

        # ── Mélanome — requiert tache/grain de beauté ────────────────────────────
        # NOTE: Mélanome ne doit pas gagner pour verrues plantaires
        # NOTE: "tache"/"spot" RETIRÉS — "tache sombre au centre de la vision" (DMLA) faisait matcher mélanome!
        # Mélanome = lésion CUTANÉE qui change (grain de beauté, naevus, peau)
        "melanoma":                         {"mole","grain de beauté","asymetric","asymétrique","color change","irregular border","melanoma","mélanome","skin lesion changing","nevus","naevus","changing mole","skin spot","skin","peau lésion","pigmented lesion","lésion pigmentée"},
        "mélanome":                         {"grain de beauté","asymétrique","irrégulier","mélanome","naevus","lésion cutanée","pigment","multicolore","lésion peau","peau qui change"},

        # ── Hydrocéphalie — requiert signes de pression intracrânienne ──────────
        # NOTE: Hydrocéphalie ne doit pas gagner pour ATM/bruxisme/alcoolisme
        # NOTE: ajout "marche"/"marcher"/"walking" pour NPH (normal pressure hydrocephalus = vieux+marche difficile)
        "hydrocephalus":                    {"hydrocephalus","hydrocéphalie","intracranial pressure","pression intracrânienne","shunt","ventriculomegaly","enlarged head","macrocephaly","infant","cerebrospinal","normal pressure","marching","difficulty walking","marche difficile","marcher","gait","démarche"},
        "hydrocéphalie":                    {"hydrocéphalie","hydrocephalus","pression intracrânienne","shunt","macrocéphalie","nourrisson","liquide céphalorachidien","marche difficile","marcher","démarche"},

        # ── Hyperthyroïdie — requiert cœur rapide / tremblements / amaigrissement ─
        # NOTE: éviter que Hyperthyroïdie gagne pour Addison (fatigue+amaigrissement)
        "hyperthyroidism":                  {"rapid heart","fast heart","palpitations","tachycard","tremor","trembling","tremblements","weight loss rapid","amaigrissement rapide","graves","thyrotoxicos","hyperthyroid","thyroïde","thyroid","nerveux","sweating","transpire","heat intolerance"},
        "hyperthyroïdie":                   {"coeur rapide","palpitations","tachycardie","tremblements","amaigrissement rapide","graves","hyperthyroïdie","thyroïde","transpire","nerveux"},

        # ── Hyperparathyroïdie — requiert hypercalcémie / calcul / parathyroïde ─
        # NOTE: éviter que Hyperparathyroïdie gagne pour Cancer du rein
        "hyperparathyroidism":              {"calcium","hypercalcemia","parathyroid","pth","calcul","stone","lithiase","bone pain","douleur osseuse","hyperparathyroid","parathyroïde"},
        "hyperparathyroïdie":               {"calcium","hypercalcémie","parathyroïde","pth","calcul","lithiase","os","hyperparathyroïdie"},

        # ── Incontinence urinaire — requiert perte involontaire d'urine ──────────
        # NOTE: éviter que Incontinence gagne pour Cancer de la vessie (hématurie)
        "urinary incontinence":             {"leakage","leak","perte urine","pertes urinaires","incontinence","perd urine","involuntary","involontaire","laugh","cough sneeze","tousse","éclat de rire","stress incontinence","urgency incontinence"},
        "incontinence urinaire":            {"fuite","perte urine","pertes urinaires","incontinence","involontaire","tousse","éclat de rire","rire"},

        # ── Cellulite infectieuse — requiert extension/warmth/plaie spécifique
        # NOTE: "rouge"/"skin"/"peau"/"infection" RETIRÉS (trop génériques!)
        # → Eczéma "peau rouge suintante" et Furoncle "rouge douloureux" passaient!
        # Cellulite doit avoir: spreading/extending/erysipelas OU plaie+fièvre+warmth
        "cellulitis":                       {"spreading","expanding","s'étend","redness spreading","erysipelas","érysipèle","cellulitis","cellulite infectieuse","plaie infectée","infected wound","gangrene","necrotizing","warm extending","bords nets","plaque nette","jambe rouge chaude","arm red warm"},
        "cellulite infectieuse":            {"s'étend","érysipèle","erysipelas","cellulite infectieuse","plaie infectée","spreading","bords nets","rougeur s'étend"},

        # ── Conjonctivite — requiert sécrétions OCULAIRES (PAS vaginales/urétrales!)
        # NOTE: "discharge" SEUL RETIRÉ → matchait pertes vaginales (Mycose) et urétrite (IST)!
        # NOTE: "sécrétions" SEUL RETIRÉ → même problème
        # Doit avoir: oeil/yeux/red eye + sécrétions oculaires spécifiques
        # NOTE: "oeil"/"eye"/"yeux" SEULS RETIRÉS → rhinite (yeux qui piquent) et orgelet (bord de l'œil) matchaient !
        # Conjonctivite = sécrétions OCULAIRES + rougeur (PAS juste "yeux" ou "œil")
        "conjunctivitis":                   {"conjunctivit","conjonctivit","eye discharge","sécrétions oculaires","eye secretion","larmoiement","watery eye","pink eye","pinkeye","red eye discharge","yeux collés","eye gunk","mucus eye","purulent eye","jaunâtres","verdâtres oeil"},
        "conjonctivite":                    {"conjonctivite","conjunctivit","sécrétions oculaires","larmoiement","yeux collés","sécrétions jaunâtres","sécrétions purulentes","yeux qui collent"},

        # ── Otite — requiert douleur auriculaire (PAS perte auditive seule) ─────
        # NOTE: Otite ne doit pas gagner pour Surdité brusque (sans douleur)
        "otitis media":                     {"ear pain","otalgie","earache","oreille douleur","fièvre","fever","enfant","child","ear","oreille","tympan","drum","pain","douleur"},
        "otite":                            {"douleur oreille","otalgie","oreille","fièvre","douleur","tympan"},
        "otitis":                           {"ear pain","otalgie","earache","ear","oreille","fièvre","fever","pain","douleur"},

        # ── Herpès — requiert cloques/vésicules ─────────────────────────────────
        # NOTE: Herpès ne doit pas gagner pour IST (pertes vaginales sans vésicules)
        "herpes simplex":                   {"blister","vesicle","cloques","vésicule","cold sore","bouton fièvre","ulcer","tingling","picotement","herpes","labial","herpès","genital herpes","herpès génital"},
        "herpès simplex":                   {"cloques","vésicule","bouton","ulcère","herpes","herpès","labial","génital","picotement"},
        "herpes simplex virus":             {"blister","vesicle","cloques","cold sore","ulcer","herpes","herpès"},

        # ── AIT/TIA — requiert épisode TRANSITOIRE résolu ────────────────────────
        # NOTE: AIT ne doit pas gagner pour SEP (faiblesse progressive chronique)
        # NOTE: "episode"/"épisode" RETIRÉS de AIT → "épisodes de vue double" (SEP) matchait AIT !
        # AIT = symptôme TRANSITOIRE qui s'est RÉSOLU (pas des épisodes chroniques progressifs)
        "transient ischemic attack":        {"transient","transitoire","resolved","revenu","everything resolved","tout revenu","10 min","minutes","brief","short","temporary","temporaire","ait","tia","tout revenu normal","revenu à la normale","revenu à normale","everything back"},
        "tia":                              {"transient","transitoire","resolved","revenu","minutes","brief","temporary","ait","tia","revenu à la normale","tout revenu"},

        # ── SOPK — requiert cycles irréguliers + hormones ────────────────────────
        "polycystic ovary syndrome":        {"menstrual","period","irrégulier","irregular","ovaire","ovary","acne","acné","hair","poil","hirsutism","weight","hormone","pcos","sopk","cycle"},
        "syndrome des ovaires polykystiques": {"cycle","irrégulier","acné","poils","hirsutisme","poids","hormones","sopk","ovaires"},

        # ── Fibrose pulmonaire — requiert fibrosis/clubbing/toux sèche SPÉCIFIQUES
        # NOTE: "years"/"années"/"chronic"/"progressive" RETIRÉS (trop génériques!)
        # "60 ans" → "years" → PF gagnait pour cancer thyroïdien → corrigé
        # "25 ans fumeur" → "years" → PF gagnait pour BPCO → corrigé
        "pulmonary fibrosis":               {"fibrosis","fibrose","dry cough","toux sèche","clubbing","digital clubbing","idiopathic","fibrose pulmonaire","crepitations","crépitations","ground glass","verre dépoli","restrictive pattern","fibrosante","fpi"},
        "fibrose pulmonaire idiopathique":  {"fibrose","fibrosante","toux sèche","fpi","idiopathic","clubbing","crepitations"},

        # ── Addison / Insuffisance surrénale — requiert bronze + hypotension ─────
        "addison's disease":                {"bronze","bronzée","hypotension","peau bronze","peau foncée","dark skin","sel","salt","fatigue","addison","adrenal","surrénale","cortisol","ACTH"},
        "addison disease":                  {"bronze","hypotension","peau","dark","sel","salt","addison","adrenal","cortisol"},
        "maladie d'addison":                {"bronze","bronzée","hypotension","peau","sel","salt","addison","surrénale","cortisol"},

        # ── Cancer du pancréas — requiert ictère + douleur dos + amaigrissement ──
        "pancreatic cancer":                {"pancrea","pancreat","jaundice","jaunisse","ictère","back pain","dos","weight loss","perte de poids","cancer pancréas","painless jaundice","obstructive"},
        "cancer du pancréas":               {"pancréas","jaunisse","ictère","dos","perte de poids","cancer","obstructif"},

        # ── Cancer du sein — requiert masse/boule au sein ────────────────────────
        "breast cancer":                    {"breast","sein","mass","masse","lump","boule","mammary","mamm","nipple","mamelon","axillary","aisselle","axillair"},
        "cancer du sein":                   {"sein","masse","boule","mamelon","aisselle","cancer sein"},

        # ── Cancer prostate — requiert PSA ou symptômes spécifiques ──────────────
        "prostate cancer":                  {"psa","prostate cancer","prostatic","cancer prostate","bone metastasis","métastase","difficult urinat","difficulty urinat","prostate mass"},
        "cancer de la prostate":            {"psa","cancer prostate","métastase","difficile uriner","prostate","cancer"},

        # ── Leucémie — requiert pallor/ecchymoses/infections (PAS juste os) ──────
        # NOTE: différencier de Myélome Multiple (douleurs osseuses + protéines)
        "leukemia":                         {"pallor","pâleur","bruise","ecchymose","bleeding","saignement","infection fréquente","frequent infection","white blood","leucocyte","leukemia","leucémie","petechiae","pétéchies","lymphadenopathy","ganglion","anemia"},
        "leucémie":                         {"pâleur","ecchymose","saignement","infection fréquente","leucocyte","leucémie","pétéchies","ganglion","anémie"},

        # ── Anorexie mentale — requiert peur de grossir / image corporelle ───────
        "anorexia nervosa":                 {"peur de grossir","fear of weight","fear gaining","body image","image corporelle","amaigrissement volontaire","restrict","restrictif","anorex","thin","mince","maigre","se voit grosse","sees herself fat"},
        "anorexie mentale":                 {"peur de grossir","image corporelle","anorexie","maigre","se voit grosse","amaigrissement volontaire","restrictif"},

        # ── BPCO/Emphysème — requiert fumeur chronique + dyspnée progressive ────
        "copd":                             {"smoker","fumeur","smoking","fume","chronic","chronique","progressive","progressif","exertion","effort","spirometry","fev1","emphysem","copd","bpco","bronchites répétition","recurrent bronchitis"},
        "copd / emphysema":                 {"smoker","fumeur","smoking","fume","progressive","progressif","exertion","emphysem","copd","bpco"},
        "emphysema":                        {"smoker","fumeur","smoking","emphysem","barrel chest","hyperinflation","air trapping","progressive"},

        # ── SEP / Sclérose en plaques — requiert épisodes neurologiques multiples ─
        # NOTE: différencier d'AVC/AIT (aigu unique) et TVP (jambe gonflée)
        "multiple sclerosis":               {"sclerosis","sclérose","episode","épisode","relaps","progressive","faiblesse progressive","vision","diplopia","numbness","tingling","fatigue sévère","sep","ms ","optic"},
        "sclérose en plaques":              {"sclérose","épisode","rechute","progressive","faiblesse","vision","fourmillements","sep","plaque"},

        # ── Cancer de la vessie — requiert hématurie SANS douleur ────────────────
        # NOTE: éviter que Incontinence gagne pour hématurie indolore
        "bladder cancer":                   {"hematuria","blood in urine","blood urine","sang urine","sang dans les urines","painless","indolore","bladder","vésical","vesical","cystoscopy","mass vésicale","mass vésical"},
        "cancer de la vessie":              {"hématurie","sang urine","indolore","vésical","vessie","cystoscopie","masse","cancer"},

        # ── Cancer du rein — requiert masse rénale / hématurie + flanc ───────────
        "renal cell carcinoma":             {"kidney","rein","renal","hematuria","hématurie","flank","flanc","mass","masse","lumbaire","loin","hypernephroma","renal cell"},
        "cancer du rein":                   {"rein","hématurie","flanc","masse","lombaire","cancer rein"},

        # ── Cancer thyroïdien — requiert masse cervicale + thyroïde ──────────────
        # NOTE: différencier de Fibrose Pulmonaire (dyspnée)
        "thyroid cancer":                   {"thyroid","thyroïde","neck mass","masse cervicale","neck lump","lump neck","hard nodule","nodule dur","hoarseness","enrouement","dysphag","thyroidectomy","cancer thyroïd"},
        "cancer thyroïdien":                {"thyroïde","masse cervicale","nodule","enrouement","dysphagie","cancer thyroïdien"},

        # ── Dyslipidémie — requiert bilan lipidique ───────────────────────────────
        "dyslipidemia":                     {"cholesterol","triglycerides","lipid","hdl","ldl","lipoprote","dyslipid","cholestérol","triglycérides","bilan","statin"},
        "dyslipidémie":                     {"cholestérol","triglycérides","lipide","ldl","hdl","bilan","dyslipidémie"},

        # ── Syndrome métabolique — requiert plusieurs critères ────────────────────
        "metabolic syndrome":               {"metabolic","obésité","obese","waist","tour de taille","triglycerides","triglycérides","glycémie","glucose","tension","syndrome","metabolic syndrome"},
        "syndrome métabolique":             {"tour de taille","triglycérides","glycémie","tension","syndrome métabolique","obésité"},

        # ── Obésité morbide — requiert IMC élevé ─────────────────────────────────
        "morbid obesity":                   {"bmi","imc","obesity","obésité","overweight","surpoids","weight","poids","morbid","morbide"},
        "obésité morbide":                  {"imc","obésité","surpoids","poids","morbide","imc 4"},

        # ── Cancer du col de l'utérus — requiert saignements post-coïtaux / HPV ──
        "cervical cancer":                  {"cervical","cervix","col utérus","col","hpv","papillomavirus","pap smear","saignement","bleeding","post-coital","intercourse","rapport","dysplasie","dysplasia"},
        "cancer du col":                    {"col utérus","col","hpv","papillomavirus","saignement","rapport","dysplasie","cancer"},

        # ── Goitre — requiert masse thyroïdienne (PAS juste cou) ─────────────────
        "goiter":                           {"thyroid","thyroïde","goiter","goitre","neck","cou","swelling","gonflement","nodule","mass","thyroid swelling","thyroïde gonflée"},
        "goitre thyroïdien":                {"thyroïde","goitre","cou","gonflement","nodule","masse","thyroïde gonflée"},

        # ── Sinusite — requiert symptômes nasaux/sinus (PAS juste maux de tête) ────
        # NOTE: Sinusite gagnait pour verrues plantaires (sans context requis)
        "sinusitis":                        {"sinus","sinusite","nez bouché","stuffy nose","blocked nose","congestion","pression sinus","pressure sinus","maxillair","frontal sinus","nasal","rhinosinusit","nez","nose"},
        "sinusite":                         {"sinus","sinusite","nez bouché","congestion","pression sinus","nasal","rhinosinusit","nez","frontal"},

        # ── Anémie — requiert palleur/hémoglobine/ferritine (PAS juste fatigue) ─────
        # NOTE: Anémie gagnait pour Parkinson et Addison (fatigue seule)
        "anemia":                           {"pallor","pâleur","pale","hemoglobin","hémoglobine","ferritin","ferritine","blood count","numération","anemia","anémie","iron","fer","fatigue+pale","red blood cell","globule rouge","MCV","MCH"},
        "anémie":                           {"pâleur","pâle","hémoglobine","ferritine","anémie","fer","numération","globule rouge","MCV"},

        # ── Tendinite achille — requiert tendon d'achille (PAS talon plantaire) ─────
        # NOTE: Tendinite achille gagnait pour Fasciite plantaire "premier pas matin"
        # NOTE: ajout "talon arrière" (ordre inversé de "arrière talon") + "course"/"sportif"
        "achilles tendinitis":              {"achilles","achille","tendon","back of heel","arrière talon","talon arrière","tendinit","heel cord","tendon calcanéen","posterior heel","heel pain sport","heel running","talon course","running heel"},
        "tendinite achilléenne":            {"achille","achilléen","tendon","arrière talon","talon arrière","tendinite achille","talon course","talons"},

        # ── Tendinite épaule — requiert épaule (PAS bas du dos) ──────────────────────
        # NOTE: Tendinite épaule gagnait pour Lombalgie "soulever des cartons"
        # NOTE: "shoulder"/"épaule" SEULS RETIRÉS → matchaient lithiase vésiculaire (douleur épaule référée)
        # Tendinite épaule doit avoir mouvement du bras + épaule (pas juste "épaule douloureuse")
        "shoulder tendinitis":              {"rotator cuff","coiffe","arm elevation","lever bras","abduction","impingement","acromion","deltoid","cannot lift arm","impossible lever bras","bras impossible","élever bras","raise arm","élévation bras"},
        "tendinite de l'épaule":            {"coiffe","rotation","lever bras","deltoïde","acromion","impingement","impossible lever","élever bras","élévation"},

        # ── Lymphome manteau — requiert pathologie spécifique (PAS juste ganglions) ──
        # NOTE: MCL gagnait pour Mononucléose (ganglions cervicaux gonflés)
        "mantle cell lymphoma":             {"mantle","mantle cell","lymphome manteau","cyclin d1","cyclin","histology","biopsy lymphoma","ki67","specific lymphoma","rare lymphoma","cd5","blastoid","mantle zone"},
        "lymphome des cellules du manteau": {"manteau","mantle","cyclin d1","biopsy","histologie","rare","cd5","blastoid"},

        # ── Verrues — requiert contexte viral plantaire (PAS autre lésion) ───────────
        "plantar warts":                    {"wart","verrue","papillomavirus","hpv plantar","plante pied","sole foot","excroissance","hard growth","mosaic wart","verrues plantaires"},
        "warts":                            {"wart","verrue","papillomavirus","excroissance","growth","hard bump skin"},

        # ── Hypoparathyroïdie — requiert calcium bas/crampes/tétanie ────────────────
        # NOTE: Hypoparathyroïdie gagnait pour AVC (engourdissement)
        "hypoparathyroidism":               {"calcium","hypocalcemia","hypocalcémie","tetany","tétanie","crampe","spasm","chvostek","trousseau","parathyroid","parathyroïde","low calcium","calcium bas","perioral","perioral tingling"},
        "hypoparathyroïdie":                {"calcium","hypocalcémie","tétanie","crampe","spasme","chvostek","trousseau","parathyroïde","calcium bas","fourmillements bouche"},

        # ── Parkinson — requiert tremblement repos + rigidité (PAS juste "lent") ─────
        "parkinson's disease":              {"tremor","tremblement","shaking","resting tremor","tremblement repos","rigidity","rigidité","bradykinesia","bradykinésie","slow movement","parkinson","shuffling gait","marche lente","pill-rolling","mask face"},
        "maladie de parkinson":             {"tremblement","rigidité","bradykinésie","parkinson","marche lente","tremblement repos","masque parkinson"},

        # ── Érysipèle — requiert plaque NETTE + bords précis (différencier de Furoncle) ─
        "erysipelas":                       {"erysipelas","érysipèle","plaque nette","bords nets","bright red","rouge brillant","well-defined","well defined","sharp border","jambe rouge","leg red","streptococ","beta strep"},
        "érysipèle":                        {"érysipèle","erysipelas","plaque nette","bords nets","rouge brillant","bien délimité","streptocoque"},

        # ── Furoncle/Abcès — requiert point blanc / pus / fluctuance ────────────────
        # NOTE: Furoncle gagnait derrière Cellulite (qui avait rouge+chaud seuls)
        "furuncle / skin abscess":          {"furuncle","furoncle","boil","abscess","abcès","pus","white head","point blanc","fluctuant","fluctuance","folliculitis","folliculite","pustule","draining","central necrosis","nécrose centrale"},
        "furoncle":                         {"furoncle","furuncle","abcès","pus","point blanc","fluctuant","folliculite","pustule"},

        # ── Herpes génital — requiert vésicules/cloques génitales (PAS juste brûlure) ─
        # NOTE: Herpès génital gagnait pour Chlamydia "pertes vaginales + brûlure rapports"
        "genital herpes":                   {"blister","vesicle","cloques","vésicule","genital blister","blister génital","ulcer genital","ulcère génital","herpes genital","herpès génital","labial genital","cold sore genital","burning blister","tingling genital"},
        "herpès génital":                   {"cloques génitales","vésicules génitales","ulcère génital","herpès génital","brûlure+vésicule","blister"},

        # ── Chlamydia / Gonorrhée — requiert rapport non protégé + pertes/brûlure ────
        "chlamydia / gonorrhea":            {"chlamydia","gonorrhea","gonorrhée","sexually transmitted","unprotected","rapport non protégé","discharge","pertes","sti","ist","urethritis","cervicitis","uréthrite"},
        "chlamydia":                        {"chlamydia","sexually transmitted","unprotected","rapport non protégé","discharge","sti","ist"},
        "gonorrhea":                        {"gonorrhea","gonorrhée","sexually transmitted","unprotected","rapport non protégé","discharge","sti"},

        # ── Infarctus du myocarde — requiert douleur thoracique + irradiation ──────
        "heart attack":                     {"crushing","pressure","squeezing","left arm","mâchoire","jaw","bras gauche","infarct","myocardial","troponin","ecg","st elevation","heart attack","cardiac enzyme","tightness chest","serrement","oppression poitrine"},
        "myocardial infarction":            {"crushing","pressure","squeezing","left arm","jaw","bras gauche","infarct","myocardial","troponin","ecg","st elevation","cardiac enzyme","tightness"},
        "infarctus du myocarde":            {"crushing","serrement","oppression","bras gauche","mâchoire","infarctus","myocardique","troponine","ecg","enzyme cardiaque"},

        # ── Arythmie — requiert cœur irrégulier / palpitations ─────────────────────
        "arrhythmia":                       {"palpitations","palpitation","heart rate","cœur irrégulier","irregular heart","tachycard","fibrillat","coeur bat","cœur bat","heartbeat","arrhythmia","arythmie","irrégulier","flutter","irregular"},
        "cardiac arrhythmia":               {"palpitations","palpitation","irregular heart","tachycard","fibrillat","arrhythmia","arythmie","flutter"},
        "atrial fibrillation":              {"palpitations","palpitation","fibrillat","irregular","irrégulier","tachycard","flutter","afib"},

        # ── Ulcère peptique — requiert douleur à JEUN (différencier de Gastrite) ────
        "peptic ulcer":                     {"à jeun","fasting","empty stomach","hunger pain","antacid","antiacide","peptic","ulcer","h pylori","nocturnal pain","réveil nocturne","soulagé manger","soulagé en mangeant","empty"},
        "peptic ulcer disease":             {"à jeun","fasting","empty stomach","hunger pain","antacid","peptic","ulcer","h pylori","nocturnal pain","réveil nocturne"},
        "duodenal ulcer":                   {"à jeun","fasting","empty stomach","hunger pain","nocturnal pain","réveil nocturne","antacid","ulcer","h pylori"},
        "ulcère gastrique":                 {"à jeun","estomac vide","faim","antiacide","ulcère","h pylori","réveil nocturne","soulagé"},

        # ── Gastrite — requiert facteur IRRITANT (aspirin/alcool/café/nsaid) PAS juste épigastrique
        # NOTE: "épigastrique"/"estomac"/"stomach" RETIRÉS (cancer gastrique "satiété précoce + épigastrique" passait!)
        # Gastrite = douleur aggravée par aspirine/alcool/café/anti-inflamm/stress
        "gastritis":                        {"gastrit","aspirin","aspirine","alcohol","alcool","stress","café","coffee","nsaid","ibuprofène","anti-inflamm","ibuprofen","naproxen","diclofenac","anti-douleur","painkiller","brûlure estomac"},
        "gastrite":                         {"gastrite","aspirine","alcool","stress","ibuprofène","anti-inflamm","café","brûlure estomac"},

        # ── HBP — requiert NOCTURIES (se lever la nuit) — différenciateur clé vs Cancer Prostate
        # NOTE: "jet faible"/"weak stream" RETIRÉS (aussi présents dans Cancer Prostate!)
        # BPH = NOCTURies + vidange incomplète (pas douleur lombaire ni PSA élevé)
        "benign prostatic hyperplasia":     {"nocturies","nocturie","nocturia","se lever nuit","getting up night","night urination","overactive bladder","incomplete emptying","vidange incomplète","luts","bph","hyperplasi","pollakiurie"},
        "bph":                              {"nocturies","nocturie","nocturia","bph","hyperplasi","se lever nuit","getting up night"},
        "hyperplasie prostate":             {"nocturies","nocturie","hyperplasie","se lever nuit","vidange incomplète","luts"},

        # ── Goutte — requiert gros orteil / articulation + acide urique ─────────────
        "gout":                             {"gros orteil","big toe","great toe","orteil","uric","acide urique","gout","goutte","urate","podagra","toe redness","hot joint","joint redness","beer","bière","joint"},
        "goutte":                           {"gros orteil","orteil","acide urique","goutte","urate","podagra","articulation chaude","rougeur","bière"},

        # ── Hémorroïdes — requiert contexte anal/rectal ────────────────────────────
        "hemorrhoids":                      {"anal","rectal","anus","rectum","selles","stool","prurit anal","hémorroïdes","hemorrhoid","sang selles","blood stool","saignement anal","boule anus","douleur assise","protrusion","thrombosed"},
        "hémorroïdes":                      {"anal","anus","rectum","selles","prurit anal","hémorroïdes","sang selles","saignement anal","boule anus","douleur assise"},

        # ── Spondylarthrite ankylosante — requiert raideur matinale AMÉLIORÉE ───────
        "ankylosing spondylitis":           {"spondyl","ankylos","morning stiffness","raideur matinale","améliore mouvement","improve movement","young","jeune","sacroiliitis","hla-b27","fessière","buttock","radiating buttock","lombaire","young man","30 ans","sacro"},
        "spondylarthrite ankylosante":      {"spondyl","ankylos","raideur matinale","améliore","sacro-iliaque","hla-b27","fessière","jeune","lombaire"},

        # ── Ménopause — requiert bouffées de chaleur + arrêt cycles ─────────────────
        "menopause":                        {"hot flash","bouffée de chaleur","chaleur","sécheresse vaginale","menopaus","ménopaus","arrêt cycles","cycles arrêtent","perimenopause","climact","flush","règles arrêtées","règles stops"},
        "ménopause":                        {"bouffée de chaleur","chaleur","sécheresse vaginale","ménopause","arrêt cycles","climactère","flush"},

        # ── Radiculopathie cervicale — requiert irradiation BRAS + fourmillements ───
        "cervical radiculopathy":           {"radiating arm","irradiant bras","fourmillements bras","fourmillements doigts","numbness arm","tingling arm","brachial","cervical herni","radiculopat","doigts engourdis","arm pain","cervicalgie bras"},
        "radiculopathie cervicale":         {"bras","fourmillements bras","fourmillements doigts","engourdissement bras","cervical","radiculopathie","hernie cervicale"},

        # ── Maladie de Lyme — requiert tique + érythème migrant ────────────────────
        "lyme disease":                     {"tick","tique","lyme","borrelia","erythema migrans","érythème migrant","tache rouge tique","bull eye","after tick","piqûre tique","rash tick"},
        "maladie de lyme":                  {"tique","lyme","borrelia","érythème migrant","tache rouge","piqûre tique"},

        # ── VIH/SIDA — requiert immunodéficience / infections opportunistes ─────────
        "hiv / aids":                       {"candid","candidose","opportunist","hiv","vih","immunodefic","cd4","multiple infections","infections répétition","aids","sida"},
        "hiv":                              {"hiv","vih","aids","sida","cd4","immunodefic","opportunist","candid","multiple infections"},
        "aids":                             {"aids","sida","hiv","vih","cd4","opportunist","immunodefic","infections répétition"},

        # ── Syphilis — requiert chancre / ulcère génital + contexte MST ─────────────
        "syphilis":                         {"chancre","painless ulcer","ulcère indolore","syphilis","treponema","vdrl","tpha","lues","penile ulcer","ulcère pénis","painless genital","genital ulcer","génitale","chancre"},
        "syphilis (secondary)":             {"rash","éruption","palms","paumes","soles","plantes","secondary syphilis","vdrl","tpha"},

        # ── Syndrome de Cushing — requiert moon face + obésité centrale ─────────────
        "cushing's syndrome":               {"moon face","visage en lune","central obesity","obésité centrale","vergetures violettes","purple striae","buffalo hump","buffalo","cushing","hypercorticism","cortisol","corticosteroid","striae"},
        "cushing syndrome":                 {"moon face","central obesity","purple striae","buffalo hump","cushing","cortisol","corticosteroid"},
        "syndrome de cushing":              {"visage lunaire","obésité centrale","vergetures violettes","bosse buffalo","cushing","cortisol","corticostéroïde"},

        # ── Ostéoporose — requiert fracture minime / densité osseuse ─────────────────
        "osteoporosis":                     {"fracture minimal","fracture minime","fractures multiples","bone density","osteoporos","ostéoporose","dexa","bisphosphonate","calcium deficien","menopause fracture","vertebral fracture","hip fracture","wrist fracture","minimal trauma"},
        "ostéoporose":                      {"fracture","densité osseuse","ostéoporose","dexa","bisphosphonate","ménopause","calcium","minime"},

        # ── Fasciite plantaire — requiert douleur talon PREMIER PAS ─────────────────
        "plantar fasciitis":                {"heel","talon","premier pas","first step","morning step","plante du pied","plantar","fascii","arch pain","sole foot","marcher sur clou","clou","heel pain"},
        "fasciite plantaire":               {"talon","premier pas","plante du pied","fasciite","douleur talon","matin","aponévrose"},

        # ── Lombalgie aiguë — requiert contexte de soulèvement/effort ───────────────
        "acute low back pain":              {"soulever","lifting","after lifting","après soulever","après avoir soulevé","aigu","sudden","soudain","bending","pencher","lumbago","lombalgie","back pain","bas du dos","lumbar"},
        "lumbago":                          {"soulever","lifting","bending","pencher","lumbago","lombalgie","bas du dos","lumbar","mouvement"},

        # ── Mononucléose — requiert fatigue EXTRÊME + adolescent + ganglions ────────
        "mononucleosis":                    {"mono","ebv","epstein","kissing disease","extrême fatigue","extreme fatigue","ganglions cervicaux","cervical lymph","gorge rouge","fièvre 40","fever 40","splenomegaly","rate","amygdales","ganglions partout","lymph nodes","adenopathy"},
        "infectious mononucleosis":         {"mono","ebv","epstein","kissing disease","fatigue extrême","ganglions","splenomegaly","lymph nodes swollen","gorge rouge","fièvre 40"},
        "mononucléose":                     {"mono","ebv","epstein","fatigue extrême","ganglions cervicaux","gorge","rate","ganglions partout","fièvre 40"},

        # ── Rosacée — requiert rougeur faciale persistante ────────────────────────────
        "rosacea":                          {"redness face","rougeur visage","facial redness","flushing","flush","érythème facial","rosacée","rosacea","cheeks","joues","nose red","nez rouge","papules rosacée"},
        "rosacée":                          {"rougeur visage","rougeur","érythème facial","rosacée","bouffées","joues","nez rouge"},

        # ── Calcul vésiculaire — requiert douleur SOUS-COSTALE DROITE après repas ────
        "gallstones":                       {"gallstone","calcul","biliaire","right upper","sous-costal droit","après repas","after meal","fatty","gras","radiate shoulder","épaule","nausea after fat","cholédoque"},
        "cholelithiasis":                   {"gallstone","calcul biliaire","right upper","sous-costal droit","après repas","fatty","nausea","cholécystite","cholédoque"},
        "cholecystitis":                    {"gallstone","calcul","biliaire","right upper","sous-costal droit","fever","fièvre","cholécystite","cholecystit"},
        "cholélithiase":                    {"calcul","biliaire","sous-costal droit","après repas","gras","épaule","nausée"},

        # ── Coqueluche — requiert quinte de toux en chant du coq ─────────────────────
        "whooping cough":                   {"whooping","coqueluche","paroxysmal cough","quinte","chant du coq","vomit after cough","child cough","pertussis","bordetella","reprise inspiration bruyante"},
        "pertussis":                        {"whooping","coqueluche","paroxysmal cough","quinte","pertussis","bordetella","reprise inspiration"},
        "coqueluche":                       {"coqueluche","quinte","chant du coq","vomit après toux","pertussis","bordetella"},

        # ── Rougeole — requiert éruption + taches de Koplik ──────────────────────────
        # NOTE: ajout "pas vacciné"/"descend"/"exanthème" — traductions variées de "non vacciné"
        "measles":                          {"measles","rougeole","koplik","morbillivirus","rash fever","unvaccinated","non vacciné","pas vacciné","éruption face","descending rash","exanthème","maculo-papuleux","descend visage","spreading rash","descending","rash descend"},
        "rougeole":                         {"rougeole","koplik","éruption","non vacciné","pas vacciné","exanthème","maculo-papuleux","descend","visage corps","rash descend"},

        # ── Varicelle — requiert vésicules PRURIGINEUSES (PAS juste urticaire/allergie) ──
        # NOTE: urticaire "boutons rouges qui démangent" sans vésicules ne doit pas matcher varicelle
        "chickenpox":                       {"chickenpox","varicelle","vesicle","vésicule","blister","cloque","itchy vesicles","vésicules prurigineuses","enfant","child","unvaccinated","crusts","croûtes","all over body","partout corps"},
        "varicelle":                        {"varicelle","vésicule","vesicle","cloques","prurigineuses","enfant","non vacciné","croûtes","partout"},

        # ── Zona — requiert distribution métamérique + brûlure ──────────────────────
        "shingles":                         {"shingles","zona","dermatomal","dermatome","one side","unilatéral","vesicles band","bande vésicule","burning rash","burning skin","brûlure peau","reactivation","postherpetic"},
        "zona":                             {"zona","dermatomal","côté","unilatéral","vésicules","bande","brûlure peau","douleur",},

        # ── Urticaire ancienne définition (remplacée plus bas par la version complète) ──

        # ── PTSD — requiert trauma antécédent + flashbacks ────────────────────────────
        "ptsd":                             {"ptsd","post traumatic","post-traumatique","flashback","nightmare","cauchemar","intrusion","hypervigilance","avoidance","trauma","accident","war","guerre","aggression","abus"},
        "post-traumatic stress disorder":   {"ptsd","post traumatic","flashback","nightmare","intrusion","hypervigilance","trauma","accident","war"},

        # ── Lupus — requiert rash papillon + atteinte multi-organes ─────────────────
        # Already defined above but add reinforcement:
        "lupus erythematosus":              {"butterfly rash","rash papillon","joint","articulaire","photosensitivity","photosensibilité","malar rash","autoimmune","renal","rein","chronic","ana","antinuclear"},
        "systemic lupus erythematosus":     {"butterfly rash","malar rash","joint","kidney","rein","photosensitivity","autoimmune","ana","antinuclear","systemic","chronique"},

        # ── Trouble anxieux généralisé — requiert anxiété chronique / inquiétude ─────
        "generalized anxiety disorder":     {"anxiety","anxiété","angoisse","worry","inquiétude","excessive worry","constant worry","tension musculaire","muscle tension","concentration","irritable","sleep","sommeil","weeks","mois"},
        "trouble anxieux généralisé":       {"anxiété","angoisse","inquiétude","excessive","tension musculaire","irritable","sommeil","mois"},

        # ── Trouble panique — requiert attaques de panique distinctes ────────────────
        "panic disorder":                   {"panic attack","attaque panique","sudden fear","peur intense","heart racing","chest tightness","dying","mourir","recurrent","récurrent","agoraphobia","anticipatory"},
        "trouble panique":                  {"attaque panique","peur intense","cœur accéléré","oppression","mourir","récurrent","agoraphobie"},

        # ── Burnout — requiert épuisement professionnel ───────────────────────────────
        "burnout":                          {"burnout","work","travail","professional","professionnel","exhaustion","épuisement","cynicism","cynisme","reduced accomplishment","overload","surcharge","emotional exhaustion"},
        "épuisement professionnel":         {"travail","professionnel","épuisement","burnout","cynisme","surcharge","émotionnel"},

        # ── Dermatite de contact — requiert allergène + contact spécifique ───────────
        "contact dermatitis":               {"contact","allergic","allergique","rash","nickel","latex","soap","detergent","savon","occupational","occupationnel","localized","localisé","vesicles","vésicules","érythème"},
        "dermatite de contact":             {"contact","allergique","nickel","latex","savon","détergent","occupationnel","rash localisé"},

        # ── AVC hémorragique — requiert tonnerre/perte conscience ────────────────────
        "hemorrhagic stroke":               {"thunderclap","tonnerre","sudden headache","céphalée brutale","intracerebral","hémorragique","subarachnoid","loss consciousness","perte conscience","hemiplegia","hémiplégie","hemorrhage","hémorragie"},
        "avc hémorragique":                 {"tonnerre","céphalée brutale","conscience","hémorragie","hémiplégie","subarachnoïdien"},

        # ── Insuffisance rénale chronique — requiert créatinine/protéinurie ──────────
        "chronic kidney disease":           {"creatinine","créatinine","proteinuria","protéinurie","renal failure","insuffisance rénale","dialysis","dialyse","nephrology","néphro","kidney function","filtration","gfr","eGFR"},
        "insuffisance rénale chronique":    {"créatinine","protéinurie","insuffisance rénale","dialyse","néphro","filtration","chronique"},

        # ── Cirrhose hépatique — requiert ascite/varices/encéphalopathie ─────────────
        "liver cirrhosis":                  {"cirrhosis","cirrhose","ascites","ascite","varices","portal hypertension","encephalopathy","encéphalopathie","jaundice","jaunisse","alcohol chronic","alcool chronique","hepatitis chronic"},
        "cirrhose hépatique":               {"cirrhose","ascite","varices","hypertension portale","encéphalopathie","jaunisse","alcool"},

        # ── Anémie ferriprive — requiert palleur + hémoglobine basse ─────────────────
        "iron deficiency anemia":           {"iron","fer","ferritin","ferritine","hemoglobin","hémoglobine","pallor","pâleur","pale","fatigue","anemia","anémie","ferriprive","menstrual loss","pertes menstruelles"},
        "anémie ferriprive":                {"fer","ferritine","hémoglobine","pâleur","anémie","ferriprive","pertes menstruelles"},

        # ── Carence en vitamine B12 — requiert neuropathie + végétarien/anémie ───────
        "vitamin b12 deficiency":           {"b12","vitamin b12","neuropathy","neuropathie","numbness","tingling","megaloblastic","mégaloblaste","vegetarian","végétarien","pallor","pâleur","fatigue","glossitis"},
        "carence en vitamine b12":          {"b12","vitamine b12","neuropathie","fourmillements","végétarien","pâleur","anémie mégaloblaste"},

        # ── Mastodynie — requiert douleur mammaire cyclique ───────────────────────────
        "mastodynia / breast tenderness":   {"breast pain","douleur sein","mastodynie","premenstrual","prémenstruel","cyclical","cyclique","bilateral breast","seins bilatéral","hormonal","hormones","before period","avant règles","mastalgia"},
        "mastodynie":                       {"douleur sein","mastodynie","prémenstruel","cyclique","bilatéral","avant règles","mastalgie"},

        # ── Péritonite — requiert ventre de bois + défense généralisée ───────────────
        "peritonitis":                      {"rigid","rigide","board","ventre de bois","rebound tenderness","défense","guarding","diffuse pain","douleur diffuse","perforation","periton","péritone"},
        "péritonite":                       {"rigide","ventre de bois","défense","douleur diffuse","perforation","péritone","fièvre"},

        # ── Stéatose hépatique — requiert foie gras / obésité / alcool ───────────────
        "fatty liver disease":              {"fatty liver","stéatose","nash","nafld","liver fat","foie gras","obese","obésité","alcohol","alcool","metabolic","triglycerides","ultrasound liver","échographie foie"},
        "stéatose hépatique":               {"stéatose","foie gras","nash","nafld","obésité","alcool","métabolique","triglycérides"},

        # ── Cancer de l'estomac — requiert satiété précoce + amaigrissement + âge ───
        # NOTE: Pancreatitis gagnait pour "satiété précoce + épigastrique + amaigrissement"
        "gastric cancer":                   {"early satiety","satiété précoce","satiété rapide","anorexia","perte appétit","anorexie","weight loss","amaigrissement","hematemesis","vomiting blood","stomach mass","masse estomac","gastric cancer","cancer estomac","vomit blood","epigastric+weight"},
        "stomach cancer":                   {"early satiety","satiété précoce","anorexia","perte appétit","weight loss","amaigrissement","hematemesis","stomach cancer","cancer estomac"},
        "cancer de l'estomac":              {"satiété précoce","satiété rapide","anorexie","perte appétit","amaigrissement","vomissement sang","masse estomac","cancer estomac"},

        # ── Myélome multiple — requiert protéines anormales (différencier Leucémie) ──
        # NOTE: Leucémie gagnait pour "douleurs osseuses + infections fréquentes"
        # Myélome = PROTÉINES anormales + douleurs osseuses diffuses (pas juste infections)
        "multiple myeloma":                 {"myeloma","myélome","monoclonal","protein","protéine anormale","abnormal protein","bence jones","plasma cell","plasmocyte","bone pain","douleur osseuse","hypercalcemia","hypercalcémie","calcium","renal failure rein","lytic lesion","lésion lytique"},
        "myélome multiple":                 {"myélome","protéine anormale","monoclonal","plasmocyte","douleur osseuse","hypercalcémie","calcium","insuffisance rénale","lésion lytique"},

        # ── Mononucléose — requiert adolescent + ganglions cervicaux + gorge ─────────
        # NOTE: MCL gagnait pour mononucléose → MCL nécessite "mantle"/"biopsy"/"cyclin"

        # ── Vitiligo — requiert dépigmentation cutanée ───────────────────────────────
        "vitiligo":                         {"vitiligo","depigmentation","dépigmentation","white patch","tache blanche","taches blanches","skin color loss","perte couleur","pale patch","white skin","amelanosis"},

        # ── Psoriasis — requiert plaques SQUAMEUSES (PAS suintante = Eczéma) ─────────
        # NOTE: Psoriasis gagnait pour Eczéma "peau rouge suintante plis coudes"
        "psoriasis":                        {"psoriasis","scaly","squameux","silvery","argenté","squameuse","scaly plaque","thick plaque","knees","genou","elbow","coude","scalp","cuir chevelu","nail","ongles","psoriatic"},

        # ── Arthrose — requiert articulation + âge/usure (PAS talon/dos aigu) ─────────
        # NOTE: Osteoarthritis gagnait pour Fasciite plantaire et Lombalgie aiguë
        "osteoarthritis":                   {"arthros","osteoarthrit","joint","articulation","usure","cartilage","radiograph","radio","xray","x-ray","dégénérescen","degenerative","worn joint","hanche","genou","knee","hip","age 60","age 65","67 ans","70 ans"},
        "arthrose":                         {"arthrose","articulation","usure","cartilage","radiographie","dégénérescence","hanche","genou","radiographie"},

        # ── Canal carpien — requiert poignet + fourmillements mains ────────────────────
        "carpal tunnel syndrome":           {"carpal","tunnel","wrist","poignet","hands","mains","tingling hands","fourmillements mains","fourmillements doigts","numbness hands","grip","prise","thenar","median nerve","night tingling"},
        "syndrome du canal carpien":        {"canal carpien","poignet","mains","fourmillements mains","fourmillements doigts","nuit","prise"},

        # ── Torsion ovarienne — requiert urgence pelvienne gynéco ─────────────────────
        "ovarian torsion":                  {"ovarian torsion","torsion ovarienne","pelvic pain severe","douleur pelvienne soudaine","ovary","ovaire","nausea vomit","acute pelvic","sudden pelvic","gynecologic emergency"},
        "torsion ovarienne":                {"torsion ovarienne","torsion ovaire","douleur pelvienne","soudaine","nausée","urgence gynéco","ovaire"},

        # ── Névralgie du trijumeau — requiert douleur faciale ÉLECTRIQUE ───────────────
        # NOTE: Trigeminal Neuralgia gagnait pour Cancer thyroïdien sans aucun keyword commun
        # NOTE: "jaw pain" RETIRÉ de névralgie trijumeau → ATM/Bruxisme "mâchoire" faisait gagner trijumeau!
        # Névralgie trijumeau = douleur ÉLECTRIQUE/DÉCHARGE (PAS claquement/grincement = ATM)
        "trigeminal neuralgia":             {"trigeminal","trijumeau","electric pain","shooting face","lightning pain","névralgie","nevralgie","stabbing face","electric shock","décharge faciale","electric","électrique","décharge","choc électrique","éclair","fulgurante","triggered by touch","déclenché toucher","courant d'air"},
        "névralgie du trijumeau":           {"trijumeau","névralgie","douleur électrique","décharge électrique","éclair douleur","choc visage","visage électrique","courant d'air","déclenché"},

        # ── Varicelle — ajout alias "varicella" (name_en dans le dataset) ──────────────
        "varicella":                        {"chickenpox","varicelle","vesicle","vésicule","blister","cloque","itchy vesicles","vésicules prurigineuses","child","enfant","unvaccinated","crusts","croûtes","all over body","partout"},

        # ── Zona — ajout alias "herpes zoster" (name_en dans le dataset) ───────────────
        "herpes zoster":                    {"shingles","zona","dermatomal","dermatome","one side","unilatéral","vesicles band","burning rash","burning skin","brûlure peau","reactivation","postherpetic","ceinture"},
        "herpes zoster (shingles)":         {"shingles","zona","dermatomal","one side","unilatéral","burning","brûlure","band"},

        # ── Verrues — requiert excroissances dures sur peau ─────────────────────────────
        "warts":                            {"wart","verrue","papillomavirus","excroissance","hard growth","growth skin","skin bump","plantaire","plante pied"},
        "plantar warts":                    {"wart","verrue","plantar","plantaire","plante du pied","sole","excroissance pied"},

        # ── VIH/SIDA — déjà ajouté ci-dessus ────────────────────────────────────────

        # ── Cancer du poumon — requiert hémoptysie OU fumeur+poids+masse ────────────
        "lung cancer":                      {"smoker","fumeur","smoking","hemoptysis","blood sputum","sang crachat","toux sang","blood cough","weight loss","perte poids","lung mass","masse poumon","nodule","lung","poumon","bronch cancer","carcinome"},
        "cancer du poumon":                 {"fumeur","hemoptysie","sang crachat","toux sang","perte poids","masse poumon","poumon","nodule","carcinome"},

        # ── Cancer du sein — requiert masse/boule au sein ────────────────────────────
        # Already defined above — double-checking for completeness

        # ── Urticaire — requiert éruption prurigineuse + allergie ────────────────────
        # NOTE: Urticaire gagnait derrière Eczéma "boutons rouges partout+allergie"
        "urticaria":                        {"hives","urticaria","urticaire","wheals","itching","prurit","allergic","allergique","allergi","migratory","migratoire","angioedema","gonflement lèvres","lip swelling","partout corps","all over","bumps"},
        "urticaire":                        {"urticaire","hives","prurit","allergi","migratoires","plaques","gonflement","angioedème","partout"},

        # ── Eczéma — requiert peau suintante / plis / réactions ─────────────────────
        "eczema":                           {"eczema","dermatit","atopic","oozing","suintant","weeping","crust","croûte","plié","pli","fold","elbow","crease","coude","knees","reaction to soap","réaction savon","allergen contact","chronic itch"},
        "eczéma":                           {"eczéma","dermatite atopique","suintant","croûte","pli","coude","réaction savon","prurit chronique"},

        # ── Rhinite allergique — requiert allergie / éternuements / yeux ─────────────
        "allergic rhinitis":                {"allerg","sneez","éternue","rhinit","hay fever","rhume des foins","pollen","itchy eye","yeux qui piquent","yeux rouges","nasal","nez qui coule","runny nose","chat","cat","poussière","dust","rhinorrhée"},
        "rhinite allergique":               {"allerg","éternue","rhinite","rhume des foins","pollen","yeux qui piquent","nez qui coule","chat","poussière"},

        # ── Apnée du sommeil — requiert ronflements / pauses respiratoires ───────────
        # NOTE: éviter que Sleep Apnea gagne pour Insomnie (réveils 3h du matin)
        "sleep apnea":                      {"snor","ronfle","ronflement","apnea","apnée","s'arrête de respirer","stop breathing","pauses breathing","somnolence diurne","daytime sleepiness","cpap","oxygen drop","oxygen","desaturation","witnessed apnea"},
        "obstructive sleep apnea":          {"snor","ronfle","ronflement","apnea","apnée","s'arrête de respirer","stop breathing","somnolence diurne","cpap","oxygen"},
        "apnée du sommeil":                 {"ronfle","ronflement","apnée","s'arrête de respirer","somnolence","somnolence diurne","cpap"},

        # ── Dégénérescence maculaire — requiert vision centrale / tache aveugle ──────
        # NOTE: éviter que Macular Degeneration gagne pour SEP (faiblesse progressive)
        # NOTE: ajout "lecture difficile"/"centre vision"/"ne voit plus le centre"
        "macular degeneration":             {"macula","macular","central vision","vision centrale","drusen","amd","armd","blind spot","scotoma","scotome","distorted vision","metamorphopsia","amsler","age-related","reading difficulty","lecture difficile","central blur","centre flou","ne voit plus le centre","voit plus le centre","center vision lost","vision centrale perdue"},
        "age-related macular degeneration": {"macula","macular","central vision","drusen","amd","armd","blind spot","scotoma","distorted","amsler","reading difficulty","lecture difficile","central blur"},
        "dégénérescence maculaire":         {"macula","maculaire","vision centrale","drusen","amd","scotome","tache aveugle","amsler","lecture difficile","centre flou","ne voit plus le centre"},

        # ── Grossesse — requiert symptômes de grossesse spécifiques ──────────────────
        # NOTE: éviter que Iron Deficiency Anemia gagne pour grossesse (fatigue + règles absentes)
        "pregnancy":                        {"pregnant","enceinte","grossesse","règles qui n'arrivent pas","règles arrêtées","retard règles","late period","missed period","nausea morning","nausées matin","test grossesse","pregnancy test","uterus","fœtus","embryon","trimestre","semaine de grossesse","enceinte","seins sensibles","breast tender"},
        "grossesse":                        {"enceinte","grossesse","règles","retard","nausées matin","test grossesse","seins sensibles","trimestre"},

        # ── Spondylose cervicale — requiert cou + irradiation chronique ──────────────
        "cervical spondylosis":             {"cervical","cervicale","neck","cou","spondyl","degenerative","dégénérat","disc","disque","osteophyte","ostéophyte","stiffness neck","raideur cou","chronic neck","douleur cou","neck pain"},
        "spondylose cervicale":             {"cervicale","spondylose","cou","dégénératif","disque","ostéophyte","raideur cou","douleur cou"},

        # ── Torsion testiculaire — requiert douleur testiculaire soudaine ────────────
        "testicular torsion":               {"testicle","testicule","testicular","testiculaire","scrotal","scrotum","sudden pain","douleur soudaine","torsion","twisted","gonflement testiculaire","testicular swelling","nausea sudden","orchidopexy","orchiectomy"},
        "torsion testiculaire":             {"testicule","testiculaire","scrotum","torsion","douleur soudaine","gonflement","nausée","urgence"},

        # ── ATM / Bruxisme — requiert mâchoire + claquement / grincement ─────────────
        "temporomandibular joint disorder": {"jaw","mâchoire","mandibule","tmj","atm","clicking","claquement","grinding","grincement","bruxism","bruxisme","temporal","temporomandibular","mouth opening","ouverture bouche","mastication","chew"},
        "temporomandibular joint dysfunction": {"jaw","mâchoire","tmj","atm","clicking","claquement","grinding","bruxism","bruxisme","temporal","chew"},
        "bruxism":                          {"bruxism","bruxisme","grinding teeth","grincement dents","mâchoire","jaw","teeth grinding","serrement dents","clench"},
        "tmj disorder":                     {"jaw","tmj","atm","clicking","claquement","grinding","bruxism","temporal","mâchoire"},

        # ── Orgelet / Chalazion — requiert paupière + bouton douloureux ──────────────
        "hordeolum":                        {"eyelid","paupière","stye","orgelet","hordeolum","chalazion","pimple eyelid","bouton paupière","eye lid","red eyelid","painful eyelid","sty"},
        "chalazion":                        {"chalazion","eyelid","paupière","stye","orgelet","nodule paupière","lump eyelid","painless lump","bouton paupière","meibomian"},
        "stye":                             {"stye","orgelet","eyelid","paupière","hordeolum","bouton œil","red bump eyelid"},

        # ── Rhumatisme articulaire aigu — requiert angine strep + articulations ───────
        "rheumatic fever":                  {"rheumatic","rhumatisme","strep","streptococ","after sore throat","après angine","joint pain","arthralgie","arthritis","carditis","cardite","migratory","migratoire","fever after sore throat","fièvre angine","erythema marginatum","subcutaneous nodule"},
        "acute rheumatic fever":            {"rheumatic","rhumatisme","strep","streptococ","after sore throat","après angine","arthralgie","arthritis","carditis","migratory"},
        "rhumatisme articulaire aigu":      {"rhumatisme","streptocoque","après angine","arthralgie","cardite","migratoire","articulaire"},

        # ── Côlon irritable — requiert alternance + crampes + ballonnements ───────────
        "irritable bowel syndrome":         {"irritable bowel","ibs","alternance","diarrhée constipation","diarrhea constipation","crampes","cramp","bloating","ballonnement","bloated","after eating","après repas","stress bowel","colon irritable","abdominal cramping","stool change"},
        "ibs":                              {"irritable bowel","ibs","alternance","crampe","bloat","ballonn","colon irritable","bowel habit"},
        "colon irritable":                  {"côlon irritable","colon irritable","alternance","diarrhée constipation","ballonnements","crampes","ballonné","gaz"},

        # ── Labyrinthite / Vertige — requiert vertige ROTATOIRE (PAS juste étourdissement) ─
        "labyrinthitis":                    {"labyrinthit","vestibular","vertigo","vertige","rotatoire","rotatory","spinning","tourne","nystagmus","equilibrium","balance","inner ear","oreille interne","nausea vertigo","vomit vertigo"},
        "vestibular neuritis":              {"vestibular","labyrinthit","vertigo","vertige","rotatoire","spinning","nystagmus","balance","inner ear","oreille interne"},
        "benign paroxysmal positional vertigo": {"bppv","positional","positionnel","head movement","tourner tête","dix-hallpike","canalith","crystals","otolith","vertige positionnel","vertige tête"},

        # ── Épistaxis — requiert saignement de nez (PAS juste hypertension) ──────────
        "epistaxis":                        {"epistaxis","nosebleed","saignement nez","saignement du nez","nez saigne","nose bleed","nasal bleeding","nasal hemorrhage","sang nez"},
        "nosebleed":                        {"epistaxis","nosebleed","saignement nez","nez saigne","nose bleed","nasal bleeding"},

        # ── Cancer du larynx / pharynx — requiert enrouement + fumeur + gorge ────────
        "laryngeal cancer":                 {"laryn","pharyn","hoarseness","enrouement","throat cancer","gorge cancer","smoker","fumeur","dysphagia","dysphagie","voice change","voix","voice hoarse","scratchy throat","persistent sore","gorge persistant","neck mass","laryngoscopy"},
        "larynx cancer":                    {"laryn","hoarseness","enrouement","smoker","fumeur","throat","gorge","dysphagia","voice"},
        "pharyngeal cancer":                {"pharyn","throat cancer","gorge","smoker","fumeur","hoarseness","enrouement","dysphagia","neck mass"},
        "cancer du larynx":                 {"larynx","enrouement","gorge","fumeur","dysphag","voix","cancer larynx"},
        "squamous cell carcinoma of the larynx": {"laryn","hoarseness","enrouement","smoker","fumeur","throat","voice"},

        # ── Alcoolisme / Dépendance — requiert consommation d'alcool + dépendance ──────
        "alcohol use disorder":             {"alcohol","alcool","drinking","boire","drunk","drink per day","litre alcool","bottle","bouteille","dependence","dépendance","withdrawal","sevrage","delirium tremens","trembling morning","tremblements matin","cannot stop","ne peut pas arrêter","addiction","addic"},
        "alcoholism":                       {"alcohol","alcool","drinking","drunk","dependence","dépendance","withdrawal","sevrage","trembling","tremblements","litre","bouteille","addiction"},
        "alcohol dependence":               {"alcohol","alcool","drinking","dependence","dépendance","trembling","withdrawal","sevrage","cannot stop","ne peut pas arrêter"},
        "alcoolisme":                       {"alcool","boire","dépendance","sevrage","tremblements matin","ne peut pas arrêter","litre","bouteille"},

        # ── Boulimie — requiert crises d'hyperphagie + purge / vomissements (PAS juste "manger") ─
        "bulimia nervosa":                  {"bulimia","boulimie","binge","purge","vomit self-induced","vomissements provoqués","vomit provoked","laxative","compensate","overeating","hyperphagie","se faire vomir","induced vomit","eating disorder","binge eating"},
        "boulimie":                         {"boulimie","bulimia","hyperphagie","purge","vomissements provoqués","se faire vomir","laxatif","crise alimentaire"},

        # ── Acné — requiert boutons/comédons cutanés (PAS furoncle = abcès profond) ──────────────
        "acne":                             {"acne","acné","pimple","blackhead","comedone","comédon","whitehead","sebaceous","sébacé","oily skin","peau grasse","spots face","boutons visage","follicle","cicatrice acné","breakout"},
        "acné":                             {"acné","acne","boutons visage","comédon","points noirs","peau grasse","sébacé","cicatrice acné"},

        # ── Laryngite — requiert voix enrouée / aphonie (PAS gorge rouge = angine) ─────────────
        "laryngitis":                       {"laryngit","hoarseness","hoarse","enrouement","enroué","voice","voix","aphonia","aphonie","dysphonia","dysphonie","voice loss","perte voix","speaking","parler douleur","lost voice","voix cassée"},
        "laryngite":                        {"laryngite","enrouement","enrouée","voix","aphonie","dysphonie","voix cassée","perte voix"},

        # ── Épanchement pleural — requiert épanchement / pleurésie explicite ────────────────────
        "pleural effusion":                 {"pleural effusion","épanchement pleural","épanchement","pleurisy","pleurésie","fluid lung","fluid chest","pleura","plèvre","thoracentesis","ponction pleurale","dullness","matité","pleural fluid"},
        "épanchement pleural":              {"épanchement pleural","épanchement","pleurésie","plèvre","ponction pleurale","matité"},

        # ── Alopécie / Pelade — requiert chute EN PLAQUES (PAS juste cheveux = SOPK) ─────────────
        "alopecia areata":                  {"alopecia","pelade","hair loss","chute cheveux","bald patch","plaques rondes","round patches","patchy hair","hair loss patch","alopécie"},
        "alopécie":                         {"pelade","chute cheveux","alopécie","plaques","calvitie","cheveux tombent plaques"},

        # ── Arthrite septique — requiert articulation INFECTÉE avec fièvre (PAS DVT) ─────────────
        "septic arthritis":                 {"septic arthritis","arthrite septique","arthrite infectieuse","joint infection","articulation infectée","infected joint","joint fever","bacteria joint","bacterial joint","fever joint","hot joint fever"},
        "arthrite septique":                {"arthrite septique","arthrite infectieuse","articulation infectée","arthrite bactérienne","fièvre articulaire"},

        # ── Maladie de Crohn — requiert marqueurs spécifiques (PAS sang simple = colorectal cancer) ─
        # NOTE: Crohn gagnait pour "sang selles + maigrit + 62 ans" sans contexte Crohn spécifique
        "crohn's disease":                  {"crohn","ibd","inflammatory bowel","fistula","fistule","aphte","perianal","terminal ileum","iléon","chronique+sang","chronic diarrhea","diarrhée chronique","granuloma","ileitis","skip lesion","right lower chronic","bas droit chronique"},
        "maladie de crohn":                 {"crohn","mici","ibd","fistule","aphte","iléon","diarrhée chronique","granulome","chronique sang","périanal"},

        # ── Bursite / Capsulite — requiert limitation mouvement épaule (PAS juste douleur) ────────
        "bursitis":                         {"bursitis","bursite","bursit","frozen shoulder","capsulitis","capsulite","shoulder stiffness","raideur épaule","limited range","limitation mouvement","shoulder movement limited","overhead","impingement bursa","subacromial"},
        "frozen shoulder":                  {"frozen shoulder","capsulitis","capsulite rétractile","stiff shoulder","épaule gelée","shoulder stiffness","raideur épaule","limitation complète","limited motion"},
        "capsulite":                        {"capsulite","frozen shoulder","épaule gelée","raideur épaule","limitation mouvement","amplitude réduite"},

        # ── Ménière — requiert TRIADE : acouphènes + perte audition + vertiges ────────
        "meniere's disease":                {"meniere","ménière","tinnitus","acouphène","hearing loss","perte audition","vertigo","vertige","fullness ear","plénitude oreille","hydrops","endolymph","fluctuating hearing"},
        "meniere disease":                  {"meniere","ménière","tinnitus","acouphène","hearing loss","vertigo","vertige","fullness ear"},
        "maladie de ménière":               {"ménière","acouphène","perte audition","vertige","plénitude oreille","surdité fluctuante"},

        # ── Alzheimer / Démence — requiert mémoire + désorientation (PAS juste lenteur = Parkinson) ─
        "alzheimer's disease":              {"alzheimer","memory loss","perte mémoire","dementia","démence","confused","désorienté","forget","oublie","cognitive decline","orientation","oublie les noms","oublie les visages","reconnaît plus","getting lost","lost in","wanders"},
        "alzheimer disease":                {"alzheimer","memory loss","dementia","perte mémoire","désorienté","oublie","cognitive"},
        "dementia":                         {"dementia","démence","alzheimer","memory loss","perte mémoire","désorienté","oublie","cognitive decline","confused"},
        "vascular dementia":                {"dementia","démence","memory","mémoire","vascular","vasculaire","stroke","avc","confused","désorienté"},

        # ── Uvéite — requiert œil DOULOUREUX + photophobie (PAS sécrétions = conjonctivite) ──────
        # NOTE: conjonctivite gagnait pour uvéite "rougeur + photophobie" → ajouter photophobie à uvéite
        "uveitis":                          {"uveitis","uvéite","iritis","photophobia","photophobie","painful eye","douleur oculaire","eye pain","red eye pain","eye pain red","intraocular","anterior chamber","ciliary flush","perilimbal"},
        "uvéite":                           {"uvéite","uveitis","iritis","photophobie","douleur oculaire","douleur œil","rougeur douleur","ciliary"},

        # ── TOC / OCD — requiert rituels/compulsions explicites (PAS juste anxiété) ─────────────
        "obsessive compulsive disorder":    {"obsessive","compulsive","ocd","ritual","rituel","compulsion","washing hands","laver mains","check","vérifier","counting","compter","symmetry","symétrie","intrusive thought","pensée intrusive","toc","contamination fear","obcess"},
        "ocd":                              {"ocd","toc","obsessive","compulsive","ritual","rituel","compulsion","washing hands","laver mains","check","vérifier","counting","intrusive thought","pensée intrusive"},
        "trouble obsessionnel compulsif":   {"toc","rituel","compulsion","obsession","laver mains","vérifier","pensée intrusive","symétrie","contamination","compter"},

        # ── Schizophrénie / Psychose — requiert hallucinations / délire ──────────────────────────
        "schizophrenia":                    {"schizophrenia","schizophrénie","hallucination","voice","voix qui parle","paranoid","paranoïa","delusion","délire","surveillance","persécution","hearing voices","bizarre thoughts","psychosis","psychose"},
        "psychosis":                        {"psychosis","psychose","hallucination","delusion","délire","paranoid","paranoïa","hearing voices","bizarre","delusional"},

        # ── Hémorragie sous-arachnoïdienne — requiert céphalée en tonnerre (PAS méningite banale) ─
        "subarachnoid hemorrhage":          {"thunderclap","tonnerre","worst headache","céphalée brutale","céphalée foudroyante","sudden severe headache","subarachnoid","worst ever","la pire","explosive headache","sentinel headache"},
        "hemorrhagic stroke":               {"thunderclap","tonnerre","sudden headache","céphalée brutale","intracerebral","hémorragique","subarachnoid","loss consciousness","perte conscience","hemiplegia","hémiplégie","hemorrhage","hémorragie"},

        # ── Épicondylite / Tennis elbow — requiert coude + serrage/tennis ───────────────────────
        "lateral epicondylitis":            {"epicondyl","elbow","coude","tennis","raquette","racket","forearm","avant-bras","lateral elbow","outer elbow","grip pain","serrer","handshake","poignée","lateral"},
        "tennis elbow":                     {"tennis","elbow","coude","grip","serrer","raquette","racket","epicondyl","forearm","avant-bras"},
        "epicondylitis":                    {"epicondyl","elbow","coude","tennis","raquette","grip","serrer","lateral","forearm"},
        "épicondylite":                     {"épicondyle","coude","tennis","raquette","serrer","poignée","avant-bras","latéral"},

        # ── Ménisque — requiert genou + sport/pivot (PAS cheville = entorse) ────────────────────
        # NOTE: ankle sprain gagnait pour lésion ménisque "gonflement genou" (trop similaire)
        "meniscus tear":                    {"meniscus","ménisque","knee","genou","cartilage","pivot","twist knee","locked knee","genou bloqué","medial","lateral knee","knee popping","clicking knee","sport knee","knee swelling+sport"},
        "meniscal tear":                    {"meniscus","ménisque","knee","genou","cartilage","pivot","locked","genou bloqué","medial","lateral"},

        # ── Pyélonéphrite — requiert UTI + fièvre HAUTE + douleur lombaire ──────────────────────
        # NOTE: UTI (cystite) gagnait pour pyélonéphrite (0.69!) → pyélonéphrite = fièvre+douleur rein
        "pyelonephritis":                   {"pyelonephritis","pyélonéphrite","kidney infection","douleur lombaire","lombalgie fébrile","flanc fièvre","renal infection","fever urine","upper uti","loin pain","fièvre urinaire","loin tenderness","costovertebral"},
        "pyélonéphrite":                    {"pyélonéphrite","pyelonephritis","douleur lombaire","flanc","rein infection","fièvre urinaire","lombalgie fébrile"},

        # ── Grossesse extra-utérine — requiert ENCEINTE + douleur unilatérale ───────────────────
        "ectopic pregnancy":                {"ectopic","grossesse extra","extra-utérine","trompe","tube","retard règles","missed period","late period","positive test","test positif","enceinte","douleur pelvienne unilatérale","shoulder tip pain","referred shoulder","douleur épaule+retard"},
        "grossesse extra-utérine":          {"extra-utérine","trompe","ectopique","retard règles","test positif","enceinte","douleur pelvienne","douleur épaule","hCG"},

        # ── Pré-éclampsie — requiert GROSSESSE + HTA + protéinurie ─────────────────────────────
        "preeclampsia":                     {"pregnancy","enceinte","grossesse","preeclampsia","pré-éclampsie","blood pressure+pregnancy","hypertension+grossesse","proteinuria","protéinurie","semaine grossesse","trimestre","gestational","pre-eclampsia","hypertension gravidique"},

        # ── Tamponnade — requiert épanchement péricardique + hypotension ────────────────────────
        "cardiac tamponade":                {"pericardial","péricardique","fluid","effusion","épanchement","tamponnade","tamponade","jugular","jugulaire","hypotension+bruits","muffled heart","bruits étouffés","pulsus paradoxus","becks triad"},

        # ── Myocardite — requiert infection virale RÉCENTE + symptômes cardiaques ───────────────
        "myocarditis":                      {"myocarditis","myocardite","after virus","après virus","post-viral","post-infectieux","post viral","heart inflammation","inflammation cardiaque","viral heart","young athlete","jeune sportif","recent infection","infection récente","chest+virus","palpitations+virus"},

        # ── Artériopathie / AOMI — requiert claudication intermittente ──────────────────────────
        "peripheral artery disease":        {"claudication","claudication intermittente","periphera","arterial","artériel","aomi","pad","artère bouchée","blocked artery","ischemia leg","ischémie","ankle brachial","doppler"},
        "peripheral arterial disease":      {"claudication","periphera","arterial","aomi","artère bouchée","blocked artery","ischemia","ankle brachial","doppler"},

        # ── Dysplipidémie — requiert bilan lipidique EXPLICITE ──────────────────────────────────
        # NOTE: coronary artery disease gagnait pour "cholestérol + triglycerides" → ajouter dyslipid
        "dyslipidemia":                     {"cholesterol","triglycerides","lipid","hdl","ldl","lipoprote","dyslipid","cholestérol","triglycérides","bilan","statin","g/l","g/l triglycérides","lipase"},
        "dyslipidémie":                     {"cholestérol","triglycérides","lipide","ldl","hdl","bilan","dyslipidémie","g/l","bilan lipidique"},

        # ── Coronaropathie — requiert EFFORT + douleur coronarienne (PAS juste cholestérol) ─────
        # NOTE: coronary artery disease gagnait pour dyslipidémie sans douleur thoracique
        "coronary artery disease":          {"coronary","coronaire","chest pain effort","douleur effort","angina","ischemi","myocardial","infarct","coronaropathie","narrowing","occlusion coronaire","stent","bypass","angioplasty"},
        "coronaropathie":                   {"coronaire","douleur effort","angine","ischémie","myocardique","stent","bypass","angioplastie"},

        # ── Cancer thyroïdien — tighten pour différencier Hyperthyroïdie ────────────────────────
        "thyroid cancer":                   {"thyroid cancer","cancer thyroïd","thyroid carcinoma","neck mass","masse cervicale","neck lump","lump neck","hard nodule","nodule dur","hoarseness","enrouement","thyroidectomy","papillary","follicular","medullary","hard thyroid"},
        "cancer thyroïdien":                {"cancer thyroïdien","cancer thyroïd","thyroïde cancer","masse cervicale","nodule dur","enrouement","thyroïdectomie","papillaire","folliculaire"},

        # ── VPPB — requiert vertige POSITIONNEL court (pas acouphènes = Ménière) ────────────────
        # NOTE: Ménière gagnait pour VPPB "vertige rotatoire position" → VPPB doit avoir "position"
        "benign paroxysmal positional vertigo": {"bppv","positional","positionnel","position","head movement","tourner tête","dix-hallpike","canalith","otolith","vertige positionnel","vertige tête","seconds","30 secondes","position change","turning head","lying down"},
        "bppv":                             {"bppv","positional","positionnel","position","head movement","tourner tête","dix-hallpike","canalith","seconds","30 secondes"},

        # ── Ulcère hémorragique — requiert SANG dans selles/vomissement (PAS juste épigastrique) ─
        # NOTE: gastroentérite gagnait pour "selles noires + vomissements sang"
        "upper gastrointestinal bleeding":  {"melena","méléna","black stool","selles noires","tarry","hematochezia","hematemesis","vomit blood","vomissement sang","coffee ground","marc de café","upper gi","gastrointestinal bleed"},
        "gastrointestinal hemorrhage":      {"melena","méléna","black stool","selles noires","hematemesis","vomit blood","vomissement sang","gi bleed"},
    }

    combined_symptoms    = (symptoms_en + " " + symptoms_fr).lower()
    negated_symptoms     = _extract_negated_symptoms(symptoms_en, symptoms_fr)
    if negated_symptoms:
        logger.info("Symptomes nies detectes: %s", negated_symptoms)

    # ── Filtre complications et symptomes ─────────────────
    diseases_only = []
    for d in diseases:
        dtype = d.get("type", "disease")
        name_lower = d.get("name_en", "").lower().strip()
        if dtype in ("complication", "symptom", "other"):
            logger.debug("Filtre '%s' (type=%s)", d.get("name_en", ""), dtype)
            continue
        if (name_lower in SYMPTOM_NAMES
                or any(name_lower.endswith(s) for s in GENERIC_SUFFIXES)
                or any(name_lower.startswith(p) for p in GENERIC_PREFIXES)):
            logger.debug("Filtre symptome-nom '%s'", d.get("name_en", ""))
            continue
        # Filtre contexte requis : exclure si aucun mot-clé déclencheur n'est présent
        required_ctx = CONTEXT_REQUIRED.get(name_lower)
        if required_ctx and not any(kw in combined_symptoms for kw in required_ctx):
            logger.debug("Filtre contexte-manquant '%s'", d.get("name_en", ""))
            continue
        diseases_only.append(d)

    if not diseases_only:
        # Fallback safe : on garde les 3 meilleures par score vectoriel uniquement
        # plutôt que de réinjecter toute la liste incluant les maladies rares absurdes
        diseases_only = sorted(diseases, key=lambda d: d.get("confidence", 0), reverse=True)[:3]

    # ── Scoring ───────────────────────────────────────────
    scored = []
    for disease in diseases_only:
        name_en      = disease.get("name_en", "")
        vector_score = disease.get("confidence", 0)
        nih_valid    = nih_results.get(name_en, False)

        disease["raw_score"] = compute_smart_score(
            disease           = disease,
            symptoms_en       = symptoms_en,
            vector_score      = vector_score,
            nih_valid         = nih_valid,
            medical_coef      = medical_coef,
            negated_symptoms  = negated_symptoms,
        )

        if disease["raw_score"] >= MIN_CONFIDENCE_THRESHOLD:
            scored.append(disease)
        else:
            logger.debug("Filtre '%s' — score %.3f < seuil %.2f",
                name_en, disease["raw_score"], MIN_CONFIDENCE_THRESHOLD)

    scored.sort(key=lambda d: d.get("raw_score", 0), reverse=True)

    # ── Déduplication — supprime quasi-doublons (même racine de nom) ──
    import re as _re

    # Synonymes médicaux canoniques (forme normalisée → clé unique)
    _CANONICAL = {
        "tooth decay":       "dental caries",
        "caries":            "dental caries",
        "tooth caries":      "dental caries",
        "dental decay":      "dental caries",
        "tooth abscess":     "dental abscess",
        "periapical abscess":"dental abscess",
        "tooth disorder":    "dental disorder",
        "dental disorder":   "dental disorder",
        "allergic rhinitis": "rhinitis",
        "hay fever":         "rhinitis",
        "hayfever":          "rhinitis",
        "viral rhinitis":    "rhinitis",
        "tonsillitis":       "pharyngitis",
        "strep throat":      "pharyngitis",
        "sore throat":       "pharyngitis",
        "urinary tract infection": "cystitis",
        "uti":               "cystitis",
        "bladder infection": "cystitis",
        # Grippe / Influenza — plusieurs entrées dataset pour la même maladie
        "influenza":         "flu",
        "h1n1 flu":          "flu",
        "h1n1 flu (swine flu)": "flu",
        "2009 h1n1 flu":     "flu",
        "swine flu":         "flu",
        "bird flu":          "avian influenza",
        "avian flu":         "avian influenza",
        # Rhume commun
        "common cold":       "cold",
        "upper respiratory infection": "cold",
        "uri":               "cold",
        # Gastro-entérite
        "stomach flu":       "gastroenteritis",
        "viral gastroenteritis": "gastroenteritis",
        "gastro":            "gastroenteritis",
        # Hypertension
        "high blood pressure": "hypertension",
        # COVID
        "covid-19":          "covid",
        "covid 19":          "covid",
        "coronavirus disease 2019": "covid",
        # Diabète
        "diabetes mellitus": "diabetes",
        "diabetes mellitus type 2": "diabetes type 2",
        "type 2 diabetes":   "diabetes type 2",
        "diabetes mellitus type 1": "diabetes type 1",
        "type 1 diabetes":   "diabetes type 1",
    }

    # Mots non-discriminants retirés avant comparaison
    _NOISE_PREFIXES = r"^(acute|chronic|viral|bacterial|primary|secondary|dental|tooth|oral|gum|pediatric|childhood|adult)\s+"
    _NOISE_SUFFIXES = r"\s+(disorder|disease|condition|syndrome|infection|injury|disorders|diseases|conditions|injuries|health|pain)s?$"
    _PLURAL_NORM    = [
        (r"ies$", "y"),          # caries → cary
        (r"(?<![cs])es$", "e"),  # abscesses → abscess (skip -ces, -ses)
        (r"(?<![aeious])s$", ""),# troubles → trouble (skip -ss, -us, -is)
    ]

    def _root(name: str) -> str:
        n = name.lower().strip()
        if n in _CANONICAL:
            return _CANONICAL[n]
        n = _re.sub(_NOISE_SUFFIXES, "", n)
        n = _re.sub(_NOISE_PREFIXES, "", n)
        if n in _CANONICAL:
            return _CANONICAL[n]
        for pat, repl in _PLURAL_NORM:
            n = _re.sub(pat, repl, n)
        return n.strip()

    def _is_dup(root_a: str, root_b: str) -> bool:
        if root_a == root_b:
            return True
        # Un root est contenu dans l'autre (ex: "cary" ⊆ "dental cary")
        words_a = set(root_a.split())
        words_b = set(root_b.split())
        if words_a and words_b:
            if words_a <= words_b or words_b <= words_a:
                return True
        return False

    seen_roots: list = []
    seen_fr:    set  = set()   # clés FR pour détecter doublons FR/EN du dataset
    deduped = []
    for d in scored:
        root   = _root(d.get("name_en", ""))
        name_fr_key = d.get("name_fr", "").lower().strip()
        is_dup = any(_is_dup(root, r) for r in seen_roots)
        # Doublon FR : même name_fr → même maladie sous un nom EN différent
        if not is_dup and name_fr_key and name_fr_key in seen_fr:
            is_dup = True
        if not is_dup:
            seen_roots.append(root)
            if name_fr_key:
                seen_fr.add(name_fr_key)
            deduped.append(d)
        else:
            logger.debug("Dédoublonnage '%s' (racine '%s' / FR '%s')",
                         d.get("name_en", ""), root, name_fr_key)
    scored = deduped

    # ── Normalisation probabilites (font 100%) ────────────
    total = sum(d.get("raw_score", 0) for d in scored)
    for d in scored:
        if total > 0:
            d["confidence"]  = d["raw_score"]
            d["probability"] = round((d["raw_score"] / total) * 100, 1)
        else:
            d["confidence"]  = 0
            d["probability"] = 0

    logger.info("%d/%d maladies conservees (seuil=%.2f)",
        len(scored), len(diseases), MIN_CONFIDENCE_THRESHOLD)

    for d in scored[:3]:
        logger.info("  → %s : %.1f%%", d.get("name_en", ""), d.get("probability", 0))

    # ── Correcteur de noms malformés dans le dataset ──────────────────
    _NAME_FIXES = {
        "waterhousefriderichsen syndrome": ("Waterhouse-Friderichsen syndrome", "Syndrome de Waterhouse-Friderichsen"),
        "waterhouse friderichsen syndrome": ("Waterhouse-Friderichsen syndrome", "Syndrome de Waterhouse-Friderichsen"),
    }
    for d in scored:
        key = d.get("name_en", "").lower().strip()
        if key in _NAME_FIXES:
            en, fr = _NAME_FIXES[key]
            d["name_en"] = en
            d["name_fr"] = fr

    # ── Correcteur d'urgence pour traumatismes musculo-squelettiques ──
    # ChromaDB stocke parfois "low" pour entorse/fracture ; on corrige en "modéré"
    _TRAUMA_MODERATE = {
        "sprain", "ankle sprain", "ligament sprain", "ligament injury",
        "fracture", "bone fracture", "stress fracture",
        "contusion", "bruise",
        "dislocation",
        "musculoskeletal injury", "musculoskeletal trauma",
        "strain", "strains", "sprains", "sprains and strains",
        "ankle injury", "wrist sprain", "knee sprain",
    }
    for d in scored:
        name_lower = d.get("name_en", "").lower().strip()
        current_urg = (d.get("urgency") or "").lower()
        if current_urg in ("low", "faible", "") and any(t in name_lower for t in _TRAUMA_MODERATE):
            d["urgency"] = "modéré"
            logger.debug("Urgence corrigée low→modéré pour '%s'", d.get("name_en", ""))

    return scored