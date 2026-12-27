import os
from pathlib import Path

import anthropic
from dotenv import load_dotenv


load_dotenv(Path(__file__).with_name(".env"))

client = anthropic.Anthropic()

response = client.messages.create(
    model=os.environ["ANTHROPIC_MODEL"],
    max_tokens=200,
    messages=[
        {
            "role": "user",
            "content": "Explain Django ORM in three simple sentences.",
        }
    ],
)

for block in response.content:
    if block.type == "text":
        print(block.text)

print("\nInput tokens:", response.usage.input_tokens)
print("Output tokens:", response.usage.output_tokens)