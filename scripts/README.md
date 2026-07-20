# scripts

Dossier contenant les scripts utilitaires pour initialiser et remplir la base de données avec des données de démonstration.

## Rôle

Ces scripts sont utilisés en environnement de développement pour :
- Créer des comptes de démonstration (médecins, patients, pharmaciens, aidants)
- Remplir les données initiales (stock pharmacie, planning aidants, offres de service)
- Réinitialiser les données de test

## Scripts disponibles

| Script | Description |
|--------|-------------|
| `create_demo_accounts.py` | Crée des comptes démo pour tous les rôles |
| `reset_demo_accounts.py` | Réinitialise les comptes démo |
| `fill_caretaker_data.py` | Remplit les données des aidants |
| `fill_caretaker_offers.py` | Crée des offres de service pour les aidants |
| `fill_daily_planning.py` | Génère un planning quotidien de démonstration |
| `fill_pharmacy_stock.py` | Initialise le stock des pharmacies |
| `add_khelifi_patients.py` | Ajoute des patients de démonstration |

## Utilisation

```bash
# Depuis la racine du projet (venv activé)
python scripts/create_demo_accounts.py
python scripts/fill_pharmacy_stock.py
```

> Ces scripts sont réservés au développement. Ne pas exécuter en production.
