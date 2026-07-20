# diagnostic_ai/services/rag_service.py
# ═══════════════════════════════════════════════════════════════════
# CORRIGÉ :
# 1. is_out_of_scope() — ne bloque plus les messages longs avec salutation
# 2. MEDICAL_PROTECTION_KEYWORDS — ajout expressions de malaise général
# 3. is_symptoms_too_vague() — seuil adaptatif selon le contenu médical
# 4. Cache désactivé quand contexte médical personnalisé présent
# 5. process_chat retourne symptoms_en pour que views.py le passe à urgency_service
# ═══════════════════════════════════════════════════════════════════

import json
import os
import logging
import concurrent.futures
from django.conf import settings
from diagnostic_ai.services.reranker import multi_query_search, rerank
from diagnostic_ai.services.chroma_service import search_diseases
from diagnostic_ai.services.gemini_service import (
    build_diagnosis_prompt,
    build_recommendation_prompt,
    generate,
    generate_stream,
    generate_conversational,
    generate_conversational_stream,
    generate_diagnosis_stream,
    generate_recommendation_stream,
    LANG_INSTRUCTIONS,
)
from diagnostic_ai.services.genetic.optimizer import get_best_params
from diagnostic_ai.services.clinical_rules import (
    apply_clinical_rules,
    check_symptom_alert,
    format_alert_for_response,
)
from diagnostic_ai.services.medical_validator import validate_diseases
from diagnostic_ai.services.scoring import apply_smart_scoring
from diagnostic_ai.services.cache_service import get_from_cache, save_to_cache

logger = logging.getLogger(__name__)

_specialists = None

MIN_SYMPTOMS_WORDS      = 2
MIN_SYMPTOMS_CHARS      = 5
# CORRIGÉ : seuil de base abaissé, le seuil réel est adaptatif (voir is_symptoms_too_vague)
MIN_FINAL_CONFIDENCE    = 0.30

DETAIL_MESSAGES = {
    "fr": (
        "Pourriez-vous me donner plus de détails sur vos symptômes ? "
        "Par exemple : depuis combien de temps, à quelle fréquence, "
        "d'autres symptômes associés (fièvre, douleurs, fatigue...) ? "
        "Plus vous êtes précis, mieux je peux vous aider. "
    ),
    "ar": (
        "هل يمكنك إعطائي مزيدًا من التفاصيل حول أعراضك؟ "
        "مثلاً: منذ متى وأنت تعاني من هذا، هل توجد أعراض أخرى "
        "(حمى، آلام، تعب...)؟ كلما كنت أكثر دقة، كان بإمكاني مساعدتك أفضل. "
    ),
    "en": (
        "Could you give me more details about your symptoms? "
        "For example: how long have you had them, how often, "
        "any other symptoms (fever, pain, fatigue...)? "
        "The more precise you are, the better I can help you. "
    ),
}

FOLLOWUP_KEYWORDS = [
    "explique", "explication", "clarifier", "précise", "détaille", "développe",
    "c'est quoi", "qu'est ce que", "que veut dire", "signifie",
    "comprends pas", "pas clair", "plus clair", "elaborate",
    "autre", "autres", "encore", "suite", "continuer", "continue",
    "davantage", "ensuite",
    "alternative", "alternatives",
    "possibilité", "possibilités",
    "quoi d'autre", "autre chose", "et aussi", "en plus",
    "déjà", "deja", "mentionné",
    "ok", "okay", "oui", "non", "d'accord", "compris",
    "merci", "super", "parfait",
    "est ce que", "est-ce que", "peux tu", "pouvez vous",
    "explain", "other", "more", "continue", "next", "elaborate",
    "yes", "no", "thanks", "thank you", "understood",
]

