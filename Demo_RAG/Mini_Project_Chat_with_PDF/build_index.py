# pip install langchain langchain-openai langchain-chroma langchain-huggingface \
#             langchain-community pypdf sentence-transformers gradio python-dotenv

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
import uuid

from print_helpers import (show_start, show_pages, show_splitter, show_chunks,
                           show_embedder, show_db, show_done)


# ---------------------------------------------------------------------------
# Main flow
# ---------------------------------------------------------------------------

def build_index(pdf_path):
    show_start(pdf_path)

    # ① READ: PyPDFLoader turns every PDF page into one LangChain Document
    #    (page_content = the page's text, metadata = source file + page number).
    pages    = PyPDFLoader(pdf_path).load()
    show_pages(pages)

    # ② SPLITTER: a recipe for cutting text, It tries to
    #    split at paragraphs first, then lines, then words, so chunks stay
    #    readable. Overlap repeats the last 100 chars at the start of the next
    #    chunk, so a sentence on a boundary is never lost.
    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
    show_splitter(splitter)

    # ③ CHUNK: apply the splitter to every page. Each chunk keeps its page's
    #    metadata, which is how ask.py can later cite page numbers.
    chunks   = splitter.split_documents(pages)
    show_chunks(pages, chunks)

    # ④ EMBEDDER: a local model that turns any text into a vector (list of
    #    numbers) capturing its meaning. Downloaded once, then cached.
    embedder = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    show_embedder(embedder)

    # ⑤ STORE: embed every chunk and save (vector + text + metadata) in Chroma.
    #    In-memory store; a fresh collection name per PDF so a new upload
    #    never mixes with chunks from a previously uploaded PDF.
    db       = Chroma.from_documents(chunks, embedder,
                                     collection_name=f"pdf_{uuid.uuid4().hex}")
    show_db(db)

    show_done(chunks)
    return db
