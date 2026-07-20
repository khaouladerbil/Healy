# messaging

Module Django gérant la messagerie instantanée temps réel entre les utilisateurs de la plateforme Healy.

## Rôle

Ce module implémente un système de chat en temps réel via WebSocket :
- Échange de messages entre patients et médecins
- Support des fichiers joints (documents, images)
- Signalement de messages inappropriés
- Historique des conversations
- Statut de lecture des messages

## Technologies

- **Django Channels** : WebSocket pour les messages temps réel
- **Redis** : Channel layer pour la distribution des messages

## Fichiers

| Fichier | Description |
|---------|-------------|
| `models.py` | Modèles : `Message`, `Conversation`, `UserReport` |
| `views.py` | Endpoints REST pour l'historique des conversations |
| `serializers.py` | Sérialisation des messages et conversations |
| `urls.py` | Routes REST : `/api/messaging/` |

## Fonctionnalités

- Messages texte et fichiers joints
- Marquage des messages supprimés (`is_deleted`)
- Edition des messages avec horodatage (`edited_at`)
- Signalement d'utilisateurs (`UserReport`)

## Endpoints principaux

- `GET /api/messaging/conversations/` — liste des conversations
- `GET /api/messaging/conversations/{id}/messages/` — messages d'une conversation
- `POST /api/messaging/report/` — signaler un utilisateur
