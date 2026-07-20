# medications

Module Django gérant les médicaments et les schémas de prise sur la plateforme Healy.

## Rôle

Ce module permet :
- La gestion d'un catalogue de médicaments
- L'association de médicaments à des prescriptions
- La définition des schémas de prise (posologie, fréquence, durée)
- Le suivi de la prise de médicaments par les aidants

## Fichiers

| Fichier | Description |
|---------|-------------|
| `models.py` | Modèles : `Medication` (catalogue), `MedicationSchedule` (planning de prise) |
| `views.py` | Endpoints REST |
| `serializers.py` | Sérialisation |
| `permissions.py` | Contrôle d'accès par rôle |
| `urls.py` | Routes : `/api/medications/` |

## Endpoints principaux

- `GET /api/medications/` — liste du catalogue de médicaments
- `POST /api/medications/` — ajouter un médicament (médecin/admin)
- `GET /api/medications/{id}/` — détail d'un médicament
- `GET /api/patient/medications/schedule/` — planning de prise du patient connecté
