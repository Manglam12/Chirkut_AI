import cv2
import numpy as np
import sqlite3
import base64
import io
import os
from flask import Flask, render_template, request, jsonify
from PIL import Image
import google.generativeai as genai
from gtts import gTTS

app = Flask(__name__)

# --- 1. SETTINGS ---
API_KEY = "AIzaSyDc6nm7dz6sj4fr1HsZGFvE-B7kpLdTRjU"  # <--- APNI KEY DOBARA DAALNA MAT BHOOLNA!
genai.configure(api_key=API_KEY)
model = genai.GenerativeModel('gemini-flash-latest')

# --- 2. FACE DETECTION SETUP (LOCAL FILE) ---
# Hum ab seedha wahi file uthayenge jo aapne download ki hai
face_cascade_path = "haarcascade_frontalface_default.xml"

if not os.path.exists(face_cascade_path):
    print("\n❌ ERROR: 'haarcascade_frontalface_default.xml' nahi mili!")
    print("👉 Pehle 'python setup.py' run karo taaki file download ho jaye.\n")
    face_cascade = None
else:
    face_cascade = cv2.CascadeClassifier(face_cascade_path)
    print("✅ Face System Ready! (Local file found)")

# --- 3. DATABASE SETUP ---
def init_db():
    conn = sqlite3.connect('chirkut_pro.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS friends 
                 (id INTEGER PRIMARY KEY, name TEXT, details TEXT, face_data BLOB)''')
    conn.commit()
    conn.close()

init_db()

# --- 4. HELPER FUNCTIONS ---

def get_face_embedding(image_bytes):
    if face_cascade is None: return None # Agar file nahi mili toh aage mat badho

    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    faces = face_cascade.detectMultiScale(gray, 1.1, 4)
    if len(faces) == 0: return None
    
    (x, y, w, h) = faces[0]
    # Resize to 64x64 for matching
    return cv2.resize(gray[y:y+h, x:x+w], (64, 64)).tobytes()

def recognize_face(current_face_bytes):
    conn = sqlite3.connect('chirkut_pro.db')
    c = conn.cursor()
    c.execute("SELECT name, details, face_data FROM friends")
    rows = c.fetchall()
    conn.close()

    if not rows: return None, None

    current_arr = np.frombuffer(current_face_bytes, dtype=np.uint8)
    min_error = float('inf')
    best_match = (None, None)

    for name, details, db_face_blob in rows:
        db_arr = np.frombuffer(db_face_blob, dtype=np.uint8)
        error = np.mean((current_arr - db_arr) ** 2)
        if error < min_error:
            min_error = error
            best_match = (name, details)

    if min_error < 80: # Sensitivity threshold
        return best_match
    return None, None

def get_audio(text):
    try:
        tts = gTTS(text=text, lang='hi', slow=False)
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return base64.b64encode(fp.read()).decode()
    except: return None

# --- 5. ROUTES ---

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/train', methods=['POST'])
def train():
    try:
        if face_cascade is None:
            return jsonify({"success": False, "message": "Server Error: XML File missing. Run setup.py"})

        data = request.json
        name = data.get('name')
        image_data = base64.b64decode(data['image'].split(',')[1])

        face_blob = get_face_embedding(image_data)
        if face_blob is None:
            return jsonify({"success": False, "message": "Chehra nahi dikh raha! Light check karo."})

        conn = sqlite3.connect('chirkut_pro.db')
        c = conn.cursor()
        c.execute("INSERT INTO friends (name, details, face_data) VALUES (?, ?, ?)", 
                  (name, data.get('details'), face_blob))
        conn.commit()
        conn.close()
        
        return jsonify({"success": True, "message": f"Saved {name}!"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        user_text = data.get('text', '')
        image_b64 = data.get('image')
        
        # --- DEBUGGING: Check karo photo aayi ya nahi ---
        if not image_b64:
            print("❌ FRONTEND SE PHOTO NAHI AAYI! (Canvas blank hai?)")
            return jsonify({"reply": "Bhai camera on kar, mujhe kuch dikh nahi raha!", "audio": None})
        else:
            print(f"✅ Photo Server par pahunch gayi! Size: {len(image_b64)} bytes")

        # 1. Image Decode
        try:
            image_bytes = base64.b64decode(image_b64.split(',')[1])
            img = Image.open(io.BytesIO(image_bytes))
        except Exception as e:
            print(f"❌ Image Error: {e}")
            return jsonify({"reply": "Photo corrupt ho gayi raste mein!", "audio": None})

        # 2. Prompt Setup
        prompt = f"User said: '{user_text}'. Look at this image strictly. Describe the person's appearance and then ROAST them in funny Hinglish. Don't say you can't see."

        # 3. Gemini Call (Zabardasti Image bhejo)
        print("👉 Gemini ko Photo + Text bhej raha hoon...")
        try:
            # Note: List mein [prompt, img] dono hone chahiye
            response = model.generate_content([prompt, img])
            reply = response.text
            print("✅ Jawab aa gaya!")
        except Exception as e:
            print(f"❌ GEMINI ERROR: {e}")
            reply = f"Dimaag (Server) mein error hai: {e}"

        # 4. Audio
        audio = get_audio(reply)
        return jsonify({"reply": reply, "audio": audio, "recognized": False})

    except Exception as e:
        print(f"❌ Server Error: {e}")
        return jsonify({"reply": "Server crash ho gaya!", "audio": None})
if __name__ == '__main__':
    app.run(debug=True)