OUT_OF_SCOPE_KEYWORDS = [
    "bonne nuit", "bonne journée", "bonne soirée",
    "qui es tu", "tu es quoi", "ton nom", "comment tu t appelles",
    "quelle heure", "quel jour", "quel mois", "quelle année",
    "météo", "weather", "il fait chaud", "il fait froid",
    "code", "coder", "programmer", "développer",
    "python", "javascript", "java", "html", "css", "sql",
    "argent", "money", "bourse", "investissement", "crypto", "bitcoin",
    "politique", "election", "president", "gouvernement",
    "film", "movie", "serie", "musique", "music",
    "football", "cuisine", "recette", "recipe", "voyage",
    "jouer à un jeu", "jeu avec toi", "jouer avec toi", "je veux jouer",
    "jeux video", "jeu video", "play a game", "let's play",
    "religion", "dieu", "philosophie",
    "blague", "joke", "humour",
    "j'ai faim", "j ai faim", "i'm hungry", "i am hungry",
    "j'ai soif", "j ai soif", "i'm thirsty",
    "je m'ennuie", "je suis ennuyé", "i'm bored",
    "je suis content", "je suis heureux", "i'm happy", "i'm sad",
    "je suis triste", "je suis en colère",
    "bonjour", "salut", "bonsoir", "hello", "hi ", "hey ",
    "au revoir", "bye", "goodbye",
    "ça va", "comment vas tu", "comment allez vous",
    "je veux manger", "je veux boire", "give me food",
]

MEDICAL_PROTECTION_KEYWORDS = [
    "douleur", "fièvre", "toux", "fatigue", "nausée", "vomissement",
    "diarrhée", "saignement", "poitrine", "gorge", "vertige", "faiblesse",
    "gonflement", "brûlure", "démangeaison", "frisson", "crampe",
    "paralysie", "convulsion", "essoufflement", "palpitation",
    "symptôme", "symptomes", "maladie", "médecin", "docteur", "urgence",
    "traitement", "médicament", "ordonnance", "allergie", "infection",
    "j'ai mal", "je souffre",
    "pain", "fever", "cough", "fatigue", "nausea", "vomiting", "diarrhea",
    "bleeding", "chest", "throat", "dizzy", "weakness", "swelling",
    "burning", "itching", "chills", "sweating", "cramp", "seizure",
    "symptom", "disease", "emergency", "medicine", "allergy",
    "infection", "i have", "i feel", "hurts",
    "ألم", "حمى", "سعال", "تعب", "غثيان", "قيء", "إسهال", "نزيف",
    "صدر", "حلق", "دوخة", "ضعف", "تورم", "حرق", "حكة", "رعشة",
    "تشنج", "مرض", "طبيب", "أعاني", "أشعر",
    # ── CORRIGÉ : ajout expressions de malaise générales ──
    "me sens", "me sent", "sens pas bien", "pas bien", "ça va pas",
    "ca va pas", "mal en point", "malade", "pas bien du tout",
    "sick", "unwell", "not well", "feel bad", "feeling bad", "don't feel good",
    "not feeling well", "i'm sick", "i am sick",
    "مريض", "ما نحسش", "ما راني مليح", "ماني مليح",
    "mal de", "mal à", "mal au", "mal aux",
    "j'ai des", "j ai des",
]

OUT_OF_SCOPE_RESPONSE = {
    "fr": (
        "Je suis un assistant médical spécialisé. 🩺\n\n"
        "Je peux uniquement vous aider avec :\n"
        "• Vos symptômes et ce qu'ils peuvent signifier\n"
        "• Les maladies possibles\n"
        "• Les conseils médicaux pratiques\n\n"
        "Décrivez-moi vos symptômes et je ferai de mon mieux pour vous aider."
    ),
    "ar": (
        "أنا مساعد طبي متخصص. \n\n"
        "يمكنني فقط مساعدتك في:\n"
        "• أعراضك وما قد تعنيه\n"
        "• الأمراض المحتملة\n"
        "• النصائح الطبية العملية\n\n"
        "صف لي أعراضك وسأبذل قصارى جهدي لمساعدتك."
    ),
    "en": (
        "I am a specialized medical assistant. \n\n"
        "I can only help you with:\n"
        "• Your symptoms and what they may mean\n"
        "• Possible diseases\n"
        "• Practical medical advice\n\n"
        "Describe your symptoms and I will do my best to help you."
    ),
}

LOCATION_RESPONSE = {
    "fr": (
        "Je suis un assistant médical IA, je ne peux pas localiser "
        "des médecins ou cliniques près de chez vous directement. \n\n"
        "Mais ne vous inquiétez pas — après votre diagnostic, "
        "je vous recommanderai automatiquement des médecins "
        "disponibles sur notre plateforme près de chez vous ! "
    ),
    "ar": (
        "أنا مساعد طبي ذكاء اصطناعي. \n\n"
        "بعد تشخيصك، سأوصي تلقائياً بأطباء متاحين على منصتنا بالقرب منك! "
    ),
    "en": (
        "I am an AI medical assistant. \n\n"
        "After your diagnosis, I will automatically recommend "
        "available doctors on our platform near you! "
    ),
}

