"""Evaluierung der Wissensbasis (Recall@K und Precision@K) für das Recruiting-System."""

from pathlib import Path
from typing import Iterable
import math


def lade_dokumente(ordner: str = "src/agentic_recruiting/documents") -> list[dict]:
    basis = Path(ordner)
    if not basis.exists():
        return [
            {"id": "JOB-AI-01", "text": "Anforderungsprofil AI Engineer: Python, LangChain, LangGraph, RAG, Vektordatenbanken."},
            {"id": "HR-POL-02", "text": "Bewertungsrichtlinie: Mindestens 3 Jahre Berufserfahrung, strukturierte Zusammenfassung an HR."},
            {"id": "MAIL-TPL-03", "text": "Vorlage HR-Benachrichtigung: Kandidatenname, Match-Score, Staerken und Risiken."},
        ]
    eintraege = []
    for pfad in sorted(basis.glob("*")):
        if pfad.is_file():
            inhalt = pfad.read_text(encoding="utf-8", errors="ignore").strip()
            if inhalt:
                eintraege.append({"id": pfad.name, "text": inhalt})
    return eintraege


def berechne_bm25_scores(abfrage: str, dokumente: list[dict]) -> list[tuple[str, float]]:
    suchwoerter = [w.lower().strip(".,:;!?()") for w in abfrage.split() if len(w) > 2]
    n_docs = max(len(dokumente), 1)
    ergebnisse = []
    for doc in dokumente:
        tokens = [w.lower().strip(".,:;!?()") for w in doc["text"].split()]
        score = 0.0
        for wort in suchwoerter:
            tf = tokens.count(wort)
            if tf > 0:
                df = sum(1 for d in dokumente if wort in d["text"].lower())
                idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
                score += idf * ((tf * 2.2) / (tf + 1.2))
        ergebnisse.append((doc["id"], round(score, 4)))
    ergebnisse.sort(key=lambda eintrag: eintrag[1], reverse=True)
    return ergebnisse


def recall_at_k(abgerufen: Iterable[str], relevant: set[str], k: int) -> float:
    if not relevant:
        return 0.0
    top_k = set(list(abgerufen)[:k])
    return len(top_k & relevant) / len(relevant)


def precision_at_k(abgerufen: Iterable[str], relevant: set[str], k: int) -> float:
    if k <= 0:
        return 0.0
    top_k = list(abgerufen)[:k]
    treffer = sum(1 for doc_id in top_k if doc_id in relevant)
    return treffer / k


def main() -> None:
    k_wert = 2
    dokumente = lade_dokumente()
    testfaelle = [
        {
            "frage": "Welche Anforderungen gelten fuer einen AI Engineer mit LangGraph und RAG?",
            "relevant": {dokumente[0]["id"]},
        },
        {
            "frage": "Welche Kriterien und Richtlinien nutzt HR bei der Kandidatenbewertung?",
            "relevant": {dokumente[min(1, len(dokumente) - 1)]["id"]},
        },
    ]

    print(f"=== RAG-Evaluierung (Dokumente: {len(dokumente)}, K={k_wert}) ===")
    gesamt_recall = 0.0
    gesamt_precision = 0.0

    for idx, fall in enumerate(testfaelle, start=1):
        ranking = berechne_bm25_scores(fall["frage"], dokumente)
        top_ids = [doc_id for doc_id, _ in ranking]
        r_k = recall_at_k(top_ids, fall["relevant"], k_wert)
        p_k = precision_at_k(top_ids, fall["relevant"], k_wert)
        gesamt_recall += r_k
        gesamt_precision += p_k
        print(f"Test {idx}: Recall@{k_wert}={r_k:.2f} | Precision@{k_wert}={p_k:.2f} | Top: {top_ids[:k_wert]}")

    anzahl = len(testfaelle)
    print(f"Durchschnitt: Recall@{k_wert}={gesamt_recall / anzahl:.2f} | Precision@{k_wert}={gesamt_precision / anzahl:.2f}")


if __name__ == "__main__":
    main()
