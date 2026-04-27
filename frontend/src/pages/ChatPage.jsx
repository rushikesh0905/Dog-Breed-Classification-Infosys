import { useState } from "react";
import { notify } from "../components/NotificationContainer";
import { useAuth } from "../context/AuthContext";

function marked(text) {
  let value = text || "";
  value = value.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  value = value.replace(/^# (.+)$/gm, "<h1>$1</h1>");
  value = value.replace(/^## (.+)$/gm, "<h2>$1</h2>");
  value = value.replace(/^• (.+)$/gm, "<li>$1</li>");
  value = value.replace(/(<li>.*<\/li>)/s, "<ul>$1</ul>");
  value = value.replace(/\n/g, "<br>");
  return value;
}

export default function ChatPage() {
  const { apiFetch } = useAuth();
  const [message, setMessage] = useState("");
  const [file, setFile] = useState(null);
  const [sending, setSending] = useState(false);
  const [messages, setMessages] = useState([
    {
      who: "bot",
      text: "👋 Hello! I'm your AI dog breed assistant. Ask me about any dog breed, their characteristics, care requirements, and more!\n\n**Try asking:**\n• Tell me about Golden Retrievers\n• What's a good family dog?\n• How much exercise does a Labrador need?\n• Upload a photo to identify the breed",
    },
  ]);

  const sendMessage = async (e) => {
    e.preventDefault();
    const trimmed = message.trim();
    const userText = trimmed || (file ? "📸 Image uploaded" : "");
    if (!userText || sending) return;

    setMessages((prev) => [...prev, { who: "user", text: userText }, { who: "bot", typing: true }]);
    setSending(true);

    try {
      const formData = new FormData();
      formData.append("message", trimmed);
      if (file) formData.append("image", file);

      const res = await apiFetch("/chat", {
        method: "POST",
        body: formData,
      });
      const data = await res.json();

      setMessages((prev) => {
        const withoutTyping = prev.filter((m) => !m.typing);
        if (data.success) {
          const next = [...withoutTyping, { who: "bot", text: data.response || "No response" }];
          if (data.top_prediction) {
            next.push({ who: "bot", text: `📌 **Predicted Breed:** ${data.top_prediction.breed} (${Number(data.top_prediction.confidence).toFixed(1)}% confidence)` });
          }
          return next;
        }
        return [...withoutTyping, { who: "bot", text: `❌ Error: ${data.error || "Unknown error"}` }];
      });

      notify("Message sent to dog assistant!", "info");
    } catch (error) {
      setMessages((prev) => [...prev.filter((m) => !m.typing), { who: "bot", text: `❌ Request failed: ${error.message}` }]);
    } finally {
      setMessage("");
      setFile(null);
      setSending(false);
    }
  };

  return (
    <div className="chat-container">
      <div className="chat-header">
        <h1>🐕 Dog Breed Assistant</h1>
        <p>Ask me anything about dog breeds, characteristics, care, and training!</p>
      </div>
      <div className="chat-meta">Upload a photo or ask a question about any dog breed</div>

      <div className="messages" aria-live="polite">
        {messages.map((m, i) => (
          <div className={`msg ${m.who}`} key={`${m.who}-${i}`}>
            <div className={`bubble ${m.who}`}>
              {m.typing ? (
                <div>typing...</div>
              ) : m.who === "bot" ? (
                <span dangerouslySetInnerHTML={{ __html: marked(m.text) }} />
              ) : (
                m.text
              )}
            </div>
          </div>
        ))}
      </div>

      <form className="chat-controls" onSubmit={sendMessage}>
        <input
          type="text"
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Ask about a breed, care tips, etc..."
          autoComplete="off"
        />
        <input type="file" accept="image/*" onChange={(e) => setFile(e.target.files?.[0] || null)} title="Upload a dog image" />
        <button type="submit" disabled={sending}>{sending ? "Sending..." : "Send"}</button>
      </form>
    </div>
  );
}
