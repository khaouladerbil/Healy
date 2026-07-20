# apps/chat/services/reranker.py
# Reranker leger + Multi-query
# Pas de modele lourd — utilise la logique medicale directement
#
# Usage dans chroma_service.py ou pipeline :
#   from apps.chat.services.reranker import rerank, expand_query

import logging
logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────
# MULTI-QUERY EXPANSION
# Transforme une query simple en plusieurs requetes
# pour ameliorer le recall (surtout pour le francais)
# ──────────────────────────────────────────────────────────

FR_TO_EN_MEDICAL = {
    # ── Symptômes de base ──────────────────────────────────
    "fièvre": "fever", "fievre": "fever",
    "toux": "cough", "toux seche": "dry cough", "toux grasse": "productive cough",
    "douleur": "pain", "douleurs": "pain",
    "fatigue": "fatigue", "épuisement": "exhaustion", "epuisement": "exhaustion",
    "nausée": "nausea", "nausee": "nausea", "nausées": "nausea",
    "vomissement": "vomiting", "vomissements": "vomiting",
    "diarrhée": "diarrhea", "diarrhee": "diarrhea",
    "maux de tete": "headache", "mal de tete": "headache",
    "maux de tête": "headache", "mal de tête": "headache",
    # ── Tête / front / sinus ──────────────────────────────
    "mal au niveau du front": "frontal headache sinus pain sinusitis frontal pressure",
    "mal au front": "frontal headache sinus pain sinusitis",
    "douleur au front": "frontal headache frontal sinus pain sinusitis",
    "douleur front": "frontal headache sinusitis sinus",
    "pression front": "frontal pressure sinusitis sinus headache",
    "front qui fait mal": "frontal headache sinusitis sinus pain",
    "tête qui tourne": "dizziness vertigo lightheadedness",
    # ── Vertiges / étourdissements ────────────────────────
    "étourdissement": "dizziness vertigo lightheadedness",
    "etourdissement": "dizziness vertigo lightheadedness",
    "étourdissements": "dizziness vertigo lightheadedness",
    "etourdissements": "dizziness vertigo lightheadedness",
    # ── Respiration ───────────────────────────────────────
    "difficultés à respirer": "difficulty breathing dyspnea breathlessness",
    "difficulte a respirer": "difficulty breathing dyspnea",
    "difficultés respiratoires": "respiratory difficulty dyspnea shortness of breath",
    "gêne respiratoire": "breathing difficulty respiratory distress",
    "gene respiratoire": "breathing difficulty dyspnea",
    "souffle court": "shortness of breath dyspnea",
    "manque de souffle": "shortness of breath dyspnea",
    "oppression thoracique": "chest tightness pressure cardiac angina asthma",
    "sensation d'etouffement": "choking sensation dyspnea",
    # ── Gorge / déglutition ───────────────────────────────
    "gorge seche": "dry throat pharyngitis",
    "gorge irritée": "sore throat irritated throat pharyngitis",
    "gorge irritee": "sore throat pharyngitis",
    "mal à avaler": "difficulty swallowing odynophagia sore throat pharyngitis tonsillitis",
    "mal a avaler": "difficulty swallowing odynophagia sore throat tonsillitis",
    "difficultés à avaler": "difficulty swallowing odynophagia sore throat tonsillitis pharyngitis",
    "difficultés a avaler": "difficulty swallowing odynophagia sore throat tonsillitis pharyngitis",
    "difficulte a avaler": "difficulty swallowing odynophagia tonsillitis",
    "douleur en avalant": "painful swallowing odynophagia sore throat tonsillitis",
    "gêne à avaler": "dysphagia swallowing difficulty sore throat",
    "gene a avaler": "dysphagia swallowing difficulty sore throat",
    # ── Nez / ORL ─────────────────────────────────────────
    "ecoulement nasal": "nasal discharge rhinorrhea",
    "écoulement nasal": "nasal discharge rhinorrhea",
    "nez qui saigne": "nosebleed epistaxis",
    "saignement de nez": "nosebleed epistaxis",
    "saignement nez": "nosebleed epistaxis",
    # ── Douleurs diffuses ─────────────────────────────────
    "mal partout": "body aches myalgia diffuse pain generalized pain",
    "douleur partout": "body aches myalgia diffuse pain",
    "douleurs partout": "body aches myalgia diffuse pain generalized",
    "courbatures": "body aches muscle pain myalgia",
    "crampes": "cramps muscle spasm",
    "crampe": "cramp muscle spasm",
    "spasmes": "muscle spasms cramps",
    # ── Gonflement / oedème ───────────────────────────────
    "gonflement": "swelling edema inflammation",
    "gonflements": "swelling edema",
    "oedeme": "edema swelling",
    "œdème": "edema swelling",
    "enflure": "swelling edema",
    # ── Digestif complémentaire ───────────────────────────
    "constipation": "constipation bowel difficulty hard stool",
    "sang dans les selles": "blood in stool melena rectal bleeding hematochezia",
    "selles noires": "black stool melena gastrointestinal bleeding",
    "selles sanglantes": "bloody stool rectal bleeding",
    "mal à l'estomac": "stomach pain gastric pain gastritis",
    "mal a l'estomac": "stomach pain gastric pain",
    "douleur épigastrique": "epigastric pain gastritis peptic ulcer",
    "douleur epigastrique": "epigastric pain gastritis peptic ulcer",
    "nausée après repas": "nausea after eating postprandial nausea gastroparesis",
    "nausee apres repas": "nausea after eating gastroparesis",
    "urine foncée": "dark urine jaundice hepatitis",
    "urine fonce": "dark urine hepatitis",
    "brûlures en urinant": "dysuria burning urination urinary tract infection",
    "brulures en urinant": "dysuria burning urination",
    "douleur à la miction": "dysuria urinary pain urinary tract infection",
    "urine trouble": "cloudy urine urinary tract infection",
    # ── Transpiration ─────────────────────────────────────
    "transpiration": "sweating diaphoresis perspiration",
    "sueurs": "sweating night sweats diaphoresis",
    # ── Peau complémentaire ───────────────────────────────
    "cloques": "blisters vesicles herpes varicella",
    "croutes": "crusts skin lesion impetigo",
    "aphtes": "mouth ulcers canker sores stomatitis",
    "grosseur": "lump mass nodule tumor",
    "masse": "mass lump tumor nodule",
    # ── ORL / audition ────────────────────────────────────
    "bourdonnement": "tinnitus ringing ears",
    "bourdonnements": "tinnitus ringing ears",
    "acouphène": "tinnitus ringing in ears",
    "acouphenes": "tinnitus ringing ears",
    "surdite": "hearing loss deafness",
    "surdité": "hearing loss deafness",
    "perte audition": "hearing loss",
    "yeux qui brulent": "burning eyes conjunctivitis",
    "yeux qui brûlent": "burning eyes conjunctivitis",
    "mauvaise haleine": "bad breath halitosis",
    "haleine": "bad breath halitosis",
    "saignement gencives": "bleeding gums gingivitis",
    "saignement des gencives": "bleeding gums gingivitis periodontitis",
    # ── Gynécologique ─────────────────────────────────────
    "regles douloureuses": "dysmenorrhea painful periods menstrual cramps",
    "règles douloureuses": "dysmenorrhea painful periods menstrual cramps",
    "pertes blanches": "white vaginal discharge",
    "pertes": "discharge vaginal discharge",
    "douleur pelvienne": "pelvic pain gynecological",
    "douleurs pelviennes": "pelvic pain dysmenorrhea",
    "menopause": "menopause hot flashes",
    "ménopause": "menopause hot flashes hot flush",
    "mal aux dents": "toothache dental pain", "mal aux dent": "toothache dental pain",
    "douleur dentaire": "dental pain toothache", "douleur dent": "tooth pain",
    "dent qui fait mal": "toothache dental pain", "dents qui font mal": "toothache",
    "abcès dentaire": "dental abscess", "abces dentaire": "dental abscess",
    "carie": "dental caries cavity tooth decay", "caries": "dental caries cavity",
    "gencive": "gum gingivitis", "gencives": "gum disease gingivitis",
    "sensibilité dentaire": "dental sensitivity", "mâchoire": "jaw pain",
    "machoire": "jaw pain", "douleur mâchoire": "jaw pain mandible",
    "courbatures": "body aches muscle pain myalgia",
    "frissons": "chills shivering",
    "essoufflement": "shortness of breath dyspnea",
    # ── Traumatismes / Musculo-squelettique ───────────────────
    "entorse": "ankle sprain sprain ligament injury twisted",
    "entorse cheville": "ankle sprain twisted ankle ligament injury",
    "foulure": "sprain ankle sprain ligament strain",
    "cheville tordue": "twisted ankle ankle sprain",
    "cheville": "ankle",
    "traumatisme": "trauma injury traumatism",
    "traumatisme crânien": "traumatic brain injury head injury concussion",
    "commotion cérébrale": "concussion traumatic brain injury",
    "commotion cerebrale": "concussion traumatic brain injury",
    "commotion": "concussion head injury",
    "contusion": "contusion bruise injury",
    "fracture": "fracture bone break",
    "fracture cheville": "ankle fracture bone fracture",
    "luxation": "dislocation joint injury",
    "hématome": "hematoma bruise contusion",
    "hematome": "hematoma bruise contusion",
    "chute": "fall trauma injury",
    "je suis tombé": "fall trauma injury fell",
    "je suis tombée": "fall trauma injury fell",
    "je me suis tordu": "twisted sprain ligament injury",
    "tordu la cheville": "twisted ankle ankle sprain",
    "foulé": "sprained sprain ankle sprain",
    "foule": "sprained sprain ankle sprain",
    "genou gonflé": "knee swelling knee injury knee sprain",
    "poignet gonflé": "wrist swelling wrist injury sprain",
    "douleur cheville": "ankle pain ankle sprain ankle injury",
    "gonflement cheville": "ankle swelling ankle sprain injury",
    "raideur nuque": "stiff neck nuchal rigidity meningitis",
    "nuque": "neck stiffness",
    "sueurs nocturnes": "night sweats",
    "perte poids": "weight loss", "perte de poids": "weight loss",
    "perte odorat": "loss of smell anosmia", "perte gout": "loss of taste ageusia",
    "brulure miction": "burning urination dysuria",
    "sang urine": "blood in urine hematuria",
    "poitrine": "chest", "bras gauche": "left arm radiating cardiac",
    "tremblements": "tremor", "raideur": "stiffness",
    "soif excessive": "excessive thirst polydipsia",
    "urination frequente": "frequent urination polyuria",
    "vision floue": "blurred vision",
    "engourdissement": "numbness", "fourmillements": "tingling paresthesia",
    "palpitations": "palpitations heart racing tachycardia",
    "sueurs froides": "cold sweats diaphoresis",
    "eruption cutanee": "skin rash", "éruption cutanée": "skin rash",
    "demangeaisons": "itching pruritus", "démangeaisons": "itching pruritus",
    "jaunisse": "jaundice",
    "ganglions": "lymph nodes swollen lymphadenopathy",
    # ── Neurologie complémentaire ─────────────────────────
    "perte mémoire":            "memory loss dementia alzheimer cognitive",
    "perte mémoire récente":    "recent memory loss alzheimer dementia",
    "désorientation":           "disorientation confusion dementia alzheimer",
    "difficulté langage":       "language difficulty aphasia dementia alzheimer",
    "confusion mémoire":        "memory confusion dementia cognitive decline",
    "mémoire":                  "memory recall cognitive",
    "vision double":            "diplopia double vision multiple sclerosis neurology",
    "récidivant":               "relapsing remitting multiple sclerosis",
    "névralgie":                "neuralgia nerve pain trigeminal facial",
    "chocs électriques":        "electric shocks trigeminal neuralgia lancinating",
    "douleur électrique":       "electric shooting pain trigeminal neuralgia",
    "chocs brefs":              "brief electric shocks trigeminal neuralgia",
    "mâchoire déclenché":       "jaw trigger trigeminal neuralgia",
    "orbitaire unilatérale":    "orbital unilateral cluster headache",
    "grappe":                   "cluster headache trigeminal autonomic",
    "céphalée grappe":          "cluster headache trigeminal autonomic",
    "fasciculations":           "fasciculations motor neuron amyotrophic als",
    "dysarthrie":               "dysarthria motor neuron als amyotrophic",
    "amyotrophie":              "amyotrophy muscle wasting als motor neuron",
    "chorée":                   "chorea huntington movement disorder",
    "mouvements involontaires": "involuntary movements chorea huntington",
    "ptosis":                   "ptosis eyelid drooping myasthenia gravis",
    "fatigabilité":             "fatigability myasthenia gravis muscle weakness",
    "aggravée fin journée":     "worse end of day myasthenia gravis fatigability",
    "polyradiculonévrite":      "guillain barre polyradiculoneuropathy ascending",
    "réflexes absents":         "absent reflexes areflexia guillain barre",
    "réflexes diminués":        "decreased reflexes neuropathy guillain",
    "paralysie ascendante":     "ascending paralysis guillain barre",
    "paralysie faciale unilatérale": "unilateral facial paralysis bell palsy seventh nerve",
    "unilatérale soudaine douleur oreille": "sudden unilateral facial bell palsy otalgia",
    "vertiges positionnels":    "positional vertigo bppv benign paroxysmal",
    "déclenché tourner":        "triggered head turn bppv positional vertigo",
    "tête lit":                 "head position bed bppv positional vertigo",
    "fugace":                   "transient brief fugitive tia transient ischemic",
    "vision fugace":            "transient vision loss tia amaurosis fugax",
    "parole fugace":            "transient speech difficulty tia",
    "maux tête progressifs":    "progressive headache intracranial pressure hydrocephalus",
    "vomissements matin":       "morning vomiting increased intracranial pressure hydrocephalus",
    "papilles":                 "papilledema optic disc swelling intracranial pressure",
    "céphalée en casque":       "tension headache bilateral band like pressure",
    "casque bilatéral":         "bilateral headache tension type band like",
    "non pulsatile":            "non pulsating tension headache",
    "syncope vagale":           "vasovagal syncope fainting reflex",
    "pertes connaissance brève":"brief loss consciousness syncope vasovagal",
    "récupération rapide":      "rapid recovery syncope vasovagal fainting",
    # ── AVC / Stroke (critique) ───────────────────────────
    "visage tombé":               "facial droop facial drooping stroke avc hemiplegia",
    "visage tombe":               "facial droop stroke hemiplegia",
    "du mal à parler":            "speech difficulty aphasia dysarthria stroke",
    "mal à parler":               "speech difficulty aphasia dysarthria stroke",
    "mal a parler":               "speech difficulty aphasia stroke dysarthria",
    "du mal a parler":            "speech difficulty aphasia stroke",
    "bras faible":                "arm weakness hemiparesis stroke",
    "bras gauche faible":         "left arm weakness hemiparesis stroke",
    "côté du corps":              "unilateral weakness hemiparesis stroke",
    "paralysie côté":             "hemiplegia hemiparesis stroke unilateral",
    "côté visage":                "facial palsy unilateral weakness stroke bell",
    "difficulté parler":          "speech difficulty aphasia dysarthria stroke",
    # ── Infarctus / Cardiaque (critique) ──────────────────
    "douleur poitrine bras gauche": "chest pain radiating left arm heart attack myocardial infarction",
    "douleur thoracique bras gauche": "chest pain left arm heart attack myocardial infarction cardiac",
    "douleur poitrine": "chest pain heart attack angina cardiac",
    "douleur thoracique": "chest pain thoracic cardiac heart attack",
    "infarctus": "myocardial infarction heart attack cardiac",
    "crise cardiaque": "heart attack myocardial infarction cardiac emergency",
    # ORL
    "mal à la gorge": "sore throat pharyngitis", "mal a la gorge": "sore throat pharyngitis",
    "gorge qui gratte": "sore throat", "gorge qui fait mal": "sore throat pharyngitis",
    "nez qui coule": "runny nose rhinorrhea", "nez bouche": "nasal congestion",
    "nez bouché": "nasal congestion stuffy nose",
    "éternuements": "sneezing rhinitis", "eternuements": "sneezing rhinitis",
    "mal aux oreilles": "earache otalgia otitis", "douleur oreille": "ear pain otitis",
    "maux d'oreilles": "earache otalgia", "oreille": "ear",
    "yeux rouges": "red eyes conjunctivitis", "yeux qui piquent": "itchy eyes conjunctivitis",
    "douleur oculaire": "eye pain",
    # Digestif
    "mal au ventre": "abdominal pain stomach ache", "douleur au ventre": "abdominal pain",
    "brûlures estomac": "heartburn acid reflux gastric burn",
    "brulures estomac": "heartburn acid reflux",
    "reflux": "acid reflux gastroesophageal reflux",
    "ballonnements": "bloating flatulence abdominal distension irritable bowel",
    "gonflement ventre": "abdominal bloating",
    "douleur abdominale gauche": "left abdominal pain irritable bowel syndrome colon spasm",
    "abdominale gauche": "left abdominal pain irritable bowel colon",
    # Musculo-squelettique
    "mal au dos": "back pain lumbar pain", "douleur dos": "back pain dorsalgia",
    "douleur lombaire": "lumbar pain back pain",
    "mal au genou": "knee pain", "mal aux jambes": "leg pain",
    # Urinaire
    "brûlures urinaires": "dysuria burning urination",
    "brulures urinaires": "dysuria burning urination",
    "envie d'uriner": "urinary urgency frequency polyuria",
    # Peau
    "peau qui gratte": "skin itching pruritus dermatitis",
    "taches sur la peau": "skin spots rash lesion",
    "boutons": "pimples acne rash skin lesion",
    "plaques rouges": "red plaques skin rash eczema dermatitis psoriasis",
    "plaques argentées": "silver plaques psoriasis scaly skin",
    "squames": "scales squamous psoriasis dandruff",
    "eruption cutanee": "skin rash eruption dermatitis",
    "éruption cutanée": "skin rash eruption dermatitis psoriasis",
    "psoriasis": "psoriasis scaly skin plaques",
    "eczema": "eczema atopic dermatitis itching skin",
    "eczéma": "eczema atopic dermatitis itching skin",
    # Yeux
    "yeux rouges": "red eyes conjunctivitis eye redness",
    "larmoiements": "tearing watery eyes conjunctivitis",
    "sécrétions yeux": "eye discharge conjunctivitis",
    "yeux qui coulent": "watery eyes conjunctivitis discharge",
    # Neuro
    "vertiges": "dizziness vertigo lightheadedness",
    "vertige": "dizziness vertigo",
    "mal à la tête": "headache cephalalgia",
    "paralysie visage": "facial paralysis bell palsy cranial nerve seventh",
    "paralysie faciale": "facial paralysis bell's palsy facial nerve",
    "paralysie côté visage": "bell palsy facial nerve palsy",
    "paralysie":   "paralysis palsy neurological weakness",
    "chute paupière": "ptosis eyelid droop bell palsy",
    # Oncologie / Os
    "douleur osseuse": "bone pain osteolysis myeloma bone cancer skeletal",
    "douleur os":      "bone pain skeletal osteosarcoma",
    "myélome":         "multiple myeloma plasma cell bone marrow",
    "myelome":         "multiple myeloma plasma cell bone marrow",
    "cancer os":       "bone cancer osteosarcoma myeloma",
    "amaigrissement":  "weight loss cachexia anorexia cancer",
    # Lymphome
    "ganglions gonflés": "swollen lymph nodes lymphadenopathy cervical adenopathy",
    "ganglions gonfles": "swollen lymph nodes lymphadenopathy cervical adenopathy",
    "ganglions":         "lymph nodes lymphadenopathy cervical",
    "boules cou":        "neck mass lymph nodes lymphadenopathy",
    # ── Dermatologie ──────────────────────────────────────
    "plaques squameuses":              "scaly plaques psoriasis silver scales",
    "plaques argentées":               "silver plaques psoriasis scaly skin",
    "cuir chevelu":                    "scalp psoriasis seborrhea dandruff",
    "plaques rouges squameuses":       "psoriasis scaly red plaques silver scales",
    "petits boutons":                  "blisters rash varicella chickenpox pimples",
    "eruption cutanee fievre boutons": "varicella chickenpox fever rash blisters",
    "boutons rouges visage":           "acne pimples face adolescent sebaceous",
    "boutons dos poitrine":            "acne pimples back chest adolescent",
    "taches blanches peau":            "white patches skin vitiligo depigmentation",
    "dépigmentation":                  "depigmentation vitiligo pigmentation loss",
    "acouphènes":                      "tinnitus ringing ears buzzing",
    "acouphenes":                      "tinnitus ringing ears",
    "bourdonnements oreille":          "tinnitus ringing ears buzzing",
    "perte audition":                  "hearing loss deafness",
    # ── Rénale / Urinaire ─────────────────────────────────
    "douleur flanc":          "flank pain kidney renal pyelonephritis",
    "flanc":                  "flank renal kidney",
    "urines sang":            "blood urine hematuria kidney",
    "sang urines":            "hematuria blood urine kidney",
    "sang dans les urines":   "hematuria blood urine kidney",
    "douleur colique flanc":  "colicky flank pain kidney stones renal colic nephrolithiasis",
    "irradiant aine":         "radiating groin kidney stones nephrolithiasis",
    "colique":                "colicky pain kidney stones biliary colic",
    # ── Digestif ──────────────────────────────────────────
    "douleur hypochondre droit": "right upper quadrant pain gallbladder cholecystitis biliary",
    "hypochondre droit":         "right hypochondrium gallbladder cholecystitis",
    "douleur épigastrique irradiant dos": "epigastric pain radiating back pancreatitis",
    "épigastrique irradiant":    "epigastric radiating back pancreatitis",
    "brûlures estomac":          "heartburn acid reflux gastritis gerd",
    "régurgitations":            "regurgitation acid reflux gerd",
    "jambes gonflées essoufflement allongé": "leg edema orthopnea heart failure cardiac",
    "jambes gonflées":           "leg edema swollen legs heart failure",
    "essoufflement allongé":     "orthopnea shortness breath lying heart failure",
    # ── Musculo-squelettique ──────────────────────────────
    "irradiant jambe":           "radiating leg sciatica disc herniation lumbar",
    "fourmillements pied":       "foot tingling sciatica radiculopathy",
    "douleur épaule bras":       "shoulder arm pain rotator cuff periarthritis",
    "impossible lever bras":     "cannot raise arm rotator cuff shoulder",
    "douleur cervicale irradiant bras": "cervical pain radiating arm radiculopathy disc",
    "engourdissement doigts":    "finger numbness cervical radiculopathy carpal tunnel",
    # ── Psychiatrie ───────────────────────────────────────
    "idées obsessionnelles":     "obsessive thoughts ocd compulsive intrusive",
    "rituels lavage mains":      "hand washing rituals ocd obsessive compulsive",
    "humeur exaltée":            "elevated mood mania bipolar manic episode",
    "idées grandeur":            "grandiosity mania bipolar manic",
    "insomnie idées":            "insomnia racing thoughts mania bipolar",
    # ── Oncologie ─────────────────────────────────────────
    "hémoptysie":                "hemoptysis blood cough lung cancer tuberculosis",
    "hemoptysie":                "hemoptysis blood cough lung cancer tuberculosis",
    "toux persistante hémoptysie": "chronic cough hemoptysis lung cancer smoker",
    "toux persistante":          "chronic cough persistent cough lung cancer tuberculosis",
    "toux chronique":            "chronic cough persistent cough tuberculosis lung",
    "fumeur":                    "smoker tobacco cigarette lung cancer copd",
    "fumeurs":                   "smoker tobacco lung cancer",
    "tabac":                     "tobacco smoking smoker lung cancer",
    "amaigrissement":            "weight loss cachexia cancer anorexia",
    "perte poids":               "weight loss cachexia cancer",
    "perte de poids":            "weight loss cachexia",
    # ── Infectieux tropical ───────────────────────────────
    "retour voyage Afrique":     "Africa tropical travel malaria return",
    "voyage Afrique":            "Africa malaria tropical travel",
    "retour Afrique":            "Africa return malaria tropical",
    "retour voyage tropical":    "tropical travel dengue malaria fever return",
    "voyage tropical":           "tropical travel malaria dengue fever",
    "douleurs articulaires voyage": "dengue arthralgia tropical fever rash",
    "sub-saharienne":            "sub-saharan Africa malaria tropical",
    # ── Arabe (complément) ────────────────────────────────
    "ذراع أيسر":  "left arm radiating cardiac myocardial infarction",
    "ألم مفاصل":  "joint pain arthralgia arthritis",
    "ألم الظهر":  "back pain lumbar",
    "حزن مستمر":  "persistent sadness depression",
    "فقدان اهتمام": "loss of interest anhedonia depression",
    "اضطراب نوم": "sleep disorder insomnia depression",
    # ── Parkinson ─────────────────────────────────────────
    "tremblements repos":       "resting tremor parkinson bradykinesia",
    "tremblements au repos":    "resting tremor parkinson bradykinesia",
    "lenteur marche":           "bradykinesia shuffling gait parkinson",
    "petits pas":               "shuffling gait bradykinesia festination parkinson",
    "petite écriture":          "micrographia parkinson",
    "lenteur mouvements":       "bradykinesia parkinson slowness",
    "marche lente":             "bradykinesia shuffling gait parkinson",
    "rigidité rouage":          "cogwheel rigidity parkinson",
    # ── Zona / Herpes Zoster ──────────────────────────────
    "éruption unilatérale":     "unilateral rash herpes zoster shingles dermatomal",
    "éruption vésiculaire":     "vesicular rash herpes zoster shingles",
    "vésicules douloureuses":   "painful vesicles herpes zoster blisters shingles",
    "brûlures dermatome":       "dermatomal burning herpes zoster shingles",
    "dermatome":                "dermatomal distribution herpes zoster shingles",
    "zona":                     "herpes zoster shingles dermatomal vesicles",
    # ── Mélanome / Cancer peau ────────────────────────────
    "grain de beauté":          "mole nevus melanoma pigmented lesion",
    "grain beauté":             "mole melanoma nevi pigmented",
    "tache brune asymétrique":  "asymmetric brown lesion melanoma malignant",
    "bords irréguliers":        "irregular borders melanoma malignant mole",
    "bords flous":              "irregular borders melanoma malignant",
    "asymétrique":              "asymmetric melanoma irregular",
    # ── Urticaire ─────────────────────────────────────────
    "plaques gonflées":         "wheals hives urticaria swollen",
    "plaques roses gonflées":   "hives wheals urticaria allergic",
    "urticaire":                "urticaria hives wheals allergic pruritus",
    # ── Varicelle ─────────────────────────────────────────
    "petits boutons rouges":    "red spots varicella chickenpox vesicles rash",
    "boutons vésicules":        "vesicles blisters varicella chickenpox",
    "varicelle":                "varicella chickenpox fever blisters vesicles",
    "vésicules":                "vesicles blisters chickenpox varicella herpes",
    "vesicules":                "vesicles blisters chickenpox varicella",
    "cloquess":                 "blisters vesicles varicella herpes",
    "cloques":                  "blisters vesicles varicella herpes",
    "contagieux":               "contagious infectious",
    "enfant contagieux":        "contagious child chickenpox varicella",
    "eruption fievre boutons":  "chickenpox varicella fever rash blisters child",
    "boutons rouges vesicules": "varicella chickenpox red spots vesicles blisters fever",
    # ── Apnée du sommeil / ORL ────────────────────────────
    "apnée":                    "sleep apnea apnoea respiratory pause obstructive",
    "apnée sommeil":            "sleep apnea obstructive apnea snoring",
    "ronflements":              "snoring sleep apnea",
    "ronflement":               "snoring sleep apnea apnoea",
    "pauses respiratoires":     "respiratory pauses sleep apnea apnoea",
    "pauses respiration":       "respiratory pauses sleep apnea",
    "voix rauque":              "hoarse voice dysphonia laryngitis",
    "extinction voix":          "aphonia voice loss laryngitis",
    "dysphonie":                "dysphonia hoarse voice laryngitis",
    "raucité":                  "hoarse voice dysphonia laryngitis",
    # ── Cataracte / Ophtalmologie ─────────────────────────
    "vision floue progressive": "progressive blurred vision cataract lens opacity",
    "cataracte":                "cataract lens opacity cloudy lens",
    "éblouissement":            "photophobia glare cataract sensitivity light",
    # ── Décollement rétine ───────────────────────────────
    "corps flottants":          "floaters vitreous retinal detachment",
    "points noirs flottants":   "floaters retinal detachment vitreous",
    "éclairs lumineux":         "photopsia flashes retinal detachment",
    "flashes lumineux":         "photopsia flashes retinal detachment",
    "rideau vision":            "curtain vision retinal detachment",
    "voile devant les yeux":    "scotoma retinal detachment vision loss",
    # ── Sécheresse oculaire ──────────────────────────────
    "yeux secs":                "dry eyes xerophthalmia keratoconjunctivitis sicca",
    "sécheresse oculaire":      "dry eye syndrome keratoconjunctivitis sicca",
    "brûlure oculaire":         "burning eyes dry eye conjunctivitis",
    "sensation sable yeux":     "foreign body sensation dry eye",
    # ── Endométriose / Gynéco ────────────────────────────
    "rapports douloureux":      "dyspareunia endometriosis painful intercourse",
    "rapport sexuel douloureux":"dyspareunia endometriosis pelvic pain",
    "dysménorrhée":             "dysmenorrhea endometriosis painful periods",
    "règles abondantes":        "menorrhagia heavy periods fibroids endometriosis",
    "pertes vaginales":         "vaginal discharge vaginitis candida bacterial vaginosis",
    "pertes anormales":         "abnormal vaginal discharge vaginitis infection",
    "brûlures vaginales":       "vaginal burning vaginitis candida infection",
    "kyste ovarien":            "ovarian cyst polycystic endometriosis",
    # ── Grossesse ────────────────────────────────────────
    "nausées matin":            "morning sickness nausea pregnancy vomiting",
    "nausée matin":             "morning sickness pregnancy nausea",
    "test grossesse":           "pregnancy test pregnant positive",
    "seins douloureux":         "breast tenderness pregnancy hormonal",
    "aménorrhée":               "amenorrhea missed period pregnancy",
    "retard règles":            "missed period amenorrhea pregnancy",
    # ── Ménopause ────────────────────────────────────────
    "bouffées chaleur":         "hot flashes menopause hot flush vasomotor",
    "bouffées de chaleur":      "hot flashes menopause climacteric",
    "ménopause":                "menopause climacteric hot flashes",
    # ── PTSD / Psychiatrie ───────────────────────────────
    "flashbacks":               "flashbacks ptsd post traumatic stress disorder",
    "cauchemars traumatisme":   "nightmares trauma ptsd",
    "cauchemars toutes les nuits": "nightmares ptsd trauma sleep disturbance",
    "cauchemars":               "nightmares ptsd trauma sleep",
    "hypervigilance":           "hypervigilance ptsd anxiety trauma stress",
    "je sursaute":              "startle response hypervigilance ptsd anxiety",
    "sursaute":                 "startle response hypervigilance ptsd",
    "sursaut":                  "startle response hypervigilance ptsd",
    "évitement traumatisme":    "avoidance trauma ptsd post traumatic",
    "j'évite":                  "avoidance ptsd avoiding triggers post traumatic",
    "éviter ce qui rappelle":   "avoidance ptsd triggers avoidance behavior",
    "engourdissement émotionnel": "emotional numbing ptsd dissociation",
    "reviviscences":            "flashbacks intrusion ptsd post traumatic",
    "stress post-traumatique":  "ptsd post traumatic stress disorder flashbacks",
    "trauma":                   "trauma ptsd post traumatic stress",
    "peur sociale":             "social phobia social anxiety disorder",
    "évitement social":         "social avoidance social phobia anxiety",
    # ── HIV / Infections ─────────────────────────────────
    "primo-infection":          "primary hiv infection seroconversion acute",
    "séroconversion":           "hiv seroconversion primary infection",
    "infections opportunistes": "opportunistic infections hiv aids immunodeficiency",
    "immunodéprimé":            "immunocompromised hiv aids",
    # ── Herpès ───────────────────────────────────────────
    "herpès génital":           "genital herpes hsv herpes simplex viral",
    "ulcères génitaux":         "genital ulcers herpes hsv sexually transmitted",
    "vésicules génitales":      "genital vesicles herpes simplex sti",
    "ulcères buccaux":          "oral ulcers herpes simplex stomatitis",
    # ── Paludisme / Dengue ───────────────────────────────
    "fièvre cyclique":          "cyclical fever malaria chills rigor plasmodium",
    "fièvre frissons retour":   "fever chills rigor malaria return travel",
    "fièvre tropicale":         "tropical fever dengue malaria",
    "douleurs articulaires rash":"rash arthralgia dengue tropical fever",
    "rash retour voyage":       "rash travel return dengue",
    # ── Cancer ───────────────────────────────────────────
    "toux sang":                "hemoptysis blood cough lung cancer tuberculosis",
    "crachat sang":             "hemoptysis blood sputum lung cancer tb",
    "masse sein":               "breast mass breast cancer lump nodule",
    "nodule sein":              "breast nodule breast cancer lump",
    "peau d'orange":            "peau d'orange breast cancer skin change",
    "ictère":                   "jaundice icterus hepatitis liver cancer pancreatic",
    "sang selles noires":       "black stool melena colorectal cancer gi bleeding",
    "selles noires perte":      "black stool melena gi bleeding colorectal",
    "psa élevé":                "elevated psa prostate cancer screening",
    "jet urine faible":         "weak urine stream prostate bph urinary obstruction",
    "difficulté uriner":        "urinary difficulty prostate bph obstruction",
    "nycturie":                 "nocturia prostate bph urinary frequency",
    # ── Oncologie complémentaire ──────────────────────────
    "transit modifié":          "bowel habit change altered colorectal cancer",
    "transit intestinal":       "bowel habit colorectal",
    "sang dans selles":         "blood in stool colorectal cancer rectal bleeding hematochezia",
    "selles sanglantes":        "bloody stool colorectal cancer rectal bleeding",
    "selles noires":            "black stool melena gastrointestinal bleeding colorectal",
    # ── Fibromyalgie ─────────────────────────────────────
    "douleur diffuse":          "widespread pain diffuse fibromyalgia chronic pain",
    "douleurs diffuses":        "widespread pain fibromyalgia chronic pain syndrome",
    "points douleur":           "tender points fibromyalgia pressure pain",
    "points douloureux":        "tender points fibromyalgia",
    "fatigue chronique douleur":"fibromyalgia chronic fatigue pain",
    "douleur musculaire chronique": "chronic muscle pain fibromyalgia myalgia",
    # ── Musculo complémentaire ────────────────────────────
    "irradiant cuisse":         "radiating thigh sciatica lumbar radiculopathy",
    "douleur fessière":         "buttock pain sciatica piriformis",
    "brachialgie":              "brachialgia cervical radiculopathy arm pain",
    "fasciite plantaire":       "plantar fasciitis heel pain morning pain",
    "talon douleur matin":      "heel pain morning plantar fasciitis",
    "premiers pas douleur":     "morning heel pain plantar fasciitis first steps",
    # ── SOPK / PCOS ──────────────────────────────────────
    "pilosité excessive":       "hirsutism excess hair pcos polycystic ovary",
    "acné cycles irréguliers":  "acne irregular cycles pcos polycystic ovary syndrome",
    "ovaires micropolykystiques":"polycystic ovary pcos hormonal",
    # ── Épistaxis ────────────────────────────────────────
    "saignement nasal":         "nosebleed epistaxis nasal hemorrhage",
    "nez qui saigne souvent":   "recurrent epistaxis nosebleed nasal bleeding",
    # ── Endocrinologie ───────────────────────────────────
    "visage lune":              "moon face cushing syndrome corticosteroid",
    "obésité abdominale":       "abdominal obesity central cushing metabolic",
    "vergetures rouges":        "purple striae stretch marks cushing syndrome",
    "peau foncée":              "skin darkening hyperpigmentation addison disease",
    "hypotension":              "hypotension low blood pressure addison",
    "gonflement cou":           "neck swelling goiter thyroid enlarged",
    "nodule thyroïde":          "thyroid nodule goiter thyroid mass",
    "déglutition difficile":    "difficulty swallowing dysphagia thyroid goiter",
    "mains pieds grandissent":  "hands feet enlargement acromegaly growth hormone",
    "visage grossit":           "facial enlargement acromegaly coarse features",
    "bouffissure":              "puffiness coarsening acromegaly",
    "soif intense":             "intense thirst polydipsia diabetes insipidus",
    "urine claire excessive":   "excessive clear urine polyuria diabetes insipidus",
    "hirsutisme":               "hirsutism excess hair pcos polycystic",
    "pilosité excessive":       "hirsutism excess hair pcos androgen",
    "crises HTA":               "hypertensive crisis pheochromocytoma paroxysmal",
    "sudation paroxystique":    "paroxysmal sweating pheochromocytoma",
    # ── Digestif complémentaire ───────────────────────────
    "boule aine":               "inguinal groin bulge hernia",
    "effort irréductible":      "hernia irreducible incarcerated strangulated",
    "matières gaz arrêt":       "bowel obstruction ileus no stool gas",
    "arrêt matières":           "intestinal obstruction ileus bowel",
    "vomissements biliaires":   "bilious vomiting intestinal obstruction",
    "rigide abdomen":           "rigid abdomen peritonitis board like",
    "abdomen rigide":           "peritonitis board like rigid abdomen",
    "douleur nuit estomac":     "night epigastric pain peptic ulcer",
    "soulagée repas":           "relieved eating peptic ulcer duodenal",
    "selles noires épigastre":  "melena epigastric peptic ulcer bleeding",
    "douleur colique gauche":   "left colonic pain diverticulitis ischemic colitis",
    # ── Musculo complémentaire ────────────────────────────
    "papillon joues":           "butterfly rash malar rash lupus erythematosus",
    "photosensibilité":         "photosensitivity lupus sun exposure",
    "arthralgies photosensibilité": "arthralgia photosensitivity lupus",
    "douleur talon":            "heel pain plantar fasciitis",
    "talon matin":              "morning heel pain plantar fasciitis first steps",
    "sports intensif":          "overuse stress fracture sports",
    "progression sport":        "progressive sport pain stress fracture overuse",
    "genou prérotulien":        "prepatellar knee bursitis",
    "point précis":             "focal tenderness bursitis tendinitis",
    "bursite":                  "bursitis bursa inflammation",
    "douleur brûlante membre":  "burning pain limb crps complex regional pain",
    "post-traumatique œdème":   "post traumatic edema crps algodystrophy",
    "couleur peau":             "skin color change crps vasomotor",
    "douleur os sport":         "bone pain stress fracture sports overuse",
    "proximal difficulté":      "proximal muscle weakness myositis polymyositis",
    "monter escaliers":         "difficulty climbing stairs proximal myopathy",
    "ck élevé":                 "elevated creatine kinase myopathy myositis",
    # ── ORL complémentaire ────────────────────────────────
    "amygdales blanches":       "white tonsils exudate tonsillitis strep",
    "toux brutale enfant":      "sudden cough child foreign body aspiration",
    "inspiration sifflante":    "inspiratory stridor foreign body airway",
    "sans fièvre soudain":      "sudden onset without fever foreign body",
    "polypes nasaux":           "nasal polyps chronic nasal obstruction",
    "perte odorat nez":         "loss of smell nasal polyps anosmia chronic",
    "tête lourde nez bouché":   "nasal obstruction nasal polyps sinus",
    "surdité jeune":            "young adult deafness otosclerosis progressive",
    "surdité progressive":      "progressive hearing loss otosclerosis",
    "otorrhée chronique":       "chronic ear discharge cholesteatoma otitis",
    # ── Psychiatrie complémentaire ─────────────────────────
    "hallucinations voix":      "auditory hallucinations schizophrenia psychosis",
    "désorganisation pensée":   "thought disorder disorganized schizophrenia",
    "délires":                  "delusions psychosis schizophrenia paranoia",
    "perception voix":          "voice hearing auditory hallucinations schizophrenia",
    "crise peur intense":       "panic attack intense fear palpitations",
    "mort imminente":           "fear of death panic attack",
    "peur mourir":              "fear of dying panic attack",
    "insomnie difficulté":      "insomnia sleep onset difficulty",
    "réveils nocturnes":        "nocturnal awakenings insomnia",
    "sommeil non réparateur":   "non restorative sleep insomnia",
    "épuisement travail":       "work exhaustion burnout professional",
    "cynisme perte":            "cynicism loss motivation burnout",
    "refus manger":             "food refusal anorexia nervosa restriction",
    "peur grossir":             "fear of gaining weight anorexia nervosa",
    "image corporelle":         "body image distortion anorexia nervosa",
    # ── Oncologie complémentaire ──────────────────────────
    "ganglions gonflés cou aisselles": "swollen lymph nodes neck axilla lymphoma hodgkin",
    "sueurs nocturnes fièvre": "night sweats fever lymphoma hodgkin b symptoms",
    "douleur os dos fatigue":  "bone pain back fatigue myeloma plasma cell",
    "protéines élevées":       "elevated protein myeloma hyperglobulinemia",
    "nodule sein dur":         "hard breast lump breast cancer malignant",
    "écoulement mamelonnaire": "nipple discharge breast cancer",
    "sein dur irrégulier":     "hard irregular breast mass breast cancer",
    "ictère perte poids dos":  "jaundice weight loss back pain pancreatic cancer",
    "jaunisse amaigrissement": "jaundice weight loss pancreatic liver cancer",
    "leucémie enfant":         "childhood leukemia fatigue bruising infections",
    "hémorragies infections":  "bleeding infections leukemia aplastic anemia",
    "jet faible nocturies":    "weak stream nocturia prostate cancer bph",
    "psa":                     "psa prostate specific antigen prostate cancer",
    # ── Infectieux complémentaire ─────────────────────────
    "fièvre progressive":      "progressive fever typhoid enteric",
    "trouble conscience fièvre":"altered consciousness fever typhoid encephalitis",
    "érythème migrant":        "erythema migrans lyme disease tick bite",
    "morsure tique":           "tick bite lyme disease borrelia",
    "tique":                   "tick lyme borrelia tick bite",
    "femme enceinte fièvre":   "pregnant woman fever listeria listeriosis",
    "fièvre ondulante":        "undulant fever brucellosis relapsing",
    "contact animaux":         "animal contact brucellosis zoonosis",
    "asthénie atypique jeune": "atypical fatigue young mononucleosis epstein barr",
    "angine ganglions atypique":"atypical tonsillitis lymph nodes mononucleosis",
    # ── Ophtalmologie complémentaire ─────────────────────
    "vision centrale floue":   "central vision loss macular degeneration amd",
    "lignes droites courbées": "metamorphopsia distorted lines macular degeneration",
    "âgé vision distordue":    "elderly distorted vision macular degeneration amd",
    "rideau noir vision":      "curtain scotoma retinal detachment",
    "vision rouge":            "red vision vitreous hemorrhage retinal",
    # ── Gynécologie complémentaire ────────────────────────
    "rapports sexuels douloureux": "dyspareunia endometriosis painful intercourse",
    "douleur périnée":         "perineal pain vulvodynia pelvic floor",
    "règles abondantes pression": "heavy menorrhagia fibroids uterine",
    "fibrome utérin":          "uterine fibroid myoma leiomyoma",
    "règles très abondantes":  "menorrhagia fibroids heavy bleeding",
    "bouffée chaleur HTA":     "hot flashes hypertension preeclampsia menopause",
    "HTA grossesse":           "hypertension pregnancy preeclampsia",
    "protéinurie":             "proteinuria preeclampsia nephrotic",
    # ── Grippe / Respiratoire ─────────────────────────────
    "grippe": "influenza flu fever cough body aches",
    "rhume": "common cold rhinovirus runny nose",
    "angine": "tonsillitis sore throat streptococcal",
    "bronchite": "bronchitis cough mucus airway",
    "pneumonie": "pneumonia lung infection fever",
    # ── AR → EN (maladies courantes en arabe) ─────────────
    "حمى سعال تعب": "fever cough fatigue influenza flu",
    "حمى": "fever", "سعال": "cough", "تعب": "fatigue weakness",
    "ألم صدري": "chest pain cardiac heart attack",
    "ذراع أيسر": "left arm radiating cardiac",
    "تعرق": "sweating diaphoresis",
    "ضيق تنفس": "shortness of breath dyspnea",
    "صداع": "headache", "دوخة": "dizziness vertigo",
    "غثيان": "nausea", "قيء": "vomiting",
    "إسهال": "diarrhea", "إمساك": "constipation",
    "تورم": "swelling edema", "حكة": "itching pruritus",
    "نزيف": "bleeding hemorrhage", "ضعف": "weakness fatigue",
    "رعشة": "tremor shaking", "تشنج": "seizure convulsion",
    "يرقان": "jaundice hepatitis",
    "عطش": "thirst excessive diabetes polydipsia",
    "كثرة التبول": "frequent urination polyuria diabetes",
    "فقدان شم": "loss of smell anosmia covid",
    "فقدان تذوق": "loss of taste ageusia covid",
    "آلام الجسم": "body aches myalgia influenza flu",
}

