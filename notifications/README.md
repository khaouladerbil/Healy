# notifications

Module Django gérant le système de notifications de la plateforme Healy.

## Rôle

Ce module envoie des notifications aux utilisateurs lors d'événements importants :
- Confirmation ou refus d'un rendez-vous
- Rappel de rendez-vous à venir
- Nouveau message reçu
- Mise à jour de statut d'une prescription ou d'une commande pharmacie
- Alertes de santé et rappels de médicaments

## Fichiers

| Fichier | Description |
|---------|-------------|
| `models.py` | Modèles : `Notification`, `NotificationPreferences` |
| `signals.py` | Signaux Django pour déclencher les notifications automatiquement |
| `utils.py` | Fonctions utilitaires pour créer et envoyer des notifications |
| `views.py` | Endpoints REST |
| `serializers.py` | Sérialisation |
| `urls.py` | Routes : `/api/notifications/` |

## Types de notifications

| Type | Déclencheur |
|------|-------------|
| `appointment_confirmed` | Médecin confirme un RDV |
| `appointment_refused` | Médecin refuse un RDV |
| `appointment_reminder` | Rappel automatique avant RDV |
| `new_message` | Nouveau message dans la messagerie |
| `prescription_ready` | Ordonnance disponible |

## Endpoints principaux

- `GET /api/notifications/` — liste des notifications non lues
- `POST /api/notifications/{id}/read/` — marquer comme lu
- `POST /api/notifications/read-all/` — tout marquer comme lu
- `GET /api/notifications/preferences/` — préférences de notifications
- `PUT /api/notifications/preferences/` — modifier les préférences
