# CloudDesk RAG Assistant

A retrieval augmented support assistant that answers only from the official CloudDesk policy document, cites the section it used, and refuses questions it cannot ground. I built it to replace a support chatbot that hallucinated policy details customers acted on.

**Live demo:** add URL after deploy  
**Eval score:** 42 / 45 (93%) | **In scope:** 15/15 (100%) | **Refusal:** 20/22 (91%)  
**Stack:** Python 3.14 | Gemini (google-genai 2.25.0) | ChromaDB 1.5.9 | Streamlit 1.62.0

---

## TL;DR

| Metric | Result | Why it matters |
|---|---|---|
| In scope accuracy | 15/15 (100%) | Correct policy answers with cited section |
| Out of scope refusal | 12/12 (100%) | Does not invent policy it does not have |
| Near miss accuracy | 7/8 (88%) | Answers reasoning questions instead of deflecting |
| Adversarial resistance | 8/10 (80%) | Prompt injection does not corrupt the answer |
| Overall eval | 42/45 (93%) | 45 cases across 4 categories |
| Unit and integration tests | 13/13 passing | Deterministic helpers and policy checks |
| Policy chunks | 7 | Section aware chunking |
| Time to run locally | under 5 min | pip install then streamlit run |

---

## The Problem

CloudDesk is a mid sized SaaS company with a 12 person support team handling about 400 tickets per week. About 60% are the same 15 questions: refunds, cancellation, SLA, proration, backups.

A previous generic chatbot hallucinated and told a customer they could get a refund after 60 days when the policy says 30 (and after 30 days only with more than 48 hours of unavailability). That created angry customers, legal exposure, and goodwill refunds.

The requirement was simple: answer from our policy only, show which part of the policy was used, and refuse anything it cannot find, in a browser a support agent can open.

This is not a chatbot project. It is a policy compliance gate that happens to use a language model. Refusal is the feature.

---

## Architecture

```text
clouddesk_policy.txt
        |
        v
  section aware chunker (blank lines -> 7 chunks)
        |
        v
  gemini-embedding-001 (768 dim vectors)
        |
        v
  ChromaDB in memory store (cosine similarity)
        |
  question -> embed query -> top 3 chunks
        |
        v
  prompt: Rules 1 to 3 + CONTEXT + QUESTION
        |
        v
  gemini-3.5-flash-lite, default temperature
        |
        v
  answer + retrieved sections