LOCATION_KEYWORDS = [
    "près de chez moi", "autour de moi", "dans ma ville",
    "trouver un médecin", "donne moi un médecin", "chercher un médecin",
    "trouver un docteur", "clinique près", "hôpital près",
    "médecin près", "docteur près", "spécialiste près",
    "rendez-vous médecin", "prendre rendez-vous",
    "recommander un médecin", "pouvez me recommander", "recommandez",
    "me recommander", "recommend a doctor", "référer à un médecin",
    "find a doctor", "doctor near", "clinic near", "hospital near",
    "أين أجد طبيب", "طبيب قريب", "عيادة قريبة",
]

GENERAL_QUESTION_PATTERNS = [
    "c'est quoi", "c est quoi", "qu'est-ce que", "qu'est ce que",
    "définition de", "definition de", "expliquer", "explique moi",
    "donne moi des informations sur", "informations sur",
    "comment fonctionne", "comment se développe", "comment se transmet",
    "quels sont les symptômes de", "quelles sont les causes de",
    "comment se soigne", "comment traiter", "quel est le traitement de",
    "quelle est la différence entre", "différence entre",
    "c'est dangereux", "est-ce grave", "comment prévenir",
    "what is", "what are", "what's", "how does", "how do",
    "explain", "tell me about", "information about",
    "definition of", "what causes", "how is it treated",
    "symptoms of", "signs of", "causes of", "treatment for",
    "difference between", "is it dangerous", "how to prevent",
    "ما هو", "ما هي", "ما هي أعراض", "كيف يعمل",
    "اشرح لي", "أخبرني عن", "معلومات عن",
]


def is_general_medical_question(symptoms: str) -> bool:
    text = symptoms.lower().strip()
    return any(pattern in text for pattern in GENERAL_QUESTION_PATTERNS)


def get_specialists() -> list:
    global _specialists
    if _specialists is None:
        path = os.path.join(settings.DATASET_PATH, "specialists.json")
        with open(path, "r", encoding="utf-8") as f:
            _specialists = json.load(f)
        logger.info("Spécialistes chargés: %d", len(_specialists))
    return _specialists


def find_specialist(key: str) -> dict:
    normalized = key.lower().replace("_", " ")
    for s in get_specialists():
        if normalized in s.get("specialty_en", "").lower():
            return s
        if normalized in s.get("specialty_fr", "").lower():
            return s
    return {"specialty_fr": key, "specialty_ar": key, "specialty_en": key}


def is_location_request(symptoms: str) -> bool:
    return any(kw in symptoms.lower() for kw in LOCATION_KEYWORDS)


# ══════════════════════════════════════════════════════════════════
# CORRIGÉ : is_out_of_scope — ne bloque plus les messages longs
# ══════════════════════════════════════════════════════════════════

def is_out_of_scope(symptoms: str) -> bool:
    """
    Détecte si le message est hors du domaine médical.

    CORRIGÉ :
    - Si un terme médical est présent → jamais hors sujet
    - Mots-clés "forts" (cuisine, recette, sport...) → hors sujet même en message long
    - Si le message est long (>8 mots) → probablement pas juste une salutation
    - Hors sujet uniquement pour les messages courts et non médicaux
    """
    symptoms_lower = symptoms.lower().strip()

    # Protection médicale : un seul terme médical → ce n'est PAS hors sujet
    if any(kw in symptoms_lower for kw in MEDICAL_PROTECTION_KEYWORDS):
        return False

    # Mots-clés "forts" hors domaine médical — hors sujet même pour un message long
    STRONG_OUT_OF_SCOPE = [
        "recette", "recipe", "cuisine", "cuisiner", "cooking", "cook",
        "football", "film", "movie", "musique", "music", "serie", "séries",
        "politique", "election", "président", "gouvernement",
        "argent", "money", "bourse", "bitcoin", "crypto", "investissement",
        "jouer à un jeu", "jeu avec toi", "jouer avec toi", "je veux jouer",
        "jeux video", "jeu video", "play a game", "let's play",
        "blague", "joke", "humour",
        "code", "coder", "programmer", "développer",
        "météo", "weather",
        "voyage", "tourisme", "touriste",
        "religion", "dieu", "philosophie",
    ]
    if any(kw in symptoms_lower for kw in STRONG_OUT_OF_SCOPE):
        return True

    # CORRIGÉ : un message de plus de 8 mots n'est probablement pas juste
    # une salutation ou un hors-sujet. "Bonjour j'ai mal à la tête depuis hier"
    # contient "bonjour" mais c'est un vrai message médical.
    words = symptoms_lower.split()
    if len(words) > 8:
        return False

    return any(kw in symptoms_lower for kw in OUT_OF_SCOPE_KEYWORDS)


