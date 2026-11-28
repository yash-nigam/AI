# Learning Notes

## 1. Goal: Learning AI Features Through Real-World Problems

- Identify problems and solve them using the features of AI
- Learn multiple features of AI by solving real-world problems

## 2. The LLM API Is Stateless

- Since the LLM API is stateless and does not remember the previous question, we need to include all previous conversation history (the messages of the user and the responses of the assistant) in every subsequent API call, so that the LLM has context and the conversation is meaningful

## 3. Problems With Sending the Entire Conversation History

- Including the entire conversation history in every API call creates the following problems:
  - The message content of the API call doubles on every turn
  - We are charged more as more tokens are passed
  - Since the input data has increased, the accuracy of the LLM reduces
  - There is a latency issue
  - The limit can be breached

## 4. Persisting the Conversation

- The conversation history with the LLM will be lost if it is not saved to disk
- Hence, the conversation history must be saved to disk
- A persistence layer needs to be added

## 5. Database Design

- Store each message (role and message) as one row in a database table
- There can be multiple conversations that I want to continue in parallel
- There can be a set of messages per conversation
- Tables: `messages` table and `conversations` table
- There will be a conversation ID as a foreign key in the `messages` table

## 6. The `/chat` Endpoint Flow

- In the `/chat` endpoint, we will add a `conversation_id` parameter
- If no conversation ID is passed, a new conversation ID is created, and all messages of this conversation will use that ID
- Insert the user-provided prompt or message into the `messages` table along with the new conversation ID
- After inserting, read all the messages from the `messages` table into a conversation history array, as we need to pass the entire history to the API

## 7. Tracking Token Usage

- An additional problem that comes up is the number of tokens used per API call
- We need to know the exact number of tokens per API call to calculate the cost
- Keep track of tokens per message in a separate `tokens` field in the `messages` and `conversations` tables

## 8. Context and the Context Window

- As the number of messages in a conversation increases, they need to be summarized infrequently to keep the number of tokens per message low
- Both the user questions and the assistant responses for the entire conversation need to be passed in every LLM API call, hence the data (tokens) passed to the API doubles on every call
- This is also called context, and there is also a limit on the context window
- If the number of input + output tokens exceeds the context window, the response could be cut off midway

## 9. Context Management, Summarization, and Compaction

- Hence, AI engineering also involves context management, context summarization, or context compaction
- Summarization needs to be done in such a way that the unnecessary content is removed but the essence is kept, so that the LLM has the required past messages to create a relevant output

## 10. Storing the Summary

- Store the ID of the last message up to which the summary has been calculated
- Store the summary inside a separate table
  - The table stores the actual summary, the conversation ID, and the ID of the message up to which the summarization was done
- We need to know up to which message the summarization was done, so that we can send the summary plus the messages after it

## 11. Summarization Logic

- Whenever the user creates a new conversation, there is no past summary, as there is no message history
- As the user keeps typing messages and the assistant responds, the conversation history grows
- A threshold of 10 messages has been set
  - If a conversation reaches 10 consecutive messages, a summary is generated for those 10 messages
  - That summary is saved in the summary table along with the last message ID, which would be 10
- When the user types the 11th question, the LLM is not sent the entire history of 10 messages
  - It is sent only the summary of the first 10 messages and the 11th message
- Similarly, for the 12th message, it is sent the summary of the first 10 messages and the 2 newer messages
- In this way, we can keep a check on the growing token usage in a conversation

## 12. Reading a Document and Using It in the LLM

- While calling the LLM, we need to call it with the relevant text
- Whatever prompt we type needs to pick up the relevant chunk first
- Enrich the chunk with the relevant LLM
- All calls will be made from the LLM client
- In ChromaDB, we should store the actual data along with the embedding data, so that when an embedding match is found for a prompt, we can pull the actual text data for that match
- An LLM can also be used to chunk the files
  - It will keep all related chunks together, along with some duplication
  - Every chunk includes metadata
  - At the same time, every chunk should be independent
- We may not always want to read from ChromaDB, as the question may or may not really need a lookup in the policy file

---

## Assignment 1: Chatbot for Internal Company Documents

### Problem Statement

- How do we design a system (a chatbot for my internal company documents), and what is its high-level design?
- The documents are sitting in various locations: some in Confluence, some as PDFs, some as Word documents, and some in doc sites. How do we design a system for that?
- The total size is 50 GB
- How do we handle changes in documents and chunking, and where will the data be stored?
- What will the overall RAG pipeline look like, and what are the nuances?

### Requirements and Constraints

