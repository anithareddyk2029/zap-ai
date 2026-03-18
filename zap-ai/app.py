from flask import Flask, request, jsonify, render_template
from sentence_transformers import SentenceTransformer
import requests, uuid, os, json

app = Flask(__name__)

# ── Config ────────────────────────────────────────────────────
ENDEE_URL = "http://localhost:8080/api/v1"
INDEX_NAME = "interview_prep"
DIMENSION  = 384
GROQ_API_KEY = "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"
GROQ_URL   = "https://api.groq.com/openai/v1/chat/completions"
MODEL_NAME = "llama-3.3-70b-versatile"

_model = None

def get_model():
    global _model
    if _model is None:
        print("Loading embedding model...")
        _model = SentenceTransformer("all-MiniLM-L6-v2")
        print("Model ready!")
    return _model

# ── Groq AI ──────────────────────────────────────────────────
def ask_groq(prompt):
    if not GROQ_API_KEY:
        return None, "GROQ_API_KEY not set. Please set it in app.py"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    body = {
        "model": MODEL_NAME,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 1500,
        "temperature": 0.7
    }
    try:
        r = requests.post(GROQ_URL, headers=headers, json=body, timeout=30)
        data = r.json()
        if "choices" in data:
            return data["choices"][0]["message"]["content"], None
        return None, str(data)
    except Exception as e:
        return None, str(e)

# ── Endee helpers ────────────────────────────────────────────
def endee_post(path, body):
    try:
        r = requests.post(f"{ENDEE_URL}{path}", json=body, timeout=20)
        return r.status_code, r.json()
    except Exception as e:
        return 500, {"error": str(e)}

def endee_get(path):
    try:
        r = requests.get(f"{ENDEE_URL}{path}", timeout=10)
        return r.status_code, r.json()
    except Exception as e:
        return 500, {"error": str(e)}

def endee_delete(path):
    try:
        r = requests.delete(f"{ENDEE_URL}{path}", timeout=10)
        return r.status_code
    except:
        return 500

def ensure_index():
    code, data = endee_get("/index/list")
    existing = data if isinstance(data, list) else []
    if INDEX_NAME not in existing:
        endee_post("/index", {
            "name": INDEX_NAME,
            "dimension": DIMENSION,
            "space_type": "cosine",
            "precision": "int8"
        })
        print(f"Created index: {INDEX_NAME}")

def store_in_endee(doc_id, vector, topic, notes, qa, diagram_svg):
    code, resp = endee_post(f"/index/{INDEX_NAME}/upsert", {
        "vectors": [{
            "id": doc_id,
            "vector": vector,
            "meta": {
                "topic": topic,
                "notes": notes,
                "qa": qa,
                "diagram_svg": diagram_svg
            }
        }]
    })
    return code

def search_endee(vector, top_k=4):
    code, resp = endee_post(f"/index/{INDEX_NAME}/query", {
        "vector": vector,
        "top_k": top_k
    })
    results = []
    if isinstance(resp, list):
        results = resp
    elif isinstance(resp, dict):
        for key in ["results", "hits", "data"]:
            if key in resp:
                results = resp[key]
                break
    return results

