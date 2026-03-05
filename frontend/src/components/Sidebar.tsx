"use client";

import { usePathname } from "next/navigation";
import Link from "next/link";

const NAV_ITEMS = [
    { href: "/dashboard", icon: "⚡", label: "Dashboard" },
    { href: "/sources", icon: "📡", label: "Sources" },
    { href: "/monitoring", icon: "🔍", label: "Monitoring" },
    { href: "/analytics", icon: "📊", label: "Analytics" },
    { href: "/library", icon: "📚", label: "Library" },
];

export default function Sidebar() {
    const pathname = usePathname();

    return (
        <aside className="sidebar">
            <div className="sidebar-logo">
                <div className="logo-icon">CN</div>
                <h1>CyberNarrative</h1>
            </div>
            <nav className="sidebar-nav">
                {NAV_ITEMS.map((item) => (
                    <Link
                        key={item.href}
                        href={item.href}
                        className={`nav-item ${pathname?.startsWith(item.href) ? "active" : ""}`}
                    >
                        <span className="nav-icon">{item.icon}</span>
                        <span>{item.label}</span>
                    </Link>
                ))}
            </nav>
            <div style={{ padding: "var(--space-md)", borderTop: "1px solid var(--border-subtle)" }}>
                <div style={{ fontSize: "var(--text-xs)", color: "var(--text-muted)" }}>
                    CYBERNARRATIVE v0.1
                </div>
            </div>
        </aside>
    );
}
