import os
import time
import logging
import pymupdf as fitz
from imap_tools import MailBox, AND, MailMessageFlags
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
            pdf_content = extract_pdf_text(msg.attachments)
            initial_state = {
                "sender": msg.from_,
                "subject": msg.subject or "(Kein Betreff)",
                "email_text": msg.text or msg.html or "",
                "pdf_text": pdf_content,
                "is_application": False,
                "evaluation": None,
            }
            app.invoke(initial_state)
            mailbox.flag(msg.uid, MailMessageFlags.SEEN, True)

def run():
    app = build_graph()
    interval = int(os.getenv("CHECK_INTERVAL_SECONDS", "300"))
    logger.info(f"RAG-Recruiting-Agent gestartet. Prüfintervall: {interval} Sekunden.")

    while True:
        try:
            process_unread_emails(app)
        except Exception as e:
            logger.error(f"Fehler im Durchlauf: {e}")
        time.sleep(interval)

if __name__ == "__main__":
    run()
