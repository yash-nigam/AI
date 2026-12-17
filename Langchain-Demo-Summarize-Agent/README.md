# AI Engineering · Class 2 — LangChain & Your First Agent

This folder has six small Python programs. Each one shows a single idea:

1. **Web scraping**: turn a URL into plain text (`scraper.py`)
2. **LangChain chains**: `prompt | model | parser` (`summarizer_langchain.py`)
3. **Conversation memory**: re-send past messages (`memory_demo.py`, `memory_chat.py`)
4. **Tool-using agents**: the LLM decides when to call a Python function (`agent.py`)
5. **A chat UI**: the agent in a Gradio web app (`app.py`)

Each file runs on its own. None of them has a `def main()`. Instead, the code that
runs first is either the `if __name__ == "__main__":` block or the top-level code
of the script. This README calls that the **entry point**.

---

## 1. Folder layout

```
Langchain-Demo-Summarize-Agent/
├── .env.example            # template for your API key  -> copy to .env
├── .gitignore              # keeps .env, venv/, __pycache__ out of git
├── requirements.txt        # Python dependencies
├── scraper.py              # URL -> clean page text              (no AI)
├── summarizer_langchain.py # scraper + LangChain chain -> summary
├── memory_demo.py          # memory with hard-coded history
├── memory_chat.py          # memory that grows in an interactive loop
├── agent.py                # OpenAI tool-calling agent (get_price tool)
└── app.py                  # Gradio chat UI wrapped around agent.py
```

---

## 2. Big picture: how the files connect

```mermaid
flowchart LR
    subgraph Config
        ENV[".env<br/>OPENAI_API_KEY"]
        REQ["requirements.txt"]
    end

    subgraph "LangChain track"
        SCR["scraper.py<br/>fetch_website_contents()"]
        SUM["summarizer_langchain.py<br/>summarize()"]
        MD["memory_demo.py"]
        MC["memory_chat.py"]
    end

    subgraph "Agent track (raw OpenAI SDK)"
        AG["agent.py<br/>agent(), get_price()"]
        APP["app.py<br/>Gradio ChatInterface"]
    end

    OPENAI[("OpenAI API<br/>gpt-4o-mini")]
    WEB[("Any website")]

    SUM -- "import" --> SCR
    APP -- "import" --> AG
    SCR -- "HTTP GET" --> WEB
    SUM --> OPENAI
    MD --> OPENAI
    MC --> OPENAI
    AG --> OPENAI
    ENV -. "load_dotenv()" .-> SUM & MD & MC & AG
```

Only two files import from other files in this folder:

| Importer | Imports | From |
|----------|---------|------|
| `summarizer_langchain.py` | `fetch_website_contents` | `scraper.py` |
| `app.py` | `agent` | `agent.py` |

Keep these files in the same folder so the imports work.

If the diagram does not render in your viewer, here is the same thing in plain text:

```
                 ┌──────────────┐  HTTP GET   ┌─────────────┐
                 │  scraper.py  │ ──────────► │  website    │
                 └──────▲───────┘             └─────────────┘
                        │ import
          ┌─────────────┴────────────┐
          │ summarizer_langchain.py  │──┐
          └──────────────────────────┘  │
          ┌──────────────────────────┐  │      ┌──────────────────┐
          │ memory_demo.py           │──┼────► │   OpenAI API     │
          └──────────────────────────┘  │      │   gpt-4o-mini    │
          ┌──────────────────────────┐  │      └──────────────────┘
          │ memory_chat.py           │──┤               ▲
          └──────────────────────────┘  │               │
          ┌──────────────────────────┐  │               │
          │ agent.py                 │──┘───────────────┘
          └──────────▲───────────────┘
                     │ import
          ┌──────────┴───────────────┐
          │ app.py  (Gradio UI)      │ ◄──── browser / public share link
          └──────────────────────────┘

   .env ──(load_dotenv)──► every file that talks to OpenAI
```

---

## 3. One-time setup

```bash
# 1. create & activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. install dependencies
pip install -r requirements.txt

# 3. add your key
cp .env.example .env            # Windows: copy .env.example .env
#    then open .env and paste your real OpenAI key after OPENAI_API_KEY=
```

You can get a key at https://platform.openai.com/api-keys. Your account needs a small amount of billing credit.

### Support files

