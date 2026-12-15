def battle(prompt):
    msgs = [{"role": "user", "content": prompt}]

    # Model A — OpenAI's GPT
    client = OpenAI(
    api_key=os.getenv("groq_api_key"),
    base_url=os.getenv("groq_api_base_url")
)
    a = client.chat.completions.create(model="openai/gpt-oss-120b", messages=msgs)

    # Model B — Llama on Groq (same code, different brain!)
    b = client.chat.completions.create(model="qwen/qwen3.8-27b", messages=msgs)

    return a.choices[0].message.content, b.choices[0].message.content
# …now we wrap this in Gradio with two columns + thumbs up/down 👇