SYMPTOM_EXPANSIONS = {
    "chest pain":          ["chest pain", "chest pressure", "thoracic pain", "cardiac pain", "myocardial infarction", "heart attack", "angina"],
    "heart attack":        ["heart attack", "myocardial infarction", "cardiac infarction", "MI", "acute coronary syndrome"],
    "myocardial":          ["myocardial infarction", "heart attack", "cardiac arrest", "coronary"],
    "left arm":            ["left arm pain", "left arm radiating", "heart attack", "myocardial infarction"],
    "influenza":           ["influenza", "flu", "grippe", "seasonal flu", "influenza virus"],
    "flu":                 ["flu", "influenza", "seasonal influenza", "fever cough body aches"],
    "headache":            ["headache", "cephalgia", "head pain", "cephalalgia"],
    "fever":               ["fever", "pyrexia", "high temperature", "febrile"],
    "cough":               ["cough", "coughing", "tussis"],
    "shortness of breath": ["shortness of breath", "dyspnea", "breathlessness"],
    "diarrhea":            ["diarrhea", "loose stool", "diarrhoea"],
    "nausea":              ["nausea", "nauseous", "queasiness"],
    "fatigue":             ["fatigue", "tiredness", "exhaustion", "weakness"],
    "stiff neck":          ["stiff neck", "neck stiffness", "nuchal rigidity", "meningismus"],
    "rash":                ["rash", "skin eruption", "exanthem", "dermatitis"],
    "tremor":              ["tremor", "trembling", "shaking", "resting tremor"],
    "loss of smell":       ["loss of smell", "anosmia", "hyposmia"],
    "loss of taste":       ["loss of taste", "ageusia", "dysgeusia"],
    "night sweats":        ["night sweats", "nocturnal hyperhidrosis", "diaphoresis"],
    "weight loss":         ["weight loss", "cachexia", "wasting"],
    "joint pain":          ["joint pain", "arthralgia", "arthritis"],
    "back pain":           ["back pain", "lumbar pain", "dorsalgia"],
    "abdominal pain":      ["abdominal pain", "stomach pain", "belly pain", "abdomen pain"],
    "burning urination":   ["burning urination", "dysuria", "painful urination"],
    "swollen lymph nodes": ["swollen lymph nodes", "lymphadenopathy", "adenopathy"],
    "jaundice":            ["jaundice", "icterus", "yellow skin"],
    "palpitations":        ["palpitations", "rapid heartbeat", "tachycardia"],
    "toothache":           ["toothache", "dental pain", "tooth pain", "odontalgia", "pulpitis", "dental abscess", "dental caries"],
    "sore throat":         ["sore throat", "pharyngitis", "tonsillitis", "throat pain", "odynophagia", "strep"],
    "runny nose":          ["runny nose", "rhinorrhea", "nasal discharge", "nasal congestion", "rhinitis"],
    "ear pain":            ["ear pain", "earache", "otalgia", "otitis", "tympanitis"],
    "abdominal pain":      ["abdominal pain", "stomach pain", "belly pain", "gastric pain", "cramping"],
    "heartburn":           ["heartburn", "acid reflux", "gastroesophageal reflux", "GERD", "pyrosis"],
    "back pain":           ["back pain", "lumbar pain", "dorsalgia", "spine pain", "lumbago"],
    "red eyes":            ["red eyes", "conjunctivitis", "eye redness", "ocular inflammation"],
    "itching":             ["itching", "pruritus", "skin itch", "dermatitis"],
    "bloating":            ["bloating", "flatulence", "abdominal distension", "meteorism", "irritable bowel syndrome", "IBS"],
    "ankle":               ["ankle sprain", "ankle fracture", "twisted ankle", "ligament injury", "ankle injury"],
    "sprain":              ["sprain", "ankle sprain", "ligament tear", "ligament injury", "musculoskeletal injury"],
    "fall":                ["fall injury", "trauma", "ankle sprain", "musculoskeletal trauma", "fracture"],
    "trauma":              ["trauma", "injury", "sprain", "fracture", "contusion", "musculoskeletal injury"],
    "fracture":            ["fracture", "bone fracture", "bone break", "bone injury"],
    "dizziness":           ["dizziness", "vertigo", "lightheadedness", "vestibular", "balance disorder"],
    "frontal headache":    ["frontal headache", "sinusitis", "sinus pain", "rhinosinusitis", "frontal sinus"],
    "frontal pain":        ["frontal pain", "sinusitis", "sinus pressure", "rhinosinusitis"],
    "sinus":               ["sinusitis", "rhinosinusitis", "sinus infection", "sinus pressure", "frontal sinusitis"],
    "sinusitis":           ["sinusitis", "rhinosinusitis", "sinus infection", "sinus inflammation", "paranasal sinus"],
    "nasal congestion":    ["nasal congestion", "sinusitis", "rhinitis", "rhinopharyngitis", "common cold", "nasal blockage"],
    "numbness":            ["numbness", "paresthesia", "tingling", "hypoesthesia"],
    "vision loss":         ["vision loss", "visual impairment", "blindness"],
    "seizure":             ["seizure", "convulsion", "epileptic attack"],
    "psoriasis":           ["psoriasis", "psoriasis vulgaris", "plaque psoriasis", "scaly skin plaques"],
    "scaly skin":          ["scaly skin", "psoriasis", "ichthyosis", "seborrhea"],
    "silver plaques":      ["psoriasis", "plaque psoriasis", "psoriasis vulgaris"],
    "scales":              ["psoriasis", "ichthyosis", "seborrheic dermatitis"],
    "bone pain":           ["bone pain", "multiple myeloma", "osteosarcoma", "bone cancer", "osteolysis"],
    "heart failure":       ["heart failure", "congestive heart failure", "cardiac failure", "pulmonary edema", "leg edema"],
    "angina":              ["angina pectoris", "chest pain exertion", "stable angina", "coronary artery disease"],
    "arrhythmia":          ["arrhythmia", "atrial fibrillation", "palpitations", "irregular heartbeat", "tachycardia"],
    "sciatica":            ["sciatica", "lumbar radiculopathy", "herniated disc", "nerve root compression"],
    "cholecystitis":       ["cholecystitis", "gallbladder", "biliary colic", "gallstones", "cholelithiasis"],
    "pancreatitis":        ["pancreatitis", "pancreatic inflammation", "epigastric pain", "amylase lipase"],
    "reflux":              ["gastroesophageal reflux", "GERD", "acid reflux", "heartburn", "esophagitis"],
    "tinnitus":            ["tinnitus", "ringing ears", "hearing loss", "auditory"],
    "vitiligo":            ["vitiligo", "depigmentation", "white patches skin", "melanocyte"],
    "acne":                ["acne vulgaris", "pimples", "sebaceous glands", "comedones", "adolescent skin"],
    "bipolar":             ["bipolar disorder", "mania", "manic episode", "mood disorder", "grandiosity"],
    "obsessive":           ["obsessive compulsive disorder", "OCD", "intrusive thoughts", "compulsive rituals"],
    "lung cancer":         ["lung cancer", "bronchogenic carcinoma", "hemoptysis", "smoker cough", "pulmonary mass"],
    "hemoptysis":          ["hemoptysis", "blood cough", "lung cancer", "tuberculosis", "pulmonary"],
    "vertigo":             ["vertigo", "labyrinthitis", "vestibular neuritis", "BPPV", "inner ear"],
    "facial paralysis":    ["bell palsy", "facial nerve palsy", "facial weakness", "seventh nerve"],
    "bell palsy":          ["bell palsy", "facial paralysis", "seventh cranial nerve", "facial nerve"],
    "lymph nodes":         ["lymphadenopathy", "lymphoma", "lymph nodes swelling", "adenopathy"],
    "weight loss":         ["weight loss", "cachexia", "wasting", "cancer", "myeloma", "lymphoma"],
}


