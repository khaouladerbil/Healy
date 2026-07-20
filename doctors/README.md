# doctors

Module Django gérant les profils et plannings des médecins sur la plateforme Healy.

## Rôle

Ce module permet aux médecins de :
- Créer et gérer leur profil professionnel (spécialité, expérience, tarif, coordonnées)
- Définir leurs horaires hebdomadaires et créneaux disponibles
- Uploader leurs diplômes et autorisations d'exercice
- Être trouvés par les patients via la recherche

## Fichiers

| Fichier | Description |
|---------|-------------|
| `models.py` | Modèles : `Doctor`, `WeeklySchedule`, `AvailabilitySlot`, `Diploma`, `Exercice` |
| `views.py` | Endpoints REST pour les profils et créneaux |
| `serializers.py` | Sérialisation complète du profil médecin |
| `filters.py` | Filtrage par spécialité, ville, nom, type de consultation |
| `urls.py` | Routes : `/api/doctors/` et `/api/doctor/` |

## Spécialités disponibles

`cardiology`, `dermatology`, `general`, `neurology`, `pediatrics`, `dentistry`, `ophthalmology`, `orthopedics`, `gynecology`, `psychiatry`, `physiotherapy`, `other`

## Endpoints principaux

- `GET /api/doctors/` — rechercher des médecins (filtres: spécialité, ville, nom)
- `GET /api/doctors/{id}/` — profil complet d'un médecin
- `GET /api/doctors/{id}/slots/` — créneaux disponibles d'un médecin
- `GET /api/doctor/profile/` — mon profil (médecin connecté)
- `PUT /api/doctor/profile/` — mettre à jour mon profil
- `POST /api/doctor/slots/` — créer un créneau
- `GET /api/doctor/slots/` — gérer mes créneaux

## Types de consultation

| Type | Description |
|------|-------------|
| `in_person` | En cabinet |
- `tele` | Téléconsultation |
| `home` | Visite à domicile |
