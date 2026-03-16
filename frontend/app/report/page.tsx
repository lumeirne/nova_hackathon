"use client";

import { useState, useRef, useEffect } from "react";
import { sendChatMessage } from "@/app/lib/api";

interface Message {
  role: "user" | "assistant";
  content: string;
}

const WELCOME = `Hello! I'm **CityPulse**, your urban issue reporting assistant. 🏙️

Please describe the issue you'd like to report. Be as detailed as possible — what's the problem, where exactly is it, and how severe does it seem?`;

export default function ReportPage() {
  const [sessionId] = useState(() => crypto.randomUUID());
  const [messages, setMessages] = useState<Message[]>([
    { role: "assistant", content: WELCOME },
  ]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [location, setLocation] = useState<{ lat: number; lng: number } | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || sending) return;
    const userMessage = input.trim();
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: userMessage }]);
    setSending(true);

    try {
      const context: Record<string, unknown> = {};
      if (location) context.location = location;

      const data = await sendChatMessage(sessionId, userMessage, context);
      setMessages((prev) => [...prev, { role: "assistant", content: data.reply }]);
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "⚠️ Sorry, something went wrong. Please try again." },
      ]);
    } finally {
      setSending(false);
    }
  };

  const handleGetLocation = () => {
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          setLocation({ lat: pos.coords.latitude, lng: pos.coords.longitude });
          setInput(`Location captured: ${pos.coords.latitude.toFixed(5)}, ${pos.coords.longitude.toFixed(5)}`);
        },
        () => setInput("Could not get location. Please type your address."),
      );
    }
  };

  return (
    <div className="mx-auto flex h-[calc(100vh-4rem)] max-w-3xl flex-col px-4 py-6">
      {/* Header */}
      <div className="mb-4 text-center">
        <h1 className="text-2xl font-bold tracking-tight">Report an Issue</h1>
        <p className="mt-1 text-sm text-surface-400">Chat with our AI assistant to submit your report</p>
      </div>

      {/* Message area */}
      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto rounded-2xl border border-surface-800/50 bg-surface-900/50 p-4 space-y-4"
      >
        {messages.map((msg, i) => (
          <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
            <div className={`max-w-[85%] ${msg.role === "user" ? "chat-bubble-user" : "chat-bubble-bot"}`}>
              <div className="whitespace-pre-wrap text-sm leading-relaxed" dangerouslySetInnerHTML={{ __html: formatMarkdown(msg.content) }} />
            </div>
          </div>
        ))}
        {sending && (
          <div className="flex justify-start">
            <div className="chat-bubble-bot">
              <div className="flex items-center gap-2 text-sm text-surface-400">
                <span className="animate-pulse-soft">●</span>
                <span className="animate-pulse-soft" style={{ animationDelay: "0.2s" }}>●</span>
                <span className="animate-pulse-soft" style={{ animationDelay: "0.4s" }}>●</span>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Input area */}
      <div className="mt-4 flex items-center gap-3">
        <button
          onClick={handleGetLocation}
          title="Capture GPS location"
          className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-surface-700 bg-surface-800/50 text-lg transition-colors hover:border-primary-500/50 hover:bg-surface-700"
        >
          📍
        </button>
        <div className="relative flex-1">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
            placeholder="Type your message..."
            className="w-full rounded-xl border border-surface-700 bg-surface-800/50 px-4 py-3 pr-12 text-sm text-white placeholder-surface-500 outline-none transition-colors focus:border-primary-500/50 focus:ring-1 focus:ring-primary-500/25"
          />
        </div>
        <button
          onClick={handleSend}
          disabled={sending || !input.trim()}
          className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-gradient-to-r from-primary-600 to-accent-600 text-white shadow-lg shadow-primary-500/20 transition-all hover:shadow-primary-500/40 disabled:opacity-40 disabled:shadow-none"
        >
          <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" /></svg>
        </button>
      </div>

      {location && (
        <p className="mt-2 text-xs text-emerald-400">
          📍 Location captured: {location.lat.toFixed(5)}, {location.lng.toFixed(5)}
        </p>
      )}
    </div>
  );
}

function formatMarkdown(text: string): string {
  return text
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\n/g, "<br/>");
}
