# consultations

Module Django gérant les comptes-rendus et données de consultation médicale sur la plateforme Healy.

## Rôle

Après la réalisation d'un rendez-vous, ce module permet :
- Au médecin de créer et renseigner un compte-rendu de consultation
- De lier la consultation à un rendez-vous existant
- De stocker les observations, diagnostics posés et recommandations
- Aux patients externes (hors plateforme) d'être consultés via un champ nom libre

## Fichiers

| Fichier | Description |
|---------|-------------|
| `models.py` | Modèle `Consultation` avec champs : `appointment`, `external_patient`, `notes`, `diagnosis`, `recommendations`, `date` |
| `views.py` | Endpoints REST pour créer et consulter les comptes-rendus |
| `serializers.py` | Sérialisation des consultations |
| `urls.py` | Routes : `/api/consultations/` |

## Endpoints principaux

- `POST /api/consultations/` — créer un compte-rendu (médecin)
- `GET /api/consultations/` — liste des consultations du médecin connecté
- `GET /api/consultations/{id}/` — détail d'une consultation
- `GET /api/patient/consultations/` — historique consultations du patient connecté
