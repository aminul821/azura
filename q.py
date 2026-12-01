from openai import OpenAI

client = OpenAI(
    base_url="https://router.huggingface.co/v1",
    api_key="YOUR_SECRET_HERE",
)

completion = client.chat.completions.create(
    model="google/gemma-4-31B-it:together",
    messages=[
        {"role": "user", "content": "Hello Azura"}
    ],
)

print(completion.choices[0].message.content)
