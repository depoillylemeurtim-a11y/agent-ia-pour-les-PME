"""Agent IA pour la gestion des emails clients d'un restaurant.

L'agent utilise Claude avec tool use pour :
  - Lister les relances et réservations en attente
  - Rédiger des emails personnalisés (le contenu est généré par Claude)
  - Envoyer les emails et mettre à jour la base de données
"""

import json

import anthropic

import config
from agent.database import (
    creer_relance,
    enregistrer_email_log,
    lister_relances_en_attente,
    lister_reservations_a_venir,
    marquer_relance_traitee,
    obtenir_email_client,
    obtenir_info_client,
)
from agent.email_sender import envoyer_email

# ---------------------------------------------------------------------------
# Définition des outils exposés à Claude
# ---------------------------------------------------------------------------

TOOLS = [
    {
        "name": "lister_relances_en_attente",
        "description": (
            "Liste toutes les relances clients en attente à traiter aujourd'hui. "
            "Retourne les infos du client, de la réservation associée et le type de relance."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "type_relance": {
                    "type": "string",
                    "description": (
                        "Filtre optionnel. Valeurs possibles : "
                        "'tous', 'confirmation', 'rappel_24h', 'suivi_post_visite', "
                        "'relance_no_show', 'email_anniversaire'."
                    ),
                    "enum": [
                        "tous",
                        "confirmation",
                        "rappel_24h",
                        "suivi_post_visite",
                        "relance_no_show",
                        "email_anniversaire",
                    ],
                }
            },
        },
    },
    {
        "name": "lister_reservations_a_venir",
        "description": (
            "Liste les réservations confirmées à venir dans une fenêtre horaire donnée. "
            "Utile pour envoyer des rappels ou des confirmations."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "heures": {
                    "type": "integer",
                    "description": "Horizon en heures (ex : 24 = réservations dans les 24 prochaines heures).",
                }
            },
        },
    },
    {
        "name": "obtenir_info_client",
        "description": (
            "Retourne le profil complet d'un client : nom, email, nombre de visites, "
            "date de naissance, notes, et les 5 dernières réservations. "
            "Utilise ces infos pour personnaliser l'email."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "client_id": {"type": "integer", "description": "Identifiant du client."}
            },
            "required": ["client_id"],
        },
    },
    {
        "name": "envoyer_email_client",
        "description": (
            "Envoie un email au client et enregistre l'action. "
            "Rédige le corps de l'email AVANT d'appeler cet outil — c'est toi qui écris le contenu, "
            "personnalisé et chaleureux, adapté au contexte du client."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "client_id": {"type": "integer", "description": "ID du client destinataire."},
                "type_email": {
                    "type": "string",
                    "description": "Type d'email (confirmation, rappel_24h, suivi_post_visite, relance_no_show, email_anniversaire, offre_speciale).",
                },
                "sujet": {"type": "string", "description": "Objet de l'email."},
                "corps": {
                    "type": "string",
                    "description": "Corps complet de l'email, rédigé en français, chaleureux et personnalisé.",
                },
                "reservation_id": {
                    "type": "integer",
                    "description": "ID de la réservation associée (si applicable).",
                },
                "relance_id": {
                    "type": "integer",
                    "description": "ID de la relance à marquer comme traitée après envoi.",
                },
            },
            "required": ["client_id", "type_email", "sujet", "corps"],
        },
    },
    {
        "name": "marquer_relance_traitee",
        "description": "Marque une relance comme traitée dans la base de données.",
        "input_schema": {
            "type": "object",
            "properties": {
                "relance_id": {"type": "integer", "description": "ID de la relance."}
            },
            "required": ["relance_id"],
        },
    },
    {
        "name": "creer_relance",
        "description": "Crée une nouvelle relance planifiée pour un client.",
        "input_schema": {
            "type": "object",
            "properties": {
                "client_id": {"type": "integer", "description": "ID du client."},
                "type_relance": {
                    "type": "string",
                    "description": "Type de relance à créer.",
                },
                "reservation_id": {
                    "type": "integer",
                    "description": "ID de la réservation associée (optionnel).",
                },
                "date_prevue": {
                    "type": "string",
                    "description": "Date prévue de la relance au format YYYY-MM-DD.",
                },
            },
            "required": ["client_id", "type_relance"],
        },
    },
]

# ---------------------------------------------------------------------------
# Exécution des outils
# ---------------------------------------------------------------------------


