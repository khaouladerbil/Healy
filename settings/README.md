# settings

Module Django gérant les préférences et paramètres personnalisables des utilisateurs de la plateforme Healy.

## Rôle

Ce module permet à chaque utilisateur de personnaliser son expérience :
- Langue de l'interface (français, arabe, anglais)
- Thème visuel (clair / sombre)
- Préférences de notifications
- Paramètres de confidentialité
- Configuration du profil (visibilité, contact)

## Fichiers

| Fichier | Description |
|---------|-------------|
| `models.py` | Modèle `UserSettings` avec toutes les préférences utilisateur |
| `views.py` | Endpoints REST pour lire et modifier les paramètres |
| `serializers.py` | Sérialisation des préférences |
| `signals.py` | Création automatique des paramètres à la création d'un utilisateur |
| `urls.py` | Routes : `/api/settings/` |

## Endpoints principaux

- `GET /api/settings/` — récupérer les paramètres de l'utilisateur connecté
- `PUT /api/settings/` — mettre à jour les paramètres
- `PATCH /api/settings/` — mise à jour partielle