def translate_fr_to_en(text: str) -> str:
    result = text.lower()
    for fr, en in sorted(FR_TO_EN_MEDICAL.items(), key=lambda x: -len(x[0])):
        result = result.replace(fr, en)
    return result


def expand_query(symptoms: str, lang: str = "en") -> list[str]:
    """
    Genere plusieurs variantes de la query pour ameliorer le recall.
    Retourne une liste de 3-5 queries.
    Gère FR, AR et EN.
    """
    queries = [symptoms]

    # Traduction si francais ou arabe
    en_version = symptoms
    if lang in ("fr", "ar"):
        en_version = translate_fr_to_en(symptoms)
        if en_version != symptoms.lower():
            queries.append(en_version)

    # Expansion des termes medicaux — cherche dans original ET traduit
    symptoms_lower = symptoms.lower()
    en_lower = en_version.lower()
    expanded_terms = []
    for term, expansions in SYMPTOM_EXPANSIONS.items():
        if term in symptoms_lower or term in en_lower:
            expanded_terms.extend(expansions[1:])  # saute le premier (deja present)

    if expanded_terms:
        expanded_query = symptoms + " " + " ".join(expanded_terms[:5])
        queries.append(expanded_query)

    # Requête séparée si symptômes multi-domaines conflictuels
    # Ex: douleur dentaire + paralysie visage → Bell's palsy noyé par dentaire
    _DENTAL_TERMS = ("dental", "tooth", "toothache", "gum", "caries", "abscess of tooth")
    _NEURO_FACIAL  = ("facial paralysis", "bell palsy", "facial nerve", "seventh nerve")
    _BONE_CANCER   = ("bone pain", "osteolysis", "myeloma", "bone cancer")
    _LYMPH_CANCER  = ("lymph nodes", "lymphadenopathy", "lymphoma")

    if any(t in en_lower for t in _DENTAL_TERMS) and any(t in en_lower for t in _NEURO_FACIAL):
        queries.append("bell palsy facial nerve paralysis facial weakness seventh cranial nerve")

    if any(t in en_lower for t in _BONE_CANCER):
        queries.append("multiple myeloma bone pain back pain plasma cell anemia weight loss")

    if any(t in en_lower for t in _LYMPH_CANCER) and ("fever" in en_lower or "fièvre" in symptoms_lower):
        queries.append("lymphoma hodgkin night sweats fever weight loss swollen lymph nodes")

    # ── Traumatisme musculo-squelettique aigu ─────────────────────────────────
    # Chute/coup + gonflement/douleur + membre → entorse/fracture EN PREMIER
    _TRAUMA_ACUTE = ("fall", "chute", "trauma", "trauma", "hit", "blow", "fell", "tombé",
                     "tomber", "accident", "twisted", "tordu", "entorse", "sprain", "foulé")
    _BODY_PART    = ("ankle", "cheville", "wrist", "poignet", "knee", "genou",
                     "shoulder", "épaule", "epaule", "foot", "pied", "hand", "main",
                     "arm", "bras", "leg", "jambe", "finger", "doigt", "toe")
    _SWELLING_PAIN = ("swelling", "gonflement", "gonflé", "swollen", "pain", "douleur",
                      "mal", "hurts", "ache")

    has_trauma = any(t in en_lower or t in symptoms_lower for t in _TRAUMA_ACUTE)
    has_part   = any(t in en_lower or t in symptoms_lower for t in _BODY_PART)
    has_swpain = any(t in en_lower or t in symptoms_lower for t in _SWELLING_PAIN)

    if has_trauma and (has_part or has_swpain):
        # Insérer en 2e position pour que ce soit la requête prioritaire après l'originale
        trauma_query = "ankle sprain fracture musculoskeletal trauma ligament injury sprained ankle twisted"
        if has_part:
            trauma_query += " " + " ".join(p for p in _BODY_PART if p in en_lower or p in symptoms_lower)
        queries.insert(1, trauma_query)

    # ── Combinaisons grippe / sinusite / rhinopharyngite ──────────────────────
    _NASAL   = ("nasal congestion", "stuffy nose", "runny nose", "rhinorrhea", "congestion nasale")
    _THROAT  = ("sore throat", "pharyngitis", "throat pain", "gorge")
    _FRONTAL = ("frontal", "sinus", "front qui", "niveau du front", "front headache")
    _FEVER   = ("fever", "fièvre", "fievre", "temperature")
    _DIZZY   = ("dizziness", "vertigo", "lightheadedness", "étourdissement", "etourdissement", "vertiges")
    _VOMIT   = ("vomiting", "nausea", "vomissement", "nausée", "nausee")
    _COUGH   = ("cough", "toux")

    # Sinusite : nez bouché + douleur frontale
    if any(t in en_lower or t in symptoms_lower for t in _NASAL) and \
       any(t in en_lower or t in symptoms_lower for t in _FRONTAL):
        queries.append("sinusitis sinus infection frontal headache nasal congestion rhinosinusitis facial pain")

    # Amygdalite / pharyngite : gorge + fièvre + ganglions gonfles
    # → les ganglions sont réactifs à l'infection ORL, pas primaires (lymphome)
    _LYMPH_NECK = ("lymph nodes", "lymphadenopathy", "lymphadenitis", "ganglions", "adenopathy", "sialoadenitis")
    if any(t in en_lower or t in symptoms_lower for t in _THROAT) and \
       any(t in en_lower or t in symptoms_lower for t in _FEVER) and \
       any(t in en_lower or t in symptoms_lower for t in _LYMPH_NECK):
        queries.append("tonsillitis pharyngitis sore throat fever swollen neck lymph nodes strep throat")

    # Dermatite / eczéma : boutons rouges démangeaisons généralisés
    _RASH_ITCH = ("rash", "itching", "pruritus", "demangeaisons", "démangeaisons", "pimples", "boutons")
    _GENERALIZED = ("whole body", "all over", "tout le corps", "partout", "generalized")
    if any(t in en_lower or t in symptoms_lower for t in _RASH_ITCH) and \
       any(t in en_lower or t in symptoms_lower for t in _GENERALIZED):
        queries.append("eczema atopic dermatitis urticaria hives generalized itching skin rash")

    # Grippe : fièvre/vomissement/étourdissement + gorge/nez
    flu_signals = sum([
        any(t in en_lower or t in symptoms_lower for t in _FEVER),
        any(t in en_lower or t in symptoms_lower for t in _VOMIT),
        any(t in en_lower or t in symptoms_lower for t in _DIZZY),
        any(t in en_lower or t in symptoms_lower for t in _COUGH),
    ])
    has_ent = any(t in en_lower or t in symptoms_lower for t in _NASAL) or \
              any(t in en_lower or t in symptoms_lower for t in _THROAT)
    if flu_signals >= 2 and has_ent:
        queries.append("influenza flu fever sore throat nasal congestion body aches dizziness vomiting")

    # Rhinopharyngite : gorge + nez + pas de frontal
    if has_ent and any(t in en_lower or t in symptoms_lower for t in _NASAL) and \
       any(t in en_lower or t in symptoms_lower for t in _THROAT) and flu_signals < 2:
        queries.append("rhinopharyngitis common cold nasopharyngitis sore throat nasal congestion")

    # ── Labyrintite / vertige isolé ───────────────────────────────────────────
    _BALANCE = ("dizziness", "vertigo", "lightheadedness")
    if any(t in en_lower for t in _BALANCE) and not any(t in en_lower for t in _FEVER):
        queries.append("labyrinthitis vertigo dizziness vestibular disorder inner ear")

    # Version clinique (ajoute termes medicaux)
    clinical_query = symptoms + " symptoms causes diagnosis"
    queries.append(clinical_query)

    return list(dict.fromkeys(queries))  # deduplique en gardant l'ordre