- After a change in any document, the change should appear within 24 hours at most
- We can use a hash to check whether a file has changed
- The maximum file size will be 5 GB, and the total will not be more than 50 GB
- The documents will not have images, but will have tables and formatting
- Pagination may be used to solve the 5 GB file problem
- Formatting is not guaranteed, so the prompt needs to be created accordingly
- The LLM also has a limit on the request body size

### Handling Tables

- There are also tables in the documents
  - Ask the LLM to summarize the table, or keep metadata on top
  - While querying, the descriptive data is used from the database
- My embedding engine does not allow searching based solely on a table
  - So, whenever you find a table, create a summary text for it, so that the table can be identified using the summary text or metadata
- If the metadata of a table is matched in the vector DB, we can retrieve the original table from the chunk and pass it back to the LLM

### Handling Images

- The same applies to images: create a text alternative for the image, so that the text is relevant to the image and search works
- We can pass the image back to the LLM
- The intent of embedding is to make search work perfectly

### Chunking Nuances

- Some data between two sections can be lost
- If the LLM is not able to chunk the last part of a section, those lines should be carried into the next chunk
- This smartness has to be added to the RAG pipeline so that we don't miss any data
- In order to chunk my data, I am using an LLM
  - That is a trade-off I am making
  - I am OK with spending on every chunking cycle, as long as my chunks are perfect and the consumer gets only the right information

### Vector Database and Embeddings

- The vector DB should scale based on the data size
- There are dedicated databases for embedding algorithms
- Just by searching "dog", I can find the photo of a dog
- The embedding algorithm needs to be language specific
- Media embeddings are completely different

### Open Questions

- Is it worth maintaining a RAG pipeline where the human effort is high if there is a low number of users?
- Can one table be one chunk?
- There can be cases where... *(incomplete note)*

---

## Assignment 2: Natural Language Questions over SQL Tables

- We have a SQL database with hundreds of tables, and someone asks a question in human language instead of SQL
- We have access to the DB and can run the query; we need a system that can do that
- There can be 2000 tables; we need an interface where a natural language question can be asked and answers can be given
- We do not always need a RAG system, as RAG has some fundamental problems
  - PageIndex is an alternative to RAG

---

## Assignment 3: Prompt Caching

- If most of the questions are common, their answers can be stored in advance instead of searching or querying for them every time, as each query requires an LLM call, which costs money
- How do we design the solution?
- I want to avoid LLM calls
- If a question matches a previous question to a certain extent, we can retrieve the top matching questions and get their answers
- Keep a note of relevant previously asked questions
- Another way to reduce the cost of the LLM is caching responses

### Semantic Prompt Caching

- Prompt caching should also be done semantically, meaning the user's prompt should be semantically matched against the history of prompts
- Use ChromaDB to store the embeddings of prompts and responses in a prompts table

### Conversation List in the UI

- All the conversations should be shown as a list in the left navigation bar of the UI
- Clicking on a conversation should load its history into the main UI as chat bubbles

---

## 13. Agents: Going Beyond Text

- An agent should not only generate and find text, but also perform additional operations and activities for me
- An LLM only does text prediction; it cannot take any action, it can only give information
- The LLM will tell us that an action needs to be performed
- The brain is borrowed from OpenAI, and the body is our own

## 14. Tool Calling

- The LLM recommends an activity through tool calling
- Tools are passed to the LLM with a name and a description, and the LLM replies with the name of the tool to call
- ChatGPT (the product) has tools, but the model itself does not have tools
- The flow:
  - The app executes the tool and passes the result back to the LLM
  - The result is passed back with the role `tool`
  - The tool call ID is important, as it is used to map the call to its result
  - Only the LLM can make the decision, as only it has the intelligence, and only it tells us which tool to use
- The responsibility of executing the tool is ours; we execute the tool and pass the result back to the LLM to decide whether the output is good
- The LLM can decide that a ticket needs to be created, based on reading the ticket conversation history and the policy document
- The entire conversation history is passed through the UI layer, the application layer, and the database
- The LLM recommends actions via tool calling, using the tools we have provided

## 15. Risks and Guardrails for Tools

- There are risks associated with tools, so guardrails should be built around them
- The LLM should not listen to overriding instructions
- Guardrails are also business rules around a tool
  - Example: do not create a new ticket if a ticket has already been created

## 16. Sequential Tool Calls

- What if a tool call suggests another tool call?
- Tool calls can be sequential, where the result of one tool call leads the LLM to request the next one

## 17. The Agent Loop

- We keep making tool calls until all the tool calls are finished
- Reasoning in a loop until the goal is achieved is called the agent loop

The LLM is the brain, and tools are the body.

---

## 18. Email Sending Capability

- Email sending capability via our chatbot
- Email sending is like a tool that the LLM can call

## 19. 24th October Overview

