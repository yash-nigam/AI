import re
from pathlib import Path

import numpy as np
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
    SentenceTransformersTokenTextSplitter,
)
from sentence_transformers import SentenceTransformer

# Load the sample document (same folder as this script)
doc_path = Path(__file__).parent / "chunking_sample_document.md"
your_long_document = doc_path.read_text(encoding="utf-8")


def show(name, how, params, chunks):
    """Print how the strategy works, its parameters, chunk count and chunk sizes."""
    print(f"\n{name}: {len(chunks)} chunks")
    print(f"   how it works : {how}")
    print(f"   parameters   : {params}")
    print(f"   sizes (chars): {[len(c) for c in chunks]}")


# ---------------------------------------------------------------------------
# 1. FIXED-SIZE CHUNKING
#    Cut every N characters, no matter what. Simplest method.
#    Problem: it can cut a word or sentence in half.
# ---------------------------------------------------------------------------
def fixed_size_chunks(text, size=800, overlap=200):
    step = size - overlap
    return [text[i:i + size] for i in range(0, len(text), step)]


fixed_params = {"size": 800, "overlap": 200}
show("1. Fixed-size",
     "Cuts the text every `size` characters, no matter where words or sentences end.",
     fixed_params, fixed_size_chunks(your_long_document, **fixed_params))


# ---------------------------------------------------------------------------
# 2. RECURSIVE CHUNKING  (the most common default in RAG)
#    Tries to split on paragraphs first, then lines, then sentences, then words,
#    so chunks stay under the size limit without cutting text mid-thought.
# ---------------------------------------------------------------------------
recursive_params = {
    "chunk_size": 800,     # aim for ~800 chars per chunk
    "chunk_overlap": 200,  # adjacent chunks share 200 chars (context glue)
}
splitter = RecursiveCharacterTextSplitter(**recursive_params)
show("2. Recursive",
     "Splits on paragraphs first, then lines, then sentences, then words, until every chunk fits under `chunk_size`.",
     recursive_params, splitter.split_text(your_long_document))


# ---------------------------------------------------------------------------
# 3. SENTENCE-BASED CHUNKING
#    Split into sentences, then pack whole sentences into a chunk
#    until it reaches the size limit. A sentence is never cut in half.
# ---------------------------------------------------------------------------
def sentence_chunks(text, max_chars=800):
    sentences = re.split(r"(?<=[.!?])\s+|\n\n+", text)
    chunks, current = [], ""
    for s in sentences:
        if current and len(current) + len(s) > max_chars:
            chunks.append(current.strip())
            current = ""
        current += s + " "
    if current.strip():
        chunks.append(current.strip())
    return chunks


sentence_params = {"max_chars": 800}
show("3. Sentence-based",
     "Splits the text into sentences and packs whole sentences into a chunk until it reaches `max_chars`.",
     sentence_params, sentence_chunks(your_long_document, **sentence_params))


# ---------------------------------------------------------------------------
# 4. STRUCTURE-BASED (MARKDOWN HEADER) CHUNKING
#    Use the document's own headings (#, ##, ###) as chunk boundaries.
#    Each chunk = one section, and we keep its headings as metadata,
#    which is very useful for citing sources in a RAG answer.
# ---------------------------------------------------------------------------
md_params = {"headers_to_split_on": [("#", "h1"), ("##", "h2"), ("###", "h3")]}
md_splitter = MarkdownHeaderTextSplitter(**md_params)
md_docs = md_splitter.split_text(your_long_document)
show("4. Markdown-header",
     "Starts a new chunk at every heading (#, ##, ###), so each chunk is one section of the document.",
     md_params, [d.page_content for d in md_docs])


# ---------------------------------------------------------------------------
# 5. TOKEN-BASED CHUNKING
#    Models read TOKENS, not characters. all-MiniLM-L6-v2 can read at most
#    256 tokens; anything beyond that is silently ignored. This splitter
#    counts tokens with the SAME model's tokenizer so no text gets lost.
# ---------------------------------------------------------------------------
token_params = {
    "model_name": "sentence-transformers/all-MiniLM-L6-v2",
    "tokens_per_chunk": 128,
    "chunk_overlap": 20,
}
token_splitter = SentenceTransformersTokenTextSplitter(**token_params)
show("5. Token-based",
     "Counts tokens with the embedding model's own tokenizer and cuts every `tokens_per_chunk` tokens.",
     token_params, token_splitter.split_text(your_long_document))


# ---------------------------------------------------------------------------
# 6. SEMANTIC CHUNKING
#    Split by MEANING instead of size:
#      a) break the text into paragraphs
#      b) embed each paragraph
#      c) compare each paragraph with the next one
#      d) where the similarity drops sharply, the topic changed -> start new chunk
# ---------------------------------------------------------------------------
model = SentenceTransformer("all-MiniLM-L6-v2")


def semantic_chunks(text, break_percent=25):
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    vectors = model.encode(paragraphs, normalize_embeddings=True)

    # similarity between paragraph i and paragraph i+1
    sims = [float(np.dot(vectors[i], vectors[i + 1])) for i in range(len(vectors) - 1)]

    # break at the lowest `break_percent`% of similarities (biggest topic changes)
    threshold = np.percentile(sims, break_percent)

    chunks, current = [], [paragraphs[0]]
    for i, sim in enumerate(sims):
        if sim < threshold:
            chunks.append("\n\n".join(current))
            current = []
        current.append(paragraphs[i + 1])
    chunks.append("\n\n".join(current))
    return chunks


semantic_params = {"break_percent": 25}
show("6. Semantic",
     "Embeds each paragraph and starts a new chunk where neighbouring paragraphs are least similar (the topic changes).",
     semantic_params, semantic_chunks(your_long_document, **semantic_params))
