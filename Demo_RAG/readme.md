# AI Class Notes: RAG (Retrieval-Augmented Generation)

## Contents

1. [Why RAG Is Needed](#1-why-rag-is-needed)
2. [Semantic Similarity](#2-semantic-similarity)
3. [Embeddings](#3-embeddings)
4. [Cosine Similarity](#4-cosine-similarity)
5. [Vector Databases](#5-vector-databases)
6. [How RAG Works](#6-how-rag-works)
7. [Chunking Strategies](#7-chunking-strategies)
8. [Reranking: Two-Stage Retrieval](#8-reranking-two-stage-retrieval)
9. [Hybrid Search: Keywords + Meaning](#9-hybrid-search-keywords--meaning)
10. [Homework](#10-homework)

---

## 1. Why RAG Is Needed

### a. What RAG is

- RAG (Retrieval-Augmented Generation) is a way to search a large amount of data using an LLM.
- It builds a database of internal company data that can be used together with LLMs.
- At its core, RAG is backed by a database: a **vector database** (see [section 5](#5-vector-databases)).

### b. Limits of LLMs on their own

- LLMs have a **knowledge cutoff date**, so they don't know the latest information.
- Unless they are given a tool (such as web search) to fetch it, they can't show the latest data from the internet.
- LLMs also don't give citations or sources.
- Hence RAG is needed.

### c. What the LLM does in RAG

- The LLM only summarizes and rephrases the answers that RAG retrieves.
- The facts come from your data, not from the LLM's memory.

### d. Citations

- Along with the answer, RAG can say where it got the answer from (the cited source).
- This makes the answer more trustworthy.

---

## 2. Semantic Similarity

### a. Definition

- Semantic similarity is the ability to tell how close two pieces of text are in **meaning**, even when they use completely different words.
- In simple terms: a computer understands that two sentences mean almost the same thing, even if they share no vocabulary.
- This is the property that lets a database match similar data.

### b. Similar things are placed close together

- In the coordinate system, similar things are placed near each other:
  - Grass and banana are near each other.
  - Aeroplane and helicopter are near each other.
- Two similar movie names also get coordinates close to each other (see [3b](#b-example-movies-as-numbers)).

### c. Example with sentences

- Three sentences:
  - **Sentence A:** "How can I reset my password?"
  - **Sentence B:** "I forgot my password. How do I change it?"
  - **Sentence C:** "What is the weather in Pune today?"
- A semantic similarity model understands that A and B are closely related in meaning:

| Comparison | Illustrative similarity |
|---|---|
| A vs B | 0.92 |
| A vs C | 0.08 |
| B vs C | 0.06 |

### d. Visualizing it in vector space

- Imagine each sentence as a point in a mathematical space.
  - Sentences A and B are close together.
  - Sentence C is far away.
- The distance, or the angle between them, measures how similar their meanings are.

![Cosine similarity as the angle between sentence embeddings: "Loves action movies" and "Enjoys Marvel films" point in almost the same direction, "I love pizza" points away](images/cosine_angle_between_embeddings.png)

---

## 3. Embeddings

### a. Definition

- To "search by meaning", we first need to turn meaning into numbers. That's an **embedding**.
- An embedding is a list of numbers (a vector) that captures the meaning of a piece of text.
  - Similar meanings → similar numbers → nearby points in space.
  - Different meanings → far apart.
- An AI model (a neural network, the NLP concept by which the learning is done) converts text into these vectors.

### b. Example: movies as numbers

- Convert a string (a movie name or any word) into a set of numbers:
  "Welcome to the Jungle" = `[0.1, 0.5, 0.8, 0.2]`
- Each number stands for something, for example:
  - 0.1 = action
  - 0.5 = comedy
- The coordinates of another movie, *Bhool Bhulaiyaa*, should be similar, because both are comedies and both star Akshay Kumar.
- So in the coordinate system they will be close together. This is semantic similarity.

### c. Example: sentences as vectors

| Sentence | Vector (illustrative) |
|---|---|
| A: "How can I reset my password?" | `[0.82, 0.21, 0.67, 0.13, ...]` |
| B: "I forgot my password. How do I change it?" | `[0.79, 0.24, 0.65, 0.16, ...]` |
| C: "What is the weather in Pune today?" | `[0.12, 0.87, 0.09, 0.72, ...]` |

- Key idea:
  - Similar meanings produce vectors that point in similar directions.
  - Different meanings produce vectors that point in different directions.
- These vectors are illustrative. Real embeddings have hundreds or thousands of dimensions.

### d. A 2D analogy: height and weight

- Forget AI for a second. If you plot people by height and weight, people of similar build end up close together on the chart.
- Embeddings are the same idea, scaled up: real embeddings have 384, 768 or even 3072 dimensions, far more than we can draw. The principle is identical: similar → close, different → far.

### e. Why so many dimensions?

- Meaning is rich. Two words can be similar in many ways at once: topic, tone, formality, language, sentiment.
- Each dimension captures a different axis of similarity. 768 isn't arbitrary; it's enough to separate millions of distinct ideas.
- More dimensions means more information, but also more storage space.

### f. Embedding math actually works

- Trained on enough text, vectors carry real relationships you can do arithmetic on:
  **king − man + woman ≈ queen**

---

## 4. Cosine Similarity

### a. What it measures

- Cosine similarity measures the **angle between two vectors**: how much they point in the same direction.
- It measures direction only. The range is −1 to 1.

![Dot product and cosine similarity: cos θ = (a · b) / (|a| |b|); a small angle gives cos θ close to 1, about 90° gives about 0, about 180° gives close to −1](images/cosine_similarity_formula.png)

### b. Reading the score

| Cosine score | Interpretation |
|---|---|
| Close to +1 | Very similar direction |
| Around 0 | Little directional similarity |
| Close to −1 | Opposite direction |

- Note: these are geometric interpretations. Real embedding models don't necessarily give a useful negative score for unrelated text.

### c. Why it matters in RAG and AI agents

- Imagine a chatbot that answers questions from company documentation. Semantic search finds the right document even when the user's words differ from the document's words (see [6c](#c-example-semantic-search-in-a-chatbot)).

---

## 5. Vector Databases

### a. Options

- **Pinecone:** used in production SaaS; good for scalability.
- **ChromaDB:** used for POCs; runs locally and holds up to about 10 million vectors.

### b. How they search fast: HNSW

- HNSW = **Hierarchical Navigable Small World**.
- It's the index that makes searching vectors very quick.

---

## 6. How RAG Works

### a. Two phases (don't confuse them)

- **Phase 1: Indexing** (offline, done once)
  - Read your documents → break them into chunks → turn each chunk into numbers (an embedding) → store them in a vector database.
  - Slow, but only redone when the documents change.
- **Phase 2: Querying** (online, on every question)
  - Turn the question into numbers → find the nearest chunks in the database using cosine similarity → paste them into the prompt with the user's question → the LLM answers.
  - Milliseconds per query.

### b. The flow

**Question** (the user types it) ➜ **Search** (find relevant chunks) ➜ **Stuff** (add the chunks to the prompt) ➜ **LLM** (answers using them) ➜ **Answer + source citation**

### c. Example: semantic search in a chatbot

- The user asks: "How do I recover access to my account?"
- The **embedding model** converts the question into a vector.
- The **vector database** searches for documents with similar vectors.
- The relevant document is retrieved: "Password reset and account recovery procedure."
- The **LLM** generates an answer, using the retrieved document as context.

### d. Why break documents into chunks

- RAG breaks everything into small parts and stores them in the database, so it's easier to find the relevant chunks and the answer.
- You might need only a small section of a whole document: the information may be in just 2–3 chunks.
- Only those chunks are sent to the LLM.

---

## 7. Chunking Strategies

**Chunking** means breaking documents into pieces before they are added to the RAG system. Each chunk is then converted into an embedding and stored in the vector database.

### a. Fixed size

- A blind character count, with no respect for words, sentences or paragraphs.
- Chunks get split mid-word and mid-sentence, so context gets fragmented.
- Cheap to write (one for-loop), but bad for retrieval. **Prototypes only.**

### b. Recursive

- The same character budget, but far cleaner cuts: splits at paragraph breaks first, then sentences, then words.
- Keeps at least a paragraph together if possible, otherwise sentences, otherwise words. Almost nothing is split mid-thought.
- This is LangChain's `RecursiveCharacterTextSplitter`, **the safe default for about 90% of RAG apps.**

### c. Semantic

- Chunks are shaped by meaning, not size. All tech sentences join one chunk, all climate sentences another, all food sentences a third.
- Sizes vary widely, and that's the point.
- Best when topic shifts matter more than uniform length. Slower, because every sentence is embedded first.

### d. Structure-based

- Looks at the headers and keeps all text under a header together: each `##` section becomes its own chunk, with the header attached to its content.
- Markdown, HTML and code already have a natural structure, so use it.
- Unbeatable for docs, wikis and source code: the author already told you how to split.

### e. The recall vs precision tradeoff

- **Big chunks** → high recall (the answer is probably in there), but low precision (lots of fluff around it).
- **Small chunks** → high precision (the chunk is exactly the answer), but low recall (the relevant part might be split across two chunks and you only retrieved one).
- Most teams tune chunk size first when improving a RAG system.

### f. Chunk overlap (`chunk_overlap`)

- If the answer sits exactly on a chunk boundary, you could miss it.
- An overlap of 50–100 characters makes sure every sentence appears in full in at least one chunk. Cheap insurance.

---

## 8. Reranking: Two-Stage Retrieval

### a. The problem: the top 5 from vector search aren't always the best 5

- Embedding similarity is fast, but sometimes ranks shallow word matches above deep semantic matches.
- Example: the query "How bad was COVID-19?" may match a user's comment "COVID-19 was really bad". That gets sent to the LLM, and you get a bad answer.
- The fix is **two-stage retrieval**: a fast first pass to narrow down, then a slow, accurate pass to pick the real winners.

### b. Analogy: hiring for one role with 1,000 applicants

- You can't interview 1,000 people; it would take a year.
- So you do two passes: a fast résumé scan to shortlist 25, then a real 30-minute interview with each of those 25.
- The bi-encoder and the cross-encoder are exactly these two passes.

### c. Bi-encoder (the résumé scan)

- Reads the query and the document **separately**, turns each into a vector, then compares the two vectors with cosine similarity.
- The encoder never sees them together; it judges each one alone.
- **Fast:** under 10 ms across millions of documents.
- **Pre-computable:** encode all your documents once and store them; only the query is encoded at runtime.
- **Shallow:** misses subtle relevance, because the model never compares query and document side by side.
- → Use it to grab the top 50–100 candidates.

### d. Cross-encoder (the 30-minute interview)

- Feeds the query and the document into **one transformer together**, so the model attends to both at once, then outputs a single relevance score.
- The model can compare them token by token, weigh trade-offs and spot nuance.
- The query is passed with each candidate document, one pair at a time (for example 25 pairs). This is **reranking**.
- **Much more accurate:** sees the query↔document word interactions directly.
- **Slow:** a full transformer run for every (query, document) pair.
- **Not pre-computable:** each score is specific to its pair, so nothing can be cached.
- → Use it to rerank those 50 down to the top 3.

---

## 9. Hybrid Search: Keywords + Meaning

### a. The problem: sometimes you need the exact word

- Pure semantic search ignores keywords. Ask "What's the price of SKU-4429?" and the embedding doesn't care about that specific code; it just sees "price" and "product".
- For codes, names, IDs and dates, keyword search beats semantic search easily.
- The fix isn't to pick one: **use both**, because they have very different strengths.

### b. Analogy: two librarians with different superpowers

- One librarian is a literalist who lives for exact words. The other is a philosopher who lives for meaning.
- Send your query to the right one and you get great results. Send it to both and merge their rankings, and you get the best of both. That's **hybrid search**.

### c. Librarian A: BM25 (keyword search, the literalist)

- Obsessed with exact words. Type "SKU-4429" or "Article 21" and she finds every document containing those exact characters.
- But ask for "running shoes" and she skips the document titled "marathon footwear": different words, same meaning.
- Brilliant at: product codes, SKUs, model numbers, version strings, proper nouns, dates, legal references, technical jargon.
- Blind to: synonyms, paraphrase, intent. Words are just characters to her.
- → Catches what vector search misses.

### d. Librarian B: vector search (semantic search, the philosopher)

- Obsessed with meaning. Ask for "running shoes" and she finds "marathon footwear", "jogging trainers", even "sneakers for athletes".
- But ask for "SKU-4429" and she shrugs: random letters and numbers are just noise to her.
- Brilliant at: natural-language questions ("what's this about?"), fuzzy queries, paraphrase, multilingual matching.
- Blind to: exact codes, IDs and technical strings, which get lost in the averages.
- → Catches what BM25 misses.

---

## 10. Homework

### a. Build a course-repository RAG

- Create a RAG over all the HTML files provided for the course.
