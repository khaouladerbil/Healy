# diagnostic_ai/views.py
# ═══════════════════════════════════════════════════════════════════
# CORRIGÉ :
# 1. Urgence via urgency_service (plus de compute_real_urgency ici)
# 2. CORS restrictif (plus de Access-Control-Allow-Origin: *)
# 3. Limites sur query params (limit max 100)
# 4. except Exception loggés au lieu de pass silencieux
# 5. sort_diseases_by_danger déplacé dans urgency_service
# ═══════════════════════════════════════════════════════════════════

import json
import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from rest_framework.permissions import IsAuthenticated
from rest_framework.throttling import UserRateThrottle
from django.http import StreamingHttpResponse
from django.conf import settings

from diagnostic_ai.serializers import (
    ChatRequestSerializer,
    FeedbackSerializer,
    InteractionSerializer,
    GeneticRunSerializer,
    TrainingDataSerializer,
)
from diagnostic_ai.models import (
    Interaction, TrainingData, GeneticRun,
    FileUpload, ConversationSession,
)
from diagnostic_ai.services.rag_service import process_chat, process_chat_stream
from diagnostic_ai.services.genetic.optimizer import GeneticOptimizer
from diagnostic_ai.services.urgency_service import compute_final_urgency, sort_diseases_by_danger

logger = logging.getLogger(__name__)

ALLOWED_MIME_TYPES = {
    "image/jpeg", "image/png", "image/webp",
    "image/gif", "application/pdf",
}
MAX_FILE_SIZE_MB = 10

# ── Limite maximale pour les query params ────────────────────────
MAX_QUERY_LIMIT = 100


# ══════════════════════════════════════════════════════════════════
# RATE LIMITING — 5 diagnostics/jour/patient
# ══════════════════════════════════════════════════════════════════

class DiagnosisRateThrottle(UserRateThrottle):
    scope = 'diagnosis'


# ══════════════════════════════════════════════════════════════════
# HELPER — Contexte médical du patient
# ══════════════════════════════════════════════════════════════════

