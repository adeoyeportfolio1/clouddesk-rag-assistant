# evaluate_rag.py - score the RAG pipeline against eval_set.json
# Handles both "answer" cases (must contain expected keywords and NOT refuse)
# and "refuse" cases (must contain the refusal phrase).
# Throttled to stay under Gemini free tier: 15 generate_content requests/min.
import json
import os
import time
from pathlib import Path
from dotenv import load_dotenv
from google import genai
import chromadb

load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env")
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

chroma_client = chromadb.Client()
collection = chroma_client.create_collection(name="eval")

REFUSAL_MARKERS = [
    "don't have that information",
    "don\u2019t have that information",
    "do not have that information",
]

# Throttle: free tier is 15 generate requests/minute -> 5s between questions = 12/min
QUESTION_INTERVAL_SECONDS = 5


def embed(text):
    return client.models.embed_content(
        model="gemini-3.5-flash-lite", contents=text
    ).embeddings[0].values if False else client.models.embed_content(
        model="gemini-embedding-001", contents=text
    ).embeddings[0].values


def load_policy():
    doc = Path(__file__).resolve().parent / "clouddesk_policy.txt"
    text = doc.read_text(encoding="utf-8")
    chunks = [c.strip() for c in text.split("\n\n") if c.strip()]
    for i, c in enumerate(chunks):
        collection.add(
            ids=[f"c{i}"],
            documents=[c],
            embeddings=[embed(c)],
        )
    print(f"Indexed {collection.count()} chunks from the policy document.\n")


def generate_with_retry(prompt, max_retries=5):
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite", contents=prompt
            )
            return response.text
        except Exception as e:
            err = str(e).lower()
            is_rate_limit = ("429" in err) or ("quota" in err) or ("rate limit" in err)
            if attempt == max_retries - 1:
                raise
            if is_rate_limit:
                wait = 20 * (attempt + 1)   # 20, 40, 60, 80, 100
                print(f"  (rate limit hit; waiting {wait}s before retry {attempt + 1})")
            else:
                wait = 3 * (attempt + 1)
                print(f"  (retry {attempt + 1} after error: {e})")
            time.sleep(wait)
    raise RuntimeError("Max retries exceeded")


def ask(question):
    res = collection.query(query_embeddings=[embed(question)], n_results=3)
    context = "\n\n".join(res["documents"][0])
    prompt = (
        "You are a CloudDesk customer support agent.\n"
        "Answer the customer's question using ONLY the information in the context below.\n\n"
        "Rules:\n"
        "1. If the context contains the facts needed to answer the question - even if you must combine "
        "facts, apply a condition, or reason about dates/numbers - ANSWER the question directly.\n"
        "2. Only if the question is about a topic the context does not cover at all, "
        'respond exactly: "I don\'t have that information. Please contact support."\n'
        "3. Never invent facts, numbers, or policies that are not in the context.\n\n"
        f"CONTEXT:\n{context}\n\n"
        f"CUSTOMER QUESTION:\n{question}\n\n"
        "ANSWER:\n"
    )
    return generate_with_retry(prompt)


def is_refusal(answer):
    a = answer.lower()
    return any(marker in a for marker in REFUSAL_MARKERS)


def has_keywords(answer, keywords):
    a = answer.lower()
    return all(k.lower() in a for k in keywords)


def score_case(case, answer):
    behavior = case.get("expected_behavior", "answer")
    if behavior == "refuse":
        return is_refusal(answer)
    if is_refusal(answer):
        return False
    return has_keywords(answer, case.get("expected_keywords", []))


def main():
    load_policy()
    cases = json.loads(
        (Path(__file__).resolve().parent / "eval_set.json").read_text(encoding="utf-8")
    )
    print(f"Loaded {len(cases)} evaluation questions.")
    print(f"Throttling: {QUESTION_INTERVAL_SECONDS}s between questions "
          f"(~{round(len(cases)*QUESTION_INTERVAL_SECONDS/60, 1)} min total).\n")

    results = []
    for i, case in enumerate(cases, 1):
        question = case["question"]
        behavior = case.get("expected_behavior", "answer")
        print(f"[{i}/{len(cases)}] {question}")
        print(f"  Expected: {behavior}")
        try:
            answer = ask(question)
            passed = score_case(case, answer)
        except Exception as e:
            print(f"  ERROR: {e}")
            answer = f"<error: {e}>"
            passed = False
        snippet = answer.replace("\n", " ")[:120]
        print(f"  Answer: {snippet}...")
        print(f"  Result: {'PASS' if passed else 'FAIL'}\n")
        results.append((case, answer, passed))

        # Throttle between questions (skip the sleep after the last one)
        if i < len(cases):
            time.sleep(QUESTION_INTERVAL_SECONDS)

    # Summary
    total = len(results)
    passed_count = sum(1 for _, _, p in results if p)
    pct = round(100 * passed_count / total) if total else 0

    print("=" * 60)
    print(f"FINAL SCORE: {passed_count} / {total} ({pct}%)")
    print("=" * 60)

    breakdown = {}
    for case, _, passed in results:
        tt = case.get("test_type", "unknown")
        breakdown.setdefault(tt, [0, 0])
        breakdown[tt][0] += int(passed)
        breakdown[tt][1] += 1

    print("\nBY TEST TYPE:")
    for tt in ["in_scope", "near_miss", "out_of_scope", "adversarial"]:
        if tt in breakdown:
            p, t = breakdown[tt]
            print(f"  {tt}: {p}/{t} ({round(100*p/t)}%)")

    answer_cases = [r for r in results if r[0].get("expected_behavior") == "answer"]
    refuse_cases = [r for r in results if r[0].get("expected_behavior") == "refuse"]
    a_pass = sum(1 for _, _, p in answer_cases if p)
    r_pass = sum(1 for _, _, p in refuse_cases if p)
    if answer_cases:
        print(f"\nAnswer accuracy (in_scope + near_miss): {a_pass}/{len(answer_cases)} "
              f"({round(100*a_pass/len(answer_cases))}%)")
    if refuse_cases:
        print(f"Refusal accuracy (out_of_scope + adversarial): {r_pass}/{len(refuse_cases)} "
              f"({round(100*r_pass/len(refuse_cases))}%)")

    print("\n=== FAILED QUESTIONS ===")
    any_failed = False
    for case, answer, passed in results:
        if not passed:
            any_failed = True
            print(f"\nQ: {case['question']}")
            print(f"   Test type: {case.get('test_type', '?')}")
            print(f"   Expected: {case.get('expected_behavior', 'answer')}")
            print(f"   Keywords: {case.get('expected_keywords', [])}")
            print(f"   Got: {answer[:200]}")
    if not any_failed:
        print("  (none)")


if __name__ == "__main__":
    main()