- **LLMs have no real-time knowledge.** A model cannot tell the current time or date, and it confidently gives stale answers because it relies on its training data.
- **LLMs are stateless.** Each API call must include the full conversation history, so the application has to resend everything every time.
- **Semantic caching saves tokens.** Before calling the LLM, the app checks whether a similar question was already answered and returns the stored response if so.
- **Caching should compare meaning, not text.** "What is your name" and "what's the name?" differ in wording but mean the same thing, so the cache compares embeddings rather than exact strings.
- **Cache lookups need guardrails.** Use only the top-1 match, and only when its distance is below a set threshold. Otherwise, irrelevant cached answers get returned.
- **Cached answers are stored separately.** The cache lives in its own vector collection (for example, in ChromaDB), separate from the policy documents, and each entry holds the prompt embedding and the response.
- **Early cache bugs.** The lookup was querying with the raw prompt text instead of its embedding, and collection names were unclear.
- **Architecture.** The UI talks to a FastAPI backend, which uses a vector database, a SQL database, and an LLM "intelligence layer."
- **The LLM is only a brain.** It can recommend actions and output text, but it cannot perform any action itself. The application must execute everything.
- **Tool calling.** The app sends the LLM a list of tools (name, description, parameters as JSON schema). The LLM responds with the tool it wants to use, and the app runs it.
- **Tool descriptions matter.** The LLM chooses tools based on their names and descriptions, so these should be clear and specific.
- **The LLM skips tools when they aren't needed.** For example, asked "12 times 12," it answered directly without calling the time tool.
- **The two-hop flow.** The app sends the question, the LLM suggests a tool, the app executes it, appends the result with role `tool` and its `tool_call_id`, and calls the LLM again to produce a human-friendly answer.
- **Tool results should be trimmed.** Send only the few fields needed, not a large raw JSON response, because every tool definition and result costs tokens.
- **Security: never let the LLM supply identity.** For example, a salary tool should use the logged-in user's session ID, not a user ID passed in by the LLM, because prompts can manipulate the LLM.
- **Guardrails on actions.** Check for duplicate tickets before creating one, cap risky actions, and assume users may try prompt injection through tools.
- **Null values broke the conversation.** A null assistant message was saved to the database, and later API calls failed with a 400 error. Such columns should be marked non-null.
- **Parallel tool calls.** The LLM can request several tools in one response, and the app must run all of them and map each result to its `tool_call_id`.
- **Sequential tool chaining.** The LLM can chain tools, such as getting latitude and longitude for a city and then using them to fetch the weather.
- **The agent loop.** An agent is a while loop that calls the LLM, executes any requested tools, appends the results, and repeats. It exits when the LLM requests no more tools.
- **Agents are simple at the core.** Complexity comes from the tools and the use case, not from the loop. Frameworks such as LangChain hide the loop, but the underlying mechanics are the same.
- **Permission prompts are tool calls too.** Coding agents that ask for approval are pausing inside the same loop.
- **Multi-agent systems.** One agent can be exposed as an endpoint and called by another agent as if it were a tool.
- **Demo result.** With two dummy tools (latitude/longitude and weather), the agent answered "How is the weather in Bangalore?" by chaining the tools, then gave a natural-language answer.
- **Real use cases discussed.** Examples included laptop replacement tickets based on policy, salary conversion from EUR or USD to INR using a live exchange-rate API, Singapore public holidays, order status for a customer-care bot, and a documentation agent that updates Confluence after each PR merge.
- **Token costs.** Tool definitions, each tool call, and each follow-up LLM call all add to cost, and large tool sets can also cause the model to choose poorly. MCP servers were mentioned as a later way to manage this.
- **Provider portability.** The OpenAI SDK format works with many providers, including Azure, AWS Bedrock, and gateways such as Portkey. Switching usually means changing the base URL and API key.
- **Headless Claude for documentation.** A headless Claude Code session can be run from a script, given skills, and asked to compare a PR and Jira ticket with existing docs and produce HTML output.
- **Assignments.** Commit the existing code first, then build the agent loop in a separate file, then integrate it into the chat application's LLM client and test it with the Bangalore weather question.
- **Next steps.** Think of repetitive office tasks that could become agent use cases, and expect a deployment session later.

## 20. 31st October Learning

Covers the recording through the Swiggy MCP setup. Timestamps are removed, and the auto-generated transcript has some garbled words, so a few details are approximate.

