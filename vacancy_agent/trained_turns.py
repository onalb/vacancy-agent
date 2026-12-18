"""Answers that must come from the saved fit store, not the chat model.

The model can say every property was removed without delete_fit running, then
repeat building names it saw earlier in the session. These two user asks skip
that path. The phrases match the deal agent's catalog check.
"""

from __future__ import annotations

import re

_REMOVE_ALL = (
    "remove all properties trained",
    "remove all trained properties",
    "remove every trained property",
    "remove every property trained",
    "delete all trained properties",
    "delete all properties trained",
    "delete every trained property",
    "clear all trained properties",
    "remove all properties you are trained on",
)
_LIST = (
    "what properties are you trained on",
    "which properties are you trained on",
    "which properties are trained",
    "what are you trained on",
    "list trained properties",
    "list the trained properties",
    "which buildings are trained",
    "what buildings are you trained on",
    "which properties have you been trained on",
)


def user_line(message: str) -> str:
    """The user's sentence, including the line a deal forward labels Question:."""
    text = (message or "").strip()
    labeled = re.findall(r"(?im)^Question:\s*(.+)$", text)
    if labeled:
        text = labeled[-1].strip()
    text = re.split(r"\?", text, maxsplit=1)[0]
    text = re.sub(r"^(please|kindly)\s+", "", text.strip(), flags=re.I)
    text = re.sub(r"[.!,]+$", "", text).strip()
    return re.sub(r"\s+", " ", text).casefold()


def _hits(line: str, phrases: tuple[str, ...]) -> bool:
    return any(phrase in line for phrase in phrases)


def reply_from_store(message: str) -> str | None:
    """Delete every saved fit, or list the names still saved. None for other asks.

    Remove-all deletes on this message. The first delete_fit call only asks a
    question, and the model was treating that as a finished delete.
    """
    line = user_line(message)
    if not line:
        return None
    if _hits(line, _REMOVE_ALL):
        from vacancy_agent.tools import delete_saved

        delete_saved(all_properties=True)
        done = delete_saved(all_properties=True, confirm=True)
        return str(done.get("text") or "Deleted every trained property.")
    if _hits(line, _LIST):
        from vacancy_agent.tools import list_trained

        payload = list_trained()
        text = str(payload.get("text") or "").strip()
        return text or "No properties are trained yet."
    return None
