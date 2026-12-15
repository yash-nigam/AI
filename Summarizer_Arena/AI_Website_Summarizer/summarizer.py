from openai import OpenAI
from dotenv import load_dotenv
from scraper import fetch_website_contents
import os   

load_dotenv()
# create a client using groq key from .env file
client = OpenAI(
    api_key=os.getenv("groq_api_key"),
    base_url=os.getenv("groq_api_base_url")
)

system_prompt = """You analyze the contents of a website and
give a short, friendly summary. Ignore navigation menus.
Respond in markdown."""

def summarize(url):
    website = fetch_website_contents(url)
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": f"Summarize this website:\n\n{website}"},
        ],
    )
    return response.choices[0].message.content
