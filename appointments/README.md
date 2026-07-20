# appointments

Module Django gérant la prise et le suivi des rendez-vous médicaux sur la plateforme Healy.

## Rôle

Ce module couvre tout le cycle de vie d'un rendez-vous :
- Création d'une demande de rendez-vous par un patient
- Confirmation ou refus par le médecin
- Reprogrammation et annulation
- Suivi du statut en temps réel

## Fichiers

| Fichier | Description |
|---------|-------------|
| `models.py` | Modèle `Appointment` avec statuts : `pending`, `confirmed`, `refused`, `cancelled`, `completed` |
| `views.py` | Endpoints REST pour patients et médecins |
| `serializers.py` | Sérialisation des rendez-vous |
| `permissions.py` | Contrôle d'accès par rôle (patient / médecin) |
| `filters.py` | Filtrage par date, statut, médecin |
| `services.py` | Logique métier (validation des créneaux, gestion des conflits) |
| `urls.py` | Routes : `/api/appointments/` |

## Statuts d'un rendez-vous

| Statut | Description |
|--------|-------------|
| `pending` | En attente de confirmation du médecin |
| `confirmed` | Confirmé par le médecin |
| `in_progress` | En cours |
| `refused` | Refusé par le médecin |
| `cancelled` | Annulé par le patient |
| `completed` | Terminé |

## Endpoints principaux

- `POST /api/appointments/` — créer un rendez-vous (patient)
- `GET /api/appointments/` — liste des rendez-vous (filtré selon le rôle)
- `POST /api/appointments/{id}/cancel/` — annuler un rendez-vous
- `POST /api/appointments/{id}/reschedule/` — reprogrammer
- `POST /api/doctor/appointments/{id}/confirm/` — confirmer (médecin)
- `POST /api/doctor/appointments/{id}/refuse/` — refuser (médecin)
- `POST /api/doctor/appointments/{id}/complete/` — marquer comme terminé
