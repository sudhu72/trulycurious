import { BrowserRouter, Routes, Route, NavLink } from "react-router-dom";
import { Map, Brain, LayoutDashboard, Megaphone, Settings, Send } from "lucide-react";
import Dashboard from "./pages/Dashboard";
import MindMapPage from "./pages/MindMap";
import NeuralMapPage from "./pages/NeuralMap";
import CampaignsPage from "./pages/Campaigns";
import SettingsPage from "./pages/Settings";
import TelegramPage from "./pages/Telegram";
import "./App.css";

export default function App() {
  return (
    <BrowserRouter>
      <div className="app-layout">
        <nav className="sidebar">
          <div className="sidebar-logo">
            <span className="logo-icon">🔭</span>
            <div>
              <div className="logo-title">Truly Curious</div>
              <div className="logo-sub">Marketing Agent</div>
            </div>
          </div>
          <ul className="sidebar-nav">
            <li><NavLink to="/" end><LayoutDashboard size={16}/> Dashboard</NavLink></li>
            <li><NavLink to="/mindmap"><Map size={16}/> Mind Map</NavLink></li>
            <li><NavLink to="/neuralmap"><Brain size={16}/> Neural Map</NavLink></li>
            <li><NavLink to="/campaigns"><Megaphone size={16}/> Campaigns</NavLink></li>
            <li><NavLink to="/telegram"><Send size={16}/> Telegram Bot</NavLink></li>
            <li><NavLink to="/settings"><Settings size={16}/> Settings</NavLink></li>
          </ul>
        </nav>
        <main className="main-content">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/mindmap" element={<MindMapPage />} />
            <Route path="/neuralmap" element={<NeuralMapPage />} />
            <Route path="/campaigns" element={<CampaignsPage />} />
            <Route path="/telegram" element={<TelegramPage />} />
            <Route path="/settings" element={<SettingsPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
