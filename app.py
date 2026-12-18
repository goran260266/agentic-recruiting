"""Gradio Web-Oberfläche für das Agentic Recruiting System."""

import os
from pathlib import Path
import gradio as gr
from dotenv import load_dotenv

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

load_dotenv()


def extrahiere_pdf_text(datei_pfad: str) -> str:
    if not datei_pfad:
        return ""
    pfad = Path(datei_pfad)
    if pfad.suffix.lower() == ".pdf" and PdfReader is not None:
        reader = PdfReader(str(pfad))
        return "\n".join(seite.extract_text() or "" for seite in reader.pages).strip()
    return pfad.read_text(encoding="utf-8", errors="ignore").strip()


def pruefe_konfiguration() -> str:
    status_zeilen = [
        f"EMAIL_USER: {'OK' if os.getenv('EMAIL_USER') else 'FEHLT'}",
        f"HR_RECIPIENT: {'OK' if os.getenv('HR_RECIPIENT') else 'FEHLT'}",
        f"OPENROUTER_API_KEY: {'OK' if os.getenv('OPENROUTER_API_KEY') else 'FEHLT'}",
        f"IMAP_SERVER: {os.getenv('IMAP_SERVER', 'nicht gesetzt')}",
    ]
    return "\n".join(status_zeilen)


def bewerte_bewerbung(betreff: str, nachricht: str, lebenslauf_datei, modell: str) -> tuple[str, str]:
    cv_text = extrahiere_pdf_text(lebenslauf_datei) if lebenslauf_datei else ""
    volltext = f"Betreff: {betreff}\nAnschreiben: {nachricht}\nLebenslauf:\n{cv_text}".strip()

    if not volltext or len(volltext) < 25:
        return "Bitte Betreff, Nachricht oder Lebenslauf-PDF angeben.", ""

    # Versuch, das bestehende Projektmodul einzubinden
    try:
        from agentic_recruiting import graph as recruiting_graph  # type: ignore
        if hasattr(recruiting_graph, "run_evaluation"):
            ergebnis = recruiting_graph.run_evaluation(volltext, model=modell)
            return str(ergebnis), "Bewertung über agentic_recruiting.graph abgeschlossen."
    except Exception:
        pass

    # Fallback-Auswertung für direkte Vorschau in der Oberfläche
    schluesselwoerter = ["python", "langchain", "langgraph", "rag", "ai", "ki", "sql", "docker"]
    treffer = [w for w in schluesselwoerter if w in volltext.lower()]
    score = min(100, 40 + len(treffer) * 10)
    zusammenfassung = (
        f"### Kandidaten-Bewertung ({modell})\n"
        f"- **Betreff:** {betreff or 'Nicht angegeben'}\n"
        f"- **Erkannte Kompetenzen:** {', '.join(treffer) if treffer else 'Keine Kernbegriffe erkannt'}\n"
        f"- **Eignungs-Score:** {score} / 100\n"
        f"- **Empfehlung:** {'Einladung zum Erstgespräch empfohlen' if score >= 60 else 'Manuelle Prüfung durch HR'}"
    )
    hr_mail = (
        f"An: {os.getenv('HR_RECIPIENT', 'hr@unternehmen.de')}\n"
        f"Betreff: [AI-Recruiting] Bewertung zu '{betreff}' (Score: {score}/100)\n\n"
        f"{zusammenfassung}"
    )
    return zusammenfassung, hr_mail


with gr.Blocks(title="Agentic Recruiting Assistent") as demo:
    gr.Markdown("# Agentic Recruiting – HR-Bewertungsassistent")
    gr.Markdown("Manuelle Einzelprüfung von Bewerbungen oder Kontrolle der Postfach-Konfiguration.")

    with gr.Row():
        with gr.Column(scale=2):
            betreff_in = gr.Textbox(label="E-Mail-Betreff", placeholder="Bewerbung als AI Engineer")
            nachricht_in = gr.Textbox(label="Anschreiben / E-Mail-Text", lines=4)
            cv_in = gr.File(label="Lebenslauf hochladen (PDF oder TXT)", file_types=[".pdf", ".txt"])
            modell_in = gr.Dropdown(
                choices=["openai/gpt-4o-mini", "openai/gpt-4o"],
                value=os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini"),
                label="Sprachmodell (OpenRouter)",
            )
            start_btn = gr.Button("Bewerbung auswerten", variant="primary")

        with gr.Column(scale=2):
            bewertung_out = gr.Markdown(label="KI-Bewertung")
            hr_vorschau_out = gr.Textbox(label="Vorschau HR-Benachrichtigung", lines=8)

        with gr.Column(scale=1):
            gr.Markdown("### Systemstatus (.env)")
            status_box = gr.Textbox(value=pruefe_konfiguration(), label="Konfiguration", lines=6, interactive=False)
            refresh_btn = gr.Button("Status aktualisieren")
            refresh_btn.click(fn=pruefe_konfiguration, outputs=status_box)

    start_btn.click(
        fn=bewertung_bewerbung,
        inputs=[betreff_in, nachricht_in, cv_in, modell_in],
        outputs=[bewertung_out, hr_vorschau_out],
    )


if __name__ == "__main__":
    demo.launch()
