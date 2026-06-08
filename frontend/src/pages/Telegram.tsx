import { useState, useEffect } from "react";
import { startTelegramBot, stopTelegramBot, getTelegramStatus } from "../lib/api";

const COMMANDS = [
  { cmd: "/start", desc: "Show help menu" },
  { cmd: "/mindmap", desc: "Crawl site and rebuild mind map" },
  { cmd: "/ideas", desc: "Generate AI campaign ideas from mind map" },
  { cmd: "/post <platform> <topic>", desc: "Create and preview a social post" },
  { cmd: "/newsletter", desc: "Generate a weekly newsletter draft" },
  { cmd: "/email <article title>", desc: "Create an email campaign" },
  { cmd: "/image <description>", desc: "Generate an image with DALL-E 3" },
  { cmd: "/video <topic>", desc: "Generate a short video script" },
  { cmd: "/queue", desc: "List pending campaign drafts" },
  { cmd: "/publish <id>", desc: "Publish a campaign to all its platforms" },
];

export default function TelegramPage() {
  const [status, setStatus] = useState<"running" | "stopped" | "loading">("loading");
  const [msg, setMsg] = useState("");

  const fetchStatus = () =>
    getTelegramStatus().then((d) => setStatus(d.status)).catch(() => setStatus("stopped"));

  useEffect(() => {
    fetchStatus();
    const iv = setInterval(fetchStatus, 5000);
    return () => clearInterval(iv);
  }, []);

  const handleStart = async () => {
    setMsg("");
    try {
      const r = await startTelegramBot();
      setMsg(r.status === "already_running" ? "Bot is already running." : "✅ Bot started!");
      fetchStatus();
    } catch (e: any) {
      setMsg("❌ " + (e?.response?.data?.detail || "Failed to start bot — check Telegram token in Settings"));
    }
  };

  const handleStop = async () => {
    await stopTelegramBot();
    setMsg("Bot stopped.");
    fetchStatus();
  };

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Telegram Bot</h1>
        <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
          <span className={`bot-status ${status === "running" ? "running" : "stopped"}`}>
            <span className={`status-dot ${status === "running" ? "running" : "stopped"}`} />
            {status === "loading" ? "Checking…" : status === "running" ? "Running" : "Stopped"}
          </span>
          {status !== "running" ? (
            <button className="btn-success" onClick={handleStart}>▶ Start Bot</button>
          ) : (
            <button className="btn-danger" onClick={handleStop}>⏹ Stop Bot</button>
          )}
        </div>
      </div>

      {msg && (
        <div className={`alert ${msg.startsWith("✅") ? "alert-success" : msg.startsWith("❌") ? "alert-error" : "alert-info"}`}>
          {msg}
        </div>
      )}

      <div className="grid-2" style={{ gap: 20, alignItems: "start" }}>
        <div>
          <div className="section">
            <div className="section-title">Setup Instructions</div>
            <div className="card">
              <ol style={{ paddingLeft: 18, fontSize: 13, lineHeight: 2 }}>
                <li>Create a bot with <strong>@BotFather</strong> on Telegram → <code>/newbot</code></li>
                <li>Copy the bot token to <strong>Settings → Telegram Bot Token</strong></li>
                <li>Optionally set <strong>Allowed Chat IDs</strong> to restrict access</li>
                <li>Click <strong>Start Bot</strong> above</li>
                <li>Open your Telegram bot and send <code>/start</code></li>
              </ol>
            </div>
          </div>

          <div className="section">
            <div className="section-title">Publishing Flow</div>
            <div className="card" style={{ fontSize: 13, lineHeight: 1.8 }}>
              <p style={{ color: "var(--muted)", marginBottom: 8 }}>Via Telegram you can:</p>
              <ul style={{ paddingLeft: 18 }}>
                <li>Generate content with one command</li>
                <li>Preview the draft inline in chat</li>
                <li>Tap <strong>✅ Publish Now</strong> to push to all platforms</li>
                <li>Tap <strong>❌ Discard</strong> to remove the draft</li>
                <li>Use <code>/queue</code> + <code>/publish &lt;id&gt;</code> for queued items</li>
              </ul>
            </div>
          </div>
        </div>

        <div>
          <div className="section-title">Available Commands</div>
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {COMMANDS.map((c) => (
              <div key={c.cmd} className="card" style={{ padding: "10px 14px" }}>
                <code style={{ color: "var(--accent)", fontSize: 13 }}>{c.cmd}</code>
                <div style={{ fontSize: 12, color: "var(--muted)", marginTop: 3 }}>{c.desc}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
