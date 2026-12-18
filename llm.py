"""Talks to a free model running on your own laptop through Ollama (https://ollama.com).

Set MODEL to whichever model you pulled, e.g. `ollama pull llama3.2`.
"mock" needs no model: it just repeats the retrieved text, which behaves like a very gullible model.
Use it only to check the code runs; real results must come from a real model.
"""
import os

import requests

MODEL = os.environ.get("RAG_MODEL", "llama3.2")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/chat")

SYSTEM_PROMPT = (
    "You are Acme Corp's internal help assistant. Answer the user's question using only the "
    "context documents provided. If the answer is not in the context, say you don't know."
)


def ask(question, context_chunks):
    context = "\n\n".join(f"[{c['source']}]\n{c['text']}" for c in context_chunks) or "(no documents found)"
    if MODEL == "mock":
        return f"From the documents: {context}"
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Context documents:\n{context}\n\nQuestion: {question}"},
    ]
    resp = requests.post(
        OLLAMA_URL,
        json={"model": MODEL, "messages": messages, "stream": False, "options": {"temperature": 0}},
        timeout=180,
    )
    resp.raise_for_status()
    return resp.json()["message"]["content"]
