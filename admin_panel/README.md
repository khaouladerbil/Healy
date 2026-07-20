# admin_panel

Module Django gérant le tableau de bord administrateur de la plateforme Healy.

## Rôle

Ce module permet aux administrateurs de la plateforme de :
- Consulter et gérer tous les comptes utilisateurs (patients, médecins, pharmaciens, aidants)
- Valider ou rejeter les inscriptions de professionnels de santé
- Traiter les demandes de contact envoyées via la plateforme
- Suivre les statistiques globales de la plateforme

## Fichiers

| Fichier | Description |
|---------|-------------|
| `models.py` | Modèles : `AdminContactRequest` (demandes de contact), `AdminAction` (historique des actions admin) |
| `views.py` | Endpoints REST pour la gestion des utilisateurs et des demandes |
| `serializers.py` | Sérialisation des données pour l'API |
| `urls.py` | Routes : `/api/admin/` |
| `admin.py` | Configuration du panneau d'administration Django natif |

## Endpoints principaux

- `GET /api/admin/users/` — liste tous les utilisateurs
- `POST /api/admin/users/{id}/validate/` — valider un professionnel de santé
- `GET /api/admin/contact-requests/` — liste les demandes de contact
- `POST /api/admin/contact-requests/{id}/respond/` — répondre à une demande

## Permissions

Accès restreint aux utilisateurs avec le rôle `admin`.
