# 🎓 Smart College Assistant — RAG-Based Q&A System

RAG pipeline using LLaMA 3.1 (Ollama) + LlamaIndex + ChromaDB + FastAPI + React.
All processing is 100% local — no data leaves your machine.

---

## 📁 Project Structure

```
smart_college_assistant/
├── backend/
│   ├── main.py            ← FastAPI server
│   ├── rag_pipeline.py    ← RAG logic (ingest + query)
│   ├── requirements.txt   ← Python dependencies
│   └── .env               ← Configuration
└── frontend/
    ├── public/
    │   └── index.html
    ├── src/
    │   ├── App.js         ← React UI
    │   ├── App.css        ← Styles
    │   └── index.js
    └── package.json
```

---

## ✅ STEP-BY-STEP SETUP GUIDE

---

### STEP 1 — Extract the ZIP file

**Windows:**
- Right-click `smart_college_assistant_final.zip`
- Click "Extract All"
- Choose a folder, click Extract

**Mac / Linux:**
```bash
unzip smart_college_assistant_final.zip
cd smart_college_assistant
```

---

### STEP 2 — Install Python

Check if Python is installed:
```bash
python --version
```

You need **Python 3.10 or higher**.
If not installed → download from https://www.python.org/downloads/

---

### STEP 3 — Install Node.js

Check if Node.js is installed:
```bash
node --version
```

You need **Node.js 18 or higher**.
If not installed → download from https://nodejs.org/

---

### STEP 4 — Install Ollama and download LLaMA 3.1

**Windows / Mac:**
- Download from https://ollama.com
- Install it (works like any normal installer)

**Linux:**
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

**Download the LLaMA 3.1 model (one-time, ~4.7 GB):**
```bash
ollama pull llama3.1
```

**Verify Ollama is working:**
```bash
ollama run llama3.1 "Hello, are you working?"
# You should get a response. Press Ctrl+D to exit.
```

---

### STEP 5 — Set up Python Virtual Environment

Open a terminal in the project folder:

```bash
# Go into backend folder
cd smart_college_assistant/backend

# Create virtual environment
python -m venv venv

# Activate it:
# Windows:
venv\Scripts\activate

# Mac / Linux:
source venv/bin/activate

# You should see (venv) at the start of your terminal line
```

---

### STEP 6 — Install Python Dependencies

Make sure you are inside `backend/` with venv activated:

```bash
pip install -r requirements.txt
```

This will take 5–10 minutes (downloads sentence-transformers, chromadb, etc.)

**Verify installation:**
```bash
python -c "import fastapi, chromadb, llama_index; print('All dependencies OK')"
```

---

### STEP 7 — Install Frontend Dependencies

Open a NEW terminal window:

```bash
# Go into frontend folder
cd smart_college_assistant/frontend

# Install Node packages
npm install
```

This will take 2–3 minutes.

---

### STEP 8 — Start Ollama (if not already running)

Ollama should already be running as a background service after installation.
If not, start it manually:

```bash
ollama serve
```

Keep this terminal open.

---

### STEP 9 — Start the Backend (FastAPI)

Go back to the terminal with venv activated:

```bash
# Make sure you are in backend/ with (venv) active
cd smart_college_assistant/backend

uvicorn main:app --reload --port 8000
```

You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Loading embedding model: BAAI/bge-small-en-v1.5
INFO:     Connecting to Ollama: llama3.1
INFO:     RAG Pipeline ready.
```

**Test it is working — open your browser and go to:**
```
http://127.0.0.1:8000/health
```
You should see: `{"status":"ok","ollama_model":"llama3.1",...}`

---

### STEP 10 — Start the Frontend (React)

In your second terminal:

```bash
cd smart_college_assistant/frontend
npm start
```

Your browser will automatically open:
```
http://localhost:3000
```

---

### STEP 11 — Use the Application

1. Click **"Click to choose PDF"** and select a college PDF
   (syllabus, timetable, notice, regulations, etc.)

2. Click **"Upload & Index"** — wait for the success message
   showing how many chunks were indexed

3. Type a question in the chat box and press Enter

4. LLaMA 3.1 will generate an answer from your document!

---

## 🔁 How to Run Again After Restart

Every time you want to use the app:

```bash
# Terminal 1 — Start Ollama (if not auto-started)
ollama serve

# Terminal 2 — Start Backend
cd smart_college_assistant/backend
source venv/bin/activate    # Windows: venv\Scripts\activate
uvicorn main:app --reload --port 8000

# Terminal 3 — Start Frontend
cd smart_college_assistant/frontend
npm start
```

Note: You do NOT need to re-upload documents — ChromaDB saves them permanently
in the `chroma_db/` folder.

---

## 🌐 API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/` | Check server is running |
| GET | `/health` | Check Ollama + ChromaDB status |
| POST | `/upload` | Upload and index a PDF |
| POST | `/ask` | Ask a question |
| GET | `/stats` | See how many chunks are indexed |
| DELETE | `/reset` | Clear all indexed documents |

---

## ❗ Common Errors and Fixes

**Error: "Connection refused on port 8000"**
→ Backend is not running. Start it with `uvicorn main:app --reload --port 8000`

**Error: "Ollama connection failed"**
→ Ollama is not running. Run `ollama serve` in a separate terminal.

**Error: "model llama3.1 not found"**
→ Run `ollama pull llama3.1` to download the model first.

**Error: "ModuleNotFoundError"**
→ Virtual environment is not activated. Run `source venv/bin/activate`

**Error: "npm: command not found"**
→ Node.js is not installed. Download from https://nodejs.org/

**Slow responses (30+ seconds)**
→ Normal on CPU-only. LLaMA 3.1 is faster with an NVIDIA GPU.
   Consider using `llama3.2` (3B model) for faster CPU responses:
   `ollama pull llama3.2` and update OLLAMA_MODEL in `.env`

---

## 🔒 Privacy

- LLaMA 3.1 runs 100% locally via Ollama
- ChromaDB stores all data locally in `./chroma_db/`
- No data is sent to any external server
- Safe for sensitive college documents
