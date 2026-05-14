const colors = {
  bg: "#0A0E1A",
  card: "#111827",
  border: "#1e2a42",
  accent: "#F97316",
  accentDim: "#F9731633",
  blue: "#3B82F6",
  blueDim: "#3B82F622",
  green: "#10B981",
  greenDim: "#10B98122",
  purple: "#A855F7",
  purpleDim: "#A855F722",
  cyan: "#06B6D4",
  cyanDim: "#06B6D422",
  red: "#EF4444",
  text: "#F1F5F9",
  textDim: "#94A3B8",
  textMuted: "#64748B",
};

function Arrow({ direction = "down", color = colors.accent, style = {} }: {
  direction?: "down" | "right" | "split";
  color?: string;
  style?: React.CSSProperties;
}) {
  return (
    <div style={{ display: "flex", justifyContent: "center", padding: "6px 0", ...style }}>
      <svg width="20" height="24" viewBox="0 0 20 24">
        {direction === "down" && (
          <>
            <line x1="10" y1="0" x2="10" y2="18" stroke={color} strokeWidth="2" />
            <polygon points="4,16 10,23 16,16" fill={color} />
          </>
        )}
        {direction === "right" && (
          <>
            <line x1="0" y1="12" x2="14" y2="12" stroke={color} strokeWidth="2" />
            <polygon points="12,6 20,12 12,18" fill={color} />
          </>
        )}
        {direction === "split" && (
          <>
            <line x1="10" y1="0" x2="10" y2="12" stroke={color} strokeWidth="2" />
            <line x1="10" y1="12" x2="2" y2="22" stroke={color} strokeWidth="2" />
            <line x1="10" y1="12" x2="18" y2="22" stroke={color} strokeWidth="2" />
            <polygon points="-1,19 2,24 5,19" fill={color} />
            <polygon points="15,19 18,24 21,19" fill={color} />
          </>
        )}
      </svg>
    </div>
  );
}

