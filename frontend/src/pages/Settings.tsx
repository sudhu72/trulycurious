import { useState, useEffect } from "react";
import { getSettings, updateSettings } from "../lib/api";

interface SettingGroup {
  title: string;
  icon: string;
  keys: { key: string; label: string; placeholder: string; type?: "text" | "password" }[];
}

const GROUPS: SettingGroup[] = [
  {
    title: "AI Models",
    icon: "🤖",
    keys: [
      { key: "anthropic_api_key", label: "Anthropic API Key (Claude)", placeholder: "sk-ant-…", type: "password" },
      { key: "openai_api_key", label: "OpenAI API Key (DALL-E images)", placeholder: "sk-…", type: "password" },
      { key: "runway_api_key", label: "Runway ML API Key (video generation)", placeholder: "rml-…", type: "password" },
    ],
  },
  {
    title: "Telegram",
    icon: "✈️",
    keys: [
      { key: "telegram_bot_token", label: "Bot Token (from @BotFather)", placeholder: "123456:ABC-DEF…", type: "password" },
      { key: "telegram_allowed_chats", label: "Allowed Chat IDs (comma-separated, leave blank for open)", placeholder: "123456789,987654321" },
    ],
  },
  {
    title: "Twitter / X",
    icon: "𝕏",
    keys: [
      { key: "twitter_api_key", label: "API Key", placeholder: "…", type: "password" },
      { key: "twitter_api_secret", label: "API Secret", placeholder: "…", type: "password" },
      { key: "twitter_access_token", label: "Access Token", placeholder: "…", type: "password" },
      { key: "twitter_access_secret", label: "Access Token Secret", placeholder: "…", type: "password" },
    ],
  },
  {
    title: "Facebook",
    icon: "👤",
    keys: [
      { key: "facebook_page_id", label: "Page ID", placeholder: "1234567890" },
      { key: "facebook_page_token", label: "Page Access Token", placeholder: "EAABsb…", type: "password" },
    ],
  },
  {
    title: "Instagram",
    icon: "📸",
    keys: [
      { key: "instagram_account_id", label: "Instagram Business Account ID", placeholder: "1234567890" },
    ],
  },
  {
    title: "LinkedIn",
    icon: "💼",
    keys: [
      { key: "linkedin_access_token", label: "Access Token", placeholder: "AQV…", type: "password" },
      { key: "linkedin_org_id", label: "Organization ID", placeholder: "12345678" },
    ],
  },
  {
    title: "Email (SendGrid)",
    icon: "📧",
    keys: [
      { key: "sendgrid_api_key", label: "SendGrid API Key", placeholder: "SG.…", type: "password" },
      { key: "sendgrid_from_email", label: "From Email", placeholder: "newsletter@trulycurious.com" },
      { key: "sendgrid_test_email", label: "Test Recipient Email", placeholder: "you@example.com" },
    ],
  },
];

export default function SettingsPage() {
  const [values, setValues] = useState<Record<string, string>>({});
  const [edits, setEdits] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    getSettings().then((data) => { setValues(data); setEdits({}); }).catch(() => {});
  }, []);

  const handleChange = (key: string, val: string) => {
    setEdits((prev) => ({ ...prev, [key]: val }));
  };

  const handleSave = async () => {
    setLoading(true);
    setError("");
    setSaved(false);
    try {
      await updateSettings(edits);
      setValues((prev) => ({ ...prev, ...edits }));
      setEdits({});
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch (e: any) {
      setError(e?.message || "Save failed");
    }
    setLoading(false);
  };

  const dirtyCount = Object.keys(edits).length;

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Settings</h1>
        <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
          {saved && <span className="alert alert-success" style={{ margin: 0, padding: "5px 12px" }}>Saved ✅</span>}
          {error && <span className="alert alert-error" style={{ margin: 0, padding: "5px 12px" }}>{error}</span>}
          <button className="btn-primary" onClick={handleSave} disabled={loading || dirtyCount === 0}>
            {loading ? <><span className="spinner" /> Saving…</> : dirtyCount > 0 ? `💾 Save ${dirtyCount} Change${dirtyCount > 1 ? "s" : ""}` : "💾 Save"}
          </button>
        </div>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
        {GROUPS.map((group) => (
          <div key={group.title} className="card">
            <h3 style={{ marginBottom: 16 }}>{group.icon} {group.title}</h3>
            {group.keys.map(({ key, label, placeholder, type }) => {
              const currentVal = edits[key] !== undefined ? edits[key] : values[key] ?? "";
              const isDirty = edits[key] !== undefined;
              return (
                <div key={key} className="form-group">
                  <label style={{ color: isDirty ? "var(--warning)" : "var(--muted)" }}>
                    {label} {isDirty && "● unsaved"}
                  </label>
                  <input
                    type={type === "password" ? "password" : "text"}
                    value={currentVal}
                    onChange={(e) => handleChange(key, e.target.value)}
                    placeholder={placeholder}
                    autoComplete="off"
                  />
                </div>
              );
            })}
          </div>
        ))}
      </div>

      <div className="card" style={{ marginTop: 20, borderColor: "#1e3a5f" }}>
        <h3 style={{ marginBottom: 8 }}>🔒 Security Note</h3>
        <p style={{ fontSize: 13, color: "var(--muted)", lineHeight: 1.7 }}>
          API keys are stored in a local SQLite database (<code>trulycurious.db</code>).
          Never commit this file to version control. For production, use environment variables
          or a secrets manager. Masked fields (shown as ••••) are not transmitted unless changed.
        </p>
      </div>
    </div>
  );
}
