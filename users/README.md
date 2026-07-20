# users

Module Django gérant l'authentification, les rôles et les profils utilisateurs de la plateforme Healy.

## Rôle

Module central de gestion des comptes. Il fournit :
- Modèle utilisateur custom (`CustomUser`) avec système de rôles
- Inscription spécifique par rôle (patient, médecin, pharmacien, aidant)
- Authentification JWT (access token + refresh token)
- Validation des profils professionnels par l'admin
- Gestion des demandes de modification de profil
- Templates d'emails de confirmation

## Fichiers

| Fichier | Description |
|---------|-------------|
| `models.py` | `CustomUser` (rôle, infos de base), `ProfileUpdateRequest` (demandes de modification) |
| `views.py` | Inscription, connexion, refresh token, profil, demandes de modification |
| `serializers.py` | Sérialisation des utilisateurs par rôle |
| `validators.py` | Validation des données d'inscription (numéro CNAS, carte d'identité, etc.) |
| `utils.py` | Utilitaires (génération de tokens, envoi d'emails) |
| `urls.py` | Routes : `/api/auth/` |
| `templates/` | Templates d'emails (confirmation, réinitialisation mot de passe) |

## Rôles disponibles

| Rôle | Description |
|------|-------------|
| `patient` | Patient utilisant la plateforme |
| `doctor` | Médecin inscrit et validé |
| `pharmacist` | Pharmacien avec licence |
| `caretaker` | Aidant médical |
| `admin` | Administrateur de la plateforme |

## Endpoints principaux

- `POST /api/auth/register/patient/` — inscription patient
- `POST /api/auth/register/doctor/` — inscription médecin
- `POST /api/auth/register/pharmacist/` — inscription pharmacien
- `POST /api/auth/register/caretaker/` — inscription aidant
- `POST /api/auth/token/` — connexion (retourne JWT)
- `POST /api/auth/token/refresh/` — rafraîchir le token
- `POST /api/auth/password/reset/` — réinitialiser le mot de passe

## Validation

Les professionnels de santé (médecins, pharmaciens, aidants) doivent soumettre leurs documents (diplômes, autorisation d'exercice) et être validés par un administrateur avant de pouvoir utiliser la plateforme.
