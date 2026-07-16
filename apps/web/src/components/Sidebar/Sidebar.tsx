"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
    LayoutDashboard,
    Users,
    Grid,
    Settings,
    ChevronLeft,
    ChevronRight,
    Search
} from "lucide-react";
import styles from "./Sidebar.module.css";
import { useState, useEffect } from "react";

const NAV_ITEMS = [
    { href: "/dashboard", icon: LayoutDashboard, label: "Workspace" },
    { href: "/dashboard/missions", icon: Users, label: "Workforce" },
    { href: "/dashboard/integrations", icon: Grid, label: "Apps" },
    { href: "/dashboard/settings", icon: Settings, label: "Settings" },
];

export default function Sidebar() {
    const [collapsed, setCollapsed] = useState(false);
    const [isConnected, setIsConnected] = useState(true);
    const pathname = usePathname();

    // Pulse: System Connection Light (Kernel Sync)
    useEffect(() => {
        const checkHealth = async () => {
            try {
                const res = await fetch("/api/health");
                setIsConnected(res.ok);
            } catch {
                setIsConnected(false);
            }
        };
        checkHealth();
        const interval = setInterval(checkHealth, 30000); // Less frequent checks for executive stability
        return () => clearInterval(interval);
    }, []);

    const isActive = (href: string) => {
        if (!pathname) return false;
        if (href === "/dashboard") return pathname === "/dashboard";
        return pathname.startsWith(href);
    }

    return (
        <aside className={`${styles.sidebar} ${collapsed ? styles.collapsed : ""}`}>
            <div style={{ flex: 1 }}>
                <div className={styles.sidebarHeader}>
                    <div className="w-4 h-4 bg-indigo-600 rounded shadow-[0_0_15px_rgba(79,70,229,0.4)]" />
                    {!collapsed && (
                        <span className={styles.logoText}>Colony.OS</span>
                    )}
                </div>

                <nav className={styles.nav}>
                    {NAV_ITEMS.map(({ href, icon: Icon, label }) => {
                        const active = isActive(href);

                        return (
                            <Link
                                key={href}
                                href={href}
                                className={`${styles.navItem} ${active ? styles.active : ""}`}
                            >
                                <span className={styles.navIcon}>
                                    <Icon size={18} strokeWidth={active ? 2.5 : 2} />
                                </span>
                                {!collapsed && (
                                    <span className={styles.navLabel}>{label}</span>
                                )}
                            </Link>
                        );
                    })}
                </nav>
            </div>

            <div className="p-6 border-t border-white/5">
                <div className="flex items-center gap-3">
                    <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-emerald-500 shadow-[0_0_10px_rgba(16,185,129,0.5)]' : 'bg-amber-500 shadow-[0_0_10px_rgba(245,158,11,0.5)]'}`} />
                    {!collapsed && (
                        <div className="flex flex-col">
                            <span className="text-[10px] font-bold text-white uppercase tracking-widest">
                                {isConnected ? 'Kernel Online' : 'Kernel Standby'}
                            </span>
                            <span className="text-[8px] text-slate-500 font-bold uppercase tracking-tighter">Sec-Protocol Lvl 5</span>
                        </div>
                    )}
                </div>
            </div>

            <button
                className={styles.collapseBtn}
                onClick={() => setCollapsed(!collapsed)}
            >
                {collapsed ? <ChevronRight size={14} /> : <ChevronLeft size={14} />}
            </button>
        </aside>
    );
}
