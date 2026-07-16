import Sidebar from "@/components/Sidebar/Sidebar";
import TopBar from "@/components/TopBar/TopBar";
import AuthGuard from "@/components/AuthGuard";
import BrandedToaster from "@/components/BrandedToaster";
import styles from "./layout.module.css";

export default function CommandLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return (
        <AuthGuard>
            <div className={styles.shell}>
                <Sidebar />
                <div className={styles.main}>
                    <TopBar />
                    <main className={styles.content}>{children}</main>
                    <BrandedToaster />
                </div>
            </div>
        </AuthGuard>
    );
}
