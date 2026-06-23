import React, { useState, useRef, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import "./App.css";

const API = "http://127.0.0.1:8000";

function App() {
  // ── State ──────────────────────────────────────────────────
  const [file, setFile]               = useState(null);
  const [uploadStatus, setUploadStatus] = useState(null);   // null | "uploading" | "success" | "error"
  const [uploadMsg, setUploadMsg]     = useState("");
  const [question, setQuestion]       = useState("");
  const [messages, setMessages]       = useState([]);        // chat history
  const [loading, setLoading]         = useState(false);
  const [uploadedDocs, setUploadedDocs] = useState([]);
  const chatEndRef = useRef(null);

  // Auto-scroll chat to bottom
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // ── Upload PDF ─────────────────────────────────────────────
  const uploadFile = async () => {
    // FIX 14: Check file is selected before uploading
    if (!file) {
      alert("Please select a PDF file first.");
      return;
    }

    setUploadStatus("uploading");
    setUploadMsg("Uploading and indexing your document...");

    const formData = new FormData();
    formData.append("file", file);

    try {
      // FIX 7: Proper error handling — check response status
      const res = await fetch(`${API}/upload`, {
        method: "POST",
        body: formData,
      });

      const data = await res.json();

      if (res.ok) {
        setUploadStatus("success");
        setUploadMsg(`✅ ${data.filename} indexed — ${data.chunks} chunks stored.`);
        setUploadedDocs((prev) => [...prev, data.filename]);
        setFile(null);
        document.getElementById("file-input").value = "";
      } else {
        setUploadStatus("error");
        setUploadMsg(`❌ Upload failed: ${data.detail || "Unknown error"}`);
      }
    } catch (err) {
      setUploadStatus("error");
      setUploadMsg("❌ Could not reach the backend. Is it running on port 8000?");
    }
  };

  // ── Ask Question ───────────────────────────────────────────
  const askQuestion = async () => {
    const q = question.trim();

    // FIX 15: Validate question is not empty
    if (!q) return;

    // FIX 8: Show loading state — prevents repeated clicking
    setLoading(true);
    setQuestion("");

    // Add user message to chat
    setMessages((prev) => [...prev, { role: "user", text: q }]);

    try {
      // FIX 6: Use POST not GET — question no longer exposed in URL
      const res = await fetch(`${API}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: q }),
      });

      const data = await res.json();

      if (res.ok) {
        setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            text: data.answer,
            sources: data.sources || [],
          },
        ]);
      } else {
        setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            text: `Error: ${data.detail || "Failed to get answer."}`,
            sources: [],
          },
        ]);
      }
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: "Could not reach the backend. Make sure FastAPI is running on port 8000.",
          sources: [],
        },
      ]);
    }

    setLoading(false);
  };

  // Send on Enter key
  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      askQuestion();
    }
  };

  // ── Render ─────────────────────────────────────────────────
  return (
    <div className="app">

      {/* Header */}
      <header className="header">
        <div className="header-inner">
          <span className="logo">🎓</span>
          <div>
            <h1>Smart College Assistant</h1>
            <p>RAG-powered · LLaMA 3.1 · ChromaDB · LlamaIndex</p>
          </div>
        </div>
      </header>

      <main className="main">

        {/* Left panel — Upload */}
        <aside className="sidebar">

          <div className="card">
            <h2 className="card-title">📄 Upload Document</h2>
            <p className="card-sub">Syllabus, notices, regulations, timetables</p>

            <label className="file-label" htmlFor="file-input">
              {file ? `📎 ${file.name}` : "Click to choose PDF"}
            </label>
            {/* FIX 12: accept=".pdf" restricts to PDF only */}
            <input
              id="file-input"
              type="file"
              accept=".pdf"
              className="file-input"
              onChange={(e) => {
                setFile(e.target.files[0]);
                setUploadStatus(null);
                setUploadMsg("");
              }}
            />

            <button
              className="btn btn-primary"
              onClick={uploadFile}
              disabled={!file || uploadStatus === "uploading"}
            >
              {uploadStatus === "uploading" ? "Indexing..." : "Upload & Index"}
            </button>

            {uploadMsg && (
              <p className={`upload-msg ${uploadStatus}`}>{uploadMsg}</p>
            )}
          </div>

          {/* Indexed documents list */}
          {uploadedDocs.length > 0 && (
            <div className="card">
              <h2 className="card-title">📚 Indexed Documents</h2>
              <ul className="doc-list">
                {uploadedDocs.map((doc, i) => (
                  <li key={i} className="doc-item">
                    <span className="doc-icon">📄</span> {doc}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Privacy badge */}
          <div className="privacy-badge">
            <span>🔒</span>
            <span>All processing is local.<br />No data leaves your server.</span>
          </div>

        </aside>

        {/* Right panel — Chat */}
        <section className="chat-panel">

          {/* Chat messages */}
          <div className="chat-area">
            {messages.length === 0 && (
              <div className="empty-chat">
                <p>👆 Upload a PDF on the left, then ask a question below.</p>
                <div className="suggestions">
                  {["What is this document about?",
                    "Summarise the key points",
                    "What are the exam rules?"].map((s) => (
                    <button
                      key={s}
                      className="suggestion-pill"
                      onClick={() => { setQuestion(s); }}
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((msg, i) => (
              <div key={i} className={`message ${msg.role}`}>
                <div className="avatar">
                  {msg.role === "user" ? "S" : "🤖"}
                </div>
                <div className="bubble">
                  <ReactMarkdown>{msg.text}</ReactMarkdown>
                  {msg.sources && msg.sources.length > 0 && (
                    <div className="sources">
                      <span className="source-label">Source:</span>
                      {msg.sources.map((s, j) => (
                        <span key={j} className="source-tag">📄 {s}</span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}

            {/* FIX 8: Loading indicator while LLaMA 3.1 generates answer */}
            {loading && (
              <div className="message assistant">
                <div className="avatar">🤖</div>
                <div className="bubble typing">
                  <span></span><span></span><span></span>
                  <small>LLaMA 3.1 is thinking...</small>
                </div>
              </div>
            )}

            <div ref={chatEndRef} />
          </div>

          {/* Input row */}
          <div className="input-row">
            <textarea
              className="q-input"
              placeholder="Ask a question about your document... (Enter to send)"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={handleKeyDown}
              rows={1}
              disabled={loading}
            />
            <button
              className="btn btn-send"
              onClick={askQuestion}
              disabled={loading || !question.trim()}
            >
              {loading ? "..." : "Send"}
            </button>
          </div>

        </section>
      </main>
    </div>
  );
}

export default App;
