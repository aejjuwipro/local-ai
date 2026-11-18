import ollama

response = ollama.chat(
    model="llama3.2:3b",
    messages=[
        {
            "role": "user",
            "content": "Reply exactly: Ollama agent connection works"
        }
    ]
)

print(response["message"]["content"])