# ──────────────────────────────────────────────────────────
# RERANKER
# Reordonne les resultats Chroma avec logique medicale
# ──────────────────────────────────────────────────────────

DISEASE_KEY_SYMPTOMS = {
    "gastroenteritis":     ["diarrhea", "vomiting", "nausea", "cramps"],
    "appendicitis":        ["right abdominal pain", "right lower quadrant", "rebound"],
    "heart attack":        ["chest pain", "left arm", "sweating", "jaw", "radiating", "myocardial"],
    "myocardial":          ["chest pain", "left arm", "sweating", "jaw", "radiating"],
    "influenza":           ["fever", "cough", "body aches", "fatigue", "headache", "chills"],
    "flu":                 ["fever", "cough", "body aches", "fatigue", "headache", "chills"],
    "meningitis":          ["stiff neck", "neck stiffness", "photophobia", "rash"],
    "diabetes":            ["thirst", "urination", "blurred vision", "fatigue"],
    "tuberculosis":        ["night sweats", "weight loss", "chronic cough", "hemoptysis"],
    "covid":               ["loss of smell", "loss of taste", "anosmia", "ageusia"],
    "migraine":            ["throbbing", "photophobia", "nausea", "aura"],
    "pneumonia":           ["fever", "productive cough", "chest pain", "sputum"],
    "stroke":              ["sudden weakness", "facial droop", "speech", "arm weakness", "hemiplegia", "aphasia"],
    "avc":                 ["facial droop", "arm weakness", "speech difficulty", "sudden", "hemiparesis", "aphasia"],
    "accident vasculaire": ["facial droop", "arm weakness", "speech", "hemiplegia", "sudden"],
    "parkinson":           ["resting tremor", "rigidity", "bradykinesia", "shuffling"],
    "epilepsy":            ["seizure", "convulsion", "loss of consciousness"],
    "glaucoma":            ["eye pain", "vision loss", "intraocular", "halos"],
    "cholecystitis":       ["right upper quadrant", "fatty food", "gallbladder"],
    "urinary tract":       ["burning urination", "dysuria", "cloudy urine", "frequency"],
    "kidney stones":       ["flank pain", "blood urine", "colicky", "renal"],
    "hepatitis":           ["jaundice", "dark urine", "pale stools", "liver"],
    "pancreatitis":        ["severe abdominal", "epigastric", "radiating back"],
    "rheumatoid arthritis":["morning stiffness", "symmetric", "hands", "feet joints"],
    "hypothyroidism":      ["cold intolerance", "weight gain", "dry skin", "constipation"],
    "hyperthyroidism":     ["heat intolerance", "weight loss", "palpitations", "anxiety"],
    "depression":          ["persistent sadness", "loss interest", "anhedonia"],
    "anxiety":             ["worry", "panic", "palpitations", "restlessness"],
    "asthma":              ["wheezing", "bronchospasm", "chest tightness", "inhaler"],
    "malaria":             ["cyclic fever", "chills", "tropical", "mosquito"],
    "lupus":               ["butterfly rash", "malar rash", "photosensitivity"],
    "multiple sclerosis":  ["relapsing", "optic neuritis", "demyelinating", "numbness tingling"],
    "psoriasis":           ["plaques", "scaly", "silver plaques", "scales", "itching skin", "psoriasis vulgaris"],
    "eczema":              ["itching", "atopic", "dry skin", "rash", "dermatitis"],
    "conjunctivitis":      ["red eyes", "eye redness", "discharge", "tearing", "crusting"],
    "bell palsy":          ["facial paralysis", "facial drooping", "eye closure", "mouth drooping", "weakness face"],
    "myeloma":             ["bone pain", "back pain", "weakness", "anemia", "weight loss", "elevated protein"],
    "lymphoma":            ["swollen lymph nodes", "night sweats", "weight loss", "fatigue", "fever"],
    "bell's palsy":        ["facial paralysis", "facial drooping", "seventh nerve", "facial weakness"],
    "dental":              ["toothache", "dental pain", "tooth pain", "jaw", "cavity"],
    "pulpitis":            ["toothache", "tooth pain", "sensitivity", "hot cold"],
    "dental abscess":      ["toothache", "swelling", "fever", "jaw", "pain"],
    "periodontitis":       ["gum", "gum pain", "bleeding gums", "loose teeth"],
    "gingivitis":          ["gum", "bleeding gums", "gum inflammation", "soreness"],
    "temporomandibular":   ["jaw", "jaw pain", "clicking jaw", "headache", "ear pain"],
    "trigeminal neuralgia":["facial pain", "jaw", "tooth pain", "shooting pain"],
    "sinusitis":           ["sinus pressure", "facial pain", "nasal congestion", "headache", "runny nose"],
    "otitis":              ["ear pain", "earache", "hearing loss", "fluid ear", "fever"],
    "pharyngitis":         ["sore throat", "throat pain", "swallowing pain", "fever"],
    "tonsillitis":         ["sore throat", "tonsils", "fever", "throat pain", "swallowing", "odynophagia", "strep", "cervical lymph", "swollen neck"],
    "rhinitis":            ["runny nose", "sneezing", "nasal congestion", "itchy nose"],
    "conjunctivitis":      ["red eyes", "eye discharge", "itchy eyes", "burning eyes"],
    "urinary tract":       ["burning urination", "frequency", "urgency", "dysuria", "cloudy urine"],
    "cystitis":            ["burning urination", "urgency", "frequency", "pelvic pain"],
    "gastroesophageal":    ["heartburn", "acid reflux", "chest burning", "regurgitation"],
    "irritable bowel":     ["abdominal pain", "bloating", "diarrhea", "constipation"],
    "hypothyroidism":      ["fatigue", "cold intolerance", "weight gain", "dry skin"],
    "hyperthyroidism":     ["weight loss", "palpitations", "heat intolerance", "anxiety"],
    "allergic rhinitis":   ["sneezing", "runny nose", "itchy eyes", "nasal congestion"],
    "eczema":              ["itching", "skin rash", "dry skin", "inflammation"],
    "anemia":              ["fatigue", "weakness", "pallor", "dizziness", "shortness of breath"],
    "pyelonephritis":      ["flank pain", "fever", "back pain", "blood urine", "hematuria", "kidney", "burning urination"],
    "varicella":           ["blisters", "itchy rash", "fever", "generalized", "chickenpox", "vesicles"],
    "chickenpox":          ["blisters", "itchy rash", "fever", "generalized", "vesicles"],
    "dengue":              ["fever", "rash", "joint pain", "arthralgia", "tropical", "mosquito", "retro-orbital", "myalgia"],
    "myeloma":             ["bone pain", "back pain", "anemia", "weakness", "weight loss", "fatigue", "plasma"],
    "cholecystitis":       ["right upper quadrant", "gallbladder", "fatty food", "nausea", "fever", "biliary"],
    "pancreatitis":        ["epigastric pain", "radiating back", "alcohol", "nausea", "vomiting", "severe abdominal"],
    "sciatica":            ["radiating leg", "lower back", "numbness", "tingling", "shooting pain", "disc"],
    "vitiligo":            ["white patches", "depigmentation", "skin discoloration", "pigmentation loss"],
    "acne":                ["pimples", "adolescent", "blackheads", "sebaceous", "face back chest"],
    "tinnitus":            ["ringing ears", "tinnitus", "hearing loss", "buzzing", "bourdonnements"],
    "obsessive":           ["obsessive", "compulsive", "rituals", "hand washing", "intrusive thoughts"],
    "bipolar":             ["mania", "elevated mood", "depression episodes", "grandiosity", "insomnia episodes"],
    "heart failure":       ["leg edema", "shortness breath lying", "weight gain rapid", "swollen legs", "orthopnea"],
    "angina":              ["chest pain effort", "chest pain exercise", "relieved rest", "exertional"],
    "arrhythmia":          ["palpitations", "irregular heartbeat", "flutter", "racing heart", "fibrillation"],
    "lung cancer":         ["hemoptysis", "chronic cough", "weight loss", "smoker", "blood cough"],
    "kidney stones":       ["flank pain", "radiating groin", "blood urine", "colicky", "renal colic"],
    "multiple sclerosis":  ["numbness tingling", "vision", "weakness", "relapsing", "fatigue episodes"],
    "vertigo":             ["dizziness", "rotational", "nausea", "vomiting", "movement triggered"],
    "labyrinthitis":       ["vertigo", "dizziness", "nausea", "vomiting", "inner ear", "hearing"],
    "reflux":              ["heartburn", "acid reflux", "regurgitation", "chest burning", "after meals"],
    "gerd":                ["heartburn", "acid reflux", "regurgitation", "chest burning", "after meals"],
    # ── Maladies manquantes ────────────────────────────────────────────────
    "parkinson":           ["resting tremor", "rigidity", "bradykinesia", "shuffling", "tremor", "stiffness", "tremblements"],
    "fibromyalgia":        ["widespread pain", "tender points", "fatigue", "sleep disorder", "generalized pain"],
    "fibromyalgie":        ["douleur diffuse", "points douleur", "fatigue", "sommeil", "généralise"],
    "plantar fasciitis":   ["heel pain", "morning pain", "first steps", "foot pain", "worse morning", "standing"],
    "fasciite plantaire":  ["talon", "matin", "premiers pas", "pied douleur"],
    "sleep apnea":         ["snoring", "apnea", "respiratory pause", "daytime sleepiness", "fatigue", "snoring"],
    "apnée":               ["ronflement", "apnée", "pauses", "fatigue", "somnolence"],
    "epistaxis":           ["nosebleed", "nasal bleeding", "blood nose", "spontaneous"],
    "laryngitis":          ["hoarse voice", "dysphonia", "voice loss", "aphonia", "voice changes"],
    "ptsd":                ["flashbacks", "nightmares", "hypervigilance", "trauma", "avoidance"],
    "post-traumatic":      ["flashbacks", "nightmares", "trauma", "hypervigilance", "avoidance"],
    "social phobia":       ["social anxiety", "fear social", "avoidance", "embarrassment", "shyness"],
    "colon cancer":        ["blood stool", "weight loss", "bowel change", "anemia", "rectal bleeding"],
    "colorectal":          ["blood stool", "weight loss", "bowel habit", "anemia", "rectal"],
    "breast cancer":       ["breast lump", "breast mass", "nipple discharge", "skin dimpling", "hard lump"],
    "cancer du sein":      ["masse sein", "nodule", "dureté", "écoulement mamelon"],
    "pancreatic cancer":   ["jaundice", "weight loss", "epigastric pain", "back pain", "diabetes new"],
    "cancer du pancréas":  ["ictère", "perte poids", "douleur épigastrique"],
    "herpes":              ["vesicles", "genital ulcers", "oral ulcers", "blisters", "burning", "viral"],
    "herpes simplex":      ["vesicles", "blisters", "genital", "oral ulcers", "tingling"],
    "herpes zoster":       ["unilateral rash", "dermatomal", "vesicles", "burning pain", "shingles", "zona"],
    "shingles":            ["unilateral rash", "dermatomal", "vesicles", "burning pain", "reactivation"],
    "hiv":                 ["weight loss", "opportunistic", "lymph nodes", "chronic fever", "immunodeficiency"],
    "aids":                ["opportunistic infections", "weight loss", "immunodeficiency", "cd4"],
    "cataract":            ["blurred vision", "progressive vision", "glare", "halos light", "painless"],
    "cataracte":           ["vision floue", "progressive", "éblouissement", "indolore"],
    "retinal":             ["floaters", "flashes", "curtain vision", "sudden vision loss", "photopsia"],
    "retinal detachment":  ["floaters", "flashes", "vision curtain", "sudden vision loss"],
    "dry eye":             ["dry eyes", "burning eyes", "tearing", "irritation", "foreign body sensation"],
    "endometriosis":       ["dysmenorrhea", "painful periods", "dyspareunia", "pelvic pain", "chronic"],
    "endométriose":        ["règles douloureuses", "rapports douloureux", "douleur pelvienne"],
    "pregnancy":           ["morning sickness", "missed period", "breast tenderness", "nausea", "fatigue"],
    "grossesse":           ["nausée matin", "aménorrhée", "seins douloureux", "test positif"],
    "menopause":           ["hot flashes", "irregular periods", "night sweats", "mood changes", "vasomotor"],
    "ménopause":           ["bouffées chaleur", "cycles irréguliers", "sueurs nocturnes"],
    "ovarian cyst":        ["pelvic pain", "irregular periods", "bloating", "ovarian", "unilateral"],
    "kyste ovarien":       ["douleur pelvienne", "cycles irréguliers", "ballonnements"],
    "varicella":           ["itchy blisters", "fever", "generalized vesicles", "chickenpox", "rash", "contagious"],
    "urticaria":           ["hives", "itching", "wheals", "allergic", "swelling", "pruritus"],
    "urticaire":           ["plaques", "démangeaisons", "allergique", "gonflées"],
    "melanoma":            ["irregular mole", "asymmetric", "changing mole", "dark lesion", "skin cancer"],
    "mélanome":            ["grain beauté", "asymétrique", "bords irréguliers", "tache brune"],
    "epistaxis":           ["nosebleed", "nasal bleeding", "spontaneous", "recurrent"],
    "varices":             ["varicose veins", "leg heaviness", "venous", "ankle swelling", "telangiectasia"],
    "thrombosis":          ["leg swelling", "calf pain", "warmth", "redness", "dvt", "deep vein"],
    "dvt":                 ["leg swelling", "calf pain", "warmth redness", "venous"],
    "polycystic":          ["irregular periods", "hirsutism", "acne", "ovarian cysts", "anovulation"],
    "pcos":                ["irregular periods", "hirsutism", "acne", "weight gain", "polycystic"],
    "vaginitis":           ["vaginal discharge", "vaginal itching", "burning vaginal", "candida", "yeast"],
    "candida":             ["vaginal discharge", "white discharge", "itching", "burning vaginal", "yeast"],
    "malaria":             ["cyclic fever", "chills", "tropical", "rigor", "africa", "mosquito", "plasmodium"],
    "paludisme":           ["fièvre cyclique", "frissons", "afrique", "voyage tropical"],
    "dengue":              ["fever", "rash", "joint pain", "arthralgia", "tropical", "mosquito", "retro-orbital"],
    "lung cancer":         ["hemoptysis", "chronic cough", "weight loss", "smoker", "blood cough", "dyspnea"],
    "cancer du poumon":    ["hémoptysie", "toux chronique", "perte poids", "fumeur"],
    "prostate":            ["weak stream", "nocturia", "frequency", "hesitancy", "elevated psa"],
    "thrombose":           ["jambe gonflée", "rougeur", "chaleur", "douleur mollet"],
    "phlébite":            ["jambe gonflée", "rouge", "chaude", "douloureuse", "mollet"],
    "insuffisance cardiaque": ["leg edema", "orthopnea", "shortness breath lying", "weight gain rapid", "swollen legs"],
    "heart failure":       ["leg edema", "shortness breath lying", "weight gain rapid", "swollen legs", "orthopnea"],
}

