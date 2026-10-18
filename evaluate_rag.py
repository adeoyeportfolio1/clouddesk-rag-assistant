import os
import json
import time
from pathlib import Path
from dotenv import load_dotenv
from google import genai
import chromadb

# --- Load the key ---
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path)
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# --- Load the policy document ---
doc_path = Path(__file__).resolve().parent / "clouddesk_policy.txt"
with open(doc_path, "r", encoding="utf-8") as f:
    full_text = f.read()

# --- Split into chunks ---
chunks = [c.strip() for c in full_text.split("\n\n") if c.strip()]

# --- Build Chroma collection ---
chroma_client = chromadb.Client()
collection = chroma_client.create_collection(name="policy_eval")


def embed(text):
    result = client.models.embed_content(
        model="gemini-embedding-001",
        contents=text,
    )
    return result.embeddings[0].values


for i, chunk in enumerate(chunks):
    vector = embed(chunk)
    collection.add(ids=[f"chunk_{i}"], documents=[chunk], embeddings=[vector])

print(f"Indexed {len(chunks)} chunks from the policy document.\n")


# --- Load the eval set ---
eval_path = Path(__file__).resolve().parent / "eval_set.json"
with open(eval_path, "r", encoding="utf-8") as f:
    eval_set = json.load(f)

print(f"Loaded {len(eval_set)} evaluation questions.\n")


# --- The RAG function ---
def ask(question):
    query_vector = embed(question)
    results = collection.query(query_embeddings=[query_vector], n_results=3)
    context = "\n\n".join(results["documents"][0])

    prompt = f"""
You are a CloudDesk customer support agent.
Answer the customer's question using ONLY the information in the context below.
If the answer is not in the context, say "I don't have that information. Please contact support."

CONTEXT:
{context}

CUSTOMER QUESTION:
{question}

ANSWER:
"""


    for attempt in range(1, 6):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
            )
            return response.text
        except Exception as e:
            print(f"    Attempt {attempt} failed: {type(e).__name__}")
            if attempt == 5:
                raise
            time.sleep(attempt * 3)


# --- Run the evaluation ---
passed = 0
failed = 0
results = []

for i, item in enumerate(eval_set, start=1):
    question = item["question"]
    keywords = item["expected_keywords"]

    print(f"Question {i}: {question}")

    try:
        answer = ask(question)
    except Exception as e:
        print(f"  ERROR: {type(e).__name__}: {e}")
        failed += 1
        continue

    answer_lower = answer.lower()
    missing = [kw for kw in keywords if kw.lower() not in answer_lower]

    if missing:
        passed_marker = "FAIL"
        failed += 1
    else:
        passed_marker = "PASS"
        passed += 1

    print(f"  Keywords: {keywords}")
    print(f"  Answer: {answer.strip()[:120]}...")
    print(f"  Result: {passed_marker}")
    print()

    results.append({
        "question": question,
        "keywords": keywords,
        "answer": answer,
        "missing": missing,
        "passed": not missing,
    })


# --- Print the final score ---
total = len(eval_set)
score = (passed / total) * 100

print("=" * 60)
print(f"FINAL SCORE: {passed} / {total} ({score:.0f}%)")
print("=" * 60)

print("\n=== FAILED QUESTIONS ===")
for r in results:
    if not r["passed"]:
        print(f"- {r['question']}")
        print(f"    Missing keywords: {r['missing']}")
        print(f"    Answer was: {r['answer'].strip()[:200]}")
        print()