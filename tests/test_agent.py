import pytest
import pymupdf as fitz
from unittest.mock import MagicMock, patch
from imap_tools import MailMessageFlags
from imap_tools.errors import MailboxLoginError
from agentic_recruiting.prompts import FilterResult, RagEvaluation
from agentic_recruiting.graph import build_graph, get_models, route_email
from agentic_recruiting.main import extract_pdf_text, process_unread_emails

# --- FIXTURES (Testdaten) ---

@pytest.fixture
def sample_pdf_attachment():
    """Erstellt ein echtes In-Memory-PDF mit Lebenslauf-Text für Tests."""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Max Mustermann - Senior AI Engineer\nSkills: LangGraph, Qdrant, Hybrid Search, Ragas, Faithfulness.")
    pdf_bytes = doc.tobytes()

    att = MagicMock()
    att.filename = "Lebenslauf_Mustermann.pdf"
    att.payload = pdf_bytes
    return att

@pytest.fixture
def non_pdf_attachment():
    att = MagicMock()
    att.filename = "foto.jpg"
    att.payload = b"fake-image-bytes"
    return att

# --- UNIT TESTS ---

@patch("agentic_recruiting.graph.ChatOpenAI")
def test_get_models_uses_openrouter_without_openai_key(mock_chat, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("OPENROUTER_FAST_MODEL", "test/filter")
    monkeypatch.setenv("OPENROUTER_MODEL", "test/evaluation")

    get_models()

    assert [call.kwargs["model"] for call in mock_chat.call_args_list] == ["test/filter", "test/evaluation"]
    for call in mock_chat.call_args_list:
        assert call.kwargs["api_key"] == "test-key"
        assert call.kwargs["base_url"] == "https://openrouter.ai/api/v1"

def test_get_models_requires_openrouter_key(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(ValueError, match="OPENROUTER_API_KEY"):
        get_models()

def test_extract_pdf_text(sample_pdf_attachment, non_pdf_attachment):
    """Prüft, ob PDF-Text sauber extrahiert wird und Nicht-PDFs ignoriert werden."""
    extracted = extract_pdf_text([sample_pdf_attachment, non_pdf_attachment])
    assert "Max Mustermann" in extracted
    assert "LangGraph" in extracted
    assert "Ragas" in extracted

def test_route_email():
    """Prüft das bedingte Routing im LangGraph."""
    assert route_email({"is_application": True}) == "evaluate"
    assert route_email({"is_application": False}) == "__end__"

@patch("agentic_recruiting.main.watch_new_emails")
@patch("agentic_recruiting.main.build_graph")
def test_run_explains_imap_login_failure(mock_build_graph, mock_process, caplog):
    from agentic_recruiting.main import run

    mock_process.side_effect = MailboxLoginError(("NO", [b"authentication failed"]), "OK")
    run()

    assert "IMAP-Anmeldung fehlgeschlagen" in caplog.text
    assert "EMAIL_USER und EMAIL_PASS" in caplog.text
    assert "App-Passwort" in caplog.text

@patch("agentic_recruiting.main.MailBox")
def test_idle_processes_only_new_messages(mock_mailbox, sample_pdf_attachment, monkeypatch, caplog):
    from agentic_recruiting.main import watch_new_emails

    caplog.set_level("INFO", logger="agentic_recruiting.main")
    monkeypatch.setenv("IMAP_SERVER", "imap.test.de")
    monkeypatch.setenv("EMAIL_USER", "bewerbung@test.de")
    monkeypatch.setenv("EMAIL_PASS", "secret")
    watcher, mailbox = MagicMock(), MagicMock()
    mock_mailbox.side_effect = [watcher, mailbox]
    watcher.login.return_value.__enter__.return_value = watcher
    mailbox.login.return_value.__enter__.return_value = mailbox
    mailbox.folder.status.side_effect = [{"UIDNEXT": 100}, {"UIDNEXT": 100}, {"UIDNEXT": 101}]
    mailbox.uids.side_effect = [["99"], ["99", "100"]]
    idle = watcher.idle.__enter__.return_value
    idle.poll.side_effect = [[b"* 100 EXISTS"], KeyboardInterrupt]
    message = MagicMock(uid="100", subject="Bewerbung", text="Bewerbung", html="")
    message.from_ = "candidate@test.de"
    message.attachments = [sample_pdf_attachment]
    mailbox.fetch.return_value = [message]
    app = MagicMock()

    with pytest.raises(KeyboardInterrupt):
        watch_new_emails(app)

    mailbox.fetch.assert_called_once_with(uid_list=["100"], mark_seen=False)
    assert mailbox.folder.set.call_count == 2
    app.invoke.assert_called_once()
    mailbox.flag.assert_called_once_with("100", MailMessageFlags.SEEN, True)
    assert "IMAP-IDLE aktiv" in caplog.text
    assert "IMAP-Änderung erkannt" in caplog.text
    assert "Neue E-Mail empfangen" in caplog.text
    assert "ab UID 100, nächste Server-UID 100, 0 neue Nachricht(en) gefunden" in caplog.text
    assert "ab UID 100, nächste Server-UID 101, 1 neue Nachricht(en) gefunden" in caplog.text

@patch("agentic_recruiting.main.MailBox")
def test_idle_refreshes_mailbox_before_searching_for_new_messages(mock_mailbox, monkeypatch):
    from agentic_recruiting.main import watch_new_emails

    monkeypatch.setenv("IMAP_SERVER", "imap.test.de")
    monkeypatch.setenv("EMAIL_USER", "bewerbung@test.de")
    monkeypatch.setenv("EMAIL_PASS", "secret")
    monkeypatch.setenv("IMAP_FOLDER", "INBOX")
    watcher, mailbox = MagicMock(), MagicMock()
    mock_mailbox.side_effect = [watcher, mailbox]
    watcher.login.return_value.__enter__.return_value = watcher
    mailbox.login.return_value.__enter__.return_value = mailbox
    mailbox.folder.status.side_effect = [{"UIDNEXT": 100}, {"UIDNEXT": 100}, {"UIDNEXT": 101}]
    mailbox.uids.side_effect = lambda *args: ["100"] if mailbox.folder.set.call_count >= 2 else []
    watcher.idle.__enter__.return_value.poll.side_effect = [[b"* 1 EXISTS"], KeyboardInterrupt]
    message = MagicMock(uid="100", subject="Bewerbung", text="Bewerbung", html="", attachments=[])
    message.from_ = "candidate@test.de"
    mailbox.fetch.return_value = [message]
    app = MagicMock()

    with pytest.raises(KeyboardInterrupt):
        watch_new_emails(app)

    mailbox.folder.set.assert_called_with("INBOX")
    mailbox.fetch.assert_called_once_with(uid_list=["100"], mark_seen=False)
    app.invoke.assert_called_once()

@patch("agentic_recruiting.main.MailBox")
def test_idle_is_not_reported_active_before_server_accepts(mock_mailbox, monkeypatch, caplog):
    from agentic_recruiting.main import watch_new_emails

    monkeypatch.setenv("IMAP_SERVER", "imap.test.de")
    monkeypatch.setenv("EMAIL_USER", "bewerbung@test.de")
    monkeypatch.setenv("EMAIL_PASS", "secret")
    watcher, mailbox = MagicMock(), MagicMock()
    mock_mailbox.side_effect = [watcher, mailbox]
    watcher.login.return_value.__enter__.return_value = watcher
    mailbox.login.return_value.__enter__.return_value = mailbox
    mailbox.folder.status.return_value = {"UIDNEXT": 100}
    watcher.idle.__enter__.side_effect = RuntimeError("IDLE abgelehnt")
    caplog.set_level("INFO", logger="agentic_recruiting.main")

    with pytest.raises(RuntimeError, match="IDLE abgelehnt"):
        watch_new_emails(MagicMock())

    assert "IMAP-IDLE aktiv" not in caplog.text

@patch("agentic_recruiting.main.MailBox")
def test_idle_stops_without_marking_failed_message_seen(mock_mailbox, monkeypatch):
    from agentic_recruiting.main import watch_new_emails

    monkeypatch.setenv("IMAP_SERVER", "imap.test.de")
    monkeypatch.setenv("EMAIL_USER", "bewerbung@test.de")
    monkeypatch.setenv("EMAIL_PASS", "secret")
    watcher, mailbox = MagicMock(), MagicMock()
    mock_mailbox.side_effect = [watcher, mailbox]
    watcher.login.return_value.__enter__.return_value = watcher
    mailbox.login.return_value.__enter__.return_value = mailbox
    mailbox.folder.status.return_value = {"UIDNEXT": 100}
    mailbox.uids.return_value = ["100"]
    mailbox.fetch.return_value = [MagicMock(uid="100", attachments=[])]
    app = MagicMock()
    app.invoke.side_effect = RuntimeError("Verarbeitung fehlgeschlagen")

    with pytest.raises(RuntimeError, match="Verarbeitung fehlgeschlagen"):
        watch_new_emails(app)

    mailbox.flag.assert_not_called()

@patch("agentic_recruiting.main.MailBox")
def test_process_unread_email_marks_seen_after_processing(mock_mailbox, monkeypatch, sample_pdf_attachment):
    monkeypatch.setenv("IMAP_SERVER", "imap.test.de")
    monkeypatch.setenv("EMAIL_USER", "bewerbung@test.de")
    monkeypatch.setenv("EMAIL_PASS", "secret")
    monkeypatch.setenv("IMAP_FOLDER", "INBOX")
    mailbox = mock_mailbox.return_value.login.return_value.__enter__.return_value
    message = MagicMock(uid="123", subject="Bewerbung", text="Meine Bewerbung", html="")
    message.from_ = "candidate@test.de"
    message.attachments = [sample_pdf_attachment]
    mailbox.fetch.return_value = [message]
    app = MagicMock()
    app.invoke.side_effect = lambda state: mailbox.flag.assert_not_called()

    process_unread_emails(app)

    mock_mailbox.assert_called_once_with("imap.test.de")
    mock_mailbox.return_value.login.assert_called_once_with("bewerbung@test.de", "secret", initial_folder="INBOX")
    assert mailbox.fetch.call_args.kwargs["mark_seen"] is False
    assert app.invoke.call_args.args[0]["sender"] == "candidate@test.de"
    assert "LangGraph" in app.invoke.call_args.args[0]["pdf_text"]
    mailbox.flag.assert_called_once_with("123", MailMessageFlags.SEEN, True)

@patch("agentic_recruiting.main.MailBox")
def test_process_unread_email_keeps_failed_message_unread(mock_mailbox):
    mailbox = mock_mailbox.return_value.login.return_value.__enter__.return_value
    message = MagicMock(uid="123", subject="Bewerbung", text="Bewerbung", html="", attachments=[])
    message.from_ = "candidate@test.de"
    mailbox.fetch.return_value = [message]
    app = MagicMock()
    app.invoke.side_effect = RuntimeError("SMTP nicht erreichbar")

    with pytest.raises(RuntimeError, match="SMTP nicht erreichbar"):
        process_unread_emails(app)

    assert mailbox.fetch.call_args.kwargs["mark_seen"] is False
    mailbox.flag.assert_not_called()

@patch("agentic_recruiting.graph.get_models")
@patch("agentic_recruiting.graph.smtplib.SMTP_SSL")
def test_full_graph_valid_application(mock_smtp, mock_get_models, monkeypatch):
    """Testet den kompletten Durchlauf für eine echte RAG-Bewerbung (ohne echte API-Calls)."""
    monkeypatch.setenv("EMAIL_USER", "info@keil-ktm.com")
    monkeypatch.setenv("EMAIL_PASS", "secret")
    monkeypatch.setenv("SMTP_SERVER", "smtp.test.de")
    monkeypatch.setenv("HR_RECIPIENT", "hr@keil-ktm.com")

    # Mock LLM Antworten
    mock_fast = MagicMock()
    mock_smart = MagicMock()
    mock_get_models.return_value = (mock_fast, mock_smart)

    mock_fast.with_structured_output.return_value.invoke.return_value = FilterResult(
        is_application=True,
        reason="Bewerbung als AI Engineer erkannt."
    )

    mock_eval = RagEvaluation(
        candidate_name="Max Mustermann",
        rag_build_score=9,
        rag_eval_score=8,
        total_match_percent=88,
        summary="Starke Erfahrung mit LangGraph, Qdrant und Ragas.",
        recommendation="Einladen"
    )
    mock_smart.with_structured_output.return_value.invoke.return_value = mock_eval

    # Graph ausführen
    app = build_graph()
    result = app.invoke({
        "sender": "max@beispiel.de",
        "subject": "Bewerbung AI Engineer",
        "email_text": "Hiermit bewerbe ich mich...",
        "pdf_text": "LangGraph, Qdrant, Ragas",
        "is_application": False,
        "evaluation": None
    })

    assert result["is_application"] is True
    assert result["evaluation"].candidate_name == "Max Mustermann"
    assert result["evaluation"].total_match_percent == 88
    # Prüfen, ob SMTP-Versand ausgelöst wurde
    mock_smtp.return_value.__enter__.return_value.send_message.assert_called_once()
    mock_smtp.assert_called_once_with("smtp.test.de", 465)
    smtp = mock_smtp.return_value.__enter__.return_value
    smtp.login.assert_called_once_with("info@keil-ktm.com", "secret")
    sent_message = smtp.send_message.call_args.args[0]
    assert sent_message["From"] == "info@keil-ktm.com"
    assert sent_message["To"] == "hr@keil-ktm.com"
    assert "Max Mustermann" in sent_message.get_content()

@patch("agentic_recruiting.main.MailBox")
@patch("agentic_recruiting.graph.get_models")
@patch("agentic_recruiting.graph.smtplib.SMTP_SSL")
def test_email_to_hr_end_to_end(mock_smtp, mock_get_models, mock_mailbox, monkeypatch, sample_pdf_attachment):
    monkeypatch.setenv("IMAP_SERVER", "imap.test.de")
    monkeypatch.setenv("SMTP_SERVER", "smtp.test.de")
    monkeypatch.setenv("EMAIL_USER", "bewerbung@test.de")
    monkeypatch.setenv("EMAIL_PASS", "secret")
    monkeypatch.setenv("HR_RECIPIENT", "hr@test.de")

    mailbox = mock_mailbox.return_value.login.return_value.__enter__.return_value
    message = MagicMock(uid="123", subject="Bewerbung", text="Meine Bewerbung", html="")
    message.from_ = "candidate@test.de"
    message.attachments = [sample_pdf_attachment]
    mailbox.fetch.return_value = [message]

    mock_fast, mock_smart = MagicMock(), MagicMock()
    mock_get_models.return_value = (mock_fast, mock_smart)
    mock_fast.with_structured_output.return_value.invoke.return_value = FilterResult(
        is_application=True, reason="Bewerbung"
    )
    mock_smart.with_structured_output.return_value.invoke.return_value = RagEvaluation(
        candidate_name="Max Mustermann", rag_build_score=9, rag_eval_score=8,
        total_match_percent=88, summary="Erfahrung mit RAG", recommendation="Einladen"
    )

    process_unread_emails(build_graph())

    smtp = mock_smtp.return_value.__enter__.return_value
    sent_message = smtp.send_message.call_args.args[0]
    assert sent_message["To"] == "hr@test.de"
    assert "candidate@test.de" in sent_message.get_content()
    mailbox.flag.assert_called_once_with("123", MailMessageFlags.SEEN, True)

@patch("agentic_recruiting.graph.get_models")
@patch("agentic_recruiting.graph.smtplib.SMTP_SSL")
def test_full_graph_ignores_non_application(mock_smtp, mock_get_models):
    """Testet, ob Rechnungen/Spam sofort abgebrochen werden und keine HR-Mail rausgeht."""
    mock_fast = MagicMock()
    mock_smart = MagicMock()
    mock_get_models.return_value = (mock_fast, mock_smart)

    mock_fast.with_structured_output.return_value.invoke.return_value = FilterResult(
        is_application=False,
        reason="Es handelt sich um eine Rechnung."
    )

    app = build_graph()
    result = app.invoke({
        "sender": "buchhaltung@lieferant.de",
        "subject": "Rechnung Nr. 2026-99",
        "email_text": "Anbei unsere Rechnung...",
        "pdf_text": "",
        "is_application": False,
        "evaluation": None
    })

    assert result["is_application"] is False
    assert result["evaluation"] is None
    mock_smart.with_structured_output.assert_not_called()
    mock_smtp.assert_not_called()