# ── SVG Diagram Generator ────────────────────────────────────
def generate_diagram_svg(topic, key_points):
    points = key_points[:5] if key_points else ["Concept 1", "Concept 2", "Concept 3"]
    n = len(points)
    box_w, box_h = 200, 44
    gap = 18
    total_h = n * (box_h + gap) + 80
    total_w = 500

    colors = ["#7c6af7", "#5b8af7", "#38bdf8", "#34d399", "#f472b6"]
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" viewBox="0 0 {total_w} {total_h}">
  <rect width="{total_w}" height="{total_h}" fill="#0f1117" rx="14"/>
  <text x="{total_w//2}" y="36" text-anchor="middle" font-family="Segoe UI,sans-serif"
    font-size="16" font-weight="bold" fill="#a78bfa">{topic[:40]}</text>
  <line x1="{total_w//2}" y1="48" x2="{total_w//2}" y2="64" stroke="#333" stroke-width="2"/>'''

    y = 64
    for i, pt in enumerate(points):
        color = colors[i % len(colors)]
        cx = total_w // 2
        svg += f'''
  <line x1="{cx}" y1="{y}" x2="{cx}" y2="{y + 10}" stroke="#333" stroke-width="2"/>
  <rect x="{cx - box_w//2}" y="{y + 10}" width="{box_w}" height="{box_h}"
    rx="10" fill="{color}22" stroke="{color}" stroke-width="1.5"/>
  <text x="{cx}" y="{y + 10 + box_h//2 + 5}" text-anchor="middle"
    font-family="Segoe UI,sans-serif" font-size="12" fill="{color}">{pt[:35]}</text>'''
        y += box_h + gap

    svg += "\n</svg>"
    return svg

# ── Routes ────────────────────────────────────────────────────
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/generate", methods=["POST"])
def generate():
    data = request.get_json()
    topic = data.get("topic", "").strip()
    if not topic:
        return jsonify({"error": "Please enter a topic"}), 400

    m = get_model()

    # ── 1. Generate Notes ──
    notes_prompt = f"""You are an expert teacher. For the topic "{topic}", generate:

1. QUICK SUMMARY (3-4 sentences)
2. KEY CONCEPTS (5 bullet points, each 1-2 lines)
3. REAL WORLD USE CASE (2-3 sentences)

Format clearly with these exact headings. Keep it concise and easy to understand."""

    notes, err = ask_groq(notes_prompt)
    if err:
        return jsonify({"error": f"Groq API error: {err}"}), 500

    # ── 2. Generate Interview Q&A ──
    qa_prompt = f"""You are an interview coach. For the topic "{topic}", generate exactly 5 interview questions with answers.

Format EXACTLY like this for each:
Q1: [question]
A1: [answer in 2-3 sentences]

Q2: [question]
A2: [answer in 2-3 sentences]

Q3: [question]
A3: [answer in 2-3 sentences]

Q4: [question]
A4: [answer in 2-3 sentences]

Q5: [question]
A5: [answer in 2-3 sentences]

Focus on what interviewers actually ask. Be practical."""

    qa_text, err = ask_groq(qa_prompt)
    if err:
        return jsonify({"error": f"Groq API error: {err}"}), 500

    # ── 3. Extract key points for diagram ──
    kp_prompt = f"""List exactly 5 key concepts of "{topic}" as very short labels (max 4 words each).
Output ONLY the 5 labels, one per line, no numbers, no bullets."""

    kp_text, _ = ask_groq(kp_prompt)
    key_points = [l.strip() for l in (kp_text or "").split("\n") if l.strip()][:5]
    if not key_points:
        key_points = [topic, "Key Concept 1", "Key Concept 2", "Key Concept 3", "Key Concept 4"]

    # ── 4. Generate SVG diagram ──
    diagram_svg = generate_diagram_svg(topic, key_points)

    # ── 5. Store in Endee ──
    vector = m.encode(topic).tolist()
    doc_id = f"topic_{uuid.uuid4().hex[:10]}"
    code = store_in_endee(doc_id, vector, topic, notes, qa_text, diagram_svg)
    print(f"Stored in Endee: {code}")

    return jsonify({
        "topic": topic,
        "notes": notes,
        "qa": qa_text,
        "diagram_svg": diagram_svg,
        "stored": code in [200, 201]
    })

@app.route("/search", methods=["POST"])
def search():
    data = request.get_json()
    query = data.get("query", "").strip()
    if not query:
        return jsonify({"error": "Enter a search query"}), 400

    m = get_model()
    vector = m.encode(query).tolist()
    results = search_endee(vector, top_k=4)

    output = []
    for item in results:
        meta = item.get("meta", {}) if isinstance(item, dict) else getattr(item, "meta", {})
        score = item.get("similarity", 0) if isinstance(item, dict) else getattr(item, "similarity", 0)
        if meta.get("topic"):
            output.append({
                "topic": meta.get("topic", ""),
                "notes": meta.get("notes", ""),
                "qa": meta.get("qa", ""),
                "diagram_svg": meta.get("diagram_svg", ""),
                "score": round(float(score), 3)
            })
    return jsonify({"results": output})

@app.route("/check_key", methods=["GET"])
def check_key():
    return jsonify({"has_key": bool(GROQ_API_KEY)})

if __name__ == "__main__":
    print("Starting Zap AI...")
    get_model()
    ensure_index()
    print("Ready! Open http://localhost:5000")
    app.run(debug=False, port=5000)
