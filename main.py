#!/usr/bin/env python3
"""
Agent IA Restaurant — Point d'entrée CLI

Commandes disponibles :
  python main.py demo              Insère des données de démo et traite toutes les relances
  python main.py relances          Traite toutes les relances en attente
  python main.py confirmations     Envoie les confirmations de réservation
  python main.py rappels           Envoie les rappels (réservations dans les 24 prochaines heures)
  python main.py anniversaires     Envoie les emails d'anniversaire planifiés
  python main.py "votre question"  Instruction libre en langage naturel
"""

import sys

import config
from agent.database import init_database
from agent.restaurant_agent import run_agent

INSTRUCTIONS = {
    "relances": (
        "Traite toutes les relances clients en attente aujourd'hui. "
        "Pour chaque relance, récupère les informations du client, rédige un email personnalisé "
        "et envoie-le. Résume ce que tu as fait à la fin."
    ),
    "confirmations": (
        "Liste les réservations à venir dans les prochaines 48 heures et envoie une confirmation "
        "personnalisée à chaque client qui n'en a pas encore reçu une. "
        "Crée une relance 'confirmation' pour chaque réservation traitée."
    ),
    "rappels": (
        "Liste les réservations confirmées dans les prochaines 24 heures et envoie un rappel "
        "chaleureux à chaque client. Inclus la date, l'heure et le nombre de couverts. "
        "Marque chaque relance 'rappel_24h' comme traitée."
    ),
    "anniversaires": (
        "Traite toutes les relances de type 'email_anniversaire' en attente. "
        "Pour chaque client, rédige un message d'anniversaire sincère et festif, "
        "et s'il a une réservation prochaine, mentionne-la."
    ),
    "no-show": (
        "Traite toutes les relances de type 'relance_no_show' en attente. "
        "Envoie un message bienveillant aux clients absents, propose-leur de re-réserver "
        "et éventuellement une petite attention pour les fidéliser."
    ),
    "post-visite": (
        "Traite toutes les relances 'suivi_post_visite' en attente. "
        "Remercie chaleureusement chaque client pour sa visite et invite-le à laisser un avis. "
        "Pour les clients fidèles, souligne l'appréciation de leur fidélité."
    ),
}


def main() -> None:
    if not config.ANTHROPIC_API_KEY:
        print("❌  Variable d'environnement ANTHROPIC_API_KEY manquante.")
        print("   Copiez .env.example en .env et renseignez votre clé.")
        sys.exit(1)

    init_database()

    args = sys.argv[1:]

    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return

    commande = args[0].lower()

    if commande == "demo":
        print("🌱  Insertion des données de démonstration…")
        from demo.seed_data import seed
        seed()
        print()
        run_agent(INSTRUCTIONS["relances"])
        return

    if commande in INSTRUCTIONS:
        run_agent(INSTRUCTIONS[commande])
        return

    # Instruction libre passée en argument
    instruction = " ".join(args)
    run_agent(instruction)


if __name__ == "__main__":
    main()
