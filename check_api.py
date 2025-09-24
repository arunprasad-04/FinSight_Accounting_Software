import google.generativeai as genai

# 🔑 Replace with your actual API key
genai.configure(api_key="AIzaSyDHpgcElUYKGqXhgFEzRTn5xg4ZsKHbgVE")

try:
    models = genai.list_models()
    for m in models:
        print(m.name)
except Exception as e:
    print("Error listing models:", e)
