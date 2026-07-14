import { useState, useEffect, useRef } from "react";
import { useDispatch, useSelector } from "react-redux";
import { addUserMessage, sendChatMessage } from "../store/crmSlice";

const QUICK_PROMPTS = [
  { label: "📋 Log Interaction", text: "Log interaction for HCP ID 1: Met via Meeting. Discussed the efficacy of OncoBoost, doctor showed strong interest, no major objections, agreed to review trial data. Follow up in 2 weeks.", step: 1 },
  { label: "✏️ Edit Interaction", text: "Edit interaction ID 1: Change the summary to 'Discussed OncoBoost trial results, doctor requested more comparative data.'", step: 2 },
  { label: "👤 Get HCP Profile", text: "Get the profile for HCP ID 1.", step: 3 },
  { label: "📜 Recent Interactions", text: "Show me the last 3 interactions for HCP ID 1.", step: 4 },
  { label: "🎯 Next Best Action", text: "What is the recommended next best action for HCP ID 1?", step: 5 },
  { label: "✅ Create Follow-up", text: "Create a follow-up task for HCP ID 1: title 'Send Phase III PDF', due date 2026-07-28.", step: 6 },
];

export default function ChatInterface() {
  const dispatch = useDispatch();
  const { messages, loading, selectedHcpId } = useSelector((state) => state.crm);
  const [message, setMessage] = useState("");
  const messagesEndRef = useRef(null);

  // Auto-scroll to latest message
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!message.trim() || loading) return;
    dispatch(addUserMessage(message));
    dispatch(sendChatMessage({ message, hcp_id: selectedHcpId }));
    setMessage("");
  };

  const handleQuickPrompt = (text) => {
    if (loading) return; // prevent double-clicks while waiting
    dispatch(addUserMessage(text));
    dispatch(sendChatMessage({ message: text, hcp_id: selectedHcpId }));
  };

  return (
    <div className="chat card ai-sidebar">
      <div className="chat-header ai-header">
        <h2>🔵 AI Assistant</h2>
        <p className="subtitle">Log interactions via natural language</p>
      </div>

      <div className="quick-prompts">
        <p className="quick-label">Try a tool: {loading && <span className="loading-indicator">⏳ waiting...</span>}</p>
        <div className="quick-chips">
          {QUICK_PROMPTS.map((p) => (
            <button
              key={p.label}
              className={`quick-chip ${loading ? "chip-disabled" : ""}`}
              onClick={() => handleQuickPrompt(p.text)}
              disabled={loading}
              title={loading ? "Wait for the current response before clicking the next tool" : `Step ${p.step}: ${p.label}`}
            >
              {p.label}
            </button>
          ))}
        </div>
        {loading && (
          <p className="chip-warning">⚠️ Please wait for the agent response before clicking the next tool.</p>
        )}
      </div>

      <div className="messages">
        {messages.length === 0 && (
          <div className="empty-state-chat">
            <p>💡 <strong>Auto-fill form:</strong> Type "I am Dr. John Smith from Apollo Hospital, pincode 400001, address 123 MG Road" — the <em>Add HCP Profile</em> tab on the left will auto-fill.</p>
            <br />
            <p>Or use the quick-tool buttons above to demo all 6 LangGraph tools. <strong>Click one at a time and wait for the response!</strong></p>
          </div>
        )}
        {messages.map((msg, index) => (
          <div key={index} className={`message ${msg.role}`}>
            <strong>{msg.role === "user" ? "You" : "Agent"}</strong>
            <p>{msg.content}</p>
          </div>
        ))}
        {loading && (
          <div className="message assistant">
            <p>⏳ Agent is thinking...</p>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <form onSubmit={handleSubmit} className="chat-input">
        <input
          placeholder="Describe interaction or ask anything..."
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          disabled={loading}
        />
        <button type="submit" className="log-btn" disabled={loading}>
          🔼 Send
        </button>
      </form>
    </div>
  );
}