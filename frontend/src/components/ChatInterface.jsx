import { useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { addUserMessage, sendChatMessage } from "../store/crmSlice";

const QUICK_PROMPTS = [
  { label: "📋 Log Interaction", text: "Log interaction for HCP ID 1: Met via Meeting. Discussed the efficacy of OncoBoost, doctor showed strong interest, no major objections, agreed to review trial data. Follow up in 2 weeks." },
  { label: "✏️ Edit Interaction", text: "Edit interaction ID 1: Change the summary to 'Discussed OncoBoost trial results, doctor requested more comparative data.'" },
  { label: "👤 Get HCP Profile", text: "Get the profile for HCP ID 1." },
  { label: "📜 Recent Interactions", text: "Show me the last 3 interactions for HCP ID 1." },
  { label: "🎯 Next Best Action", text: "What is the recommended next best action for HCP ID 1?" },
  { label: "✅ Create Follow-up", text: "Create a follow-up task for HCP ID 1: title 'Send Phase III PDF', due date 2026-07-28." },
];

export default function ChatInterface() {
  const dispatch = useDispatch();
  const { messages, loading, selectedHcpId } = useSelector((state) => state.crm);
  const [message, setMessage] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!message.trim()) return;
    dispatch(addUserMessage(message));
    dispatch(sendChatMessage({ message, hcp_id: selectedHcpId }));
    setMessage("");
  };

  const handleQuickPrompt = (text) => {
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
        <p className="quick-label">Try a tool:</p>
        <div className="quick-chips">
          {QUICK_PROMPTS.map((p) => (
            <button key={p.label} className="quick-chip" onClick={() => handleQuickPrompt(p.text)}>
              {p.label}
            </button>
          ))}
        </div>
      </div>

      <div className="messages">
        {messages.length === 0 && (
          <div className="empty-state-chat">
            <p>💡 <strong>Auto-fill form:</strong> Type "I am Dr. John Smith from Apollo Hospital, pincode 400001, address 123 MG Road" — the <em>Add HCP Profile</em> tab on the left will auto-fill.</p>
            <br />
            <p>Or use the quick-tool buttons above to demo all 6 LangGraph tools.</p>
          </div>
        )}
        {messages.map((msg, index) => (
          <div key={index} className={`message ${msg.role}`}>
            <strong>{msg.role === "user" ? "You" : "Agent"}</strong>
            <p>{msg.content}</p>
          </div>
        ))}
        {loading && <div className="message assistant"><p>⏳ Thinking...</p></div>}
      </div>

      <form onSubmit={handleSubmit} className="chat-input">
        <input
          placeholder="Describe interaction or ask anything..."
          value={message}
          onChange={(e) => setMessage(e.target.value)}
        />
        <button type="submit" className="log-btn">🔼 Send</button>
      </form>
    </div>
  );
}