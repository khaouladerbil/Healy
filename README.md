# Healy — Backend Django

API REST complète pour la plateforme médicale Healy. Gestion des patients, médecins, rendez-vous, consultations, prescriptions, pharmacies, aidants, messagerie, diagnostic IA et notifications.

---

## Technologies

- **Python 3.13** + **Django 5** + **Django REST Framework**
- **PostgreSQL** (base de données principale)
- **JWT** (authentification via `djangorestframework-simplejwt`)
- **ChromaDB** (base vectorielle pour le diagnostic IA RAG)
- **Google Gemini** (LLM pour le diagnostic IA)
- **Django Channels** (WebSocket pour la messagerie temps réel)

---

## Structure du projet

```
med-yassirback/
├── backend/            # Configuration Django (settings, urls, wsgi, asgi)
├── users/              # Modèle utilisateur custom (patient, médecin, admin, pharmacien, aidant)
├── patients/           # Profil et données médicales des patients
├── doctors/            # Profil médecin, planning hebdomadaire, diplômes
├── appointments/       # Gestion des rendez-vous
├── consultations/      # Comptes-rendus de consultation
├── prescriptions/      # Ordonnances médicales
├── medications/        # Médicaments et schémas de prise
├── caretaker/          # Aidants médicaux (tâches, diplômes, planning)
├── pharmacy/           # Pharmacies et stock
├── messaging/          # Messagerie temps réel (WebSocket)
├── notifications/      # Système de notifications push
├── diagnostic_ai/      # Module IA de diagnostic (RAG + ChromaDB + Gemini)
├── admin_panel/        # Tableau de bord administrateur
├── settings/           # Préférences utilisateur
├── dataset/            # Scripts de construction du dataset médical IA
├── scripts/            # Scripts utilitaires de seed et de démo
├── manage.py
├── requirements.txt
└── .env.example
```

---

## Installation

### 1. Créer un environnement virtuel

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate
```

### 2. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 3. Configurer les variables d'environnement

Copier `.env.example` en `.env` et remplir les valeurs :

```bash
cp .env.example .env
```

### 4. Appliquer les migrations

```bash
python manage.py migrate
```

### 5. Créer un superutilisateur

```bash
python manage.py createsuperuser
```

### 6. Lancer le serveur

```bash
python manage.py runserver
```

API disponible sur : **http://127.0.0.1:8000/api/**  
Interface admin : **http://127.0.0.1:8000/admin/**

---

## Variables d'environnement (.env)

| Variable | Description |
|----------|-------------|
| `SECRET_KEY` | Clé secrète Django |
| `DEBUG` | `True` en dev, `False` en prod |
| `DATABASE_URL` | URL PostgreSQL |
| `GEMINI_API_KEY` | Clé API Google Gemini (IA) |
| `ALLOWED_HOSTS` | Domaines autorisés |
| `CORS_ALLOWED_ORIGINS` | Origines CORS autorisées |

---

## Modules principaux

| Module | Description |
|--------|-------------|
| `users` | Auth JWT, rôles, inscription |
| `doctors` | Profil médecin, planning, créneaux |
| `patients` | Dossier patient, antécédents |
| `appointments` | Réservation, confirmation, annulation |
| `diagnostic_ai` | Diagnostic IA (RAG + ChromaDB + Gemini) |
| `messaging` | Chat temps réel WebSocket |
| `notifications` | Notifications push |
| `pharmacy` | Stock pharmacie, commandes |
| `prescriptions` | Ordonnances, médicaments prescrits |
| `caretaker` | Aidants, tâches, planning quotidien |