# Entrées parasites du dataset qui ne doivent jamais apparaître comme diagnostic
# Vérifié sur name_en ET name_fr (substring)
JUNK_RESULTS = {
    "alcool", "alcohol", "développement de l'enfant", "child development",
    "avortement", "abortion", "nutrition", "malnutrition",
    "radiothérapie", "radiotherapy", "antidépresseurs", "antidepressants",
    "maladie des mouvements", "motion sickness treatment",
    "lèvre de fente", "cleft lip", "réactions médicamenteuses", "drug reactions",
    "reconstruction mammaire", "breast reconstruction",
    "tonsiles et adénoïdes", "tonsils and adenoids",
    "affections de la peau",  # catégorie générique
    "caffeine", "caféine",
    "produits cosmétiques", "cosmetic products",
    "adoption",
    "adhésions", "adhesions",
    "ozone",
    "personal health records",
    "disaster preparation",
    "birth control",
    "vasectomy",
    "dialyse", "dialysis",
    "sueur",  # standalone "sweat" as disease name
    "fréquent",  # standalone frequency entry
}

# Noms exacts à bloquer (pour éviter les faux positifs sur les sous-chaînes)
JUNK_EXACT_NAMES = {
    "paralysie", "paralysis",
    "sang", "blood",
    "douleur abdominale", "abdominal pain",
    "douleur pelvienne", "pelvic pain",
    "règles", "periods", "menstruation",
    "edème", "edema", "oedeme",
    "douleur", "pain",
    "fièvre", "fever",
    "toux", "cough",
}