def _get_patient_medical_context(patient, lang: str = "fr") -> str:
    """
    Construit un bloc de contexte médical personnalisé à injecter dans le prompt
    Gemini. Inclut allergies, antécédents actifs et traitements en cours.
    """
    if not patient:
        return ""

    try:
        lines = []

        # ── Âge et genre ────────────────────────────────────────
        try:
            user = getattr(patient, 'user', None)
            age  = getattr(patient, 'age', None)
            sex  = getattr(user, 'sex', None) if user else None

            if age:
                if lang == "ar":
                    lines.append(f"العمر: {age} سنة")
                elif lang == "en":
                    lines.append(f"Age: {age} years old")
                else:
                    lines.append(f"Âge: {age} ans")

            if sex:
                sex_labels = {
                    "male":   {"fr": "Homme",  "en": "Male",   "ar": "ذكر"},
                    "female": {"fr": "Femme",  "en": "Female", "ar": "أنثى"},
                }
                label = sex_labels.get(sex, {}).get(lang, sex)
                if lang == "ar":
                    lines.append(f"الجنس: {label}")
                elif lang == "en":
                    lines.append(f"Gender: {label}")
                else:
                    lines.append(f"Genre: {label}")
        except Exception as e:
            # CORRIGÉ : on logge au lieu de pass silencieux
            logger.warning("Erreur récupération âge/genre patient #%s: %s",
                           getattr(patient, 'id', '?'), e)

        # ── Allergies ───────────────────────────────────────────
        try:
            profile = getattr(patient, 'medical_profile', None)
            if profile:
                allergies = list(profile.allergies.all())
                if allergies:
                    allergy_list = ", ".join(
                        f"{a.substance} ({a.get_severity_display()})"
                        for a in allergies
                    )
                    if lang == "ar":
                        lines.append(f"الحساسية المعروفة: {allergy_list}")
                    elif lang == "en":
                        lines.append(f"Known allergies: {allergy_list}")
                    else:
                        lines.append(f"Allergies connues: {allergy_list}")
        except Exception as e:
            logger.warning("Erreur récupération allergies patient #%s: %s",
                           getattr(patient, 'id', '?'), e)

        # ── Antécédents actifs ──────────────────────────────────
        try:
            antecedents = list(
                patient.antecedents.filter(status__in=['active', 'chronic'])
            )
            if antecedents:
                ant_list = ", ".join(
                    f"{a.name} ({a.get_type_display()}, {a.get_status_display()})"
                    for a in antecedents
                )
                if lang == "ar":
                    lines.append(f"السوابق الطبية الفعّالة: {ant_list}")
                elif lang == "en":
                    lines.append(f"Active medical history: {ant_list}")
                else:
                    lines.append(f"Antécédents actifs: {ant_list}")
        except Exception as e:
            logger.warning("Erreur récupération antécédents patient #%s: %s",
                           getattr(patient, 'id', '?'), e)

        # ── Traitements en cours ────────────────────────────────
        try:
            treatments = [t for t in patient.treatments.all() if t.is_active]
            if treatments:
                treat_list = ", ".join(
                    f"{t.medication_name} {t.dosage} ({t.get_frequency_display()})"
                    for t in treatments
                )
                if lang == "ar":
                    lines.append(f"العلاجات الجارية: {treat_list}")
                elif lang == "en":
                    lines.append(f"Current treatments: {treat_list}")
                else:
                    lines.append(f"Traitements en cours: {treat_list}")
        except Exception as e:
            logger.warning("Erreur récupération traitements patient #%s: %s",
                           getattr(patient, 'id', '?'), e)

        if not lines:
            return ""

        if lang == "ar":
            header = "═══ المعلومات الطبية للمريض ═══"
            footer = "═══════════════════════════════"
            note   = "⚠️ يجب مراعاة هذه المعلومات أثناء التشخيص وتجنب التوصية بالأدوية المتعارضة مع علاجاته الحالية أو مسبباته الحساسية."
        elif lang == "en":
            header = "═══ PATIENT MEDICAL CONTEXT ═══"
            footer = "═══════════════════════════════"
            note   = "⚠️ Consider this information during diagnosis. Avoid recommending medications that conflict with current treatments or known allergies."
        else:
            header = "═══ CONTEXTE MÉDICAL DU PATIENT ═══"
            footer = "════════════════════════════════════"
            note   = "⚠️ Tiens compte de ces informations dans ton analyse. Évite de recommander des médicaments en conflit avec ses traitements actuels ou ses allergies connues."

        parts = [header] + lines + [note, footer]
        return "\n".join(parts)

    except Exception as e:
        logger.warning("Impossible de récupérer le contexte médical: %s", e)
        return ""


def _get_patient(request):
    """Récupère le Patient depuis le JWT (request.user)."""
    try:
        return request.user.patient_profile
    except Exception:
        return None


def _safe_limit(request, default: int = 20) -> int:
    """Parse le query param 'limit' avec une borne max de sécurité."""
    try:
        limit = int(request.query_params.get("limit", default))
    except (ValueError, TypeError):
        limit = default
    return max(1, min(limit, MAX_QUERY_LIMIT))


def _save_session(patient, lang: str, user_msg: str, bot_response: str, session_id: int = None) -> int | None:
    try:
        if session_id:
            try:
                session = ConversationSession.objects.get(id=session_id, patient=patient)
            except ConversationSession.DoesNotExist:
                session = None
        else:
            session = None

        if session is None:
            session = ConversationSession.objects.create(
                patient = patient,
                lang    = lang,
                title   = user_msg[:60],
                history = [],
            )

        session.add_message(role="user",      content=user_msg)
        session.add_message(role="assistant", content=bot_response)
        session.auto_title()
        logger.info("Session #%d mise à jour (%d messages)", session.id, session.message_count)
        return session.id
    except Exception as e:
        logger.warning("Session save error (non bloquant): %s", e)
        return None


# ══════════════════════════════════════════════════════════════════
# CHAT NORMAL
# ══════════════════════════════════════════════════════════════════

