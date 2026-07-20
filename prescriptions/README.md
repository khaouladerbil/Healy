# prescriptions

Module Django gérant les ordonnances médicales sur la plateforme Healy.

## Rôle

Ce module permet aux médecins de créer des ordonnances numériques et aux patients de les consulter et les utiliser auprès des pharmacies partenaires :
- Création d'ordonnances par les médecins
- Association à une consultation
- Liste des médicaments prescrits avec posologie
- Transmission à la pharmacie
- Génération et téléchargement au format PDF

## Fichiers

| Fichier | Description |
|---------|-------------|
| `models.py` | Modèles : `Prescription`, `PrescriptionItem` (médicament + posologie) |
| `views.py` | Endpoints REST |
| `serializers.py` | Sérialisation des ordonnances |
| `urls.py` | Routes : `/api/prescriptions/` |

## Endpoints principaux

- `POST /api/prescriptions/` — créer une ordonnance (médecin)
- `GET /api/prescriptions/` — liste des ordonnances (médecin : ses ordonnances ; patient : les siennes)
- `GET /api/prescriptions/{id}/` — détail d'une ordonnance
- `GET /api/prescriptions/{id}/pdf/` — télécharger l'ordonnance en PDF
- `POST /api/prescriptions/{id}/send-to-pharmacy/` — envoyer à une pharmacie