1. **Email integration.** The team is adding email sending to the HR assistant chatbot. Vasundhara created a Resend.com account, generated an API key from the dashboard, and confirmed a test email arrived.
2. **Agent moved into the app.** Last session's standalone `agent.py` had to be integrated into the HR assistant's LLM client. Sujal demoed this, with the tools and their definitions in the LLM client.
3. **Walkthrough of the agent flow.** Execution starts from the question "How is the weather in Bangalore?" The run starts with a system prompt that sets guardrails, calls the LLM with messages and tools, and checks whether the response contains tool calls.
4. **Tool execution.** The loop runs each requested tool, returns the result with its `tool_call_id`, appends the results to the message history, and calls the LLM again. The loop repeats while tool calls keep appearing.
5. **Hard-coded tool outputs.** The latitude/longitude tool returned fixed coordinates, and the weather tool returned a fixed 25°C and sunny, so the team could test the loop without integrating real APIs.
6. **The LLM chose the tool chain.** Nobody told the model to fetch coordinates first. It did that itself, then used the result to call the weather tool, and wrote a natural-language answer.
7. **An agent is a loop.** Each iteration reasons, calls a tool if needed, observes the result, and checks whether the goal is met. The loop exits when no tool calls remain. The LLM provider does not supply this loop; engineers build it.
8. **Review of the code.** Redundant assignments to the messages variable were flagged for removal, since Python passes references and the update may already take effect.
9. **Token usage was high.** The weather question consumed about 2,800 to 3,000 tokens. A major cause was that the RAG index was rebuilt on every startup, when it should be a one-time step.
10. **RAG ran on every message.** Even "hi" triggered a database lookup. Instead, the policy lookup should become a tool the LLM calls only when it needs internal data.
11. **Why the first LLM call is still needed.** The LLM decides whether a tool is needed, which tool to use, and what arguments to pass, such as extracting the city from the question. For "hi, how are you," no tool runs.
12. **Parallel tool calls.** When the LLM requests independent tools together, they can run concurrently using async I/O or threads, and the results are collected afterwards.
13. **Tool descriptions drive selection.** The description and name are the main signals the LLM uses to choose a tool, so they should be clear and specific.
14. **Scaling many tools.** Tool metadata is sent with every request and costs tokens. Options discussed include storing tool definitions in a registry and passing only the relevant ones, or using a lightweight selector model, which was described as a "toolbox" approach.
15. **Who should write tool definitions.** For third-party systems like Jira, the vendor should own the interface. Copying their API into your own tool definitions creates drift whenever the API changes.
16. **Guideline before writing a tool.** Ask whether the tool needs an API call and whether you really need to own that definition.
17. **MCP explained.** The Model Context Protocol standardizes how agents discover and execute a remote system's tools. Its operations include listing tools and executing them, and it is compared to HTTP or REST as a standard.
18. **MCP tools are action-oriented.** One MCP tool can call several underlying APIs, so tool count stays manageable.
19. **Services should expose MCP servers too.** Businesses that want agents to use their services can publish an MCP server alongside their APIs.
20. **Live demo.** Through ChatGPT's connector, a Swiggy MCP server was used to search for pizza, add items to a cart, and place a cash-on-delivery order. The platform showed a safety warning for the COD order, which the presenter approved.
21. **Agents can run unattended.** Examples included a daily order for 50 grams of protein, a scheduled weekly order, and reminders for medicines.
22. **Business models.** MCP servers are often free and monetized through transactions. Ideas raised included platform commissions, idea-submission programs, and subscriptions gated behind MCP access.
23. **Two ways to use a remote MCP server.** Your app can connect to the server, list tools at runtime, and execute them itself. Alternatively, the LLM provider can call the MCP server directly, and your app only passes the server details.
24. **Authentication.** A token is needed to connect to the MCP server. The presenter copied one from a live session into a `.env` file. Providers shorten token expiry after abuse, so this approach should not be used in production.
25. **Next step.** Write a Python script with an MCP client that connects to a public MCP server, lists its tools, and calls one. Starter code was generated with ChatGPT and still needs to be checked.


---

## 21. Deciding When to Look Up Documents

- To do: make sure the RAG pipeline does not run on every run
- How do we decide whether a lookup in the document is needed?
- We will add another tool for the lookup inside the RAG system
  - The LLM will check whether a lookup is needed
  - For any policy-related question, the LLM will be directed to look inside the RAG pipeline
- `when_to_lookup` *(incomplete note)*

## 22. MCP and Agents as Tools

- Integrate the Swiggy MCP server
- Launching another agent is also a tool

---

## Assignment 4: Leave Management System

### Problem Statement

- Create a leave system that lets me apply for leave and sends an email to the manager

### Data Sources

- The number of leaves I have should be read from the database
- More information can be read from the policy
- Manager data is stored in the database

### Tools to Define

- A tool to get the logged-in user's details
- A tool to get the leave balance
- A tool to send an email to the manager, with the manager's email address, subject, and body
- A tool to record a leave entry

### Operations

- Apply for leave
- List leaves
- List details


