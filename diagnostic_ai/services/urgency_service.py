# diagnostic_ai/services/urgency_service.py
# ═══════════════════════════════════════════════════════════════════
# SERVICE UNIFIÉ D'URGENCE
# Point unique de calcul d'urgence — remplace la duplication entre
# views.compute_real_urgency() et clinical_rules.check_symptom_alert()
#
# Principe : on calcule l'urgence via deux axes (symptômes bruts + maladies)
# et on prend toujours le MAX. Jamais de downgrade d'une alerte critique.
# ═══════════════════════════════════════════════════════════════════

import logging

from diagnostic_ai.services.clinical_rules import (
    check_symptom_alert,
    format_alert_for_response,
)

logger = logging.getLogger(__name__)

# ── Mapping alerte → urgence ──────────────────────────────────────
ALERT_TO_URGENCY = {
    "critical": "urgent",
    "moderate": "modéré",
    "low":      "faible",
}

URGENCY_RANK = {"faible": 1, "modéré": 2, "modere": 2, "urgent": 3}

# ── Mots-clés d'urgence absolue (symptômes bruts) ────────────────
URGENCY_10_KEYWORDS = [
    "douleur poitrine", "bras gauche", "infarctus", "arrêt cardiaque",
    "arret cardiaque",
    "perte de conscience", "convulsion", "paralysie", "avc",
    "saignement abondant", "difficulté respirer", "méningite",
    "chest pain", "left arm", "heart attack", "loss of consciousness",
    "seizure", "paralysis", "stroke", "severe bleeding", "cannot breathe",
    "ألم صدري", "ألم في الصدر", "فقدان وعي", "تشنج", "شلل",
]

# ── Maladies critiques (top-3 → urgent) ──────────────────────────
URGENT_DISEASE_NAMES = {
    "appendicitis", "appendicite",
    "meningitis", "méningite",
    "heart attack", "myocardial infarction",
    "pulmonary embolism", "embolie pulmonaire",
    "aortic dissection", "dissection aortique",
    "sepsis",
    "stroke", "cerebrovascular", "brain infarction", "avc",
    "heart failure", "cardiac failure", "congestive heart",
    "pneumonia", "bacterial pneumonia",
}

# ── Infections respiratoires communes → plafond modéré ───────────
FORCE_MODERE_NAMES = {
    "covid", "coronavirus", "sars-cov",
    "influenza", "flu", "grippe",
    "sinusitis", "rhinosinusitis",
    "bronchitis",
    "asthma", "chronic bronchitis",
}

# ── Dentaire ─────────────────────────────────────────────────────
DENTAL_KEYWORDS = {
    "dental abscess", "abcès dentaire", "abces dentaire",
    "pulpitis", "pulpite",
}
DENTAL_SPREAD_PAIRS = [
    ({"mal aux dents", "douleur dentaire", "dent", "toothache"},
     {"fièvre", "fever", "maux de tête", "headache", "mâchoire", "machoire"}),
]

# ── Conditions bénignes → faible ─────────────────────────────────
# CORRIGÉ : "peptic ulcer" retiré — un ulcère peut perforer
ALWAYS_LOW_DISEASES = {
    "rhinitis", "allergic rhinitis", "hayfever", "hay fever",
    "common cold", "rhinorrhea", "rhinopharyngitis",
    "allergy",
    "reflux", "gastroesophageal", "gerd",
    "heartburn", "dyspepsia",
    "psoriasis", "eczema", "atopic dermatitis",
    "irritable bowel", "ibs",
    "irritable colon", "spastic colon", "functional bowel",
}

# ── NOUVEAU : maladies conditionnellement modérées ───────────────
# Faibles par défaut, mais upgrade si signaux d'alarme
CONDITIONALLY_MODERATE_DISEASES = {
    "gastritis", "peptic ulcer",
}

# Signaux d'alarme pour maladies gastro-intestinales
ALARM_KEYWORDS_GI = {
    "urgent": {
        "vomissement sang", "vomissement de sang", "vomiting blood",
        "sang noir", "black stool", "melena", "méléna",
        "hématémèse", "hematemesis", "hematemese",
        "syncope", "évanouissement", "evanouissement",
        "perte de conscience", "loss of consciousness",
        "perforation", "péritonite", "peritonite",
    },
    "modere": {
        "douleur", "pain", "severe", "sévère", "crampe", "cramp",
        "nuit", "night", "réveil", "reveil",
        "poids", "weight loss", "amaigrissement",
        "fièvre", "fievre", "fever",
        "sang dans selles", "blood in stool",
    },
}

# ── Traumatisme aigu → au moins modéré ───────────────────────────
ACUTE_TRAUMA_KEYWORDS = {
    "chute", "tomber", "tombé", "tombée", "je suis tombé",
    "fall", "fell", "accident", "trauma", "traumatisme",
    "tordu", "entorse", "foulé", "sprain", "twisted",
    "coup", "choc", "impact", "blessure",
}

URGENCY_SCORES = {"urgent": 3, "modéré": 2, "faible": 1}


# ══════════════════════════════════════════════════════════════════
# FONCTION PRINCIPALE — point unique de calcul
# ══════════════════════════════════════════════════════════════════

