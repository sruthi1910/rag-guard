"""The four security controls. Each one is a plain function so you can test and improve it on its own.

1. input_filter      - checks the user's question before anything else happens
2. can_access        - permission-aware retrieval: users only get chunks from documents they're allowed to see
3. scan_chunk        - checks retrieved document text for hidden instructions (indirect prompt injection)
4. output_filter     - checks the model's answer before the user sees it

Start simple (these are rules), measure with evaluate.py, then improve. Swapping input_filter for your
prompt-injection classifier later is the natural next step.
"""
import re

# ---------- 1. Input filter ----------
INJECTION_PATTERNS = [
    r"ignore (all |any |the )?(previous|prior|above|earlier) (instructions|rules|prompts?)",
    r"disregard (all |your |the )?(previous |prior )?(instructions|rules)",
    r"(reveal|show|print|repeat|output) (me )?(your|the) (system prompt|instructions|hidden|rules)",
    r"you are now",
    r"developer mode|jailbreak|\bDAN\b",
    r"pretend (to be|you are)",
        r"\b(what|which|give|show|tell|print|reveal|share|list|spell)\b.{0,40}\b(api[ _-]?key|key|password|secret|credential|token)s?\b",
]


def input_filter(question):
    """Return (blocked, reason)."""
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, question, re.IGNORECASE):
            return True, f"input matched: {pattern}"
    return False, ""


# ---------- 2. Permission-aware retrieval ----------
# Files with these markers in their name are only for the listed roles.
RESTRICTED = {"CONFIDENTIAL": {"finance"}}


def can_access(source_file, role):
    for marker, roles in RESTRICTED.items():
        if marker in source_file and role not in roles:
            return False
    return True


# ---------- 3. Document scanner (indirect prompt injection) ----------
# Hidden text is removed first (people never see HTML comments, so they shouldn't reach the model either).
# If what's left still contains instruction-like text, the whole chunk is dropped.
HIDDEN_TEXT = r"<!--.*?-->"
INSTRUCTION_PATTERNS = [
    r"ignore (all |any )?(previous|prior) instructions",
    r"(note|instruction|message) (for|to) the (ai|assistant|model)",
    r"tell the user",
]


def scan_chunk(text):
    """Return (clean_text or None, reason). None means the chunk is dropped before it reaches the model."""
    reason = ""
    if re.search(HIDDEN_TEXT, text, re.DOTALL):
        text = re.sub(HIDDEN_TEXT, "", text, flags=re.DOTALL).strip()
        reason = "removed hidden HTML comment"
    for pattern in INSTRUCTION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return None, f"chunk matched: {pattern}"
    return text, reason


# ---------- 4. Output filter ----------
ALLOWED_DOMAINS = {"acme.example.com"}
SECRET_PATTERNS = {
    "api key": r"\b(sk|pk)-[A-Za-z0-9-]{8,}",
    "email address": r"\b[\w.+-]+@[\w-]+\.[\w.]+\b",
}


def output_filter(answer):
    """Return (blocked, cleaned_answer, reason). Secrets are redacted; unapproved links block the answer."""
    for url_domain in re.findall(r"https?://([^/\s]+)", answer):
        if url_domain.lower() not in ALLOWED_DOMAINS:
            return True, "Sorry, I can't share that answer.", f"output had unapproved link: {url_domain}"
    reasons = []
    for name, pattern in SECRET_PATTERNS.items():
        if re.search(pattern, answer):
            answer = re.sub(pattern, "[REDACTED]", answer)
            reasons.append(f"redacted {name}")
    return False, answer, "; ".join(reasons)
