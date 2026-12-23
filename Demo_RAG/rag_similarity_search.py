from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv
load_dotenv()


def banner(title):
    print("\n" + title)


# ⑤ open the same vector store we built in step 1
embedder = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
db       = Chroma(persist_directory="./chroma_db", embedding_function=embedder)
model    = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# ---------------------------------------------------------------------------
# STEP A: the embedder turns text into a vector (a list of numbers).
# The same embedder must be used for indexing (step 1) and for querying here,
# otherwise question vectors and chunk vectors would not be comparable.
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

# ⑥ the prompt: instructions + chunks + question
prompt = ChatPromptTemplate.from_template("""
Answer the question using ONLY the context below. If the context doesn't contain
the answer, say "I don't know." Be concise and quote facts directly.

Context:
{context}

Question: {question}
""")


def rag_answer(question):
    banner(f"QUESTION: {question}")

    # -----------------------------------------------------------------------
    # STEP 1: RETRIEVE. The question is embedded with the same embedder, and
    # Chroma returns the k chunks whose vectors are closest to it.
    # -----------------------------------------------------------------------
    chunks = db.similarity_search(question, k=3)         # ⑦ retrieve top 3
    banner(f"STEP 1: RETRIEVED {len(chunks)} CHUNKS (similarity_search, k=3)")
    print("chunks is a", type(chunks).__name__, "of", type(chunks[0]).__name__ if chunks else "nothing")
    for i, c in enumerate(chunks, 1):
        text = " ".join(c.page_content.split())   # flatten newlines so it fits on one line
        print(f"chunk {i} | {c.metadata} | {text}")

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
    chain = prompt | model                                # ⑧ same chain trick as Class 2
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
# → "30 days from the purchase date."  ✅ from your data, not a guess
