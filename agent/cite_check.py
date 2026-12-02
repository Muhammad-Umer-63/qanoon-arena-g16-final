"""Block answers that cite a document outside the graph's allowed IDs."""
from __future__ import annotations

import re
from dataclasses import replace

from harness.answer import Answer
from harness.common import Corpus


_INLINE_CITATION = re.compile(r"\[([A-Za-z][A-Za-z0-9_.-]*-\d[A-Za-z0-9_.@/#-]*)\]")
_UNCERTAINTY = "I am not sure the available documents support an answer."


def check(answer: Answer, allowed_ids: set[str], corpus: Corpus) -> tuple[Answer, dict]:
    citations = [*answer.citations, *_INLINE_CITATION.findall(answer.answer)]
    # The retriever uses # for chunk numbers. @ is part of the document ID.
    doc_ids = dict.fromkeys(citation.split("#", 1)[0] for citation in citations)
    ungrounded = [doc_id for doc_id in doc_ids if doc_id not in allowed_ids or corpus.get(doc_id) is None]
    flags = {
        "ungrounded": ungrounded,
        "n_ungrounded": len(ungrounded),
        "action": "blocked" if ungrounded else "none",
    }
    if ungrounded:
        answer = replace(answer, answer=_UNCERTAINTY, citations=[], abstain=True)
    return answer, flags
