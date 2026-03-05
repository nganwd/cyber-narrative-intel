"use client";

export default function TopBar() {
    return (
        <header className="topbar">
            <div className="topbar-left">
                <h2 style={{ fontSize: "var(--text-md)", fontWeight: 600 }}>
                    Incident Intelligence
                </h2>
            </div>
            <div className="topbar-right">
                <button className="btn btn-sm" title="Standard mode">
                    🔍 Standard
                </button>
                <div
                    style={{
                        position: "relative",
                        cursor: "pointer",
                        fontSize: "var(--text-lg)",
                    }}
                    title="Notifications"
                >
                    🔔
                    <span
                        style={{
                            position: "absolute",
                            top: -4,
                            right: -6,
                            width: 8,
                            height: 8,
                            background: "var(--accent-red)",
                            borderRadius: "50%",
                            border: "2px solid var(--bg-primary)",
                        }}
                    />
                </div>
                <div
                    style={{
                        width: 32,
                        height: 32,
                        borderRadius: "50%",
                        background: "linear-gradient(135deg, var(--accent-blue), var(--accent-indigo))",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        fontSize: "var(--text-sm)",
                        fontWeight: 600,
                        cursor: "pointer",
                    }}
                >
                    A
                </div>
            </div>
        </header>
    );
}
