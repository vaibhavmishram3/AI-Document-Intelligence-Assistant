import { useState } from "react";
import "../styles/ChatSidebar.css";

export default function ChatSidebar({
  sessions,
  activeSession,
  onNewChat,
  onSelectChat,
  onDeleteChat,
  loading,
  isOpen = false,
}) {
  const [searchQuery, setSearchQuery] = useState("");
  const normalizedQuery = searchQuery.trim().toLowerCase();
  const filteredSessions = sessions.filter((session) => {
    const searchableName = `${session.title || ""} ${session.filename || ""}`;
    return searchableName.toLowerCase().includes(normalizedQuery);
  });

  return (
    <aside
      id="chat-sidebar"
      className={`chat-sidebar ${isOpen ? "mobile-open" : ""}`}
    >
      <div className="brand">
        <div className="brand-mark">D</div>
        <div>
          <h2>DocuMind</h2>
          <p>Document intelligence</p>
        </div>
      </div>

      <button className="new-chat-btn" onClick={onNewChat}>
        <span className="plus">+</span>
        New chat
      </button>

      <div className="history-section">
        <h4>Conversations</h4>
        <input
          className="conversation-search"
          type="search"
          aria-label="Search conversations by name"
          placeholder="Search chats..."
          value={searchQuery}
          onChange={(event) => setSearchQuery(event.target.value)}
        />

        {loading && <p className="sidebar-empty">Loading chats...</p>}

        {!loading && sessions.length === 0 && (
          <p className="sidebar-empty">
            No conversations yet. Upload a PDF to start one.
          </p>
        )}

        {!loading && sessions.length > 0 && filteredSessions.length === 0 && (
          <p className="sidebar-empty">No chats match your search.</p>
        )}

        {filteredSessions.map((session) => (
          <div
            key={session.id}
            className={`history-item ${
              activeSession === session.id ? "active" : ""
            }`}
          >
            <button
              className="history-title"
              onClick={() => onSelectChat(session.id)}
              title={
                session.filename && session.filename !== session.title
                  ? `${session.title} — ${session.filename}`
                  : session.title || session.filename
              }
            >
              <span className="doc-icon">📄</span>
              <span className="doc-name">
                {session.title || session.filename}
              </span>
            </button>

            <button
              className="delete-chat-btn"
              title="Delete chat"
              aria-label="Delete chat"
              onClick={() => onDeleteChat(session.id)}
            >
              ×
            </button>
          </div>
        ))}
      </div>

      <div className="sidebar-footer">
        <span className="footer-dot" />
        <div>
          <span>AI document assistant</span>
          <small>Powered by Gemini AI</small>
        </div>
      </div>
    </aside>
  );
}