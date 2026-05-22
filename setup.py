import urllib.request
import os

# Ye official OpenCV ki face detection file ka link hai
url = "https://raw.githubusercontent.com/opencv/opencv/master/data/haarcascades/haarcascade_frontalface_default.xml"
filename = "haarcascade_frontalface_default.xml"

print("⏳ File download kar raha hoon... wait karo...")

try:
    urllib.request.urlretrieve(url, filename)
    print(f"✅ Success! '{filename}' download ho gayi hai.")
    print("👉 Ab aap 'python app.py' chala sakte hain.")
except Exception as e:
    print(f"❌ Error aaya: {e}")
    print("Check karo internet chal raha hai na?")