COMPLICATIONS_LIST = {
    "hypovolemia", "dehydration", "shock", "septic shock",
    "respiratory failure", "organ failure", "cardiac arrest",
    "hypoxia", "acidosis", "coagulopathy", "hyponatremia",
    "hypokalemia", "hypocalcemia", "pulmonary edema", "cerebral edema",
    "ascites", "hepatic encephalopathy", "renal failure",
    "diabetic ketoacidosis", "hypertensive crisis", "withdrawal",
}

RARE_NOISE_KEYWORDS = [
    "triade", "carney", "dysplasia", "dysgenesis", "dysmorphia",
    "malformation", "chromosom", "x-linked", "autosomal dominant",
    "autosomal recessive", "familial adenomatous",
]


def _is_complication(name_en: str) -> bool:
    name = name_en.lower()
    return any(comp in name for comp in COMPLICATIONS_LIST)


def _is_rare_noise(name_en: str) -> bool:
    name = name_en.lower()
    return any(kw in name for kw in RARE_NOISE_KEYWORDS)


def _key_symptom_match(disease_name: str, symptoms: str) -> float:
    name  = disease_name.lower()
    syms  = symptoms.lower()
    score = 0.0
    for key, key_syms in DISEASE_KEY_SYMPTOMS.items():
        if key in name:
            matched = sum(1 for ks in key_syms if ks in syms)
            score   = matched / len(key_syms)
            break
    return score


