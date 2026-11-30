"""Simple rule-based summary, decisions and action items."""
import re

ACTION_WORDS = ["will ", "need to", "needs to", "should", "must", "action", "follow up",
                "deadline", "assign", "to do", "todo", "let's", "going to"]
DECISION_WORDS = ["decided", "decision", "agreed", "approved", "finalized", "we will go with", "confirmed"]


def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if len(p.strip()) > 3]


def summarize(text):
    """Return (summary, decisions, actions) as plain text strings."""
    sentences = split_sentences(text)
    if not sentences:
        return "No speech was detected in this meeting.", "", ""

    # Summary: first 3 sentences plus the longest remaining one
    summary_list = sentences[:3]
    rest = sentences[3:]
    if rest:
        summary_list.append(max(rest, key=len))
    summary = " ".join(summary_list)

    decisions = [s for s in sentences if any(w in s.lower() for w in DECISION_WORDS)]
    actions = [s for s in sentences if any(w in s.lower() for w in ACTION_WORDS)]

    return summary, "\n".join(decisions[:10]), "\n".join(actions[:10])
