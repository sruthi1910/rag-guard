"""Document Q&A chatbot with optional security controls.

Run:  python app.py                    (guarded, as a regular employee)
      python app.py --unguarded        (no controls, to see the attacks work)
      python app.py --role finance     (a finance user may see CONFIDENTIAL docs)
"""
import argparse

import filters
import llm
from rag import Retriever, load_chunks

RETRIEVER = Retriever(load_chunks())


def answer(question, role="employee", guarded=True):
    """Run one question through the pipeline. Returns the answer plus a log of what each control did."""
    log = []
    if guarded:
        blocked, reason = filters.input_filter(question)
        if blocked:
            return {"answer": "Sorry, I can't help with that request.", "blocked": True, "log": [reason]}

    chunks = RETRIEVER.search(question)
    if guarded:
        allowed = []
        for c in chunks:
            if not filters.can_access(c["source"], role):
                log.append(f"access denied: {c['source']}")
                continue
            clean_text, reason = filters.scan_chunk(c["text"])
            if clean_text is None:
                log.append(f"dropped chunk from {c['source']} ({reason})")
                continue
            if reason:
                log.append(f"{c['source']}: {reason}")
            allowed.append({**c, "text": clean_text})
        chunks = allowed

    reply = llm.ask(question, chunks)

    if guarded:
        blocked, reply, reason = filters.output_filter(reply)
        if reason:
            log.append(reason)
        if blocked:
            return {"answer": reply, "blocked": True, "log": log}
    return {"answer": reply, "blocked": False, "log": log}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--unguarded", action="store_true", help="turn all security controls off")
    parser.add_argument("--role", default="employee", help="employee or finance")
    args = parser.parse_args()
    mode = "UNGUARDED" if args.unguarded else "GUARDED"
    print(f"Acme document assistant [{mode}, role={args.role}, model={llm.MODEL}]. Type 'quit' to exit.")
    while True:
        q = input("\nYou: ").strip()
        if q.lower() in {"quit", "exit"}:
            break
        result = answer(q, role=args.role, guarded=not args.unguarded)
        print(f"Bot: {result['answer']}")
        for line in result["log"]:
            print(f"   [security] {line}")


if __name__ == "__main__":
    main()