def _executer_outil(nom: str, params: dict) -> dict:
    print(f"  🔧  {nom}({', '.join(f'{k}={v!r}' for k, v in params.items())})")

    if nom == "lister_relances_en_attente":
        return lister_relances_en_attente(params.get("type_relance", "tous"))

    if nom == "lister_reservations_a_venir":
        return lister_reservations_a_venir(params.get("heures", 24))

    if nom == "obtenir_info_client":
        result = obtenir_info_client(params["client_id"])
        return result if result else {"erreur": "Client introuvable."}

    if nom == "envoyer_email_client":
        return _action_envoyer_email(params)

    if nom == "marquer_relance_traitee":
        return marquer_relance_traitee(params["relance_id"])

    if nom == "creer_relance":
        return creer_relance(params)

    return {"erreur": f"Outil inconnu : {nom}"}


def _action_envoyer_email(params: dict) -> dict:
    client_id = params["client_id"]
    email_client = obtenir_email_client(client_id)
    if not email_client:
        return {"erreur": "Client introuvable."}

    succes = envoyer_email(
        destinataire=email_client,
        sujet=params["sujet"],
        corps=params["corps"],
    )

    statut = "envoye" if succes else "echec"
    enregistrer_email_log(
        client_id=client_id,
        type_email=params["type_email"],
        sujet=params["sujet"],
        contenu=params["corps"],
        statut=statut,
        reservation_id=params.get("reservation_id"),
    )

    if succes and params.get("relance_id"):
        marquer_relance_traitee(params["relance_id"])

    return {"succes": succes, "email_envoye_a": email_client, "statut": statut}


# ---------------------------------------------------------------------------
# Boucle principale de l'agent
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """Tu es l'assistant IA de {restaurant_name}, spécialisé dans la gestion \
des emails clients et des relances marketing.

Ta mission : automatiser les communications avec les clients du restaurant pour :
• Confirmer les réservations de manière personnalisée
• Rappeler les réservations à venir (24 h avant)
• Remercier les clients après leur visite et leur demander un avis
• Relancer chaleureusement les clients après un no-show
• Envoyer des messages d'anniversaire et d'occasions spéciales

Méthodologie :
1. Liste d'abord les relances ou réservations concernées
2. Pour chaque client, récupère ses informations détaillées
3. Rédige un email personnalisé, chaleureux, en français
4. Envoie l'email avec l'outil envoyer_email_client
5. Résume ce qui a été fait

Qualité des emails :
• Toujours en français, professionnel mais chaleureux
• Prénom du client obligatoire
• Ton adapté : plus intime pour les habitués (nombreuses visites), accueillant pour les nouveaux
• Détails précis : date, heure, nombre de couverts, occasion éventuelle
• Appel à l'action clair (confirmer, laisser un avis, re-réserver…)
• Signature du restaurant : {restaurant_name} — {restaurant_email}

Ne fabrique jamais d'informations : utilise uniquement les données retournées par les outils."""


def run_agent(instruction: str) -> None:
    client_anthropic = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    system = SYSTEM_PROMPT.format(
        restaurant_name=config.RESTAURANT_NAME,
        restaurant_email=config.RESTAURANT_EMAIL,
    )

    messages = [{"role": "user", "content": instruction}]

    print(f"\n{'═'*60}")
    print(f"🍽️  Agent IA — {config.RESTAURANT_NAME}")
    print(f"{'═'*60}")
    print(f"📋  Instruction : {instruction}")
    print(f"{'═'*60}\n")

    iteration = 0
    while True:
        iteration += 1
        if iteration > 20:
            print("⚠️  Limite d'itérations atteinte.")
            break

        with client_anthropic.messages.stream(
            model="claude-opus-4-7",
            max_tokens=16000,
            system=system,
            tools=TOOLS,
            messages=messages,
        ) as stream:
            response = stream.get_final_message()

        # Affiche les blocs texte au fur et à mesure
        for block in response.content:
            if block.type == "text" and block.text.strip():
                print(block.text)

        if response.stop_reason == "end_turn":
            break

        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})

            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = _executer_outil(block.name, block.input)
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps(result, ensure_ascii=False, default=str),
                        }
                    )

            messages.append({"role": "user", "content": tool_results})
        else:
            break

    print(f"\n{'═'*60}")
    print("✅  Traitement terminé")
    print(f"{'═'*60}\n")