function Card({ title, subtitle, items, color, icon, small = false, style = {} }: {
  title: string;
  subtitle?: string;
  items?: string[];
  color: string;
  icon: string;
  small?: boolean;
  style?: React.CSSProperties;
}) {
  return (
    <div
      style={{
        background: colors.card,
        border: `1px solid ${color}33`,
        borderRadius: 10,
        padding: small ? "12px 14px" : "16px 20px",
        position: "relative",
        overflow: "hidden",
        ...style,
      }}
    >
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: 3,
          background: `linear-gradient(90deg, ${color}, transparent)`,
        }}
      />
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: items ? 10 : 0 }}>
        <span style={{ fontSize: small ? 16 : 20 }}>{icon}</span>
        <div>
          <div style={{ color: colors.text, fontSize: small ? 13 : 15, fontWeight: 600, fontFamily: "'JetBrains Mono', monospace", letterSpacing: "-0.01em" }}>
            {title}
          </div>
          {subtitle && (
            <div style={{ color: colors.textDim, fontSize: 11, marginTop: 2, fontFamily: "'DM Sans', sans-serif" }}>
              {subtitle}
            </div>
          )}
        </div>
      </div>
      {items && (
        <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
          {items.map((item, i) => (
            <div
              key={i}
              style={{
                display: "flex",
                alignItems: "flex-start",
                gap: 8,
                fontSize: 12,
                color: colors.textDim,
                fontFamily: "'DM Sans', sans-serif",
                lineHeight: 1.4,
              }}
            >
              <span style={{ color, fontSize: 8, marginTop: 4, flexShrink: 0 }}>&#9679;</span>
              <span>{item}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function SectionLabel({ label, number, color }: { label: string; number: string; color: string }) {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 14 }}>
      <div
        style={{
          background: `${color}18`,
          border: `1px solid ${color}44`,
          borderRadius: 6,
          padding: "3px 10px",
          fontFamily: "'JetBrains Mono', monospace",
          fontSize: 11,
          fontWeight: 700,
          color,
          letterSpacing: "0.05em",
        }}
      >
        {number}
      </div>
      <div
        style={{
          fontFamily: "'DM Sans', sans-serif",
          fontSize: 14,
          fontWeight: 600,
          color: colors.text,
          letterSpacing: "-0.01em",
        }}
      >
        {label}
      </div>
      <div style={{ flex: 1, height: 1, background: `${color}22` }} />
    </div>
  );
}

export default function ArchitectureView() {
  return (
    <div style={{ padding: "32px 28px", fontFamily: "'DM Sans', sans-serif" }}>
      <link
        href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=DM+Sans:wght@400;500;600;700&display=swap"
        rel="stylesheet"
      />

      {/* Header */}
      <div style={{ textAlign: "center", marginBottom: 36 }}>
        <div
          style={{
            fontFamily: "'JetBrains Mono', monospace",
            fontSize: 11,
            fontWeight: 600,
            color: colors.accent,
            letterSpacing: "0.15em",
            textTransform: "uppercase",
            marginBottom: 8,
          }}
        >
          Cloudera AI &middot; Retail Industry Solutions
        </div>
        <h1
          style={{
            fontFamily: "'DM Sans', sans-serif",
            fontSize: 28,
            fontWeight: 700,
            color: colors.text,
            margin: 0,
            letterSpacing: "-0.03em",
            lineHeight: 1.2,
          }}
        >
          Retail Visual Intelligence
        </h1>
        <h2
          style={{
            fontFamily: "'DM Sans', sans-serif",
            fontSize: 16,
            fontWeight: 400,
            color: colors.textDim,
            margin: "6px 0 0 0",
            letterSpacing: "-0.01em",
          }}
        >
          Two-Tier SKU Recognition with Agentic Intelligence
        </h2>
        <div style={{
          marginTop: 14,
          fontSize: 12,
          color: colors.textMuted,
          maxWidth: 640,
          margin: "14px auto 0",
          lineHeight: 1.6,
          fontFamily: "'DM Sans', sans-serif",
        }}>
          YOLOv8 handles high-velocity SKU detection at the edge. OpenSearch multimodal identifies the long tail
          without retraining. Agents correlate visual events with operational data to drive real-time decisions.
        </div>
      </div>

      <div style={{ maxWidth: 900, margin: "0 auto" }}>

        {/* Layer 1: Edge / Camera */}
        <SectionLabel label="Edge &middot; Physical Store" number="01" color={colors.cyan} />
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 12, marginBottom: 4 }}>
          <Card
            icon="&#x1F4F7;"
            title="Cooler Cameras"
            subtitle="Beverage fridges, grab-and-go"
            items={["Continuous frame capture", "Hand-in / hand-out detection", "Product removal events"]}
            color={colors.cyan}
          />
          <Card
            icon="&#x1F4F7;"
            title="Shelf Cameras"
            subtitle="Aisle-mounted, overhead"
            items={["Planogram monitoring", "Stock level tracking", "Customer interaction events"]}
            color={colors.cyan}
          />
          <Card
            icon="&#x1F4F7;"
            title="Checkout Cameras"
            subtitle="Self-checkout, registers"
            items={["Product identification at scan", "Basket vs. scanned item match", "Skip-scan detection"]}
            color={colors.cyan}
          />
        </div>
        <Arrow color={colors.cyan} />

        {/* Layer 2: Two-Tier Recognition */}
        <SectionLabel label="Two-Tier Product Recognition" number="02" color={colors.accent} />
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14, marginBottom: 4 }}>
          <div>
            <Card
              icon="&#x26A1;"
              title="Tier 1 &middot; YOLOv8 Fine-Tuned"
              subtitle="On-device, millisecond latency"
              items={[
                "Fine-tuned on top 200-500 high-velocity SKUs",
                "Instant recognition: Coca-Cola, Pepsi, Lay's, etc.",
                "Runs on edge GPU (Jetson Nano / NVIDIA T4)",
                "Handles ~80% of shelf products",
                "Outputs: bounding box + SKU ID + confidence score",
              ]}
              color={colors.accent}
            />
            <div style={{
              marginTop: 8,
              padding: "8px 14px",
              background: colors.accentDim,
              borderRadius: 8,
              border: `1px solid ${colors.accent}22`,
            }}>
              <div style={{ fontSize: 11, color: colors.accent, fontFamily: "'JetBrains Mono', monospace", fontWeight: 600 }}>
                HIGH CONFIDENCE &rarr; DIRECT TO AGENTS
              </div>
              <div style={{ fontSize: 11, color: colors.textDim, marginTop: 3, fontFamily: "'DM Sans', sans-serif" }}>
                Known SKUs bypass OpenSearch entirely. Zero latency penalty.
              </div>
            </div>
          </div>
          <div>
            <Card
              icon="&#x1F50D;"
              title="Tier 2 &middot; OpenSearch Multimodal"
              subtitle="Visual catalog lookup, sub-second"
              items={[
                "Full product catalog indexed as visual embeddings",
                "Identifies long-tail, new, and seasonal SKUs",
                "No retraining needed: index new product images instantly",
                "Handles ~20% that YOLOv8 doesn't recognize",
                "Neural search: query with cropped image &rarr; nearest SKU match",
              ]}
              color={colors.blue}
            />
            <div style={{
              marginTop: 8,
              padding: "8px 14px",
              background: colors.blueDim,
              borderRadius: 8,
              border: `1px solid ${colors.blue}22`,
            }}>
              <div style={{ fontSize: 11, color: colors.blue, fontFamily: "'JetBrains Mono', monospace", fontWeight: 600 }}>
                LOW CONFIDENCE &rarr; OPENSEARCH FALLBACK
              </div>
              <div style={{ fontSize: 11, color: colors.textDim, marginTop: 3, fontFamily: "'DM Sans', sans-serif" }}>
                Unknown objects get cropped and sent as multimodal query. New products recognized day one.
              </div>
            </div>
          </div>
        </div>
        <Arrow color={colors.accent} />

        {/* Layer 3: Real-Time Event Stream */}
        <SectionLabel label="SKU-Level Event Stream" number="03" color={colors.green} />
        <div style={{
          background: colors.card,
          border: `1px solid ${colors.green}33`,
          borderRadius: 10,
          padding: "16px 20px",
          marginBottom: 4,
          position: "relative",
          overflow: "hidden",
        }}>
          <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: 3, background: `linear-gradient(90deg, ${colors.green}, transparent)` }} />
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12 }}>
            <span style={{ fontSize: 18 }}>&#x1F4E1;</span>
            <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 14, fontWeight: 600, color: colors.text }}>
              Apache Kafka &middot; Real-Time Event Bus
            </div>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 1fr", gap: 8 }}>
            {[
              { event: "PRODUCT_REMOVED", detail: "Cooler 3 \u00B7 Coca-Cola 12oz \u00B7 14:32:07" },
              { event: "STOCK_LOW", detail: "Shelf A4 \u00B7 Lay's Classic \u00B7 2 units remaining" },
              { event: "UNKNOWN_IDENTIFIED", detail: "OpenSearch match: New Oat Milk SKU \u00B7 91% conf" },
              { event: "PLANOGRAM_DRIFT", detail: "Cooler 5 \u00B7 Position B3 \u00B7 Expected: Monster \u00B7 Found: Red Bull" },
            ].map((e, i) => (
              <div key={i} style={{
                background: `${colors.green}08`,
                border: `1px solid ${colors.green}18`,
                borderRadius: 6,
                padding: "8px 10px",
              }}>
                <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 10, color: colors.green, fontWeight: 600 }}>
                  {e.event}
                </div>
                <div style={{ fontSize: 10, color: colors.textMuted, marginTop: 3, fontFamily: "'DM Sans', sans-serif", lineHeight: 1.4 }}>
                  {e.detail}
                </div>
              </div>
            ))}
          </div>
        </div>
        <Arrow color={colors.green} />

        {/* Layer 4: Agent Orchestration */}
        <SectionLabel label="Agent Orchestration &middot; Cloudera Agent Studio" number="04" color={colors.purple} />
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 1fr 1fr", gap: 10, marginBottom: 4 }}>
          {[
            {
              icon: "&#x1F4E6;",
              title: "Replenishment Agent",
              detail: "Predicts stockout time, identifies nearest associate, triggers restock directive",
              color: colors.purple,
            },
            {
              icon: "&#x1F4CA;",
              title: "Demand Sensing Agent",
              detail: "Tracks pick-up/put-back ratios, correlates with price and placement data",
              color: colors.purple,
            },
            {
              icon: "&#x1F512;",
              title: "Shrinkage Agent",
              detail: "Matches removal events against POS transactions, flags discrepancies",
              color: colors.red,
            },
            {
              icon: "&#x1F5C2;",
              title: "Planogram Agent",
              detail: "Compares detected shelf state against planogram spec, scores compliance",
              color: colors.blue,
            },
            {
              icon: "&#x1F3F7;",
              title: "Merchandising Agent",
              detail: "Analyzes velocity by shelf position, recommends placement swaps",
              color: colors.green,
            },
          ].map((agent, i) => (
            <Card
              key={i}
              icon={agent.icon}
              title={agent.title}
              items={[agent.detail]}
              color={agent.color}
              small
            />
          ))}
        </div>
        <Arrow color={colors.purple} />

        {/* Layer 5: Data Layer */}
        <SectionLabel label="Cloudera Data Platform &middot; Unified Data Layer" number="05" color={colors.textMuted} />
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr 1fr", gap: 10, marginBottom: 4 }}>
          {[
            { icon: "&#x2744;", title: "Apache Iceberg", detail: "POS transactions, inventory levels, vendor data, historical velocity", color: colors.cyan },
            { icon: "&#x1F50D;", title: "OpenSearch", detail: "Product catalog embeddings, multimodal index, visual similarity scores", color: colors.blue },
            { icon: "&#x1F504;", title: "Apache NiFi", detail: "Camera feed ingestion, image routing, catalog sync pipelines", color: colors.green },
            { icon: "&#x1F4CB;", title: "RAG Knowledge Base", detail: "Planogram specs, compliance docs, operational SOPs", color: colors.purple },
          ].map((d, i) => (
            <Card key={i} icon={d.icon} title={d.title} items={[d.detail]} color={d.color} small />
          ))}
        </div>

        {/* Why This Architecture */}
        <div style={{ marginTop: 28 }}>
          <SectionLabel label="Why This Architecture" number="&mdash;" color={colors.accent} />
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 14 }}>
            <div style={{
              background: `${colors.accent}08`,
              border: `1px solid ${colors.accent}22`,
              borderRadius: 10,
              padding: "16px 18px",
            }}>
              <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 13, fontWeight: 700, color: colors.accent, marginBottom: 8 }}>
                No Retraining Tax
              </div>
              <div style={{ fontSize: 12, color: colors.textDim, lineHeight: 1.6, fontFamily: "'DM Sans', sans-serif" }}>
                New product arrives? Index catalog images in OpenSearch. The system recognizes it immediately. No GPU retraining cycles. No model redeployment. Assortment changes weekly, your CV system keeps up.
              </div>
            </div>
            <div style={{
              background: `${colors.blue}08`,
              border: `1px solid ${colors.blue}22`,
              borderRadius: 10,
              padding: "16px 18px",
            }}>
              <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 13, fontWeight: 700, color: colors.blue, marginBottom: 8 }}>
                Edge-First, Hybrid by Design
              </div>
              <div style={{ fontSize: 12, color: colors.textDim, lineHeight: 1.6, fontFamily: "'DM Sans', sans-serif" }}>
                Tier 1 runs at the edge with zero cloud dependency. Tier 2 runs on-prem OpenSearch. Camera feeds never leave the store network. No retailer sends surveillance footage to a public cloud. Cloudera makes this possible.
              </div>
            </div>
            <div style={{
              background: `${colors.green}08`,
              border: `1px solid ${colors.green}22`,
              borderRadius: 10,
              padding: "16px 18px",
            }}>
              <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 13, fontWeight: 700, color: colors.green, marginBottom: 8 }}>
                Intelligence, Not Dashboards
              </div>
              <div style={{ fontSize: 12, color: colors.textDim, lineHeight: 1.6, fontFamily: "'DM Sans', sans-serif" }}>
                Agents don't just detect and report. They correlate visual events with POS, inventory, staffing, and planogram data to generate decisions. The shelf becomes transparent. The store operates like e-commerce.
              </div>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div style={{
          marginTop: 32,
          paddingTop: 16,
          borderTop: `1px solid ${colors.border}`,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}>
          <div style={{ fontSize: 11, color: colors.textMuted, fontFamily: "'JetBrains Mono', monospace" }}>
            CLOUDERA &middot; RETAIL VISUAL INTELLIGENCE &middot; ARCHITECTURE v0.1
          </div>
          <div style={{ fontSize: 11, color: colors.textMuted, fontFamily: "'DM Sans', sans-serif" }}>
            Neelabh Pant &middot; Director, Global AI Industry Solutions, Retail
          </div>
        </div>
      </div>
    </div>
  );
}
