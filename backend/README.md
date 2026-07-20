# backend

Dossier de configuration principale du projet Django Healy.

## Rôle

Contient les fichiers de configuration globale de l'application Django :

| Fichier | Description |
|---------|-------------|
| `settings.py` | Configuration complète : base de données, apps installées, JWT, CORS, fichiers media, ChromaDB, Channels |
| `urls.py` | Routeur principal — regroupe toutes les URLs des modules |
| `wsgi.py` | Point d'entrée WSGI (serveur HTTP classique) |
| `asgi.py` | Point d'entrée ASGI (WebSocket via Django Channels) |

## Applications enregistrées

Toutes les apps Django du projet sont déclarées dans `INSTALLED_APPS` de `settings.py` :
`users`, `doctors`, `patients`, `appointments`, `consultations`, `prescriptions`, `medications`, `caretaker`, `pharmacy`, `messaging`, `notifications`, `diagnostic_ai`, `admin_panel`, `settings` (app).

## Configuration notable

- **Base de données** : PostgreSQL via `dj-database-url`
- **Auth** : JWT avec `djangorestframework-simplejwt`
- **CORS** : configuré pour accepter le frontend React
- **Media** : fichiers uploadés servis depuis `/media/`
- **WebSocket** : Django Channels avec Redis comme channel layer