def rerank(diseases: list, symptoms_en: str, symptoms_fr: str = "") -> list:
    """
    Reordonne les resultats Chroma avec logique medicale.
    Appeler APRES search_diseases(), AVANT apply_smart_scoring().
    Note: traduit automatiquement symptoms_fr en EN pour le matching des key symptoms.
    """
    # Traduit le FR en EN pour que les key symptoms (anglais) matchent aussi les requetes françaises
    translated_fr = translate_fr_to_en(symptoms_fr) if symptoms_fr else ""
    combined = (symptoms_en + " " + symptoms_fr + " " + translated_fr).lower()
    results  = []

    # Vérifie si au moins une maladie a une VRAIE correspondance forte (>0.25, pas juste >0)
    has_strong_match = any(
        _key_symptom_match(d.get("name_en", ""), combined) > 0.25
        for d in diseases
    )

    for d in diseases:
        name    = d.get("name_en", "")
        name_fr = d.get("name_fr", "")
        name_combined_lower = (name + " " + name_fr).lower()

        # Exclure entrées parasites du dataset (vérifie name_en ET name_fr)
        if any(junk in name_combined_lower for junk in JUNK_RESULTS):
            logger.debug("Reranker: exclut parasite '%s'", name or name_fr)
            continue

        # Exclure noms exacts parasites
        if name.strip().lower() in JUNK_EXACT_NAMES or name_fr.strip().lower() in JUNK_EXACT_NAMES:
            logger.debug("Reranker: exclut parasite exact '%s'", name or name_fr)
            continue

        # Exclure complications
        if _is_complication(name):
            logger.debug("Reranker: exclut complication '%s'", name)
            continue

        # Score de correspondance symptomes cles
        match_score = _key_symptom_match(name, combined)

        # Exclure maladies rares sans correspondance de symptomes (faux positifs RAG)
        if match_score == 0.0 and _is_rare_noise(name) and d.get("confidence", 0) < 0.55:
            logger.debug("Reranker: exclut bruit rare '%s'", name)
            continue

        # Exclure maladies hors-sujet quand de VRAIES correspondances fortes existent
        # Seuil abaissé à 0.50 (était 0.65) pour moins filtrer les maladies valides
        if match_score == 0.0 and has_strong_match and d.get("confidence", 0) < 0.50:
            logger.debug("Reranker: exclut hors-sujet '%s' (conf=%.2f)", name, d.get("confidence", 0))
            continue

        # Score final = confiance Chroma + bonus matching
        d["rerank_score"] = d.get("confidence", 0) + (match_score * 0.3)
        results.append(d)

    results.sort(key=lambda x: x.get("rerank_score", 0), reverse=True)

    logger.info("Reranker: %d → %d maladies (complications filtrees)", len(diseases), len(results))
    return results


def multi_query_search(symptoms: str, lang: str, search_fn, k: int = 10) -> list:
    """
    Lance plusieurs recherches Chroma avec des queries expandees.
    Fusionne et deduplique les resultats.
    Remplace l'appel simple a search_diseases().

    Usage dans ton pipeline :
        from apps.chat.services.reranker import multi_query_search
        from apps.chat.services.chroma_service import search_diseases

        diseases = multi_query_search(
            symptoms  = symptoms,
            lang      = lang,
            search_fn = search_diseases,
            k         = 10,
        )
    """
    queries = expand_query(symptoms, lang)
    logger.info("Multi-query: %d queries generees", len(queries))

    seen     = {}
    for query in queries:
        try:
            results = search_fn(query, k=k, lang=lang)
            for d in results:
                name = d.get("name_en", "").lower()
                if name not in seen or d.get("confidence", 0) > seen[name].get("confidence", 0):
                    seen[name] = d
        except Exception as e:
            logger.warning("Multi-query echec pour '%s': %s", query[:40], e)

    merged = list(seen.values())
    merged.sort(key=lambda x: x.get("confidence", 0), reverse=True)
    logger.info("Multi-query: %d resultats fusionnes", len(merged))
    return merged[:k]