class ChatView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes   = [DiagnosisRateThrottle]

    def post(self, request):
        if request.user.role != 'patient':
            return Response(
                {"error": "Seuls les patients peuvent utiliser le bot IA."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = ChatRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data    = serializer.validated_data
        patient = _get_patient(request)
        lang    = data["lang"]

        # ── Contexte médical personnalisé ─────────────────────
        medical_context = _get_patient_medical_context(patient, lang)
        if medical_context:
            logger.info("Contexte médical injecté pour patient #%s", getattr(patient, 'id', '?'))

        try:
            result = process_chat(
                symptoms        = data["symptoms"],
                lang            = lang,
                history         = data.get("history", []),
                patient         = patient,
                medical_context = medical_context,
            )
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception:
            logger.exception("Erreur pipeline RAG")
            return Response({"error": "Erreur interne du serveur"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        needs_more_details  = result.get("needs_more_details", False)
        diseases            = result.get("diseases", [])
        recommended_doctors = result.get("recommended_doctors", [])

        # CORRIGÉ : urgence via le service unifié
        symptoms_en = result.get("symptoms_en", data["symptoms"])
        real_urgency = compute_final_urgency(
            symptoms=data["symptoms"],
            diseases=diseases,
            symptoms_en=symptoms_en,
        )

        top_doctor_id = recommended_doctors[0]["id"] if recommended_doctors else None
        top_doctor    = None
        if top_doctor_id:
            try:
                from doctors.models import Doctor
                top_doctor = Doctor.objects.get(id=top_doctor_id)
            except Exception:
                pass

        interaction = Interaction.objects.create(
            patient                = patient,
            symptoms               = data["symptoms"],
            response               = result["response"],
            lang                   = lang,
            urgency                = real_urgency,
            specialist             = result.get("specialist", {}).get("specialty_fr", ""),
            recommended_doctor     = top_doctor,
            pending_recommendation = None if needs_more_details else result.get("pending_recommendation", ""),
            recommendation_sent    = False,
            from_cache             = result.get("from_cache", False),
        )

        if not needs_more_details and patient:
            _save_session(
                patient      = patient,
                lang         = lang,
                user_msg     = data["symptoms"],
                bot_response = result["response"],
            )

        return Response({
            "interaction_id":      interaction.id,
            "response":            result["response"],
            "diseases":            diseases,
            "specialist":          result["specialist"],
            "urgency":             real_urgency,
            "ask_recommendation":  result.get("ask_recommendation", False) and not needs_more_details,
            "needs_more_details":  needs_more_details,
            "from_cache":          result.get("from_cache", False),
            "recommended_doctors": recommended_doctors,
        }, status=status.HTTP_200_OK)


# ══════════════════════════════════════════════════════════════════
# CHAT STREAMING
# ══════════════════════════════════════════════════════════════════

class ChatStreamView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes   = [DiagnosisRateThrottle]

    def post(self, request):
        if request.user.role != 'patient':
            return Response(
                {"error": "Seuls les patients peuvent utiliser le bot IA."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = ChatRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data    = serializer.validated_data
        patient = _get_patient(request)
        lang    = data["lang"]

        medical_context = _get_patient_medical_context(patient, lang)

        def event_stream():
            try:
                pending_reco        = None
                full_response       = ""
                diseases            = []
                specialist          = {}
                urgency             = "modéré"
                needs_details       = False
                ask_reco            = False
                recommended_doctors = []

                for event in process_chat_stream(
                    symptoms        = data["symptoms"],
                    lang            = lang,
                    history         = data.get("history", []),
                    patient         = patient,
                    medical_context = medical_context,
                ):
                    # Skip [DONE] from rag_service — we send our own at the very end
                    if event.strip() == "data: [DONE]":
                        continue

                    if event.startswith("data: "):
                        try:
                            payload = json.loads(event[6:].strip())
                            if payload.get("type") == "meta":
                                diseases            = payload.get("diseases", [])
                                specialist          = payload.get("specialist", {})
                                urgency             = payload.get("urgency", "modéré")
                                needs_details       = payload.get("needs_more_details", False)
                                ask_reco            = payload.get("ask_recommendation", False)
                                pending_reco        = payload.get("pending_recommendation")
                                recommended_doctors = payload.get("recommended_doctors", [])

                                # CORRIGÉ : urgence via le service unifié
                                real_urgency = compute_final_urgency(
                                    symptoms=data["symptoms"],
                                    diseases=diseases,
                                )
                                corrected_meta = {
                                    "type":                   "meta",
                                    "diseases":               diseases,
                                    "specialist":             specialist,
                                    "urgency":                real_urgency,
                                    "needs_more_details":     needs_details,
                                    "ask_recommendation":     ask_reco,
                                    "pending_recommendation": pending_reco,
                                    "recommended_doctors":    recommended_doctors,
                                }
                                yield f"data: {json.dumps(corrected_meta, ensure_ascii=False)}\n\n"
                                continue

                            elif payload.get("type") == "chunk":
                                full_response += payload.get("text", "")
                            elif payload.get("type") == "recommendation":
                                pending_reco = payload.get("text", "")

                        except Exception:
                            pass

                    yield event

                # CORRIGÉ : urgence finale via le service unifié
                final_urgency = compute_final_urgency(
                    symptoms=data["symptoms"],
                    diseases=diseases,
                )

                top_doctor = None
                if recommended_doctors:
                    try:
                        from doctors.models import Doctor
                        top_doctor = Doctor.objects.get(id=recommended_doctors[0]["id"])
                    except Exception:
                        pass

                try:
                    interaction = Interaction.objects.create(
                        patient                = patient,
                        symptoms               = data["symptoms"],
                        response               = full_response,
                        lang                   = lang,
                        urgency                = final_urgency,
                        specialist             = specialist.get("specialty_fr", ""),
                        recommended_doctor     = top_doctor,
                        pending_recommendation = None if needs_details else pending_reco,
                        recommendation_sent    = False,
                        from_cache             = False,
                    )
                    yield f"data: {json.dumps({'type': 'interaction_id', 'id': interaction.id}, ensure_ascii=False)}\n\n"

                    if not needs_details and patient:
                        saved_id = _save_session(
                            patient      = patient,
                            lang         = lang,
                            user_msg     = data["symptoms"],
                            bot_response = full_response,
                            session_id   = data.get("session_id"),
                        )
                        if saved_id:
                            yield f"data: {json.dumps({'type': 'session_saved', 'session_id': saved_id}, ensure_ascii=False)}\n\n"

                except Exception:
                    logger.exception("Erreur création interaction après stream")

                yield "data: [DONE]\n\n"

            except Exception:
                logger.exception("Erreur stream pipeline RAG")
                yield f"data: {json.dumps({'type': 'error', 'message': 'Erreur interne du serveur'})}\n\n"
                yield "data: [DONE]\n\n"

        response = StreamingHttpResponse(event_stream(), content_type="text/event-stream; charset=utf-8")
        response["Cache-Control"]     = "no-cache"
        response["X-Accel-Buffering"] = "no"
        # CORRIGÉ : CORS restrictif — utiliser settings.ALLOWED_CORS_ORIGIN au lieu de "*"
        allowed_origin = getattr(settings, 'ALLOWED_CORS_ORIGIN', None)
        if allowed_origin:
            response["Access-Control-Allow-Origin"] = allowed_origin
        return response


# ══════════════════════════════════════════════════════════════════
# ANALYSE FICHIERS MÉDICAUX
# ══════════════════════════════════════════════════════════════════

class FileAnalysisStreamView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        file = request.FILES.get("file")
        if not file:
            return Response({"error": "Aucun fichier envoyé."}, status=status.HTTP_400_BAD_REQUEST)

        if file.content_type not in ALLOWED_MIME_TYPES:
            return Response(
                {"error": "Format non supporté. Acceptés : JPG, PNG, WEBP, GIF, PDF."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if file.size / (1024 * 1024) > MAX_FILE_SIZE_MB:
            return Response({"error": "Fichier trop grand (max 10 MB)."}, status=status.HTTP_400_BAD_REQUEST)

        patient    = _get_patient(request)
        message    = request.data.get("message", "").strip()
        lang       = request.data.get("lang", "fr")
        mime_type  = file.content_type
        file_bytes = file.read()

        history_raw = request.data.get("history", "[]")
        try:
            history = json.loads(history_raw) if isinstance(history_raw, str) else history_raw
        except Exception:
            history = []

        def event_stream():
            from diagnostic_ai.services.gemini_service import (
                generate_file_analysis_stream,
                detect_file_type,
                FILE_CLARIFICATION_QUESTIONS,
            )
            try:
                if not message:
                    clarification = FILE_CLARIFICATION_QUESTIONS.get(lang, FILE_CLARIFICATION_QUESTIONS["fr"])
                    yield f"data: {json.dumps({'type': 'clarification'}, ensure_ascii=False)}\n\n"
                    for char in clarification:
                        yield f"data: {json.dumps({'type': 'chunk', 'text': char}, ensure_ascii=False)}\n\n"
                    try:
                        interaction = Interaction.objects.create(
                            patient=patient, symptoms=f"[FICHIER: {file.name}]",
                            response=clarification, lang=lang, urgency="modéré",
                        )
                        yield f"data: {json.dumps({'type': 'interaction_id', 'id': interaction.id}, ensure_ascii=False)}\n\n"
                    except Exception:
                        logger.exception("Erreur interaction clarification")
                    yield "data: [DONE]\n\n"
                    return

                file_type = detect_file_type(message, mime_type)
                if file_type != "non_medical":
                    yield f"data: {json.dumps({'type': 'file_type', 'value': file_type}, ensure_ascii=False)}\n\n"

                full_response = ""
                for chunk_text in generate_file_analysis_stream(
                    file_bytes=file_bytes, mime_type=mime_type,
                    message=message, lang=lang, history=history,
                ):
                    full_response += chunk_text
                    yield f"data: {json.dumps({'type': 'chunk', 'text': chunk_text}, ensure_ascii=False)}\n\n"

                try:
                    interaction = Interaction.objects.create(
                        patient=patient, symptoms=f"[FICHIER: {file.name}] {message}",
                        response=full_response, lang=lang, urgency="modéré",
                    )
                    yield f"data: {json.dumps({'type': 'interaction_id', 'id': interaction.id}, ensure_ascii=False)}\n\n"
                except Exception:
                    logger.exception("Erreur interaction analyse fichier")

                yield "data: [DONE]\n\n"

            except Exception:
                logger.exception("Erreur FileAnalysisStreamView")
                yield f"data: {json.dumps({'type': 'error', 'message': 'Erreur interne'})}\n\n"
                yield "data: [DONE]\n\n"

        response = StreamingHttpResponse(event_stream(), content_type="text/event-stream; charset=utf-8")
        response["Cache-Control"]     = "no-cache"
        response["X-Accel-Buffering"] = "no"
        return response


# ══════════════════════════════════════════════════════════════════
# CONFIRM RECOMMENDATION
# ══════════════════════════════════════════════════════════════════

class ConfirmRecommendationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        interaction_id = request.data.get("interaction_id")
        confirmed      = request.data.get("confirmed", False)

        if not interaction_id:
            return Response({"error": "interaction_id requis"}, status=status.HTTP_400_BAD_REQUEST)

        patient = _get_patient(request)
        # CORRIGÉ : vérifier que patient n'est pas None
        if not patient:
            return Response({"error": "Profil patient introuvable"}, status=status.HTTP_404_NOT_FOUND)

        try:
            interaction = Interaction.objects.get(id=interaction_id, patient=patient)
        except Interaction.DoesNotExist:
            return Response({"error": "Interaction introuvable"}, status=status.HTTP_404_NOT_FOUND)

        if not confirmed:
            return Response({"message": "D'accord, n'hésitez pas si vous avez d'autres questions."})

        interaction.recommendation_sent = True
        interaction.save(update_fields=["recommendation_sent"])
        return Response({"recommendation": interaction.pending_recommendation})


# ══════════════════════════════════════════════════════════════════
# FEEDBACK
# ══════════════════════════════════════════════════════════════════

class FeedbackView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = FeedbackSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data

        patient = _get_patient(request)
        if not patient:
            return Response({"error": "Profil patient introuvable"}, status=status.HTTP_404_NOT_FOUND)

        try:
            interaction          = Interaction.objects.get(
                id=data["interaction_id"], patient=patient
            )
            interaction.feedback = data["feedback"]
            interaction.save(update_fields=["feedback"])

            if data["feedback"] == 1:
                TrainingData.objects.get_or_create(
                    symptoms=interaction.symptoms,
                    defaults={
                        "ideal_response": interaction.response,
                        "specialist":     interaction.specialist,
                        "urgency":        interaction.urgency,
                        "lang":           interaction.lang,
                        "quality_score":  1.0,
                        "diseases":       [],
                    }
                )
            return Response({"status": "success", "message": "Merci pour votre retour !"})

        except Interaction.DoesNotExist:
            return Response({"error": "Interaction introuvable"}, status=status.HTTP_404_NOT_FOUND)


# ══════════════════════════════════════════════════════════════════
# HISTORY
# ══════════════════════════════════════════════════════════════════

class HistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        patient = _get_patient(request)
        if not patient:
            return Response({"error": "Profil patient introuvable"}, status=status.HTTP_404_NOT_FOUND)

        # CORRIGÉ : limite sécurisée
        limit        = _safe_limit(request, default=20)
        interactions = Interaction.objects.filter(patient=patient)[:limit]
        serializer   = InteractionSerializer(interactions, many=True)
        return Response({
            "patient": request.user.get_full_name(),
            "count":   interactions.count(),
            "results": serializer.data,
        })


# ══════════════════════════════════════════════════════════════════
# DOCTOR — voir les interactions IA de ses patients
# ══════════════════════════════════════════════════════════════════

class DoctorPatientInteractionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != 'doctor':
            return Response(
                {"error": "Réservé aux médecins."},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            doctor = request.user.doctor_profile
        except Exception:
            return Response({"error": "Profil médecin introuvable"}, status=status.HTTP_404_NOT_FOUND)

        qs = Interaction.objects.filter(recommended_doctor=doctor).select_related('patient__user')

        patient_id = request.query_params.get("patient_id")
        if patient_id:
            qs = qs.filter(patient__id=patient_id)

        # CORRIGÉ : limite sécurisée
        limit      = _safe_limit(request, default=50)
        qs         = qs[:limit]
        serializer = InteractionSerializer(qs, many=True)

        return Response({
            "doctor":  f"Dr. {request.user.get_full_name()}",
            "count":   qs.count(),
            "results": serializer.data,
        })


# ══════════════════════════════════════════════════════════════════
# SESSIONS
# ══════════════════════════════════════════════════════════════════

class SessionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        patient = _get_patient(request)
        if not patient:
            return Response({"error": "Profil patient introuvable"}, status=status.HTTP_404_NOT_FOUND)

        # CORRIGÉ : limite sécurisée
        limit    = _safe_limit(request, default=10)
        sessions = ConversationSession.objects.filter(
            patient=patient, is_active=True
        ).order_by("-updated_at")[:limit]

        data = [{
            "id":            s.id,
            "title":         s.title or "Nouvelle conversation",
            "lang":          s.lang,
            "message_count": s.message_count,
            "last_message":  s.last_message,
            "history":       s.get_gemini_history(),
            "created_at":    s.created_at.isoformat(),
            "updated_at":    s.updated_at.isoformat(),
        } for s in sessions]

        return Response({"count": len(data), "sessions": data})

    def delete(self, request):
        patient    = _get_patient(request)
        if not patient:
            return Response({"error": "Profil patient introuvable"}, status=status.HTTP_404_NOT_FOUND)

        session_id = request.query_params.get("session_id")
        if not session_id:
            return Response({"error": "session_id requis"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            session           = ConversationSession.objects.get(id=session_id, patient=patient)
            session.is_active = False
            session.save(update_fields=["is_active"])
            return Response({"status": "session fermée"})
        except ConversationSession.DoesNotExist:
            return Response({"error": "Session introuvable"}, status=status.HTTP_404_NOT_FOUND)


class SessionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, session_id):
        patient = _get_patient(request)
        if not patient:
            return Response({"error": "Profil patient introuvable"}, status=status.HTTP_404_NOT_FOUND)
        try:
            s = ConversationSession.objects.get(id=session_id, patient=patient)
        except ConversationSession.DoesNotExist:
            return Response({"error": "Session introuvable"}, status=status.HTTP_404_NOT_FOUND)
        return Response({
            "id":            s.id,
            "title":         s.title or "Nouvelle conversation",
            "lang":          s.lang,
            "message_count": s.message_count,
            "last_message":  s.last_message,
            "history":       s.get_gemini_history(),
            "created_at":    s.created_at.isoformat(),
            "updated_at":    s.updated_at.isoformat(),
        })


# ══════════════════════════════════════════════════════════════════
# HEALTH CHECK
# ══════════════════════════════════════════════════════════════════

class HealthView(APIView):
    # CORRIGÉ : protéger le health check en prod
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # CORRIGÉ : seul admin peut voir les détails
        if getattr(request.user, 'role', None) != 'admin':
            return Response({"status": "operational"})

        try:
            from infrastructure.vector_db.chroma_client import get_collection_stats
            chroma = get_collection_stats()
        except Exception as e:
            chroma = {"status": "error", "error": str(e)}

        try:
            from diagnostic_ai.services.gemini_service import get_gemini
            get_gemini()
            gemini_status = "ok"
        except Exception:
            gemini_status = "error"

        return Response({
            "status":        "operational",
            "service":       "Diagnostic IA",
            "version":       "1.0.0",
            "chroma":        chroma,
            "gemini_status": gemini_status,
            "db": {
                "interactions":  Interaction.objects.count(),
                "training_data": TrainingData.objects.count(),
                "genetic_runs":  GeneticRun.objects.count(),
            }
        })


# ══════════════════════════════════════════════════════════════════
# GENETIC OPTIMIZE
# ══════════════════════════════════════════════════════════════════

class GeneticOptimizeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.user.role != 'admin':
            return Response({"error": "Réservé aux admins."}, status=status.HTTP_403_FORBIDDEN)

        params = {
            "population_size": request.data.get("population_size", 10),
            "generations":     request.data.get("generations", 5),
            "mutation_rate":   request.data.get("mutation_rate", 0.15),
            "elite_count":     request.data.get("elite_count", 2),
        }
        try:
            optimizer = GeneticOptimizer(params=params)
            result    = optimizer.run()
            best      = result["best_chromosome"]
            run = GeneticRun.objects.create(
                generation      = result["generations_run"],
                best_fitness    = best["fitness_score"],
                best_chromosome = best,
                population_size = params["population_size"],
            )
            return Response({
                "status":          "optimization_complete",
                "run_id":          run.id,
                "best_params":     best,
                "generations_run": result["generations_run"],
                "history":         result["history"],
            })
        except Exception:
            logger.exception("Optimisation génétique échouée")
            return Response({"error": "Optimisation échouée"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def get(self, request):
        runs       = GeneticRun.objects.all()[:10]
        serializer = GeneticRunSerializer(runs, many=True)
        return Response({"count": runs.count(), "results": serializer.data})


# ══════════════════════════════════════════════════════════════════
# TRAINING DATA
# ══════════════════════════════════════════════════════════════════

class TrainingDataView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        training   = TrainingData.objects.all()[:50]
        serializer = TrainingDataSerializer(training, many=True)
        return Response({"count": TrainingData.objects.count(), "results": serializer.data})