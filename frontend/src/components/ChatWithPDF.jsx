import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Menu, Moon, Plus, Sun, X } from "lucide-react";
import { useState, useEffect, useCallback, useRef } from "react";
import ChatSidebar from "./ChatSidebar";
import "../styles/ChatWithPDF.css";

const API_URL = import.meta.env.VITE_API_URL;
const THEME_STORAGE_KEY = "ai-document-assistant-theme";

export default function ChatWithPDF() {
  const [theme, setTheme] = useState(() =>
    window.localStorage.getItem(THEME_STORAGE_KEY) === "light"
      ? "light"
      : "dark",
  );
  const [sessions, setSessions] = useState([]);
  const [activeSession, setActiveSession] = useState(null);
  const [messages, setMessages] = useState([]);

  const [question, setQuestion] = useState("");

  const [selectedFiles, setSelectedFiles] = useState([]);
  const [uploadedDocuments, setUploadedDocuments] = useState([]);
  const [previewDocument, setPreviewDocument] = useState(null);
  const [deletingDocumentId, setDeletingDocumentId] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [exportingFormat, setExportingFormat] = useState(null);
  const [loading, setLoading] = useState(false);
  const [isThinking, setIsThinking] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const fileInputRef = useRef(null);
  const bottomRef = useRef(null);

  // Load all chat sessions
  const loadSessions = useCallback(async () => {
    setHistoryLoading(true);

    try {
      const response = await fetch(`${API_URL}/api/sessions`);

      if (!response.ok) {
        throw new Error("Unable to load chat history.");
      }

      const data = await response.json();
      setSessions(data.sessions || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSessions();
  }, [loadSessions]);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    window.localStorage.setItem(THEME_STORAGE_KEY, theme);
  }, [theme]);

  useEffect(() => {
    if (!sidebarOpen) return undefined;

    const handleKeyDown = (event) => {
      if (event.key === "Escape") {
        setSidebarOpen(false);
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [sidebarOpen]);

  useEffect(() => {
    if (!previewDocument) return undefined;

    const handleKeyDown = (event) => {
      if (event.key === "Escape") {
        setPreviewDocument(null);
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [previewDocument]);

  // Scroll to latest message
  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, loading]);

  const selectFiles = (files) => {
    const chosenFiles = Array.from(files || []);

    if (chosenFiles.length === 0) return;

    if (chosenFiles.length > 5) {
      setError("Maximum 5 PDF files allowed.");
      setSelectedFiles([]);
      return;
    }

    const validFiles = chosenFiles.filter(
      (chosenFile) =>
        chosenFile.name.toLowerCase().endsWith(".pdf") &&
        chosenFile.size <= 10 * 1024 * 1024,
    );

    if (validFiles.length !== chosenFiles.length) {
      setError("Only PDF files under 10 MB are allowed.");
      setSelectedFiles([]);
      return;
    }

    setSelectedFiles(validFiles);
    setError("");
  };

  const handleFileSelection = (event) => {
    selectFiles(event.target.files);
    event.target.value = "";
  };

  const handleDragOver = (event) => {
    if (Array.from(event.dataTransfer.types).includes("Files")) {
      event.preventDefault();
      setDragging(true);
    }
  };

  const handleDragLeave = (event) => {
    const nextTarget = event.relatedTarget;
    if (!(nextTarget instanceof Node) || !event.currentTarget.contains(nextTarget)) {
      setDragging(false);
    }
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setDragging(false);
    selectFiles(event.dataTransfer.files);
  };

  const suggestions = [
    "Summarize this document",
    "What are the key points?",
    "List important dates and numbers",
  ];

  // Create new chat
  const handleNewChat = () => {
    setActiveSession(null);
    setMessages([]);
    setSelectedFiles([]);
    setUploadedDocuments([]);
    setPreviewDocument(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
    setQuestion("");
    setError("");
  };

  // Open previous chat
  const handleSelectChat = async (sessionId) => {
    setLoading(true);
    setError("");
    setPreviewDocument(null);
    setActiveSession(sessionId);

    try {
      const response = await fetch(
        `${API_URL}/api/sessions/${sessionId}/messages`,
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to open chat.");
      }

      setMessages(data.messages || []);
      setSelectedFiles([]);

      const documentsResponse = await fetch(
        `${API_URL}/api/sessions/${sessionId}/documents`,
      );
      const documentsData = await documentsResponse.json();

      if (!documentsResponse.ok) {
        throw new Error(
          documentsData.detail || "Unable to load uploaded PDFs.",
        );
      }

      setUploadedDocuments(documentsData.documents || []);
    } catch (err) {
      setError(err.message);
      setActiveSession(null);
    } finally {
      setLoading(false);
    }
  };

  // Send question
  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!activeSession) {
      setError("Please upload a PDF or select an existing chat.");
      return;
    }

    if (!question.trim() || loading) return;

    const currentQuestion = question.trim();

    setQuestion("");
    setError("");

    setMessages((prev) => [
      ...prev,
      {
        id: `temp-${Date.now()}`,
        role: "user",
        content: currentQuestion,
      },
    ]);

    setLoading(true);
    setIsThinking(true);

    try {
      const formData = new FormData();
      formData.append("question", currentQuestion);

      const response = await fetch(
        `${API_URL}/api/sessions/${activeSession}/messages`,
        {
          method: "POST",
          body: formData,
        },
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to generate answer.");
      }

      setMessages((prev) => [
        ...prev,
        {
          id: `answer-${Date.now()}`,
          role: "assistant",
          content: data.answer,
          sources: data.sources || [],
        },
      ]);
      if (data.title_warning) {
        setError(data.title_warning);
      }
    } catch (err) {
      setError(err.message);
      setIsThinking(false);
      await handleSelectChat(activeSession);
    } finally {
      setLoading(false);
      setIsThinking(false);
      loadSessions();
    }
  };

  // Delete chat
  const handleDeleteChat = async (sessionId) => {
    const confirmed = window.confirm(
      "Are you sure you want to delete this conversation?",
    );

    if (!confirmed) return;

    try {
      const response = await fetch(`${API_URL}/api/sessions/${sessionId}`, {
        method: "DELETE",
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Delete failed.");
      }

      if (activeSession === sessionId) {
        handleNewChat();
      }

      await loadSessions();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDeleteDocument = async (document) => {
    if (!activeSession) return;

    const confirmed = window.confirm(
      `Delete "${document.filename}" and its stored vectors?`,
    );
    if (!confirmed) return;

    if (previewDocument?.id === document.id) {
      setPreviewDocument(null);
    }

    setDeletingDocumentId(document.id);
    setError("");

    try {
      const response = await fetch(
        `${API_URL}/api/sessions/${activeSession}/documents/${document.id}`,
        { method: "DELETE" },
      );
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to delete PDF.");
      }

      setUploadedDocuments(data.documents || []);
      await loadSessions();
    } catch (err) {
      setError(err.message);
    } finally {
      setDeletingDocumentId(null);
    }
  };

  const uploadMultiplePDFs = async () => {
    if (!selectedFiles.length) {
      setError("Please select PDF files first.");
      return;
    }

    try {
      setUploading(true);
      setError("");

      let sessionId = activeSession;
      let filesToUpload = selectedFiles;

      if (!sessionId) {
        const firstFileForm = new FormData();
        firstFileForm.append("file", selectedFiles[0]);

        const createResponse = await fetch(`${API_URL}/api/sessions`, {
          method: "POST",
          body: firstFileForm,
        });
        const createData = await createResponse.json();

        if (!createResponse.ok) {
          throw new Error(createData.detail || "Unable to create chat.");
        }

        sessionId = createData.session?.id;
        if (!sessionId) {
          throw new Error("The server did not return a chat session ID.");
        }

        setActiveSession(sessionId);
        setMessages([]);
        setUploadedDocuments([
          {
            id: createData.session.document_id,
            filename: selectedFiles[0].name,
            is_primary: true,
          },
        ]);

        filesToUpload = selectedFiles.slice(1);
        setSelectedFiles(filesToUpload);
        if (fileInputRef.current) {
          fileInputRef.current.value = "";
        }
      }

      if (filesToUpload.length > 0) {
        const formData = new FormData();
        filesToUpload.forEach((selectedFile) => {
          formData.append("files", selectedFile);
        });

        const response = await fetch(
          `${API_URL}/api/sessions/${sessionId}/documents`,
          {
            method: "POST",
            body: formData,
          },
        );
        const data = await response.json();

        if (!response.ok) {
          throw new Error(data.detail || "Upload failed.");
        }

        setUploadedDocuments((prev) => [...prev, ...data.documents]);
      }

      setSelectedFiles([]);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
      await loadSessions();
    } catch (error) {
      setError(error.message);
    } finally {
      setUploading(false);
    }
  };

  const activeChat = sessions.find((session) => session.id === activeSession);
  const handleExportConversation = async (format) => {
    if (!activeSession) return;

    setExportingFormat(format);
    setError("");

    try {
      const response = await fetch(
        `${API_URL}/api/sessions/${activeSession}/messages`,
      );
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to load conversation.");
      }

      const conversation = data.messages || [];
      if (conversation.length === 0) {
        throw new Error("There are no messages to export yet.");
      }

      const title =
        activeChat?.title || activeChat?.filename || "Conversation";
      const safeTitle =
        title.replace(/[<>:"/\\|?*]/g, "-").trim() || "Conversation";
      const exportedAt = new Date().toLocaleString();

      if (format === "txt") {
        const transcript = [
          title,
          `Exported: ${exportedAt}`,
          "",
          ...conversation.flatMap((message) => [
            message.role === "user" ? "You:" : "Assistant:",
            message.content || "",
            "",
          ]),
        ].join("\n");
        const blob = new Blob(["\uFEFF", transcript], {
          type: "text/plain;charset=utf-8",
        });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = `${safeTitle}.txt`;
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
        return;
      }

      const { jsPDF } = await import("jspdf");
      const pdf = new jsPDF({ unit: "pt", format: "a4" });
      const margin = 48;
      const pageWidth = pdf.internal.pageSize.getWidth();
      const pageHeight = pdf.internal.pageSize.getHeight();
      let y = margin;

      const writeText = (text, fontSize, fontStyle = "normal", gap = 6) => {
        pdf.setFont("helvetica", fontStyle);
        pdf.setFontSize(fontSize);
        const lines = pdf.splitTextToSize(
          String(text || " "),
          pageWidth - margin * 2,
        );
        const lineHeight = fontSize * 1.4;

        for (const line of lines) {
          if (y + lineHeight > pageHeight - margin) {
            pdf.addPage();
            y = margin;
          }
          pdf.text(line, margin, y);
          y += lineHeight;
        }
        y += gap;
      };

      writeText(title, 18, "bold", 4);
      writeText(`Exported: ${exportedAt}`, 9, "normal", 14);

      conversation.forEach((message) => {
        writeText(
          message.role === "user" ? "You" : "Assistant",
          11,
          "bold",
          3,
        );
        writeText(message.content || "", 11, "normal", 12);
      });

      pdf.save(`${safeTitle}.pdf`);
    } catch (err) {
      setError(err.message || "Conversation export failed.");
    } finally {
      setExportingFormat(null);
    }
  };

  const uploadButtonLabel = uploading
    ? "Uploading..."
    : activeSession
      ? selectedFiles.length > 0
        ? `Add ${selectedFiles.length} PDF${selectedFiles.length === 1 ? "" : "s"}`
        : "Add PDFs"
      : selectedFiles.length > 1
        ? `Start with ${selectedFiles.length} PDFs`
        : "Start conversation";

  const uploadCard = (
    <div className="upload-card">
      <label
        className={`dropzone ${dragging ? "dragging" : ""}`}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        <div className="upload-icon">📄</div>
        <strong>Drop your PDFs here</strong>
        <span>or click to browse (up to 5 PDFs)</span>
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,application/pdf"
          multiple
          onChange={handleFileSelection}
        />
      </label>

      {selectedFiles.length > 0 && (
        <div className="selected-files">
          {selectedFiles.map((selectedFile, index) => (
            <p key={`${selectedFile.name}-${index}`}>{selectedFile.name}</p>
          ))}
        </div>
      )}

      <button
        className="upload-btn"
        onClick={uploadMultiplePDFs}
        disabled={uploading || selectedFiles.length === 0}
      >
        {uploadButtonLabel}
      </button>
    </div>
  );
  const activeUploadControls = (
    <div
      className={`active-upload-controls ${dragging ? "dragging" : ""}`}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
    >
      <input
        ref={fileInputRef}
        className="compact-file-input"
        type="file"
        accept=".pdf,application/pdf"
        multiple
        onChange={handleFileSelection}
      />
      <button
        type="button"
        className="compact-add-pdfs"
        onClick={() => fileInputRef.current?.click()}
        disabled={uploading}
      >
        <Plus size={16} />
        Add PDFs
      </button>
      <span className="active-drop-hint">Drop PDFs to add</span>

      {selectedFiles.length > 0 && (
        <>
          <div className="selected-files compact-selected-files">
            {selectedFiles.map((selectedFile, index) => (
              <p key={`${selectedFile.name}-${index}`}>{selectedFile.name}</p>
            ))}
          </div>
          <button
            type="button"
            className="compact-upload-submit"
            onClick={uploadMultiplePDFs}
            disabled={uploading}
          >
            {uploadButtonLabel}
          </button>
        </>
      )}
    </div>
  );

  return (
    <div className="app-layout">
      {sidebarOpen && (
        <button
          type="button"
          className="sidebar-backdrop"
          aria-label="Close conversation sidebar"
          onClick={() => setSidebarOpen(false)}
        />
      )}
      <ChatSidebar
        sessions={sessions}
        activeSession={activeSession}
        isOpen={sidebarOpen}
        onNewChat={() => {
          setSidebarOpen(false);
          handleNewChat();
        }}
        onSelectChat={(sessionId) => {
          setSidebarOpen(false);
          handleSelectChat(sessionId);
        }}
        onDeleteChat={handleDeleteChat}
        loading={historyLoading}
      />

      <main className="main-chat">
        <header className="top-header">
          <div className="header-title">
            <button
              type="button"
              className="mobile-menu-toggle"
              onClick={() => setSidebarOpen((open) => !open)}
              aria-expanded={sidebarOpen}
              aria-controls="chat-sidebar"
              aria-label={sidebarOpen ? "Close sidebar" : "Open sidebar"}
            >
              {sidebarOpen ? <X size={19} /> : <Menu size={19} />}
            </button>
            <div>
              <h2>AI Document Assistant</h2>
              <p>Intelligent document conversations</p>
            </div>
          </div>

          <div className="header-actions">
            <button
              type="button"
              className="theme-toggle"
              onClick={() =>
                setTheme((currentTheme) =>
                  currentTheme === "dark" ? "light" : "dark",
                )
              }
              aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
              title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
            >
              {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
              <span>{theme === "dark" ? "Light" : "Dark"}</span>
            </button>
            {activeSession && messages.length > 0 && (
              <div className="export-actions" aria-label="Download conversation">
                <button
                  type="button"
                  className="export-btn"
                  onClick={() => handleExportConversation("txt")}
                  disabled={exportingFormat !== null || loading}
                  title="Download conversation as text"
                  aria-label="Download conversation as TXT"
                >
                  {exportingFormat === "txt" ? "Preparing..." : "TXT"}
                </button>
                <button
                  type="button"
                  className="export-btn"
                  onClick={() => handleExportConversation("pdf")}
                  disabled={exportingFormat !== null || loading}
                  title="Download conversation as PDF"
                  aria-label="Download conversation as PDF"
                >
                  {exportingFormat === "pdf" ? "Preparing..." : "PDF"}
                </button>
              </div>
            )}
            <span className="status-badge">AI online</span>
          </div>
        </header>

        {!activeSession ? (
          <section className="welcome-screen">
            <div className="welcome-icon">✦</div>

            <h1>What would you like to understand?</h1>

            <p>
              Upload a PDF and ask questions in plain language. Every answer
              points back to the page it came from.
            </p>

            {uploadCard}
          </section>
        ) : (
          <>
            <div className="active-document">
              <span>📄</span>
              <div>
                <strong>{activeChat?.filename || "PDF Document"}</strong>
              </div>
            </div>

            {activeUploadControls}

            <details className="uploaded-documents">
              <summary>Uploaded PDFs ({uploadedDocuments.length})</summary>
              {uploadedDocuments.length === 0 ? (
                <p className="no-documents">No PDFs uploaded yet.</p>
              ) : (
                uploadedDocuments.map((doc) => (
                  <div key={doc.id} className="document-item">
                    <span>📄 {doc.filename}</span>
                    <div className="document-actions">
                      <button
                        type="button"
                        className="preview-document-btn"
                        onClick={() => setPreviewDocument(doc)}
                        aria-label={`Preview ${doc.filename}`}
                        title={`Preview ${doc.filename}`}
                      >
                        Preview
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteDocument(doc)}
                        disabled={deletingDocumentId !== null}
                        aria-label={`Delete ${doc.filename}`}
                        title={`Delete ${doc.filename}`}
                      >
                        {deletingDocumentId === doc.id
                          ? "Deleting..."
                          : "Delete"}
                      </button>
                    </div>
                  </div>
                ))
              )}
            </details>

            <section className="messages-container">
              <div className="messages-inner">
                {messages.length === 0 && (
                  <div className="empty-messages">
                    <h2>Ask anything about your PDF</h2>
                    <p>Your document is ready. Try one of these:</p>

                    <div className="suggestions">
                      {suggestions.map((text) => (
                        <button
                          key={text}
                          type="button"
                          className="suggestion-chip"
                          onClick={() => setQuestion(text)}
                        >
                          {text}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {messages.map((message) => (
                  <div
                    key={message.id}
                    className={`message-row ${message.role}`}
                  >
                    <div className="message-avatar">
                      {message.role === "user" ? "You" : "✦"}
                    </div>

                    <div className="message-content">
                      {message.role === "assistant" ? (
                        <div className="markdown-content">
                          <ReactMarkdown remarkPlugins={[remarkGfm]}>
                            {message.content || ""}
                          </ReactMarkdown>
                        </div>
                      ) : (
                        <p>{message.content}</p>
                      )}

                      {message.role === "assistant" &&
                        message.sources?.length > 0 && (
                          <div className="source-citations">
                            <p className="source-title">Sources</p>

                            <div className="source-list">
                              {message.sources.map((page, index) => (
                                <span
                                  key={`${page}-${index}`}
                                  className="source-badge"
                                >
                                  Page {page}
                                </span>
                              ))}
                            </div>
                          </div>
                        )}
                    </div>
                  </div>
                ))}

                {isThinking && (
                  <div className="message-row assistant">
                    <div className="message-avatar">✦</div>
                    <div className="message-content">
                      <div className="typing" role="status" aria-live="polite">
                        <i aria-hidden="true" />
                        <i aria-hidden="true" />
                        <i aria-hidden="true" />
                        <span className="typing-label">
                          AI is thinking...
                        </span>
                      </div>
                    </div>
                  </div>
                )}

                <div ref={bottomRef} />
              </div>
            </section>

            <div className="composer">
              <form className="message-form" onSubmit={handleSubmit}>
                <input
                  type="text"
                  placeholder="Ask anything about your document..."
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  disabled={loading}
                />

                <button type="submit" disabled={loading || !question.trim()}>
                  {isThinking ? "Sending..." : "Send"}
                </button>
              </form>

              <p className="disclaimer">
                AI can make mistakes. Verify important information.
              </p>
            </div>
          </>
        )}

        {error && (
          <div className="error-message">
            {error}
            <button onClick={() => setError("")}>×</button>
          </div>
        )}
      </main>

      {previewDocument && activeSession && (
        <div
          className="pdf-preview-backdrop"
          onClick={(event) => {
            if (event.target === event.currentTarget) {
              setPreviewDocument(null);
            }
          }}
        >
          <section
            className="pdf-preview-dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="pdf-preview-title"
          >
            <header className="pdf-preview-header">
              <h2 id="pdf-preview-title">{previewDocument.filename}</h2>
              <div className="pdf-preview-actions">
                <a
                  href={`${API_URL}/api/sessions/${activeSession}/documents/${previewDocument.id}/preview`}
                  target="_blank"
                  rel="noreferrer"
                >
                  Open in new tab
                </a>
                <button
                  type="button"
                  onClick={() => setPreviewDocument(null)}
                  aria-label="Close PDF preview"
                  title="Close preview"
                >
                  <X size={18} />
                </button>
              </div>
            </header>
            <iframe
              className="pdf-preview-frame"
              src={`${API_URL}/api/sessions/${activeSession}/documents/${previewDocument.id}/preview`}
              title={`PDF preview: ${previewDocument.filename}`}
            />
          </section>
        </div>
      )}
    </div>
  );
}
