# caretaker

Module Django gérant les aidants médicaux (infirmiers à domicile, auxiliaires de vie) sur la plateforme Healy.

## Rôle

Ce module permet de gérer les professionnels de santé non-médecins qui interviennent au domicile des patients :
- Création et gestion du profil aidant (diplômes, certifications, casier judiciaire)
- Définition des offres de service et des tarifs
- Planification quotidienne des interventions
- Suivi des tâches réalisées chez les patients
- Gestion du planning et des disponibilités

## Fichiers

| Fichier | Description |
|---------|-------------|
| `models.py` | Modèles : `Caretaker`, `CaretakerTask`, `CaretakerDiploma`, `MedicationSchedule` |
| `views.py` | Endpoints REST pour la gestion des aidants |
| `serializers.py` | Sérialisation des données |
| `urls.py` | Routes : `/api/caretaker/` |

## Modèles principaux

- **Caretaker** : profil complet de l'aidant (spécialité, disponibilités, tarif, wilaya)
- **CaretakerTask** : tâches assignées à un patient (soins, médicaments, hygiène)
- **CaretakerDiploma** : diplômes et certifications vérifiables
- **MedicationSchedule** : planning de prise de médicaments suivi par l'aidant

## Endpoints principaux

- `GET /api/caretaker/` — liste des aidants disponibles
- `GET /api/caretaker/{id}/` — profil complet d'un aidant
- `POST /api/caretaker/tasks/` — créer une tâche de soin
- `GET /api/caretaker/planning/` — planning quotidien de l'aidant