| File | Purpose |
|------|---------|
| `.env.example` | Template that shows the variable you need (`OPENAI_API_KEY`). It also has an optional `GROQ_API_KEY`, which no file here uses yet. |
| `.env` | Your real key; you create it. `load_dotenv()` reads it into environment variables, and both `OpenAI()` and `ChatOpenAI()` pick up `OPENAI_API_KEY` from there automatically. |
| `.gitignore` | Stops `.env`, `venv/`, `__pycache__/` and `*.pyc` from being committed. |
| `requirements.txt` | `openai`, `langchain`, `langchain-openai`, `gradio`, `requests`, `beautifulsoup4`, `python-dotenv`. |

---

## 4. File by file: what each one does and how it runs

### 4.1 `scraper.py`: URL → readable text (no AI)

**Purpose:** download a web page and strip it down to plain text that an LLM can read.

**Contents:**
- `HEADERS`: browser-like request headers (User-Agent, Accept, Accept-Language), so sites don't reject the request as a bot.
- `fetch_website_contents(url)`: the only function.

**How it runs** (`python scraper.py`):

```mermaid
flowchart TD
    A["Entry point:<br/>if __name__ == '__main__'"] --> B["fetch_website_contents('https://anthropic.com')"]
    B --> C{"URL starts with<br/>http:// or https:// ?"}
    C -- No --> D["Prepend 'https://'"]
    C -- Yes --> E
    D --> E["requests.get(url, headers=HEADERS, timeout=15)"]
    E --> F{"Request OK?<br/>raise_for_status()"}
    F -- "RequestException" --> G["return 'Could not fetch the website. Error: ...'"]
    F -- OK --> H["BeautifulSoup(html, 'html.parser')"]
    H --> I["Read &lt;title&gt; or 'No title found'"]
    I --> J["Remove script, style, nav, footer,<br/>header, img, input tags (decompose)"]
    J --> K["soup.get_text(separator='\\n', strip=True)"]
    K --> L["return 'Title: ...\\n\\nPage contents:\\n...'"]
    L --> M["print first 500 characters"]
```

Errors are **returned as a string**, not raised. Whoever calls the function, such as the summarizer, always gets text back.

---

### 4.2 `summarizer_langchain.py`: website summarizer built as a LangChain chain

**Purpose:** rebuild the Class 1 summarizer with LangChain's building blocks, joined by the `|` (pipe) operator.

**What runs when the module loads (top level):**
1. `load_dotenv()` loads the API key.
2. `prompt = ChatPromptTemplate.from_template("...{website}")` creates a reusable prompt with a `{website}` blank.
3. `model = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)` creates the LLM wrapper. The low temperature keeps summaries focused.
4. `parser = StrOutputParser()` turns the model's `AIMessage` into a plain `str`.
5. `chain = prompt | model | parser` joins the three steps into a pipeline.

**How it runs** (`python summarizer_langchain.py`):

```mermaid
sequenceDiagram
    participant Main as __main__
    participant S as summarize(url)
    participant Scr as scraper.fetch_website_contents
    participant P as ChatPromptTemplate
    participant M as ChatOpenAI (gpt-4o-mini)
    participant O as StrOutputParser

    Main->>S: summarize("https://anthropic.com")
    S->>Scr: fetch_website_contents(url)
    Scr-->>S: "Title: ...\n\nPage contents: ..."
    S->>P: chain.invoke({"website": text})
    P->>M: formatted chat messages
    M-->>O: AIMessage(content="...")
    O-->>S: plain string summary
    S-->>Main: summary
    Main->>Main: print(summary)
```

The `|` operator means "pass the output of the left step to the right step":

```
{"website": text} ──► prompt ──► [messages] ──► model ──► AIMessage ──► parser ──► "summary string"
```

---

### 4.3 `memory_demo.py`: memory, version 1 (hard-coded history)

**Purpose:** show that an LLM has **no memory of its own**. It only "remembers" what we send back to it with each request.

**Contents (all top level, no functions):**
1. `load_dotenv()` and `model = ChatOpenAI(model="gpt-4o-mini")`.
2. A prompt built with `ChatPromptTemplate.from_messages([...])`, which has:
   - a `system` message: "You are a friendly tutor."
   - `MessagesPlaceholder("history")`, a slot where the past messages are inserted
   - a `human` message `{question}`
