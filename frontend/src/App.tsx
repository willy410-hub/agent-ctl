import { NavLink, Route, Routes } from "react-router-dom";
import { RunsPage } from "./pages/RunsPage";
import { NewRunPage } from "./pages/NewRunPage";
import { RunDetailPage } from "./pages/RunDetailPage";
import { ComparePage } from "./pages/ComparePage";
import { PermissionsPage } from "./pages/PermissionsPage";
import { KnowledgeBasePage } from "./pages/KnowledgeBasePage";

const NAV_ITEMS = [
  { to: "/", label: "Runs", end: true },
  { to: "/new", label: "New run" },
  { to: "/compare", label: "Compare" },
  { to: "/permissions", label: "Permission policies" },
  { to: "/knowledge", label: "Knowledge base" },
];

export default function App() {
  return (
    <div style={{ display: "flex", minHeight: "100vh" }}>
      <aside
        style={{
          width: 220,
          flexShrink: 0,
          borderRight: "1px solid var(--border)",
          background: "var(--bg-raised)",
          padding: "20px 12px",
        }}
      >
        <div
          style={{
            fontFamily: "var(--font-mono)",
            fontSize: 15,
            fontWeight: 700,
            padding: "0 10px 20px",
            display: "flex",
            alignItems: "baseline",
            gap: 6,
          }}
        >
          agentctl
          <span style={{ fontSize: 10, fontWeight: 400, color: "var(--text-faint)" }}>v0.1</span>
        </div>
        <nav style={{ display: "flex", flexDirection: "column", gap: 2 }}>
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              style={({ isActive }) => ({
                padding: "8px 10px",
                borderRadius: "var(--radius)",
                fontSize: 13,
                color: isActive ? "var(--text)" : "var(--text-dim)",
                background: isActive ? "var(--bg-inset)" : "transparent",
                borderLeft: isActive ? "2px solid var(--accent)" : "2px solid transparent",
              })}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </aside>

      <main style={{ flex: 1, padding: "28px 36px", maxWidth: 1100 }}>
        <Routes>
          <Route path="/" element={<RunsPage />} />
          <Route path="/new" element={<NewRunPage />} />
          <Route path="/runs/:runId" element={<RunDetailPage />} />
          <Route path="/compare" element={<ComparePage />} />
          <Route path="/permissions" element={<PermissionsPage />} />
          <Route path="/knowledge" element={<KnowledgeBasePage />} />
        </Routes>
      </main>
    </div>
  );
}
