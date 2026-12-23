from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv
from print_helpers import show_question, show_found_chunks, show_context, show_chain
load_dotenv()

model = ChatOpenAI(model="gpt-4o-mini", temperature=0)

prompt = ChatPromptTemplate.from_template("""
You are a helpful PDF assistant. Answer the question using ONLY the context below.
If the context doesn't contain the answer, say "I couldn't find that in the document."
After your answer, list the page numbers you used as: Sources: page X, page Y.

Context:
{context}

Question: {question}
""")

def ask(db, question):
    show_question(question)

    # ① RETRIEVE: embed the question and fetch the 4 closest chunks from Chroma.
    chunks  = db.similarity_search(question, k=4)
    show_found_chunks(chunks, k=4)

    # ② CONTEXT: join the chunks into one string, each tagged with its page
    #    number (PyPDFLoader counts from 0, so +1) so the LLM can cite sources.
    context = "\n\n".join(
        f"[page {c.metadata['page']+1}] {c.page_content}" for c in chunks)
    show_context(context, chunks)

    # ③ CHAIN: prompt | model. The prompt fills {context} and {question},
    #    then the filled-in messages flow into the LLM.
    chain = prompt | model
    show_chain(chain, prompt)

    return chain.invoke({"context": context, "question": question}).content