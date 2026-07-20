# patients

Module Django gérant les profils et dossiers médicaux des patients sur la plateforme Healy.

## Rôle

Ce module centralise toutes les informations médicales et personnelles des patients :
- Profil complet (coordonnées, date de naissance, groupe sanguin)
- Antécédents médicaux et maladies chroniques
- Allergies et traitements en cours
- Documents médicaux uploadés
- Lien avec les médecins traitants

## Fichiers

| Fichier | Description |
|---------|-------------|
| `models.py` | Modèle `Patient` avec données démographiques et médicales |
| `views.py` | Endpoints REST pour la gestion du profil patient |
| `serializers.py` | Sérialisation du dossier patient |
| `urls.py` | Routes : `/api/patient/` |

## Champs du modèle Patient

| Champ | Description |
|-------|-------------|
| `date_of_birth` | Date de naissance |
| `phone` | Numéro de téléphone |
| `address`, `city`, `wilaya` | Adresse complète |
| `blood_type` | Groupe sanguin (A+, A-, B+, B-, AB+, AB-, O+, O-) |
| `medical_history` | Antécédents médicaux (texte libre) |
| `chronic_diseases` | Maladies chroniques |
| `allergies` | Allergies connues |
| `current_medications` | Traitements en cours |
| `id_card` | Numéro de carte d'identité nationale |

## Endpoints principaux

- `GET /api/patient/profile/` — profil du patient connecté
- `PUT /api/patient/profile/` — mettre à jour son profil
- `GET /api/patient/medical-history/` — historique médical complet
- `POST /api/patient/documents/` — uploader un document médical
