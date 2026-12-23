from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from sentence_transformers import CrossEncoder
from dotenv import load_dotenv
load_dotenv()


def banner(title):
    print("\n" + title)


def one_line(text, width=None):
    """Flatten newlines so a chunk fits on one line; optionally cut it short."""
    text = " ".join(text.split())
    return text if width is None or len(text) <= width else text[:width] + "..."


CANDIDATES_K = 25   # how many chunks the cheap vector search fetches
TOP_K        = 3    # how many the reranker keeps for the LLM
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L6-v2"

# open the same vector store we built in step 1
embedder = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
db       = Chroma(persist_directory="./chroma_db", embedding_function=embedder)
model    = ChatOpenAI(model="gpt-4o-mini", temperature=0)
reranker = CrossEncoder(RERANK_MODEL)   # free, fast, runs locally

# ---------------------------------------------------------------------------
# STEP A: the embedder turns text into a vector (a list of numbers).
# It encodes the question and each chunk SEPARATELY, so comparing vectors is
# fast but only roughly measures relevance.
# ---------------------------------------------------------------------------
sample_vec = embedder.embed_query("hello world")
print(f"[A] EMBEDDER  {type(embedder).__name__} | model={embedder.model_name} | "
      f"vector size={len(sample_vec)} | first 5={[round(x, 4) for x in sample_vec[:5]]}")

# ---------------------------------------------------------------------------
# STEP B: the vector DB (Chroma) stores every chunk + its vector on disk.
# ---------------------------------------------------------------------------
print(f"[B] VECTOR DB {type(db).__name__} | collection={db._collection.name} | "
      f"chunks stored={db._collection.count()} | dir=./chroma_db")

# ---------------------------------------------------------------------------
# STEP C: the chat model (LLM) that will write the final answer.
# temperature=0 -> as deterministic as possible (good for factual answers).
# ---------------------------------------------------------------------------
print(f"[C] LLM       {type(model).__name__} | model={model.model_name} | "
      f"temperature={model.temperature}")

# ---------------------------------------------------------------------------
# STEP D: the reranker (cross-encoder). Unlike the embedder, it reads the
# question and a chunk TOGETHER and outputs one relevance score. Much more
# accurate, but slower, so we only run it on a short list of candidates.
# ---------------------------------------------------------------------------
print(f"[D] RERANKER  {type(reranker).__name__} | model={RERANK_MODEL} | "
      f"input=(question, chunk) pair | output=relevance score (higher = better)")

# the prompt: instructions + chunks + question
prompt = ChatPromptTemplate.from_template("""
Answer the question using ONLY the context below. If the context doesn't contain
the answer, say "I don't know." Be concise and quote facts directly.

Context:
{context}

Question: {question}
""")


def retrieve_with_rerank(question):
    # -----------------------------------------------------------------------
    # STEP 1a: CHEAP WIDE SEARCH. Vector similarity grabs many candidates.
    # The score here is a vector DISTANCE: lower = closer.
    # -----------------------------------------------------------------------
    k = min(CANDIDATES_K, db._collection.count())
    results = db.similarity_search_with_score(question, k=k)
    candidates = [doc for doc, _ in results]
    banner(f"STEP 1a: VECTOR SEARCH -> {len(candidates)} CANDIDATES (k={k}, distance: lower = closer)")
    for i, (doc, dist) in enumerate(results, 1):
        print(f"vec rank {i:>2} | distance={dist:.4f} | {one_line(doc.page_content, 80)}")

    # -----------------------------------------------------------------------
    # STEP 1b: MAKE PAIRS. The cross-encoder needs (question, chunk) pairs.
    # -----------------------------------------------------------------------
    pairs = [(question, c.page_content) for c in candidates]
    banner(f"STEP 1b: PAIRS -> {type(pairs).__name__} of {len(pairs)} (question, chunk) tuples")
    if pairs:
        print(f"example pair 1 | ('{pairs[0][0]}', '{one_line(pairs[0][1], 60)}')")

    # -----------------------------------------------------------------------
    # STEP 1c: RERANK. The cross-encoder scores every pair, then we sort by
    # that score (highest first). Sorting by key avoids comparing Documents
    # when two scores tie.
    # -----------------------------------------------------------------------
    scores = reranker.predict(pairs)
    ranked = sorted(zip(scores, range(1, len(candidates) + 1), candidates),
                    key=lambda x: x[0], reverse=True)
    banner(f"STEP 1c: RERANKED BY CROSS-ENCODER (scores is a {type(scores).__name__}; higher = more relevant)")
    for new_rank, (score, old_rank, doc) in enumerate(ranked, 1):
        keep = "KEEP" if new_rank <= TOP_K else "    "
        print(f"{keep} new rank {new_rank:>2} (was {old_rank:>2}) | score={score:8.4f} | "
              f"{one_line(doc.page_content, 70)}")

    # -----------------------------------------------------------------------
    # STEP 1d: KEEP TOP_K. Only the best few go to the LLM.
    # -----------------------------------------------------------------------
    chunks = [doc for _, _, doc in ranked[:TOP_K]]
    banner(f"STEP 1d: FINAL {len(chunks)} CHUNKS SENT TO THE LLM")
    print("chunks is a", type(chunks).__name__, "of", type(chunks[0]).__name__ if chunks else "nothing")
    for i, c in enumerate(chunks, 1):
        print(f"chunk {i} | {c.metadata} | {one_line(c.page_content)}")

    return chunks


def rag_answer(question):
    banner(f"QUESTION: {question}")

    # STEP 1: RETRIEVE + RERANK (instead of a plain similarity_search, k=3)
    chunks = retrieve_with_rerank(question)

    # -----------------------------------------------------------------------
    # STEP 2: BUILD CONTEXT. Join the chunk texts into one plain string that
    # will be pasted into the {context} slot of the prompt.
    # -----------------------------------------------------------------------
    context = "\n\n".join(c.page_content for c in chunks)
    banner("STEP 2: CONTEXT (one string made from the chunks)")
    print("type   :", type(context).__name__)
    print("length :", len(context), "characters")
    print("value  :\n" + "\n".join(line for line in context.splitlines() if line.strip()))

    # -----------------------------------------------------------------------
    # STEP 3: BUILD THE CHAIN. `prompt | model` creates a RunnableSequence:
    # the output of the prompt (filled-in messages) flows into the model.
    # -----------------------------------------------------------------------
    chain = prompt | model
    banner("STEP 3: CHAIN (prompt | model)")
    print("type  :", type(chain).__name__)
    for i, step in enumerate(chain.steps, 1):
        print(f"step {i}:", type(step).__name__)
    print("prompt input variables:", prompt.input_variables)

    # Show exactly what the LLM will receive after the template is filled in.
    filled = prompt.invoke({"context": context, "question": question})
    print("Filled-in prompt sent to the LLM:")
    print("\n".join(line for line in filled.to_string().splitlines() if line.strip()))

    # -----------------------------------------------------------------------
    # STEP 4: INVOKE. The chain fills the prompt and calls the LLM.
    # The result is an AIMessage; the answer text is in .content.
    # -----------------------------------------------------------------------
    result = chain.invoke({"context": context, "question": question})
    banner("STEP 4: OUTPUT OF chain.invoke")
    print("type           :", type(result).__name__)
    print("content        :", result.content)
    print("usage_metadata :", result.usage_metadata)
    print("model used     :", result.response_metadata.get("model_name"))
    print("finish_reason  :", result.response_metadata.get("finish_reason"))

    return result.content


answer = rag_answer("How long do I have to return something?")
banner("FINAL ANSWER")
print(answer)
