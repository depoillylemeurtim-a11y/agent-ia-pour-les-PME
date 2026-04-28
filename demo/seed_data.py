"""Peuple la base de données avec des données de démonstration réalistes."""

from datetime import date, datetime, timedelta

from agent.database import creer_relance, get_db, init_database


def seed():
    init_database()

    today = date.today()
    yesterday = today - timedelta(days=1)
    tomorrow = today + timedelta(days=1)
    two_days = today + timedelta(days=2)
    last_week = today - timedelta(days=7)

    with get_db() as conn:
        # -- Clients -----------------------------------------------------------
        clients = [
            # (nom, prenom, email, telephone, date_naissance, nombre_visites, notes)
            ("Dubois", "Marie",    "marie.dubois@email.com",    "06 11 22 33 44", f"{today.year - 35}-{today.month:02d}-{today.day:02d}", 1, "Allergie aux crustacés"),
            ("Martin", "Pierre",   "pierre.martin@email.com",   "06 55 66 77 88", "1978-03-15", 8, "Client fidèle, aime le vin naturel"),
            ("Bernard","Sophie",   "sophie.bernard@email.com",  "06 12 34 56 78", "1990-07-22", 2, "Végétarienne"),
            ("Petit",  "Jean",     "jean.petit@email.com",      "06 98 76 54 32", "1965-11-03", 15, "VIP — table habituelle côté fenêtre"),
            ("Robert", "Isabelle", "isabelle.robert@email.com", "06 44 55 66 77", f"{today.year}-{(today + timedelta(days=3)).month:02d}-{(today + timedelta(days=3)).day:02d}", 3, "Fête son anniversaire dans 3 jours"),
            ("Leroy",  "Thomas",   "thomas.leroy@email.com",    "06 23 45 67 89", "1988-09-10", 0, "Nouveau client — venu sur recommandation"),
        ]

        client_ids = []
        for nom, prenom, email, tel, dob, nb_visites, notes in clients:
            try:
                cursor = conn.execute(
                    """INSERT INTO clients (nom, prenom, email, telephone, date_naissance, nombre_visites, notes)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (nom, prenom, email, tel, dob, nb_visites, notes),
                )
                client_ids.append(cursor.lastrowid)
            except Exception:
                row = conn.execute("SELECT id FROM clients WHERE email = ?", (email,)).fetchone()
                client_ids.append(row["id"])

        marie_id, pierre_id, sophie_id, jean_id, isabelle_id, thomas_id = client_ids

        # -- Réservations -------------------------------------------------------
        reservations = [
            # Marie : réservation hier → no-show
            (marie_id,    yesterday.isoformat(), "20:00", 2, "no_show",   "anniversaire", "Table réservée pour l'anniversaire"),
            # Pierre : visite hier → suivi post-visite
            (pierre_id,   yesterday.isoformat(), "19:30", 4, "terminee",  None,           "Super soirée, très satisfait"),
            # Sophie : réservation demain → rappel 24h
            (sophie_id,   tomorrow.isoformat(),  "12:30", 2, "confirmee", None,           "Menu végétarien souhaité"),
            # Jean : réservation ce soir dans 2h → rappel 2h
            (jean_id,     today.isoformat(),     (datetime.now() + timedelta(hours=2)).strftime("%H:%M"), 3, "confirmee", None, "Table habituelle"),
            # Isabelle : réservation dans 2 jours + anniversaire
            (isabelle_id, two_days.isoformat(),  "20:00", 6, "confirmee", "anniversaire", "Grand repas d'anniversaire"),
            # Thomas : première réservation il y a 1 semaine, confirmation
            (thomas_id,   last_week.isoformat(), "19:00", 2, "terminee",  None,           "Premier passage"),
        ]

        res_ids = []
        for row in reservations:
            cursor = conn.execute(
                """INSERT INTO reservations (client_id, date_reservation, heure, nb_personnes, statut, occasion, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                row,
            )
            res_ids.append(cursor.lastrowid)

        (res_marie, res_pierre, res_sophie, res_jean, res_isabelle, res_thomas) = res_ids

    # -- Relances à traiter aujourd'hui ----------------------------------------
    today_str = today.isoformat()
    yesterday_str = yesterday.isoformat()

    relances = [
        # Marie : no-show hier → relance + email anniversaire
        {"client_id": marie_id,    "reservation_id": res_marie,    "type_relance": "relance_no_show",   "date_prevue": today_str},
        {"client_id": marie_id,    "reservation_id": None,          "type_relance": "email_anniversaire","date_prevue": today_str},
        # Pierre : visite hier → suivi post-visite
        {"client_id": pierre_id,   "reservation_id": res_pierre,   "type_relance": "suivi_post_visite", "date_prevue": today_str},
        # Sophie : réservation demain → rappel 24h
        {"client_id": sophie_id,   "reservation_id": res_sophie,   "type_relance": "rappel_24h",        "date_prevue": today_str},
        # Jean : réservation ce soir → rappel 2h
        {"client_id": jean_id,     "reservation_id": res_jean,     "type_relance": "rappel_24h",        "date_prevue": today_str},
        # Isabelle : anniversaire bientôt
        {"client_id": isabelle_id, "reservation_id": res_isabelle, "type_relance": "email_anniversaire","date_prevue": today_str},
        # Thomas : première visite terminée → demande d'avis
        {"client_id": thomas_id,   "reservation_id": res_thomas,   "type_relance": "suivi_post_visite", "date_prevue": today_str},
    ]

    for r in relances:
        creer_relance(r)

    print("✅  Données de démonstration insérées :")
    print(f"   • {len(clients)} clients")
    print(f"   • {len(reservations)} réservations")
    print(f"   • {len(relances)} relances en attente")
