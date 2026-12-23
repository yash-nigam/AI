"""Print helpers: one function per step, so the main flow stays clean.
- build_index.py (indexing a PDF):   show_start ... show_done
- ask.py         (answering a question): show_question, show_found_chunks,
                                         show_context, show_chain
- app.py         (the Gradio app):    show_app_start, show_upload_received,
                                      show_upload_done, show_chat_turn,
                                      show_chat_blocked, show_chat_done"""

import os


def preview(text, width=100):
    """Flatten newlines and cut long text so it fits on one line."""
    text = " ".join(text.split())
    return text if len(text) <= width else text[:width] + "..."


def show_start(pdf_path):
    print(f"\n[BUILD INDEX] Indexing PDF: {os.path.basename(pdf_path)}")


def show_pages(pages):
    total_chars = sum(len(p.page_content) for p in pages)
    print(f"\n[1] LOADED  {len(pages)} pages -> a {type(pages).__name__} of {type(pages[0]).__name__ if pages else 'nothing'} "
          f"| {total_chars} characters in total")
    if pages:
        print(f"   page 1 | metadata={pages[0].metadata} | {len(pages[0].page_content)} chars "
              f"| {preview(pages[0].page_content)}")


def show_splitter(splitter):
    print(f"\n[2] SPLITTER {type(splitter).__name__} | chunk_size={splitter._chunk_size} chars "
          f"| chunk_overlap={splitter._chunk_overlap} chars | split order: paragraphs -> lines -> words")


def show_chunks(pages, chunks, how_many=3):
    sizes = [len(c.page_content) for c in chunks]
    print(f"\n[3] CHUNKED {len(pages)} pages -> {len(chunks)} chunks "
          f"| size min={min(sizes, default=0)} avg={sum(sizes) // max(len(sizes), 1)} max={max(sizes, default=0)} chars")
    for i, c in enumerate(chunks[:how_many], 1):
        page = c.metadata.get("page", 0) + 1          # PyPDFLoader counts pages from 0
        print(f"   chunk {i} | page={page} | {len(c.page_content)} chars | {preview(c.page_content, 80)}")
    if len(chunks) > how_many:
        print(f"   ... and {len(chunks) - how_many} more chunks")


def show_embedder(embedder):
    dim = len(embedder.embed_query("test"))
    print(f"\n[4] EMBEDDER {type(embedder).__name__} | model={embedder.model_name} "
          f"| every chunk becomes a vector of {dim} numbers")


def show_db(db):
    print(f"\n[5] STORED  {db._collection.count()} vectors in {type(db).__name__} "
          f"| collection={db._collection.name} | in memory (lost when the app stops)")


def show_done(chunks):
    print(f"\n[BUILD INDEX] Done: the PDF is searchable. Questions will be matched against these "
          f"{len(chunks)} chunks.")


# ---------------------------------------------------------------------------
# ask.py helpers
# ---------------------------------------------------------------------------

def show_question(question):
    print(f"\n[ASK] Question: {question}")


def show_found_chunks(chunks, k):
    pages = sorted({c.metadata.get("page", 0) + 1 for c in chunks})   # PyPDFLoader counts pages from 0
    print(f"\n[1] FOUND   {len(chunks)} chunks (asked for top k={k}, closest by vector similarity) "
          f"| from pages {pages}")
    for i, c in enumerate(chunks, 1):
        page = c.metadata.get("page", 0) + 1
        print(f"   chunk {i} | page={page} | {len(c.page_content)} chars | {preview(c.page_content, 80)}")


def show_context(context, chunks):
    print(f"\n[2] CONTEXT {type(context).__name__} of {len(context)} chars "
          f"| {len(chunks)} chunks joined by blank lines, each tagged [page N] so the LLM can cite it")
    print(f"   starts with: {preview(context, 120)}")


def show_chain(chain, prompt):
    steps = " -> ".join(type(s).__name__ for s in chain.steps)
    model = chain.steps[-1]
    print(f"\n[3] CHAIN   {type(chain).__name__}: {steps} "
          f"| prompt fills {prompt.input_variables} | model={model.model_name} temperature={model.temperature}")


# ---------------------------------------------------------------------------
# app.py helpers
# ---------------------------------------------------------------------------

def show_app_start(share):
    print(f"\n[APP] Starting 'Chat with your PDF' | public share link={'ON (anyone with the URL can use it)' if share else 'OFF'} "
          f"| Gradio prints the URL(s) below")


def show_upload_received(pdf_path, replacing):
    size_kb = os.path.getsize(pdf_path) / 1024
    action = "replaces the previously indexed PDF" if replacing else "first PDF of this session"
    print(f"\n[APP] Upload received: {os.path.basename(pdf_path)} | {size_kb:.1f} KB | {action}")


def show_upload_done(db, seconds):
    print(f"\n[APP] Indexing finished in {seconds:.1f}s | {db._collection.count()} chunks ready "
          f"| this slow step runs once per PDF")


def show_chat_turn(turn, message, history):
    print(f"\n[APP] Chat turn {turn} | message: {preview(message, 80)} "
          f"| {len(history)} earlier messages in history (not sent to the LLM, each question is answered on its own)")


def show_chat_blocked():
    print("\n[APP] Chat blocked: no PDF indexed yet, asked the user to upload one")


def show_chat_done(answer, seconds):
    print(f"\n[APP] Answer returned in {seconds:.1f}s | {len(answer)} chars | {preview(answer, 80)}")
