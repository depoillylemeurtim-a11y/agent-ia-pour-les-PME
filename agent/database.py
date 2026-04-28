import sqlite3
from contextlib import contextmanager
from datetime import datetime, date, timedelta
from typing import Any, Dict, List, Optional

import config


@contextmanager
def get_db():
    conn = sqlite3.connect(config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_database():
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom TEXT NOT NULL,
                prenom TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                telephone TEXT,
                date_naissance TEXT,
                nombre_visites INTEGER DEFAULT 0,
                notes TEXT,
                cree_le TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS reservations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER REFERENCES clients(id),
                date_reservation TEXT NOT NULL,
                heure TEXT NOT NULL,
                nb_personnes INTEGER NOT NULL DEFAULT 2,
                statut TEXT DEFAULT 'confirmee',
                occasion TEXT,
                notes TEXT,
                cree_le TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS relances (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER REFERENCES clients(id),
                reservation_id INTEGER REFERENCES reservations(id),
                type_relance TEXT NOT NULL,
                statut TEXT DEFAULT 'en_attente',
                date_prevue TEXT,
                date_traitee TEXT,
                cree_le TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS email_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER REFERENCES clients(id),
                reservation_id INTEGER REFERENCES reservations(id),
                type_email TEXT NOT NULL,
                sujet TEXT NOT NULL,
                contenu TEXT NOT NULL,
                statut TEXT DEFAULT 'envoye',
                date_envoi TEXT DEFAULT (datetime('now'))
            );
        """)


def lister_relances_en_attente(type_relance: str = "tous") -> List[Dict]:
    with get_db() as conn:
        today = date.today().isoformat()
        base_query = """
            SELECT
                r.id, r.type_relance, r.date_prevue, r.client_id, r.reservation_id,
                c.nom, c.prenom, c.email, c.nombre_visites, c.date_naissance,
                res.date_reservation, res.heure, res.nb_personnes, res.occasion, res.statut as statut_reservation
            FROM relances r
            JOIN clients c ON r.client_id = c.id
            LEFT JOIN reservations res ON r.reservation_id = res.id
            WHERE r.statut = 'en_attente'
              AND (r.date_prevue IS NULL OR r.date_prevue <= ?)
        """
        if type_relance == "tous":
            rows = conn.execute(base_query + " ORDER BY r.date_prevue ASC", (today,)).fetchall()
        else:
            rows = conn.execute(
                base_query + " AND r.type_relance = ? ORDER BY r.date_prevue ASC",
                (today, type_relance),
            ).fetchall()
        return [dict(row) for row in rows]


def obtenir_info_client(client_id: int) -> Optional[Dict]:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
        if not row:
            return None
        client = dict(row)

        reservations = conn.execute(
            "SELECT * FROM reservations WHERE client_id = ? ORDER BY date_reservation DESC LIMIT 5",
            (client_id,),
        ).fetchall()
        client["reservations_recentes"] = [dict(r) for r in reservations]

        nb_emails = conn.execute(
            "SELECT COUNT(*) FROM email_logs WHERE client_id = ?", (client_id,)
        ).fetchone()[0]
        client["nb_emails_envoyes"] = nb_emails

        return client


def obtenir_email_client(client_id: int) -> Optional[str]:
    with get_db() as conn:
        row = conn.execute("SELECT email FROM clients WHERE id = ?", (client_id,)).fetchone()
        return row["email"] if row else None


def lister_reservations_a_venir(heures: int = 24) -> List[Dict]:
    with get_db() as conn:
        now = datetime.now()
        limit = now + timedelta(hours=heures)
        rows = conn.execute(
            """
            SELECT res.*, c.nom, c.prenom, c.email, c.telephone, c.nombre_visites
            FROM reservations res
            JOIN clients c ON res.client_id = c.id
            WHERE res.statut = 'confirmee'
              AND (res.date_reservation || ' ' || res.heure) BETWEEN ? AND ?
            ORDER BY res.date_reservation, res.heure
            """,
            (now.strftime("%Y-%m-%d %H:%M"), limit.strftime("%Y-%m-%d %H:%M")),
        ).fetchall()
        return [dict(row) for row in rows]


def marquer_relance_traitee(relance_id: int) -> Dict:
    with get_db() as conn:
        conn.execute(
            "UPDATE relances SET statut = 'traitee', date_traitee = datetime('now') WHERE id = ?",
            (relance_id,),
        )
        return {"succes": True, "relance_id": relance_id}


def creer_relance(params: Dict) -> Dict:
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO relances (client_id, reservation_id, type_relance, date_prevue) VALUES (?, ?, ?, ?)",
            (
                params["client_id"],
                params.get("reservation_id"),
                params["type_relance"],
                params.get("date_prevue"),
            ),
        )
        return {"succes": True, "relance_id": cursor.lastrowid}


def enregistrer_email_log(
    client_id: int,
    type_email: str,
    sujet: str,
    contenu: str,
    statut: str = "envoye",
    reservation_id: Optional[int] = None,
) -> int:
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO email_logs (client_id, reservation_id, type_email, sujet, contenu, statut) VALUES (?, ?, ?, ?, ?, ?)",
            (client_id, reservation_id, type_email, sujet, contenu, statut),
        )
        return cursor.lastrowid
