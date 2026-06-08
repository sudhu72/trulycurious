import axios from "axios";

// In dev, Vite proxies /api/* to localhost:8000 (see vite.config.ts).
// In production, Nginx reverse-proxies /api/* to the backend container.
const api = axios.create({ baseURL: "" });

export const getSettings = () => api.get("/api/settings").then((r) => r.data);
export const updateSettings = (settings: Record<string, string>) =>
  api.post("/api/settings", { settings }).then((r) => r.data);

export const buildMindMap = () => api.post("/api/mindmap/build").then((r) => r.data);
export const getMindMap = () => api.get("/api/mindmap").then((r) => r.data);

export const generateSocialPost = (
  platform: string, topic: string, articleTitle = "", articleSummary = ""
) =>
  api.post("/api/generate/social-post", {
    platform, topic, article_title: articleTitle, article_summary: articleSummary,
  }).then((r) => r.data);

export const generateNewsletter = (editionTheme = "") =>
  api.post("/api/generate/newsletter", { edition_theme: editionTheme }).then((r) => r.data);

export const generateEmailCampaign = (
  articleTitle: string, articleSummary = "", articleUrl = ""
) =>
  api.post("/api/generate/email-campaign", {
    article_title: articleTitle, article_summary: articleSummary, article_url: articleUrl,
  }).then((r) => r.data);

export const generateImage = (prompt: string, size = "1024x1024") =>
  api.post("/api/generate/image", { prompt, size }).then((r) => r.data);

export const generateVideoScript = (topic: string, durationSeconds = 30) =>
  api.post("/api/generate/video-script", { topic, duration_seconds: durationSeconds }).then(
    (r) => r.data
  );

export const generateCampaignIdeas = () =>
  api.post("/api/generate/campaign-ideas").then((r) => r.data);

export const getCampaigns = (status?: string) =>
  api.get("/api/campaigns", { params: status ? { status } : {} }).then((r) => r.data);

export const getCampaign = (id: number) =>
  api.get(`/api/campaigns/${id}`).then((r) => r.data);

export const publishCampaign = (id: number) =>
  api.post(`/api/campaigns/${id}/publish`).then((r) => r.data);

export const updateCampaignImage = (id: number, imageUrl: string) =>
  api.patch(`/api/campaigns/${id}/image`, { image_url: imageUrl }).then((r) => r.data);

export const startTelegramBot = () =>
  api.post("/api/telegram/start").then((r) => r.data);

export const stopTelegramBot = () =>
  api.post("/api/telegram/stop").then((r) => r.data);

export const getTelegramStatus = () =>
  api.get("/api/telegram/status").then((r) => r.data);