3. `chain = prompt | model`. There is no parser here, so the result is an `AIMessage` and the code reads `.content` from it.
4. `history = [HumanMessage("My name is Aarav."), AIMessage("Hi Aarav!")]`, a conversation written by hand.
5. `chain.invoke({"history": history, "question": "What's my name?"})`.
6. The answer is printed. It should be something like "Your name is Aarav."

**How it runs** (`python memory_demo.py`):

```mermaid
flowchart TD
    A["Script start (top-level code)"] --> B["load_dotenv() + ChatOpenAI()"]
    B --> C["Build prompt:<br/>system → [history] → human {question}"]
    C --> D["chain = prompt | model"]
    D --> E["history = [Human 'My name is Aarav.', AI 'Hi Aarav!']"]
    E --> F["chain.invoke(history, 'What's my name?')"]
    F --> G["Final messages sent to OpenAI:<br/>1. system: friendly tutor<br/>2. human: My name is Aarav.<br/>3. ai: Hi Aarav!<br/>4. human: What's my name?"]
    G --> H["print(answer.content) → 'Your name is Aarav.'"]
```

---

### 4.4 `memory_chat.py`: memory, version 2 (history builds itself)

**Purpose:** the same idea as `memory_demo.py`, but as a real interactive chat. `history` starts empty and grows by two messages every turn.

**Contents:** the same setup as above, with a different system prompt ("Use the conversation history to stay consistent"), followed by a `while True` loop at the top level.

> Note: this file has **no** `if __name__ == "__main__":` guard. Importing it from another file would start the chat loop straight away. Only run it directly.

**How it runs** (`python memory_chat.py`):

```mermaid
flowchart TD
    A["Script start"] --> B["load_dotenv(), model, prompt, chain"]
    B --> C["history = []"]
    C --> D["print 'Chat with the bot...'"]
    D --> E["question = input('You: ')"]
    E --> F{"question is<br/>'quit' or 'exit'?"}
    F -- Yes --> Z["break → program ends"]
    F -- No --> G["chain.invoke({history, question}).content"]
    G --> H["print 'Bot: ' + answer"]
    H --> I["history.append(HumanMessage(question))"]
    I --> J["history.append(AIMessage(answer))"]
    J --> K["print history size (2, 4, 6, ...)"]
    K --> E
```

Each turn sends the **whole** conversation so far. That is how the bot stays consistent, and it is also why long chats cost more tokens.

---

### 4.5 `agent.py`: your first tool-using agent

**Purpose:** an LLM plus one tool plus a loop. The **model decides** whether to call the tool. This file uses the **plain OpenAI SDK** rather than LangChain, so you can see every step.

**Contents:**

| Piece | What it is |
|-------|------------|
| `load_dotenv()`, `client = OpenAI()` | Sets up the API client when the module loads |
| `PRICES` | A dict that stands in for a database: shoes 799, hat 399, bag 1420, shorts 1299, pants 1699 |
| `get_price(item)` | **The tool**: an ordinary Python function. It prints `🔧 tool called: ...` and returns `"₹<price>"`, or `"₹unknown"` if the item is missing (because it uses `.get`) |
| `tools` | The JSON schema that describes `get_price` to the model: its name, description and one required `item` string |
| `agent(user_message)` | The agent loop (see below) |

**How it runs** (`python agent.py`):

The entry point calls `agent()` twice:
1. `agent("How much are the shoes?")`: the tool is used and the answer contains ₹799.
2. `agent("Hi! What can you help with?")`: no tool is needed, so the model just chats.

**What happens inside `agent()`:**

```mermaid
sequenceDiagram
    participant U as Caller
    participant A as agent()
    participant LLM as OpenAI gpt-4o-mini
    participant T as get_price()

    U->>A: "How much are the shoes?"
    A->>A: messages = [{role: user, ...}]
    A->>LLM: chat.completions.create(messages, tools)
    LLM-->>A: msg with tool_calls = [get_price({"item":"shoes"})]
    alt msg.tool_calls is not empty
        A->>A: messages.append(msg)
        loop for each tool call
            A->>A: args = json.loads(call.function.arguments)
            A->>T: get_price("shoes")
            T-->>A: "₹799"
            A->>A: messages.append({role: "tool", tool_call_id, content: "₹799"})
        end
        A->>LLM: chat.completions.create(messages)  (2nd call)
        LLM-->>A: "The shoes cost ₹799."
    else no tool call
        Note over A: first reply is already the answer
    end
    A-->>U: msg.content
```

