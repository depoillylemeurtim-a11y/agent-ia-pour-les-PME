import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import config


def envoyer_email(destinataire: str, sujet: str, corps: str) -> bool:
    if config.DEMO_MODE:
        return _demo(destinataire, sujet, corps)
    return _smtp(destinataire, sujet, corps)


def _demo(destinataire: str, sujet: str, corps: str) -> bool:
    apercu = corps[:400] + ("..." if len(corps) > 400 else "")
    print(f"\n{'─'*55}")
    print("📧  [MODE DÉMO] Email simulé — non envoyé réellement")
    print(f"    À      : {destinataire}")
    print(f"    Sujet  : {sujet}")
    print(f"    Corps  :\n{apercu}")
    print(f"{'─'*55}")
    return True


def _smtp(destinataire: str, sujet: str, corps: str) -> bool:
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = sujet
        msg["From"] = config.RESTAURANT_EMAIL
        msg["To"] = destinataire

        texte_brut = (
            corps.replace("<br>", "\n")
            .replace("<br/>", "\n")
            .replace("<p>", "\n")
            .replace("</p>", "\n")
        )
        msg.attach(MIMEText(texte_brut, "plain", "utf-8"))
        if "<" in corps:
            msg.attach(MIMEText(corps, "html", "utf-8"))

        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(config.SMTP_USER, config.SMTP_PASSWORD)
            server.sendmail(config.RESTAURANT_EMAIL, destinataire, msg.as_string())

        return True
    except Exception as exc:
        print(f"❌  Erreur SMTP : {exc}")
        return False
