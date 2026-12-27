import os
import time
import requests

MODEL = os.getenv("OLLAMA_MODEL", "qwen3:4b")
URL = "http://localhost:11434/api/generate"

prompt = "Explain Django ORM in three simple sentences."

start_time = time.perf_counter()

response = requests.post(
    URL,
    json={
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "think": False,
    },
    timeout=180,
)

response.raise_for_status()

data = response.json()

elapsed_time = time.perf_counter() - start_time

print("Model:", data.get("model", MODEL))
print("\nResponse:")
print(data["response"])

print("\nInput tokens:", data["prompt_eval_count"])
print("Output tokens:", data["eval_count"])
print(f"Response time: {elapsed_time:.2f} seconds")