import os
import sys
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pprint import pprint

from uploader import get_or_create_store

SYSTEM_PROMPT = """You are OptiBot, the customer-support bot for OptiSigns.com.
• Tone: helpful, factual, concise.
• Only answer using the uploaded docs.
• Max 5 bullet points; else link to the doc.
• Cite up to 3 "Article URL:" lines per reply."""


def main():
    load_dotenv()
    api_key = (os.getenv("API_KEY") or "").strip()
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
    store_display_name = os.getenv("GEMINI_STORE_DISPLAY_NAME", "kestrel-kb-store")

    question = (
        " ".join(sys.argv[1:]).strip()
        if len(sys.argv) > 1
        else "How do I add a YouTube video?"
    )

    client = genai.Client(api_key=api_key)
    store_name = get_or_create_store(client, store_display_name)

    response = client.models.generate_content(
        model=model_name,
        contents=question,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.MINIMAL),
            tools=[
                types.Tool(
                    file_search=types.FileSearch(
                        file_search_store_names=[store_name]
                    )
                )
            ],
        ),
    )

    pprint(f"Store: {store_name}")
    pprint(f"Question: {question}\n")
    pprint(response.text)
    return 0


if __name__ == "__main__":
    sys.exit(main())