import Link from "next/link";

export default function LoginPage() {
    return (
        <div style={{
            minHeight: "100vh",
            background: "#0A0A0B",
            color: "white",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            fontFamily: "Space Grotesk, sans-serif",
        }}>
            <div style={{ textAlign: "center", marginBottom: 40 }}>
                <h1 style={{ fontSize: 28, fontWeight: 800, marginBottom: 8 }}>
                    Exis | Colony OS
                </h1>
                <p style={{ fontSize: 12, color: "#666", textTransform: "uppercase", letterSpacing: 3 }}>
                    The Executive Intelligence System
                </p>
            </div>
            <Link
                href="/dashboard"
                style={{
                    background: "white",
                    color: "black",
                    padding: "14px 48px",
                    borderRadius: 8,
                    fontWeight: 600,
                    fontSize: 14,
                    textDecoration: "none",
                }}
            >
                Enter Workspace →
            </Link>
        </div>
    );
}
