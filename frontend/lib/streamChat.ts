type Meta = { domain?: string; tool?: string };
type Final = { answer_markdown?: string; sources?: any[] };

export async function streamChat(opts: {
  apiBase: string;
  sessionId: string;
  message: string;
  onMeta: (m: Meta) => void;
  onDelta: (d: string) => void;
  onFinal: (f: Final) => void;
}) {
  const res = await fetch(`${opts.apiBase}/api/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: opts.sessionId, message: opts.message })
  });

  if (!res.ok || !res.body) throw new Error(`Stream failed: ${res.status}`);

  const reader = res.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buf = "";

  function emitEvent(type: string, dataStr: string) {
    const data = JSON.parse(dataStr);
    if (type === "meta") opts.onMeta(data);
    if (type === "delta") opts.onDelta(data.text || "");
    if (type === "final") opts.onFinal(data);
    if (type === "error") throw new Error(data.message || "Unknown error");
  }

  let currentEvent = "message";
  let currentData = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    while (true) {
      const idx = buf.indexOf("\n");
      if (idx === -1) break;
      const line = buf.slice(0, idx).replace(/\r$/, "");
      buf = buf.slice(idx + 1);

      if (line.startsWith("event:")) currentEvent = line.slice("event:".length).trim();
      else if (line.startsWith("data:")) currentData += line.slice("data:".length).trim();
      else if (line === "") {
        if (currentData) emitEvent(currentEvent, currentData);
        currentEvent = "message";
        currentData = "";
      }
    }
  }
}

