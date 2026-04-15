"use client";

import { useMemo, useRef, useState } from "react";
import { streamChat } from "../lib/streamChat";

type Msg = { role: "user" | "assistant"; content: string };
type Source = { kind: string; title?: string | null; url?: string | null; snippet?: string | null };

export default function Page() {
  const [sessionId] = useState(() => {
    const existing = typeof window !== "undefined" ? localStorage.getItem("irn_session") : null;
    const sid = existing || crypto.randomUUID();
    if (typeof window !== "undefined") localStorage.setItem("irn_session", sid);
    return sid;
  });

  const [messages, setMessages] = useState<Msg[]>([
    { role: "assistant", content: "Ask me anything (Legal / Medical / Coding / General). I can use RAG and web search when needed." }
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [meta, setMeta] = useState<{ domain?: string; tool?: string; sources?: Source[] }>({});

  const scrollRef = useRef<HTMLDivElement | null>(null);
  const apiBase = useMemo(() => process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000", []);

  function scrollToBottom() {
    const el = scrollRef.current;
    if (!el) return;
    el.scrollTop = el.scrollHeight;
  }

  async function onSend() {
    const text = input.trim();
    if (!text || busy) return;

    setInput("");
    setBusy(true);
    setMeta({});
    setMessages((m) => [...m, { role: "user", content: text }, { role: "assistant", content: "" }]);
    setTimeout(scrollToBottom, 20);

    let current = "";
    try {
      await streamChat({
        apiBase,
        sessionId,
        message: text,
        onMeta: (m) => setMeta((prev) => ({ ...prev, ...m })),
        onDelta: (d) => {
          current += d;
          setMessages((prev) => {
            const copy = [...prev];
            copy[copy.length - 1] = { role: "assistant", content: current };
            return copy;
          });
          scrollToBottom();
        },
        onFinal: (f) => {
          if (f?.sources) setMeta((prev) => ({ ...prev, sources: f.sources }));
        }
      });
    } finally {
      setBusy(false);
      setTimeout(scrollToBottom, 50);
    }
  }

  return (
    <div className="container">
      <div className="header">
        <div className="title">IRN-AI</div>
        <div className="badge">Multi-domain • RAG • Web Search • Memory</div>
      </div>

      <div className="panel">
        <div className="messages" ref={scrollRef}>
          {messages.map((m, idx) => (
            <div className={`row ${m.role}`} key={idx}>
              <div className="bubble">{m.content}</div>
            </div>
          ))}

          {(meta.domain || meta.tool || (meta.sources && meta.sources.length > 0)) && (
            <div className="meta">
              {meta.domain && <div className="pill">domain: {meta.domain}</div>}
              {meta.tool && <div className="pill">tool: {meta.tool}</div>}
              {meta.sources && meta.sources.length > 0 && <div className="pill">sources: {meta.sources.length}</div>}
            </div>
          )}

          {meta.sources && meta.sources.length > 0 && (
            <div className="meta">
              {meta.sources.slice(0, 6).map((s, i) => (
                <div className="pill" key={i} title={s.snippet || ""}>
                  {s.kind}:{s.url ? (
                    <a href={s.url} target="_blank" rel="noreferrer">
                      {s.title || "link"}
                    </a>
                  ) : (
                    <span>{s.title || "source"}</span>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="composer">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Type a message…"
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                onSend();
              }
            }}
          />
          <button onClick={onSend} disabled={busy || !input.trim()}>
            {busy ? "Thinking…" : "Send"}
          </button>
        </div>
      </div>
    </div>
  );
}

