# Agent IA pour restaurants — Automatisation des emails clients

Agent intelligent alimenté par **Claude Opus 4.7** (Anthropic) qui rédige et envoie automatiquement des emails personnalisés aux clients d'un restaurant : confirmations, rappels, suivis post-visite, relances no-show, anniversaires.

## Fonctionnalités

| Type d'email | Déclencheur |
|---|---|
| ✉️ Confirmation de réservation | Nouvelle réservation |
| 🔔 Rappel 24 h avant | Veille de la réservation |
| 🙏 Suivi post-visite | Lendemain d'une visite |
| 😔 Relance no-show | Client absent sans annulation |
| 🎂 Email d'anniversaire | Date de naissance |
| ⭐ Demande d'avis | Après chaque visite |

**La valeur clé :** Claude rédige chaque email de façon unique — il connaît l'historique du client, adapte le ton (habitué vs nouveau), mentionne les détails de la réservation.

## Installation

```bash
# 1. Cloner le projet
git clone <repo> && cd agent-ia-pour-les-PME

# 2. Installer les dépendances
pip install -r requirements.txt

# 3. Configurer l'environnement
cp .env.example .env
# → Renseigner ANTHROPIC_API_KEY dans .env
```

## Démarrage rapide — démo en 30 secondes

```bash
python main.py demo
```

Cette commande :
1. Insère 6 clients fictifs avec réservations et relances variées
2. Lance l'agent qui traite toutes les relances du jour
3. Affiche les emails générés par Claude (mode simulation, aucun vrai email envoyé)

## Utilisation

```bash
# Traiter toutes les relances en attente
python main.py relances

# Envoyer les confirmations de réservation
python main.py confirmations

# Envoyer les rappels 24 h avant
python main.py rappels

# Traiter les no-shows
python main.py no-show

# Suivis post-visite
python main.py post-visite

# Emails d'anniversaire
python main.py anniversaires

# Instruction libre en langage naturel
python main.py "Envoie un email de remerciement spécial au client Jean Petit pour sa 15e visite"
```

## Envoi réel d'emails

Par défaut, `DEMO_MODE=true` — les emails sont simulés dans la console. Pour envoyer de vrais emails :

```bash
# Dans .env :
DEMO_MODE=false
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=votre@gmail.com
SMTP_PASSWORD=mot_de_passe_application   # Google App Password
```

## Architecture

```
main.py                    ← CLI (commandes prédéfinies + instruction libre)
config.py                  ← Chargement des variables d'environnement
agent/
  restaurant_agent.py      ← Boucle agent Claude + tool use
  database.py              ← SQLite (clients, réservations, relances, logs)
  email_sender.py          ← Envoi SMTP ou simulation
demo/
  seed_data.py             ← Données de démonstration
```

## Automatisation (cron)

```cron
# Rappels chaque matin à 10h
0 10 * * * cd /chemin/du/projet && python main.py rappels >> logs/rappels.log 2>&1

# Suivis post-visite chaque matin à 9h
0 9 * * * cd /chemin/du/projet && python main.py post-visite >> logs/post-visite.log 2>&1
```

## Ajouter vos propres clients

La base de données SQLite (`restaurant.db`) se crée automatiquement. Vous pouvez y insérer vos clients directement ou adapter `demo/seed_data.py` pour importer depuis votre logiciel de réservation.