def is_followup_message(symptoms: str, history: list) -> bool:
    if not history:
        return False
    symptoms_lower = symptoms.lower().strip()
    if len(symptoms_lower.split()) <= 5:
        if any(kw in symptoms_lower for kw in FOLLOWUP_KEYWORDS):
            return True
    return False


def handle_followup(symptoms: str, lang: str, history: list) -> dict:
    from diagnostic_ai.services.cache_service import get_question_from_cache, save_question_to_cache
    from diagnostic_ai.services.gemini_service import detect_intent

    cached_response = get_question_from_cache(symptoms, lang)
    if cached_response:
        return {
            "response": cached_response, "diseases": [], "specialist": {},
            "urgency": "modéré", "lang": lang, "params_used": {},
            "pending_recommendation": None, "ask_recommendation": False,
            "needs_more_details": False, "from_cache": True,
            "recommended_doctors": [],
        }

    intent   = detect_intent(symptoms, history)
    response = generate_conversational(symptoms, lang, history)
    save_question_to_cache(question=symptoms, lang=lang, response=response, intent=intent)

    return {
        "response": response, "diseases": [], "specialist": {},
        "urgency": "modéré", "lang": lang, "params_used": {},
        "pending_recommendation": None, "ask_recommendation": False,
        "needs_more_details": False, "from_cache": False,
        "recommended_doctors": [],
    }


def handle_followup_stream(symptoms: str, lang: str, history: list):
    from diagnostic_ai.services.cache_service import get_question_from_cache, save_question_to_cache
    from diagnostic_ai.services.gemini_service import detect_intent
    import json as _json

    cached_response = get_question_from_cache(symptoms, lang)
    if cached_response:
        meta = {
            "type": "meta", "diseases": [], "specialist": {},
            "urgency": "modéré", "ask_recommendation": False,
            "needs_more_details": False, "from_cache": True,
            "recommended_doctors": [],
        }
        yield f"data: {_json.dumps(meta, ensure_ascii=False)}\n\n"
        for char in cached_response:
            yield f"data: {_json.dumps({'type': 'chunk', 'text': char}, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"
        return

    intent = detect_intent(symptoms, history)
    meta = {
        "type": "meta", "diseases": [], "specialist": {},
        "urgency": "modéré", "ask_recommendation": False,
        "needs_more_details": False, "from_cache": False,
        "recommended_doctors": [],
    }
    yield f"data: {_json.dumps(meta, ensure_ascii=False)}\n\n"

    full_response = ""
    for chunk in generate_conversational_stream(symptoms, lang, history):
        full_response += chunk
        yield f"data: {_json.dumps({'type': 'chunk', 'text': chunk}, ensure_ascii=False)}\n\n"

    yield "data: [DONE]\n\n"
    save_question_to_cache(question=symptoms, lang=lang, response=full_response, intent=intent)


def extract_cumulative_symptoms(symptoms: str, history: list) -> str:
    import re as _re

    if not history:
        return symptoms

    all_user_msgs = [
        m["content"] for m in history
        if m["role"] == "user" and m["content"].strip()
    ]
    if not all_user_msgs:
        return symptoms

    RESOLVED_PATTERNS = [
        r"(?:la |le |les |ma |mon |mes )?(\w+)\s+(?:est|sont|a|ont)\s+pass[ée]e?s?",
        r"plus\s+de\s+(\w+)",
        r"j[e']?\s*(?:n[e'])?\s*ai\s+plus\s+(?:de\s+)?(\w+)",
        r"(\w+)\s+(?:a|ont)\s+dispar[uui]",
        r"(?:ça|ca|c[' ]est)\s+pass[ée]",
        r"(?:ça|ca)\s+va\s+mieux",
    ]
    resolved_words: set = set()
    for msg in all_user_msgs + [symptoms]:
        lower = msg.lower()
        for pat in RESOLVED_PATTERNS:
            for m in _re.finditer(pat, lower):
                if m.lastindex:
                    resolved_words.update(m.group(1).strip().split())

    MAX_CHARS = 700
    combined = " ".join(all_user_msgs + [symptoms])
    if len(combined) > MAX_CHARS:
        combined = " ".join(all_user_msgs[-6:] + [symptoms])

    seen, unique_words = set(), []
    for word in combined.split():
        w = word.lower().strip(".,;:!?")
        if w and w not in seen and w not in resolved_words:
            seen.add(w)
            unique_words.append(word)

    return " ".join(unique_words)


