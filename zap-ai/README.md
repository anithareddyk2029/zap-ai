# 🎯 Zap AI

An AI-powered interview preparation tool built using **Endee Vector Database** + **Groq AI**.
Enter any topic → Get short notes, interview Q&A, and concept diagrams instantly.

## 🎯 Use Case
- Type "Java OOP" → Get notes + 5 interview Q&As + concept diagram
- All content stored in Endee for semantic search
- Search past topics using natural language

## 🏗️ System Design

```
User Enters Topic
        ↓
Groq LLaMA AI → Generates Notes + Interview Q&A
        ↓
Sentence Transformer → 384-dim Embedding
        ↓
Endee Vector DB → Stores topic + content
        ↓
User Searches → Endee Semantic Search → Returns saved notes
```

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| Vector Database | Endee (Docker) |
| AI Generation | Groq API (LLaMA 3) |
| Embedding Model | all-MiniLM-L6-v2 |
| Backend | Python + Flask |
| Frontend | HTML + CSS + JS |

## ⚙️ Setup Instructions

### Step 1: Get Free Groq API Key
- Go to https://console.groq.com
- Sign up (free)
- Click API Keys → Create API Key
- Copy the key

### Step 2: Set API Key in app.py
Open app.py → find this line:
```python
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
```
Replace with:
```python
GROQ_API_KEY = "your_groq_api_key_here"
```

### Step 3: Star and Fork Endee
- Star: https://github.com/endee-io/endee
- Fork to your account

### Step 4: Start Endee
```bash
docker rm -f endee-server
docker compose up -d
```

### Step 5: Install dependencies
```bash
pip install -r requirements.txt
```

### Step 6: Run app
```bash
python app.py
```

Open http://localhost:5000

## 🔥 Features
- AI-generated short notes for any topic
- 5 interview questions + answers per topic
- Auto-generated concept diagram (SVG)
- All topics stored in Endee vector DB
- Semantic search across saved notes
- Quick topic tags for common CS subjects

## 📌 Use of Endee
- Index created with dimension=384, space_type=cosine
- Each topic embedded and stored via Endee REST API
- Semantic search using vector similarity for past notes retrieval

## 📄 License
MIT