def compute_final_urgency(
    symptoms:    str,
    diseases:    list,
    symptoms_en: str = "",
) -> str:
    """
    Point unique de calcul d'urgence.

    Calcule l'urgence via deux axes :
    1. Alerte symptômes (texte brut, via clinical_rules)
    2. Analyse maladies (pipeline RAG)

    Retourne toujours le MAX des deux. Jamais de downgrade.
    """
    # ── Axe 1 : alerte symptômes bruts ──
    alert = check_symptom_alert(
        symptoms_fr=symptoms,
        symptoms_en=symptoms_en or symptoms,
    )
    alert_urgency = ALERT_TO_URGENCY.get(alert["level"], "faible")

    # ── Axe 2 : urgence par maladies ──
    disease_urgency = _urgency_from_diseases(symptoms, diseases)

    # ── MAX des deux axes ──
    rank_alert   = URGENCY_RANK.get(alert_urgency, 1)
    rank_disease = URGENCY_RANK.get(disease_urgency, 1)

    if rank_alert >= rank_disease:
        final = alert_urgency
    else:
        final = disease_urgency

    logger.info(
        "Urgence finale: '%s' (alerte=%s, maladies=%s) pour: '%s'",
        final, alert_urgency, disease_urgency, symptoms[:60],
    )
    return final


def get_alert_for_symptoms(symptoms: str, symptoms_en: str = "", lang: str = "fr") -> dict:
    """
    Retourne l'alerte brute pour injection en tête de réponse.
    Utilisé par gemini_service pour le préfixe d'alerte.
    """
    return check_symptom_alert(
        symptoms_fr=symptoms,
        symptoms_en=symptoms_en or symptoms,
    )


# ══════════════════════════════════════════════════════════════════
# ANALYSE URGENCE PAR MALADIES (anciennement compute_real_urgency)
# ══════════════════════════════════════════════════════════════════

def _urgency_from_diseases(symptoms: str, diseases: list) -> str:
    """
    Calcule l'urgence à partir des symptômes + maladies identifiées.
    Anciennement compute_real_urgency() dans views.py.
    """
    sym = symptoms.lower()

    # ── Urgence absolue (mots-clés critiques) ──
    if any(kw in sym for kw in URGENCY_10_KEYWORDS):
        return "urgent"

    if not diseases:
        return "modéré"

    # ── Abcès dentaire / pulpite → modéré ──
    if any(kw in sym for kw in DENTAL_KEYWORDS):
        return "modéré"

    top_names_str = " ".join(d.get("name_en", "").lower() for d in diseases[:3])
    if "abscess" in top_names_str or "pulpit" in top_names_str:
        return "modéré"

    # ── Infections respiratoires communes → cap à modéré ──
    for d in diseases[:2]:
        name_en = d.get("name_en", "").lower()
        if any(m in name_en for m in FORCE_MODERE_NAMES):
            return "modéré"

    # ── Maladie critique dans le top-3 → urgent ──
    for d in diseases[:3]:
        name_en = d.get("name_en", "").lower()
        if any(u in name_en for u in URGENT_DISEASE_NAMES):
            return "urgent"

    # ── Douleur dentaire + fièvre → modéré ──
    for dental_set, spread_set in DENTAL_SPREAD_PAIRS:
        if any(kw in sym for kw in dental_set) and any(kw in sym for kw in spread_set):
            return "modéré"

    # ── Traumatisme aigu → au moins modéré ──
    if any(kw in sym for kw in ACUTE_TRAUMA_KEYWORDS):
        return "modéré"

    # ── CORRIGÉ : Maladies conditionnellement modérées ──
    for d in diseases[:3]:
        name_en = d.get("name_en", "").lower()
        if any(cond in name_en for cond in CONDITIONALLY_MODERATE_DISEASES):
            # Signaux d'alarme urgents
            if any(kw in sym for kw in ALARM_KEYWORDS_GI["urgent"]):
                return "urgent"
            # Signaux d'alarme modérés
            if any(kw in sym for kw in ALARM_KEYWORDS_GI["modere"]):
                return "modéré"
            return "faible"

    # ── Conditions bénignes connues → faible ──
    for d in diseases[:3]:
        name_en = d.get("name_en", "").lower()
        if any(low in name_en for low in ALWAYS_LOW_DISEASES):
            return "faible"

    # ── Règle générale ──
    top_urgency = diseases[0].get("urgency", "modéré").lower() if diseases else "modéré"
    if top_urgency == "urgent":
        return "urgent"

    has_urgent = any(d.get("urgency", "").lower() == "urgent" for d in diseases)
    has_modere = any(d.get("urgency", "").lower() == "modéré" for d in diseases)
    if has_urgent or has_modere:
        return "modéré"

    return "faible"


# ══════════════════════════════════════════════════════════════════
# CORRIGÉ : tri par danger en ordre décroissant
# ══════════════════════════════════════════════════════════════════

def sort_diseases_by_danger(diseases: list) -> list:
    """Trie les maladies par dangerosité décroissante (urgent en premier)."""
    return sorted(
        diseases,
        key=lambda d: URGENCY_SCORES.get(d.get("urgency", "modéré").lower(), 2),
        reverse=True,  # CORRIGÉ : était absent → triait à l'envers
    )