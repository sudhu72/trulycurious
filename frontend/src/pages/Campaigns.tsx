import { useState, useEffect } from "react";
import {
  getCampaigns, publishCampaign,
  generateSocialPost, generateNewsletter, generateEmailCampaign,
  generateImage, generateVideoScript,
} from "../lib/api";

const PLATFORMS = ["twitter", "instagram", "facebook", "linkedin"];

interface Campaign {
  id: number;
  name: string;
  type: string;
  status: string;
  platforms: string[];
  created_at: string;
  published_at?: string;
}

export default function CampaignsPage() {
  const [tab, setTab] = useState<"create" | "queue">("create");
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);

  // Create form state
  const [createTab, setCreateTab] = useState<"social" | "newsletter" | "email" | "image" | "video">("social");
  const [platform, setPlatform] = useState("twitter");
  const [topic, setTopic] = useState("");
  const [articleTitle, setArticleTitle] = useState("");
  const [articleSummary, setArticleSummary] = useState("");
  const [articleUrl, setArticleUrl] = useState("");
  const [imagePrompt, setImagePrompt] = useState("");
  const [videoTopic, setVideoTopic] = useState("");
  const [duration, setDuration] = useState(30);
  const [newsletterTheme, setNewsletterTheme] = useState("");

  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState("");

  const loadCampaigns = () => getCampaigns().then(setCampaigns).catch(() => {});

  useEffect(() => { if (tab === "queue") loadCampaigns(); }, [tab]);

  const run = async (fn: () => Promise<any>) => {
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const data = await fn();
      setResult(data);
      if (tab === "queue") loadCampaigns();
    } catch (e: any) {
      setError(e?.response?.data?.detail || e?.message || "Request failed");
    }
    setLoading(false);
  };

  const handleCreate = () => {
    if (createTab === "social") run(() => generateSocialPost(platform, topic, articleTitle, articleSummary));
    else if (createTab === "newsletter") run(() => generateNewsletter(newsletterTheme));
    else if (createTab === "email") run(() => generateEmailCampaign(articleTitle, articleSummary, articleUrl));
    else if (createTab === "image") run(() => generateImage(imagePrompt));
    else if (createTab === "video") run(() => generateVideoScript(videoTopic, duration));
  };

  const handlePublish = (id: number) =>
    run(async () => { const r = await publishCampaign(id); loadCampaigns(); return r; });

  const renderForm = () => {
    if (createTab === "social") return (
      <>
        <div className="form-group">
          <label>Platform</label>
          <select value={platform} onChange={(e) => setPlatform(e.target.value)}>
            {PLATFORMS.map((p) => <option key={p} value={p}>{p}</option>)}
          </select>
        </div>
        <div className="form-group">
          <label>Topic / Angle *</label>
          <input value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="e.g. Fish can do arithmetic" />
        </div>
        <div className="form-group">
          <label>Article Title (optional)</label>
          <input value={articleTitle} onChange={(e) => setArticleTitle(e.target.value)} placeholder="Paste an article headline" />
        </div>
        <div className="form-group">
          <label>Article Summary (optional)</label>
          <textarea value={articleSummary} onChange={(e) => setArticleSummary(e.target.value)} placeholder="Brief summary..." rows={2} />
        </div>
      </>
    );
    if (createTab === "newsletter") return (
      <div className="form-group">
        <label>Edition Theme (optional)</label>
        <input value={newsletterTheme} onChange={(e) => setNewsletterTheme(e.target.value)} placeholder="e.g. Breakthroughs in animal cognition" />
      </div>
    );
    if (createTab === "email") return (
      <>
        <div className="form-group">
          <label>Article Title *</label>
          <input value={articleTitle} onChange={(e) => setArticleTitle(e.target.value)} placeholder="e.g. Some fish can do arithmetic" />
        </div>
        <div className="form-group">
          <label>Summary (optional)</label>
          <textarea value={articleSummary} onChange={(e) => setArticleSummary(e.target.value)} rows={2} />
        </div>
        <div className="form-group">
          <label>Article URL (optional)</label>
          <input value={articleUrl} onChange={(e) => setArticleUrl(e.target.value)} placeholder="https://trulycurious.com/..." />
        </div>
      </>
    );
    if (createTab === "image") return (
      <div className="form-group">
        <label>Image Description *</label>
        <textarea value={imagePrompt} onChange={(e) => setImagePrompt(e.target.value)} placeholder="A fish solving math equations on an underwater chalkboard" rows={3} />
      </div>
    );
    if (createTab === "video") return (
      <>
        <div className="form-group">
          <label>Video Topic *</label>
          <input value={videoTopic} onChange={(e) => setVideoTopic(e.target.value)} placeholder="e.g. How supermountains powered life on Earth" />
        </div>
        <div className="form-group">
          <label>Duration (seconds)</label>
          <select value={duration} onChange={(e) => setDuration(Number(e.target.value))}>
            <option value={15}>15s (TikTok short)</option>
            <option value={30}>30s (Reels / Shorts)</option>
            <option value={60}>60s (long-form)</option>
          </select>
        </div>
      </>
    );
  };

  const renderResult = () => {
    if (!result) return null;
    if (createTab === "image" && result.url) return (
      <>
        <img src={result.url} alt="Generated" className="image-preview" />
        <div style={{ fontSize: 11, color: "var(--muted)", marginTop: 6 }}>{result.revised_prompt}</div>
      </>
    );
    if (createTab === "social") return (
      <div className="result-box">{result.text}</div>
    );
    if (createTab === "newsletter") {
      const nl = result.newsletter;
      return (
        <div className="result-box">
          Subject: {nl?.subject_line}{"\n"}Preview: {nl?.preview_text}{"\n\n"}{nl?.intro}{"\n\n"}{nl?.body}
        </div>
      );
    }
    if (createTab === "email") {
      const ec = result.campaign;
      return (
        <div className="result-box">
          Subject: {ec?.subject_line}{"\n"}Headline: {ec?.headline}{"\n\n"}{ec?.body}
        </div>
      );
    }
    if (createTab === "video") return (
      <div className="result-box">
        Hook: {result.hook}{"\n\n"}Script:{"\n"}{result.narration}{"\n\n"}Runway Prompt:{"\n"}{result.runway_prompt}
      </div>
    );
    return <div className="result-box">{JSON.stringify(result, null, 2)}</div>;
  };

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Campaigns</h1>
      </div>
      <div className="tab-bar">
        <button className={`tab-btn ${tab === "create" ? "active" : ""}`} onClick={() => setTab("create")}>Create Content</button>
        <button className={`tab-btn ${tab === "queue" ? "active" : ""}`} onClick={() => { setTab("queue"); loadCampaigns(); }}>Queue & Publish</button>
      </div>

      {tab === "create" && (
        <div className="grid-2" style={{ alignItems: "start" }}>
          <div>
            <div className="tab-bar" style={{ borderColor: "transparent", marginBottom: 16 }}>
              {(["social","newsletter","email","image","video"] as const).map((t) => (
                <button key={t} className={`tab-btn ${createTab === t ? "active" : ""}`} onClick={() => setCreateTab(t)}>
                  {t === "social" ? "📱 Social Post" : t === "newsletter" ? "📰 Newsletter" : t === "email" ? "📧 Email" : t === "image" ? "🎨 Image" : "🎬 Video"}
                </button>
              ))}
            </div>
            {renderForm()}
            <button className="btn-primary" onClick={handleCreate} disabled={loading} style={{ marginTop: 4 }}>
              {loading ? <><span className="spinner" /> Generating…</> : "⚡ Generate"}
            </button>
          </div>
          <div>
            {error && <div className="alert alert-error">{error}</div>}
            {result && (
              <>
                <div className="section-title">Generated Content (ID: {result.id})</div>
                {renderResult()}
                {result.id && (
                  <button className="btn-success" onClick={() => handlePublish(result.id)} disabled={loading} style={{ marginTop: 12 }}>
                    🚀 Publish Campaign {result.id}
                  </button>
                )}
              </>
            )}
          </div>
        </div>
      )}

      {tab === "queue" && (
        <div className="campaign-list">
          {campaigns.length === 0 && (
            <div style={{ color: "var(--muted)", padding: "20px 0" }}>No campaigns yet.</div>
          )}
          {campaigns.map((c) => (
            <div key={c.id} className="campaign-item">
              <div className="campaign-meta">
                <div className="campaign-name">#{c.id} — {c.name}</div>
                <div className="campaign-detail">
                  {c.type} · {c.platforms.join(", ")} · {new Date(c.created_at).toLocaleDateString()}
                  {c.published_at && ` · Published ${new Date(c.published_at).toLocaleDateString()}`}
                </div>
              </div>
              <div className="campaign-actions">
                <span className={`badge badge-${c.status}`}>{c.status}</span>
                {c.status === "draft" && (
                  <button className="btn-success" onClick={() => handlePublish(c.id)} disabled={loading} style={{ padding: "5px 12px" }}>
                    🚀 Publish
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