The same logic as a block diagram:

```
 user msg ─► [LLM call #1 + tools menu] ─► tool_calls?
                                             │
                     ┌──── no ───────────────┴─────── yes ────┐
                     ▼                                        ▼
              return reply                for each call: parse JSON args
                                          → run get_price(item)
                                          → append {"role":"tool", ...}
                                                      │
                                                      ▼
                                          [LLM call #2 with tool results]
                                                      │
                                                      ▼
                                               return reply
```

Things to notice:
- There are three message roles: `user`, `assistant` (the `msg` that gets appended), and **`tool`**.
- `tool_call_id` links each tool result to the request it answers.
- The second call does **not** pass `tools`, so the agent does a single round of tool use. A full agent would keep looping until the model stops asking for tools.
- `agent()` keeps no memory between calls. Each call starts a new `messages` list.

---

### 4.6 `app.py`: the agent with a Gradio chat UI

**Purpose:** put a web chat interface in front of `agent.py`, with a public share link.

**Contents:**
- `from agent import agent`: importing `agent.py` runs its top-level code (`load_dotenv()`, `OpenAI()`, `PRICES`, `tools`). Its `__main__` block does **not** run, so the two demo questions are not asked.
- `chat(message, history)`: the callback Gradio calls on every message. It ignores `history` and returns `agent(message)`.
- `gr.ChatInterface(fn=chat, title="🛍️ Smart Shop Assistant", ...).launch(share=True)`: starts a local web server and also prints a temporary public `gradio.live` URL.

**How it runs** (`python app.py`):

```mermaid
flowchart TD
    A["python app.py"] --> B["import gradio"]
    B --> C["from agent import agent<br/>(runs agent.py top level:<br/>load_dotenv, OpenAI client, PRICES, tools)"]
    C --> D["gr.ChatInterface(fn=chat, ...)"]
    D --> E[".launch(share=True)<br/>local URL + public link printed"]
    E --> F["Server waits for browser messages"]
    F --> G["User types a message in the browser"]
    G --> H["Gradio calls chat(message, history)"]
    H --> I["agent(message) → OpenAI (+ get_price if needed)"]
    I --> J["Reply string shown in chat window"]
    J --> F
```

Homework hint from the code: pass Gradio's `history` into `agent()` and add it to `messages`. That gives the shop assistant memory, using the same technique as `memory_chat.py`.

---

## 5. End-to-end request flow (app.py)

This is the full path of one question asked in the web UI:

```mermaid
flowchart LR
    U["👤 Browser:<br/>'price of bag?'"] --> G["Gradio server<br/>(app.py)"]
    G --> C["chat(message, history)"]
    C --> A["agent(message)<br/>(agent.py)"]
    A --> L1["OpenAI call #1<br/>with tools schema"]
    L1 -->|"tool_call: get_price('bag')"| T["get_price → PRICES dict<br/>'₹1420'"]
    T --> L2["OpenAI call #2<br/>with tool result"]
    L2 -->|"'The bag costs ₹1420.'"| A
    A --> C --> G --> U
```

---

## 6. What to run, in class order

| # | File | Concept | Command | Interactive? |
|---|------|---------|---------|--------------|
| 1 | `scraper.py` | Scraping (Class 1 helper) | `python scraper.py` | No |
| 2 | `summarizer_langchain.py` | `prompt \| model \| parser` | `python summarizer_langchain.py` | No |
| 3 | `memory_demo.py` | Memory = re-sending history | `python memory_demo.py` | No |
| 4 | `memory_chat.py` | Memory that grows each turn | `python memory_chat.py` | Yes, type `quit` to exit |
| 5 | `agent.py` | LLM + tool + loop | `python agent.py` | No |
| 6 | `app.py` | Agent with a web UI | `python app.py` | Yes, in the browser; press `Ctrl + C` to stop |

---

## 7. Notes

- Every file uses the low-cost `gpt-4o-mini` model.
- **LangChain vs raw SDK:** the summarizer and memory files use LangChain (`ChatOpenAI`, prompt templates, `|`). The agent uses the `openai` package directly, so the tool-calling steps are visible. LangChain also has its own agent and tool helpers, which do the same thing with less code.
- `share=True` creates a public link. Anyone with the link can use your agent, and the usage is billed to your API key. Stop the app with `Ctrl + C` when you are done.
- Never commit `.env`. The included `.gitignore` already ignores it.
