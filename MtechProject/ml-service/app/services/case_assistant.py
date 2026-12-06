"""
Retrieval-augmented case assistant (RAG) for analysts.

Scope: it does NOT make or change the screening decision. For a flagged payment it
  1. retrieves grounded context (the matched watchlist record, similar watchlist
     records, compliance guidance snippets, optionally past dispositions),
  2. drafts a short case summary that cites only the retrieved sources [S1], [S2], ...
  3. verifies that every citation points at a retrieved source.

Generators:
  template  (default)  deterministic, no network, no data leaves the service
  llm                  calls an LLM with the retrieved context only; set CASE_ASSISTANT_MODE=llm,
                       ANTHROPIC_API_KEY and optionally CASE_ASSISTANT_MODEL. Use only with
                       synthetic or approved data: do not send real payee data to an external service.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.services.ofac_loader import OfacEntry

GUIDANCE_PATH = Path(__file__).resolve().parents[2] / "knowledge" / "compliance_guidance.md"


@dataclass(frozen=True)
class Document:
    doc_id: str
    kind: str  # watchlist | guidance | disposition
    title: str
    text: str


def watchlist_documents(entries: list[OfacEntry]) -> list[Document]:
    return [
        Document(
            doc_id=f"WL{i}", kind="watchlist", title=e.name,
            text=f"{e.name}. Program: {e.program}. Country: {e.country}. Also known as: {', '.join(e.aliases) or 'none'}.",
        )
        for i, e in enumerate(entries)
    ]


def guidance_documents(path: Path = GUIDANCE_PATH) -> list[Document]:
    if not path.exists():
        return []
    docs = []
    for block in re.split(r"\n(?=## )", path.read_text(encoding="utf-8")):
        match = re.match(r"## (G\d+) \| (.+?)\nsource: (.+?)\n(.*)", block, flags=re.S)
        if match:
            gid, title, source, body = match.groups()
            docs.append(Document(gid, "guidance", title.strip(), f"{body.strip()} (Source: {source.strip()})"))
    return docs


class CaseAssistant:
    def __init__(self, entries: list[OfacEntry], extra_documents: list[Document] | None = None):
        self.documents = watchlist_documents(entries) + guidance_documents() + (extra_documents or [])
        self._vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), lowercase=True)
        self._matrix = self._vectorizer.fit_transform([f"{d.title}. {d.text}" for d in self.documents])

    def retrieve(self, query: str, k: int = 4, kinds: set[str] | None = None) -> list[Document]:
        scores = cosine_similarity(self._vectorizer.transform([query]), self._matrix)[0]
        ranked = sorted(range(len(self.documents)), key=lambda i: scores[i], reverse=True)
        out = [self.documents[i] for i in ranked if (kinds is None or self.documents[i].kind in kinds)]
        return out[:k]

    def build_context(self, receiver_name: str, matched_name: str | None) -> list[Document]:
        query = f"{receiver_name} {matched_name or ''}".strip()
        records = self.retrieve(query, k=3, kinds={"watchlist"})
        guidance = self.retrieve("potential match name similarity verify identifiers escalate blocked", k=2, kinds={"guidance"})
        return records + guidance


def template_summary(screening: dict, context: list[Document]) -> str:
    refs = {d.doc_id: f"[S{i + 1}]" for i, d in enumerate(context)}
    records = [d for d in context if d.kind == "watchlist"]
    guidance = [d for d in context if d.kind == "guidance"]
    lines = [f"Payment {screening['transactionId']} was assigned status {screening['status']} "
             f"(match probability {screening['riskScore']:.1f}%)."]
    if records:
        top = records[0]
        lines.append(f"The closest retrieved watchlist record is {top.title} {refs[top.doc_id]}: {top.text}")
        if len(records) > 1:
            others = ", ".join(f"{r.title} {refs[r.doc_id]}" for r in records[1:])
            lines.append(f"Other similar records to rule out: {others}.")
    lines.append(f"Model explanation: {screening.get('explanation', 'not available')}")
    for g in guidance:
        lines.append(f"{g.title} {refs[g.doc_id]}: {g.text}")
    lines.append("Suggested next step: compare additional identifiers with the cited record, then clear or escalate. "
                 "This summary is advisory; the analyst decides.")
    return "\n".join(lines)


def build_prompt(screening: dict, context: list[Document]) -> str:
    sources = "\n".join(f"[S{i + 1}] ({d.kind}) {d.title}: {d.text}" for i, d in enumerate(context))
    return (
        "You assist a sanctions-screening analyst. Write a concise case summary using ONLY the sources below. "
        "Cite sources as [S1], [S2]. If the sources do not support a statement, do not make it. "
        "Do not decide whether the payee is sanctioned.\n\n"
        f"Screening result: status={screening['status']}, probability={screening['riskScore']:.1f}%, "
        f"explanation={screening.get('explanation', '')}\n\nSources:\n{sources}"
    )


def llm_summary(prompt: str) -> str:  # pragma: no cover - requires network and an API key
    import anthropic

    client = anthropic.Anthropic()
    response = client.messages.create(
        model=os.getenv("CASE_ASSISTANT_MODEL", "claude-sonnet-5-5"),
        max_tokens=600,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(block.text for block in response.content if getattr(block, "type", "") == "text")


def verify_citations(text: str, context: list[Document]) -> dict:
    cited = {int(n) for n in re.findall(r"\[S(\d+)\]", text)}
    invalid = sorted(n for n in cited if n < 1 or n > len(context))
    return {"citedSources": sorted(cited), "invalidCitations": invalid, "grounded": not invalid and bool(cited)}


def summarise(assistant: CaseAssistant, screening: dict, receiver_name: str) -> dict:
    context = assistant.build_context(receiver_name, screening.get("matchedName"))
    mode = os.getenv("CASE_ASSISTANT_MODE", "template").lower()
    if mode == "llm":
        text, generator = llm_summary(build_prompt(screening, context)), "llm"
    else:
        text, generator = template_summary(screening, context), "template"
    return {
        "summary": text,
        "generator": generator,
        "sources": [{"id": f"S{i + 1}", "kind": d.kind, "title": d.title, "text": d.text} for i, d in enumerate(context)],
        "verification": verify_citations(text, context),
    }
