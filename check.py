import google.generativeai as genai

# APNI KEY YAHAN DAALO
API_KEY = "AIzaSyDc6nm7dz6sj4fr1HsZGFvE-B7kpLdTRjU"
genai.configure(api_key=API_KEY)

print("🔍 Google se models ki list mangwa raha hoon...\n")

try:
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            print(f"✅ Available: {m.name}")
except Exception as e:
    print(f"❌ Error: {e}")