# ══════════════════════════════════════════════════════════════════
# CORRIGÉ : seuil adaptatif au lieu d'un seuil fixe arbitraire
# ══════════════════════════════════════════════════════════════════

def is_symptoms_too_vague(symptoms: str, diseases: list) -> bool:
    """
    Vérifie si les symptômes sont trop vagues pour un diagnostic.

    CORRIGÉ : seuil adaptatif basé sur la qualité du message.
    Un patient descriptif ("fièvre, frissons, sueurs nocturnes, perte de poids")
    ne devrait pas recevoir "donnez plus de détails" juste parce que la
    meilleure maladie a 0.35 de confiance (maladie rare mais symptômes clairs).
    """
    words = symptoms.strip().split()
    if len(words) < MIN_SYMPTOMS_WORDS:
        return True
    if len(symptoms.strip()) < MIN_SYMPTOMS_CHARS:
        return True
    if not diseases:
        return True

    best_confidence = max(d.get("confidence", 0) for d in diseases)

    # Seuil adaptatif : si le message contient beaucoup de termes médicaux,
    # on accepte des scores plus bas (maladie rare mais message précis)
    from diagnostic_ai.services.scoring import is_medical_message
    medical_coeff = is_medical_message(symptoms, symptoms)

    if medical_coeff >= 0.85:
        threshold = 0.20  # Patient très descriptif → seuil bas
    elif medical_coeff >= 0.65:
        threshold = 0.30  # Descriptif → seuil normal
    elif medical_coeff <= 0.40:
        threshold = 0.45  # Message peu médical → seuil strict
    else:
        threshold = MIN_FINAL_CONFIDENCE

    if best_confidence < threshold:
        logger.info(
            "Symptômes trop vagues: confidence=%.2f < threshold=%.2f (medical_coeff=%.2f)",
            best_confidence, threshold, medical_coeff,
        )
        return True

    return False


def translate_symptoms(symptoms: str) -> str:
    try:
        from deep_translator import GoogleTranslator
        translated = GoogleTranslator(source="auto", target="en").translate(symptoms)
        if translated and translated.strip():
            return translated
        return symptoms
    except Exception as e:
        logger.warning("Traduction échouée: %s", e)
        return symptoms


def _make_static_response(response: str, lang: str) -> dict:
    return {
        "response": response, "diseases": [], "specialist": {},
        "urgency": "modéré", "lang": lang, "params_used": {},
        "pending_recommendation": None, "ask_recommendation": False,
        "needs_more_details": False, "from_cache": False,
        "recommended_doctors": [],
    }


def _stream_static_response(response: str, lang: str):
    import json as _json
    meta = {
        "type": "meta", "diseases": [], "specialist": {},
        "urgency": "modéré", "ask_recommendation": False,
        "needs_more_details": False, "from_cache": False,
        "recommended_doctors": [],
    }
    yield f"data: {_json.dumps(meta, ensure_ascii=False)}\n\n"
    for char in response:
        yield f"data: {_json.dumps({'type': 'chunk', 'text': char}, ensure_ascii=False)}\n\n"
    yield "data: [DONE]\n\n"


_ANTECEDENT_PATTERNS = [
    "j'ai de l'hypertension", "j ai de l hypertension",
    "j'ai de l'", "j ai de l ",
    "je suis hypertendu", "je suis hypertensif", "je suis hypertensive",
    "j'ai le diabète", "j ai le diabete", "je suis diabétique", "je suis diabetique",
    "antécédents de", "antecedents de",
    "je prends des médicaments", "je prends des medicaments",
    "sous traitement pour", "traitement pour l'",
    "i have hypertension", "i'm hypertensive", "i am hypertensive",
    "i have diabetes", "i'm diabetic", "i am diabetic",
    "history of hypertension", "history of diabetes",
    "known hypertension", "known diabetic",
]

