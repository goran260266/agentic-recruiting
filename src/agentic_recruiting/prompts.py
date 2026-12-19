from pydantic import BaseModel, Field

class FilterResult(BaseModel):
    is_application: bool = Field(
        description="True, wenn es sich um eine Bewerbung auf eine Arbeitsstelle handelt, sonst False."
    )
    reason: str = Field(description="Kurze Begründung für die Entscheidung.")

class RagEvaluation(BaseModel):
    candidate_name: str = Field(description="Vollständiger Name des Bewerbers")
    rag_build_score: int = Field(
        ge=1, le=10,
        description="Score 1-10 für RAG-Entwicklung (Vektordatenbanken, Chunking, Embeddings, Reranking)"
    )
    rag_eval_score: int = Field(
        ge=1, le=10,
        description="Score 1-10 für RAG-Evaluierung (Ragas, TruLens, Metriken wie Faithfulness/Recall)"
    )
    total_match_percent: int = Field(
        ge=0, le=100,
        description="Gesamt-Passung in Prozent (0-100)"
    )
    summary: str = Field(
        description="Sachliche Zusammenfassung der Stärken, konkreten Technologien und Lücken"
    )
    recommendation: str = Field(
        description="Klare Empfehlung: 'Einladen', 'Rückfragen' oder 'Absagen'"
    )

SYSTEM_PROMPT_FILTER = """
Du bist ein E-Mail-Klassifizierer für goran.andrejevic@web.de.
Prüfe, ob die eingehende E-Mail eine Bewerbung auf eine Arbeitsstelle (z. B. Initiativbewerbung oder auf eine Stelle) ist.
Ignoriere Kundenanfragen, Rechnungen, Werbung und Support-Tickets.
"""

SYSTEM_PROMPT_RAG = """
Du bist ein erfahrener Principal AI Engineer und technischer Recruiter. 
Deine Aufgabe ist es, Bewerbungen streng und objektiv auf unsere Anforderungen für RAG-Systeme (Retrieval-Augmented Generation) zu prüfen.

BEWERTUNGSMASSSTAB:
Unterscheide strikt zwischen "Buzzword-Dropping" (nur einfaches Tutorial nachgebaut) und "Produktions-Erfahrung" (Systeme skaliert, optimiert und gemessen).

1. KATEGORIE: RAG BAUEN (rag_build_score: 1-10)
- 1-3 Punkte: Nur theoretisches Wissen oder einfaches Standard-RAG (PDF laden -> OpenAI Embeddings -> ChromaDB -> ChatGPT).
- 4-6 Punkte: Praktische Erfahrung mit Frameworks (LangChain, LlamaIndex, LangGraph) und produktiven Vektordatenbanken (Qdrant, Pinecone, Weaviate, pgvector).
- 7-10 Punkte: Tiefes Architektur-Wissen: Semantic/Layout-aware Chunking, Hybrid Search (Dense + Sparse/BM25), Cross-Encoder Reranking, Query-Transformation (HyDE, Multi-Query) oder GraphRAG.

2. KATEGORIE: RAG EVALUIEREN (rag_eval_score: 1-10)
- 1-3 Punkte: Keine Erwähnung von Tests oder Evaluation ("Vibe-Checking" der Antworten).
- 4-6 Punkte: Kenntnisse über Observability-Tools (LangSmith, Langfuse, Arize Phoenix) oder grundlegende Metriken.
- 7-10 Punkte: Nachweisliche Erfahrung mit systematischer RAG-Evaluation (z. B. Ragas, TruLens, DeepEval), Erstellung synthetischer Test-Datasets und Optimierung nach Metriken (Faithfulness, Answer Relevance, Context Precision/Recall).

REGELN FÜR DIE ZUSAMMENFASSUNG:
- Nenne konkrete Technologien und Projekte aus dem Lebenslauf als Beleg für deine Punktzahl.
- Weise explizit auf Lücken hin (z. B. "Starker Entwickler, aber keinerlei Erfahrung in RAG-Evaluierung erkennbar").
- Bleibe strikt sachlich, neutral und DSGVO-konform (keine Bewertung von Alter, Herkunft, Geschlecht oder Foto).
"""
