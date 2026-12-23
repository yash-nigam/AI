import time
import gradio as gr
from build_index import build_index
from ask import ask
from print_helpers import (show_app_start, show_upload_received, show_upload_done,
                           show_chat_turn, show_chat_blocked, show_chat_done)

SHARE = True                            # True = also create a public link (anyone with the URL can use it)

state = {"db": None, "turn": 0}         # ① remember the index (and a turn counter) across turns

def upload(pdf):
    # Gradio 4+ passes a file path string; older versions pass a file object
    pdf_path = pdf if isinstance(pdf, str) else pdf.name
    show_upload_received(pdf_path, replacing=state["db"] is not None)

    start = time.time()
    state["db"] = build_index(pdf_path)   # ② re-index whenever a new PDF arrives
    show_upload_done(state["db"], time.time() - start)

    return "✅ PDF indexed! Ask me anything about it."

def chat(message, history):
    state["turn"] += 1
    show_chat_turn(state["turn"], message, history)

    if state["db"] is None:
        show_chat_blocked()
        return "Please upload a PDF first 📄"

    start = time.time()
    answer = ask(state["db"], message)
    show_chat_done(answer, time.time() - start)
    return answer

with gr.Blocks(title="📄 Chat with your PDF") as demo:
    gr.Markdown("## 📄 Chat with your PDF (powered by RAG)")
    pdf    = gr.File(label="Upload a PDF", file_types=[".pdf"])
    status = gr.Markdown()
    pdf.upload(upload, inputs=pdf, outputs=status)
    gr.ChatInterface(fn=chat)

show_app_start(share=SHARE)
demo.launch(share=SHARE)