_CHRONIC_WORDS_TO_STRIP = {
    "hypertension", "hypertendu", "hypertensif", "hypertensive",
    "diabète", "diabete", "diabétique", "diabetique",
    "cholestérol", "cholesterol", "hypercholestérolémie",
}


def _build_chroma_query(symptoms: str) -> str:
    lower = symptoms.lower()
    if not any(pat in lower for pat in _ANTECEDENT_PATTERNS):
        return symptoms

    words = symptoms.split()
    cleaned = [w for w in words if w.lower().rstrip(",.;:!?") not in _CHRONIC_WORDS_TO_STRIP]
    result = " ".join(cleaned).strip()
    if result:
        logger.info("Antécédents retirés de la query ChromaDB: '%s' → '%s'", symptoms[:60], result[:60])
        return result
    return symptoms


def _run_rag_pipeline(symptoms: str, lang: str, symptoms_en: str, k: int = 15) -> list:
    chroma_query = _build_chroma_query(symptoms)
    diseases = multi_query_search(chroma_query, lang, search_diseases, k=k)
    diseases = rerank(diseases, symptoms_en, symptoms)
    if diseases:
        diseases = apply_clinical_rules(
            symptoms_fr=symptoms, symptoms_en=symptoms_en, diseases=diseases,
        )
    nih_results = {}
    if diseases:
        diseases, nih_results = validate_diseases(diseases)
    if diseases:
        diseases = apply_smart_scoring(
            diseases=diseases, symptoms_en=symptoms_en,
            nih_results=nih_results, symptoms_fr=symptoms,
        )
    return diseases


# ══════════════════════════════════════════════════════════════════
# PIPELINE NORMAL
# ══════════════════════════════════════════════════════════════════

def process_chat(
    symptoms:        str,
    lang:            str  = "fr",
    history:         list = None,
    patient=None,
    medical_context: str  = "",
) -> dict:

    if not symptoms or not symptoms.strip():
        raise ValueError("Les symptômes ne peuvent pas être vides")

    history      = history or []
    raw_symptoms = symptoms.strip()

    # ── Classification sur le message ORIGINAL (avant accumulation) ──
    if is_location_request(raw_symptoms):
        return _make_static_response(LOCATION_RESPONSE.get(lang, LOCATION_RESPONSE["fr"]), lang)

    if is_out_of_scope(raw_symptoms):
        return _make_static_response(OUT_OF_SCOPE_RESPONSE.get(lang, OUT_OF_SCOPE_RESPONSE["fr"]), lang)

    if is_general_medical_question(raw_symptoms):
        return handle_followup(raw_symptoms, lang, history)

    if is_followup_message(raw_symptoms, history):
        return handle_followup(raw_symptoms, lang, history)

    # ── Accumulation des symptômes pour le RAG ──
    symptoms = extract_cumulative_symptoms(raw_symptoms, history)

    # CORRIGÉ : ne pas utiliser le cache si le patient a un contexte médical
    # (sinon un cache personnalisé pour un diabétique serait servi à un non-diabétique)
    has_medical_ctx = bool(medical_context and medical_context.strip())

    if not has_medical_ctx:
        cached = get_from_cache(symptoms, lang)
        if cached:
            logger.info("✅ Depuis cache")
            cached["lang"]                = lang
            cached["params_used"]         = {}
            cached["recommended_doctors"] = _get_recommended_doctors(
                cached.get("specialist", {}), patient
            )
            return cached
    else:
        logger.info("Contexte médical détecté → cache désactivé pour cette requête")

    params      = get_best_params()
    symptoms_en = translate_symptoms(symptoms)
    diseases    = _run_rag_pipeline(symptoms, lang, symptoms_en, k=15)

    if is_symptoms_too_vague(symptoms, diseases):
        return _make_static_response(
            DETAIL_MESSAGES.get(lang, DETAIL_MESSAGES["fr"]), lang
        ) | {"needs_more_details": True, "params_used": params}

    truncated_history = history[-params.get("history_len", 4):]

    diagnosis_prompt = build_diagnosis_prompt(
        symptoms        = symptoms,
        diseases        = diseases,
        lang            = lang,
        history         = truncated_history,
        prompt_style    = params.get("prompt_style", 2),
        medical_context = medical_context,
    )
    recommendation_prompt = build_recommendation_prompt(
        symptoms=symptoms, diseases=diseases, lang=lang,
    )

    with concurrent.futures.ThreadPoolExecutor() as executor:
        diag_future = executor.submit(generate, diagnosis_prompt,
                                      params.get("temperature", 0.7), params.get("top_p", 0.9))
        reco_future = executor.submit(generate, recommendation_prompt,
                                      params.get("temperature", 0.7), params.get("top_p", 0.9))
        response     = diag_future.result()
        pending_reco = reco_future.result()

    # Prepend critical/moderate alert to non-streaming response
    alert = check_symptom_alert(symptoms_fr=raw_symptoms, symptoms_en=symptoms_en)
    if alert["level"] in ("critical", "moderate"):
        alert_prefix = format_alert_for_response(alert, lang=lang)
        response = alert_prefix + "\n\n" + response

    top_disease = diseases[0] if diseases else {}
    specialist  = find_specialist(top_disease.get("specialist", "médecin_généraliste"))
    recommended_doctors = _get_recommended_doctors(specialist, patient)

    # Ne sauvegarder en cache que si pas de contexte médical personnalisé
    if not has_medical_ctx:
        save_to_cache(
            symptoms=symptoms, symptoms_en=symptoms_en, lang=lang,
            response=response, recommendation=pending_reco,
            diseases=diseases[:3], specialist=specialist,
            urgency=top_disease.get("urgency", "modéré"),
        )

    return {
        "response":               response,
        "diseases":               diseases[:3],
        "specialist":             specialist,
        "urgency":                top_disease.get("urgency", "modéré"),
        "lang":                   lang,
        "params_used":            params,
        "pending_recommendation": pending_reco,
        "ask_recommendation":     True,
        "needs_more_details":     False,
        "from_cache":             False,
        "recommended_doctors":    recommended_doctors,
        # CORRIGÉ : retourner symptoms_en pour que views.py le passe à urgency_service
        "symptoms_en":            symptoms_en,
    }


