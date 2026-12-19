import os
import logging
import pymupdf as fitz
from imap_tools import MailBox, AND, MailMessageFlags
from imap_tools.errors import MailboxLoginError
from dotenv import load_dotenv
from agentic_recruiting.graph import build_graph

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

def extract_pdf_text(attachments) -> str:
    text = ""
    for att in attachments:
        if att.filename and att.filename.lower().endswith(".pdf"):
            try:
                doc = fitz.open(stream=att.payload, filetype="pdf")
                for page in doc:
                    text += page.get_text() + "\n"
            except Exception as e:
                logger.error(f"Fehler beim Lesen von PDF {att.filename}: {e}")
    return text

def process_message(app, mailbox, msg):
    initial_state = {
        "sender": msg.from_,
        "subject": msg.subject or "(Kein Betreff)",
        "email_text": msg.text or msg.html or "",
        "pdf_text": extract_pdf_text(msg.attachments),
        "is_application": False,
        "evaluation": None,
    }
    app.invoke(initial_state)
    mailbox.flag(msg.uid, MailMessageFlags.SEEN, True)

def process_unread_emails(app):
    imap_server = os.getenv("IMAP_SERVER")
    email_user = os.getenv("EMAIL_USER")
    email_pass = os.getenv("EMAIL_PASS")
    folder = os.getenv("IMAP_FOLDER", "INBOX")

    with MailBox(imap_server).login(email_user, email_pass, initial_folder=folder) as mailbox:
        unread_msgs = list(mailbox.fetch(AND(seen=False), mark_seen=False))
        if not unread_msgs:
            logger.info(f"Keine neuen ungelesenen E-Mails in '{folder}'.")
            return

        logger.info(f"{len(unread_msgs)} neue E-Mail(s) in '{folder}' gefunden.")
        for msg in unread_msgs:
            process_message(app, mailbox, msg)

def watch_new_emails(app):
    imap_server = os.getenv("IMAP_SERVER")
    email_user = os.getenv("EMAIL_USER")
    email_pass = os.getenv("EMAIL_PASS")
    folder = os.getenv("IMAP_FOLDER", "INBOX")

    if not imap_server or not email_user or not email_pass:
        raise ValueError("IMAP_SERVER, EMAIL_USER und EMAIL_PASS müssen gesetzt sein.")

    with (
        MailBox(imap_server).login(email_user, email_pass, initial_folder=folder) as watcher,
        MailBox(imap_server).login(email_user, email_pass, initial_folder=folder) as mailbox,
    ):
        next_uid = mailbox.folder.status(folder, ("UIDNEXT",))["UIDNEXT"]
        while True:
            with watcher.idle as idle:
                logger.info("IMAP-IDLE aktiv für '%s'. Bereits vorhandene E-Mails werden übersprungen.", folder)
                mailbox.folder.set(folder)
                uids = mailbox.uids(AND(uid=f"{next_uid}:*"))
                new_uids = sorted(int(uid) for uid in uids if int(uid) >= next_uid)
                server_next_uid = mailbox.folder.status(folder, ("UIDNEXT",))["UIDNEXT"]
                logger.info(
                    "IMAP-Diagnose: ab UID %s, nächste Server-UID %s, %s neue Nachricht(en) gefunden.",
                    next_uid, server_next_uid, len(new_uids),
                )
                for uid in new_uids:
                    messages = mailbox.fetch(uid_list=[str(uid)], mark_seen=False)
                    for msg in messages:
                        logger.info("Neue E-Mail empfangen. Verarbeitung beginnt.")
                        process_message(app, mailbox, msg)
                    next_uid = uid + 1
                if idle.poll(timeout=29 * 60):
                    logger.info("IMAP-Änderung erkannt. Suche nach neuen E-Mails.")

def run():
    app = build_graph()
    logger.info("RAG-Recruiting-Agent gestartet. Warte auf neue E-Mails.")
    try:
        watch_new_emails(app)
    except MailboxLoginError:
        logger.error(
            "IMAP-Anmeldung fehlgeschlagen. Prüfen Sie EMAIL_USER und EMAIL_PASS "
            "in der .env sowie die IMAP-Freigabe Ihres E-Mail-Anbieters. "
            "Bei WEB.DE kann ein App-Passwort erforderlich sein."
        )
    except Exception as e:
        logger.error("Überwachung beendet: %s", e)

if __name__ == "__main__":
    run()
