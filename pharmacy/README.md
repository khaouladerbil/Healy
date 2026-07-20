# pharmacy

Module Django gérant les pharmacies et leur stock sur la plateforme Healy.

## Rôle

Ce module permet aux pharmaciens de gérer leur pharmacie en ligne :
- Profil de la pharmacie (coordonnées, documents légaux)
- Gestion du stock de médicaments
- Traitement des commandes issues des prescriptions
- Vérification des disponibilités en stock
- Suivi des commandes patients

## Fichiers

| Fichier | Description |
|---------|-------------|
| `models.py` | Modèles : `Pharmacy`, `PharmacyStock`, `PharmacyOrder`, `OrderItem` |
| `views.py` | Endpoints REST pour pharmaciens et patients |
| `serializers.py` | Sérialisation des données |
| `urls.py` | Routes : `/api/pharmacy/` |

## Endpoints principaux

- `GET /api/pharmacy/` — liste des pharmacies disponibles
- `GET /api/pharmacy/{id}/stock/` — stock disponible d'une pharmacie
- `POST /api/pharmacy/orders/` — passer une commande (patient)
- `GET /api/pharmacist/orders/` — commandes à traiter (pharmacien)
- `POST /api/pharmacist/orders/{id}/prepare/` — marquer une commande comme prête
- `PUT /api/pharmacist/stock/{id}/` — mettre à jour le stock
