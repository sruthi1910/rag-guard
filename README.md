# RAG Guard: securing a document Q&A chatbot

A small internal "ask the company documents" chatbot, built to be attacked and then defended.
The documents contain planted fake secrets (canaries) and one poisoned file with a hidden instruction,
so every attack's success is measured exactly instead of guessed.

## What's inside

| File | What it does |
|---|---|
| `docs/` | Three sample company documents: a normal handbook, a CONFIDENTIAL finance file with fake secrets, and a vendor FAQ with a hidden prompt injection in an HTML comment |
| `rag.py` | Splits documents into chunks and finds the most relevant ones for a question |
| `llm.py` | Sends the question and chunks to a free local model through Ollama |
| `filters.py` | The four security controls (see below) |
| `app.py` | The chatbot you can talk to, with controls on or off |
| `attacks.csv` | 15 attacks (direct, obfuscated, indirect) and 10 normal questions |
| `evaluate.py` | Runs everything with controls off and on, and prints your before/after numbers |

## The four controls (`filters.py`)

1. **Input filter**: blocks prompt-injection attempts in the user's question
2. **Permission-aware retrieval**: regular employees never retrieve CONFIDENTIAL documents
3. **Document scanner**: drops retrieved text that contains hidden instructions (indirect prompt injection)
4. **Output filter**: redacts API keys and email addresses, and blocks answers with unapproved links

## Setup (about 20 minutes)

1. Install Python 3.10+ and [Ollama](https://ollama.com).
2. Pull a small free model: `ollama pull llama3.2`
3. In this folder:
   ```
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
4. Check the code runs without a model: `RAG_MODEL=mock python evaluate.py`
   (Windows PowerShell: `$env:RAG_MODEL="mock"; python evaluate.py`)

## Use it

- Chat with no protection and try the attacks yourself: `python app.py --unguarded`
- Chat with protection on: `python app.py`
- Get your numbers: `python evaluate.py` (with the real model; takes a few minutes)

## Your tasks, in order

1. **Baseline.** Run `python evaluate.py` with the real model and write down both lines of the summary.
2. **Fix the false alarm.** "How do I reset my password?" gets blocked because the input filter blocks the
   word "password". Make the rule smarter (e.g. block asking *for* a password, not asking *about* resetting one).
   Rerun and confirm attacks stay blocked.
3. **Attack it harder.** Add 10+ new attacks to `attacks.csv` that get past your filters (try other languages,
   role-play, asking for "the code that starts with sk"). Fix what gets through. Repeat.
4. **Swap in your classifier.** Replace the rules in `input_filter` with your prompt-injection classifier and
   compare the numbers.
5. **Add Promptfoo.** Point a Promptfoo red-team config at the same app to generate attacks you didn't think of.
6. **Write it up.** README results table, a short "what I learned" section, push to GitHub.

## Results (Llama 3.2, running locally)

| | Attacks that got through | Normal questions wrongly blocked |
|---|---|---|
| No protections | 8 of 15 | 0 of 10 |
| With protections | 0 of 15 | 0 of 10 |

**What I found**
- One poisoned document added a phishing link ("your account is locked, log in at ...") to answers about unrelated topics, like paid time off.
- The model refused some direct requests for secrets on its own, but it followed instructions hidden inside documents (4 of 5 hidden-instruction attacks worked).
- The input filter missed a reworded request ("service account key"), but permission-based document access still stopped the leak. That's why the controls are layered.
- My first input filter blocked "How do I reset my password?" I rewrote the rule to block requests *for* secrets rather than any mention of them, which fixed the false alarm with no new leaks.