def _get_recommended_doctors(specialist: dict, patient) -> list:
    try:
        from diagnostic_ai.services.doctor_recommender import (
            find_doctors_near_patient,
            get_patient_location,
        )
        specialist_key = (
            specialist.get("specialty_fr") or specialist.get("specialty_en") or "général"
        ).lower()
        location = get_patient_location(patient)
        return find_doctors_near_patient(
            specialist_key = specialist_key,
            patient_city   = location["city"],
            patient_wilaya = location["wilaya"],
            patient_lat    = location.get("lat"),
            patient_lon    = location.get("lon"),
            limit          = 3,
        )
    except Exception as e:
        logger.warning("Recommandation médecin échouée: %s", e)
        return []


# ══════════════════════════════════════════════════════════════════
# PIPELINE STREAMING
# ══════════════════════════════════════════════════════════════════

def process_chat_stream(
    symptoms:        str,
    lang:            str  = "fr",
    history:         list = None,
    patient=None,
    medical_context: str  = "",
):
    import json as _json

    if not symptoms or not symptoms.strip():
        yield f"data: {_json.dumps({'type': 'error', 'message': 'Les symptômes ne peuvent pas être vides'})}\n\n"
        yield "data: [DONE]\n\n"
        return

    history      = history or []
    raw_symptoms = symptoms.strip()

    # ── Classification sur le message ORIGINAL (avant accumulation) ──
    if is_location_request(raw_symptoms):
        yield from _stream_static_response(LOCATION_RESPONSE.get(lang, LOCATION_RESPONSE["fr"]), lang)
        return

    if is_out_of_scope(raw_symptoms):
        yield from _stream_static_response(OUT_OF_SCOPE_RESPONSE.get(lang, OUT_OF_SCOPE_RESPONSE["fr"]), lang)
        return

    if is_general_medical_question(raw_symptoms):
        yield from handle_followup_stream(raw_symptoms, lang, history)
        return

    if is_followup_message(raw_symptoms, history):
        yield from handle_followup_stream(raw_symptoms, lang, history)
        return

    # ── Accumulation des symptômes pour le RAG ──
    symptoms = extract_cumulative_symptoms(raw_symptoms, history)

    # CORRIGÉ : cache désactivé si contexte médical
    has_medical_ctx = bool(medical_context and medical_context.strip())

    if not has_medical_ctx:
        cached = get_from_cache(symptoms, lang)
    else:
        cached = None
        logger.info("Contexte médical détecté → cache désactivé (stream)")

    if cached:
        logger.info("✅ Stream depuis cache")
        recommended_doctors = _get_recommended_doctors(cached.get("specialist", {}), patient)
        meta = {
            "type":                   "meta",
            "diseases":               cached.get("diseases", []),
            "specialist":             cached.get("specialist", {}),
            "urgency":                cached.get("urgency", "modéré"),
            "ask_recommendation":     cached.get("ask_recommendation", False),
            "pending_recommendation": cached.get("pending_recommendation"),
            "needs_more_details":     False,
            "from_cache":             True,
            "recommended_doctors":    recommended_doctors,
        }
        yield f"data: {_json.dumps(meta, ensure_ascii=False)}\n\n"
        for char in cached.get("response", ""):
            yield f"data: {_json.dumps({'type': 'chunk', 'text': char}, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"
        return

    params      = get_best_params()
    symptoms_en = translate_symptoms(symptoms)
    diseases    = _run_rag_pipeline(symptoms, lang, symptoms_en, k=15)

    if is_symptoms_too_vague(symptoms, diseases):
        yield from _stream_static_response(DETAIL_MESSAGES.get(lang, DETAIL_MESSAGES["fr"]), lang)
        return

    top_disease           = diseases[0] if diseases else {}
    specialist            = find_specialist(top_disease.get("specialist", "médecin_généraliste"))
    truncated_history     = history[-params.get("history_len", 4):]
    recommendation_prompt = build_recommendation_prompt(symptoms=symptoms, diseases=diseases, lang=lang)

    with concurrent.futures.ThreadPoolExecutor() as executor:
        reco_future    = executor.submit(generate, recommendation_prompt,
                                         params.get("temperature", 0.7), params.get("top_p", 0.9))
        doctors_future = executor.submit(_get_recommended_doctors, specialist, patient)

        recommended_doctors = doctors_future.result()

        meta = {
            "type":                "meta",
            "diseases":            diseases[:3],
            "specialist":          specialist,
            "urgency":             top_disease.get("urgency", "modéré"),
            "ask_recommendation":  True,
            "needs_more_details":  False,
            "from_cache":          False,
            "recommended_doctors": recommended_doctors,
        }
        yield f"data: {_json.dumps(meta, ensure_ascii=False)}\n\n"

        full_response = ""
        gemini_ok = True
        try:
            for chunk in generate_diagnosis_stream(
                symptoms        = symptoms,
                diseases        = diseases,
                lang            = lang,
                history         = truncated_history,
                prompt_style    = params.get("prompt_style", 2),
                medical_context = medical_context,
            ):
                full_response += chunk
                yield f"data: {_json.dumps({'type': 'chunk', 'text': chunk}, ensure_ascii=False)}\n\n"
        except Exception as gen_err:
            logger.warning("Gemini text generation failed: %s — sending fallback", gen_err)
            gemini_ok = False
            fallback = (
                " L'analyse textuelle est temporairement indisponible  "
                "mais les hypothèses diagnostiques ont été identifiées. "
                "Consultez les résultats ci-contre et prenez rendez-vous avec le spécialiste recommandé."
            )
            full_response = fallback
            yield f"data: {_json.dumps({'type': 'chunk', 'text': fallback}, ensure_ascii=False)}\n\n"

        try:
            pending_reco = reco_future.result()
        except Exception:
            pending_reco = ""

    yield f"data: {_json.dumps({'type': 'recommendation', 'text': pending_reco}, ensure_ascii=False)}\n\n"
    yield "data: [DONE]\n\n"

    # Ne sauvegarder en cache que si pas de contexte médical personnalisé
    if gemini_ok and not has_medical_ctx:
        save_to_cache(
            symptoms=symptoms, symptoms_en=symptoms_en, lang=lang,
            response=full_response, recommendation=pending_reco,
            diseases=diseases[:3], specialist=specialist,
            urgency=top_disease.get("urgency", "modéré"),
        )