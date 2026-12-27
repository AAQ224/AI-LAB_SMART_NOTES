import os
from pathlib import Path

from google import genai
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"]
)

response = client.models.generate_content(
    model=os.environ["GEMINI_MODEL"],
    contents="Explain Django ORM in three simple sentences.",
)

print(response.text)

print("\nInput tokens:", response.usage_metadata.prompt_token_count)
print("Output tokens:", response.usage_metadata.candidates_token_count)
