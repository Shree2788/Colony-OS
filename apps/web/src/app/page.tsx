import Link from "next/link";
import styles from "./storefront.module.css";
import { CheckCircle } from "lucide-react";

export default function LandingPage() {
  return (
    <div className={styles.container}>
      {/* Navigation */}
      <nav className={styles.nav}>
        <div className={styles.logo}>Exis | Colony OS</div>
        <div className={styles.navLinks}>
          <a href="#features" className={styles.navLink}>Features</a>
          <a href="#pricing" className={styles.navLink}>Pricing</a>
          <Link href="/dashboard" className={styles.btnPrimary} style={{ padding: '8px 24px' }}>
            Launch Colony Terminal
          </Link>
        </div>
      </nav>

      {/* Hero Section */}
      <header className={styles.hero}>
        <div className={styles.badge}>The Executive Intelligence System.</div>
        <h1 className={styles.headline}>
          Autonomous Operations for the Modern Enterprise.
        </h1>
        <p className={styles.subhead}>
          Deploy departments, not prompts. Scale your business with Sovereign Intelligence and Actuator-safe agents.
        </p>
        <div className={styles.ctaGroup}>
          <Link href="/dashboard" className={styles.btnPrimary}>
            Launch Colony Terminal
          </Link>
          <a href="#pricing" className={styles.btnSecondary}>
            Explore Plans
          </a>
        </div>
      </header>

      {/* Pricing Section */}
      <section id="pricing" className={styles.pricing}>
        <h2 className={styles.sectionTitle}>Built for Scale.</h2>
        <div className={styles.pricingGrid}>
          {/* Basic Tier */}
          <div className={styles.priceCard}>
            <div className={styles.tierName}>Exis Lite</div>
            <div className={styles.price}>$0<span>/mo</span></div>
            <ul className={styles.features}>
              <li className={styles.feature}><CheckCircle size={14} className={styles.check} /> 2 Active Agents</li>
              <li className={styles.feature}><CheckCircle size={14} className={styles.check} /> Standard Logic Routing</li>
              <li className={styles.feature}><CheckCircle size={14} className={styles.check} /> Basic Tool Access</li>
            </ul>
            <Link href="/dashboard" className={styles.btnSecondary} style={{ display: 'block', textAlign: 'center' }}>
              Current Plan
            </Link>
          </div>

          {/* Pro Tier */}
          <div className={styles.priceCard} style={{ borderColor: '#4F46E5', background: 'rgba(79, 70, 229, 0.05)' }}>
            <div className={styles.tierName}>Exis Pro</div>
            <div className={styles.price}>$250<span>/mo</span></div>
            <ul className={styles.features}>
              <li className={styles.feature}><CheckCircle size={14} className={styles.check} /> Full Colony OS</li>
              <li className={styles.feature}><CheckCircle size={14} className={styles.check} /> DNA Memory Vector Store</li>
              <li className={styles.feature}><CheckCircle size={14} className={styles.check} /> 2026 Live Web Access</li>
              <li className={styles.feature}><CheckCircle size={14} className={styles.check} /> Unlimited Parallel Streams</li>
            </ul>
            <Link href="/dashboard" className={styles.btnPrimary} style={{ display: 'block', textAlign: 'center' }}>
              Upgrade to Pro
            </Link>
          </div>

          {/* Enterprise Tier */}
          <div className={styles.priceCard}>
            <div className={styles.tierName}>Exis Sovereign</div>
            <div className={styles.price}>Custom</div>
            <ul className={styles.features}>
              <li className={styles.feature}><CheckCircle size={14} className={styles.check} /> On-premise orchestration</li>
              <li className={styles.feature}><CheckCircle size={14} className={styles.check} /> High-security Compliance</li>
              <li className={styles.feature}><CheckCircle size={14} className={styles.check} /> Local Sandbox Connectors</li>
              <li className={styles.feature}><CheckCircle size={14} className={styles.check} /> Custom Model Fine-tunes</li>
            </ul>
            <a href="mailto:enterprise@exis.ai" className={styles.btnSecondary} style={{ display: 'block', textAlign: 'center' }}>
              Contact Exis Sales
            </a>
          </div>
        </div>
      </section>

      <footer className={styles.footer}>
        © 2026 Exis Architecture. All rights reserved. The Executive Intelligence System.
      </footer>
    </div>
  );
}
