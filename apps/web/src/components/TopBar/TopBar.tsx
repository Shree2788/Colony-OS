"use client";
import { Bell, Terminal, User } from "lucide-react";
import styles from "./TopBar.module.css";

interface TopBarProps {
    title?: string;
}

export default function TopBar({ title }: TopBarProps) {
    return (
        <header className={styles.topbar}>
            <div className={styles.left}>
                {title && <h1 className={styles.title}>{title}</h1>}
            </div>

            <div className={styles.right}>
                {/* Terminal hint */}
                <button className={styles.iconBtn} data-tooltip="Open Terminal">
                    <Terminal size={15} />
                </button>

                {/* Notifications */}
                <button className={styles.iconBtn} data-tooltip="Notifications">
                    <Bell size={15} />
                    <span className={styles.notifDot} />
                </button>

                {/* User Avatar */}
                <div style={{
                    width: 32,
                    height: 32,
                    borderRadius: 8,
                    background: "linear-gradient(135deg, #6366f1, #8b5cf6)",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    cursor: "pointer",
                }}>
                    <User size={16} color="white" />
                </div>
            </div>
        </header>
    );
}
