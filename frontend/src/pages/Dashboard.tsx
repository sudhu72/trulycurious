import { useState, useEffect } from "react";
import { getCampaigns, buildMindMap, generateCampaignIdeas } from "../lib/api";

interface Campaign {
  id: number;
  name: string;
  type: string;
  status: string;
  platforms: string[];
  created_at: string;
}

interface Idea {
  name: string;
  type: string;
  platform: string;
  angle: string;
  hook: string;
}

export default function Dashboard() {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [ideas, setIdeas] = useState<Idea[]>([]);
  const [loadingMap, setLoadingMap] = useState(false);
  const [loadingIdeas, setLoadingIdeas] = useState(false);
  const [mapMsg, setMapMsg] = useState("");

  useEffect(() => { getCampaigns().then(setCampaigns).catch(() => {}); }, []);

  const stats = {
    total: campaigns.length,
    published: campaigns.filter((c) => c.status === "published").length,
    draft: campaigns.filter((c) => c.status === "draft").length,
  };

  const handleBuildMap = async () => {
    setLoadingMap(true);
    setMapMsg("");
    try {
      const data = await buildMindMap();
      setMapMsg(`✅ Mind map built: ${data.nodes?.length ?? 0} nodes`);
    } catch {
      setMapMsg("❌ Failed — check that the backend is running");
    }
    setLoadingMap(false);
  };

  const handleIdeas = async () => {
    setLoadingIdeas(true);
    try {
      const data = await generateCampaignIdeas();
      setIdeas(data.ideas || []);
    } catch {
      setIdeas([]);
    }
    setLoadingIdeas(false);
  };

  return (
    <div>
      <div className="page-header">
        <h1 className="page-title">Dashboard</h1>
        <div style={{ display: "flex", gap: 10 }}>
          <button className="btn-secondary" onClick={handleBuildMap} disabled={loadingMap}>
            {loadingMap ? <><span className="spinner" /> Building…</> : "🕸 Crawl & Build Mind Map"}
          </button>
          <button className="btn-primary" onClick={handleIdeas} disabled={loadingIdeas}>
            {loadingIdeas ? <><span className="spinner" /> Thinking…</> : "💡 Generate Campaign Ideas"}
          </button>
        </div>
      </div>

      {mapMsg && <div className={`alert ${mapMsg.startsWith("✅") ? "alert-success" : "alert-error"}`}>{mapMsg}</div>}

      <div className="grid-3" style={{ marginBottom: 24 }}>
        <div className="stat-card">
          <div className="stat-value">{stats.total}</div>
          <div className="stat-label">Total Campaigns</div>
        </div>
        <div className="stat-card">
          <div className="stat-value" style={{ color: "var(--success)" }}>{stats.published}</div>
          <div className="stat-label">Published</div>
        </div>
        <div className="stat-card">
          <div className="stat-value" style={{ color: "var(--warning)" }}>{stats.draft}</div>
          <div className="stat-label">Drafts</div>
        </div>
      </div>

      {ideas.length > 0 && (
        <div className="section">
          <div className="section-title">AI Campaign Ideas</div>
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {ideas.map((idea, i) => (
              <div key={i} className="card" style={{ padding: "14px 16px" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
                  <div>
                    <div style={{ fontWeight: 600, marginBottom: 4 }}>{idea.name}</div>
                    <div style={{ color: "var(--muted)", fontSize: 12 }}>{idea.angle}</div>
                    <div style={{ color: "var(--accent2)", fontSize: 12, marginTop: 4, fontStyle: "italic" }}>
                      "{idea.hook}"
                    </div>
                  </div>
                  <div style={{ display: "flex", gap: 6, flexShrink: 0 }}>
                    <span className="badge badge-draft">{idea.type}</span>
                    <span className="badge" style={{ background: "#1e3a5f", color: "#60a5fa" }}>{idea.platform}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="section">
        <div className="section-title">Recent Campaigns</div>
        {campaigns.length === 0 ? (
          <div style={{ color: "var(--muted)", padding: "20px 0" }}>No campaigns yet. Use the Campaigns page to create one.</div>
        ) : (
          <div className="campaign-list">
            {campaigns.slice(0, 8).map((c) => (
              <div key={c.id} className="campaign-item">
                <div className="campaign-meta">
                  <div className="campaign-name">{c.name}</div>
                  <div className="campaign-detail">{c.type} · {c.platforms.join(", ")} · {new Date(c.created_at).toLocaleDateString()}</div>
                </div>
                <span className={`badge badge-${c.status}`}>{c.status}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
