from flask import Flask, request, jsonify
from flask_cors import CORS
import google.generativeai as genai
from PIL import Image
import os, json

# ===============================
# 🔑 PUT YOUR GEMINI API KEY
# ===============================
genai.configure(api_key="AIzaSyBJf0ls8wvKrMnaF8zovqm_0DEWgVAPKmk")


app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

last_image_path = None

# model
model = genai.GenerativeModel("gemini-1.5-pro")


# =====================================================
# UPLOAD IMAGE
# =====================================================
@app.route("/upload", methods=["POST"])
def upload():
    global last_image_path

    if "image" not in request.files:
        return jsonify({"error": "No image"}), 400

    file = request.files["image"]
    path = os.path.join(UPLOAD_FOLDER, "room.jpg")
    file.save(path)

    last_image_path = path

    print("✅ Image saved")
    return jsonify({"status": "ok"})


# =====================================================
# DESIGN ANALYSIS
# =====================================================
@app.route("/design", methods=["GET"])
def design():
    global last_image_path

    if not last_image_path:
        return jsonify({"error": "Upload image first"}), 400

    try:
        print("🧠 Calling Gemini for analysis...")

        image = Image.open(last_image_path)

        prompt = """
You are a professional interior designer.

Return STRICT JSON:
{
  "room_type": "",
  "analysis": "",
  "confidence": "",
  "themes": [
    {
      "theme_name": "",
      "style": [],
      "furniture": [],
      "lighting": [],
      "estimated_budget": ""
    }
  ]
}

Give minimum 3 themes.
Budget must be INR.
"""

        response = model.generate_content([prompt, image])

        raw = response.text if response.text else "{}"
        raw = raw.replace("```json", "").replace("```", "").strip()

        print("🧠 Gemini raw output:")
        print(raw)

        data = json.loads(raw)

        return jsonify(data)

    except Exception as e:
        print("🔥 GEMINI ERROR:", e)

        # fallback so UI doesn't break
        return jsonify({
            "room_type": "Room",
            "analysis": "AI detected improvement scope.",
            "confidence": "Medium",
            "themes": []
        })


# =====================================================
# IMAGE RENDER
# =====================================================
@app.route("/render", methods=["POST"])
def render():
    try:
        print("🎨 Rendering image...")

        data = request.json
        theme = data.get("theme", {})

        prompt = f"""
Create an interior redesign image.

Keep SAME architecture.

Style: {", ".join(theme.get("style", []))}
Furniture: {", ".join(theme.get("furniture", []))}
Lighting: {", ".join(theme.get("lighting", []))}

Photorealistic.
Interior photography.
Ultra detailed.
4k.
"""

        response = model.generate_content(prompt)

        image_base64 = None

        if hasattr(response, "candidates"):
            for part in response.candidates[0].content.parts:
                if hasattr(part, "inline_data"):
                    image_base64 = "data:image/png;base64," + part.inline_data.data

        if image_base64:
            print("✅ Image generated")
            return jsonify({"image": image_base64})
        else:
            print("⚠️ No image from Gemini")
            return jsonify({"error": "No image returned"})

    except Exception as e:
        print("🔥 RENDER ERROR:", e)
        return jsonify({"error": "Rendering failed"})


# =====================================================
# RUN
# =====================================================
if __name__ == "__main__":
    app.run(debug=True)
