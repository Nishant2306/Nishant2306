#!/usr/bin/env python3
"""Generate the themed SVG asset set for the GitHub profile README.

Palette and type mirror the portfolio at nishcodes.com:
  bg #09090b, mint #00ffc8, violet #7850ff, cyan #00d4ff, wide-tracked mono
  microlabels, heavy sans display, and `// nn` section eyebrows.

Everything in assets/ is generated. Edit a content dict below and re-run
`python gen_cards.py`; use **double asterisks** to accent a metric.
"""
import html, os, re

# ------------------------------------------------------------------ tokens
BG_TOP, BG_BOT = "#0c0c12", "#09090b"
MINT, VIOLET, CYAN = "#00ffc8", "#7850ff", "#00d4ff"
MINT_TXT, VIOLET_TXT = "#7dffb2", "#c7a7ff"
WHITE, DIM, MUTED = "#ffffff", "#a3a3b2", "#6c6c7d"

MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
SANS = "'Segoe UI',-apple-system,BlinkMacSystemFont,Helvetica,Arial,sans-serif"


def esc(s):
    return html.escape(s, quote=True)


def parse_bold(text):
    """Split '**bold** normal' into [(segment, is_bold), ...]."""
    runs, bold = [], False
    for part in text.split("**"):
        if part:
            runs.append((part, bold))
        bold = not bold
    return runs


def tokenize(runs):
    """Split styled runs into whitespace-delimited tokens.

    A token keeps its own fragments, so '(**95% hit rate**,' stays one word
    instead of gaining spaces around the bold segment.
    """
    tokens, cur = [], []
    for text, bold in runs:
        parts = text.split(" ")
        for i, part in enumerate(parts):
            if i > 0:
                if cur:
                    tokens.append(cur)
                cur = []
            if part:
                cur.append((part, bold))
    if cur:
        tokens.append(cur)
    return tokens


def wrap_runs(runs, max_chars):
    """Word-wrap styled runs; returns lines, each a list of tokens."""
    lines, cur, cur_len = [], [], 0
    for tok in tokenize(runs):
        tl = sum(len(t) for t, _ in tok)
        add = tl + (1 if cur else 0)
        if cur and cur_len + add > max_chars:
            lines.append(cur)
            cur, cur_len = [tok], tl
        else:
            cur.append(tok)
            cur_len += add
    if cur:
        lines.append(cur)
    return lines


def spaced(line):
    """Flatten a line to (text, bold) fragments, re-inserting word spaces."""
    frags = []
    for i, tok in enumerate(line):
        for j, (t, b) in enumerate(tok):
            piece = (" " + t) if (i > 0 and j == 0) else t
            if frags and frags[-1][1] == b:
                frags[-1] = (frags[-1][0] + piece, b)
            else:
                frags.append((piece, b))
    return frags


def plain(runs):
    return "".join(t for t, _ in runs)


# ------------------------------------------------------------------ chrome
def panel_defs(uid, w, h, r):
    """Shared background: grid, corner glows, gradient edge, rounded clip."""
    return f"""<defs>
  <linearGradient id="{uid}bg" x1="0" y1="0" x2="0" y2="{h}" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="{BG_TOP}"/><stop offset="1" stop-color="{BG_BOT}"/>
  </linearGradient>
  <linearGradient id="{uid}edge" x1="0" y1="0" x2="{w}" y2="{h}" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="{MINT}" stop-opacity="0.55"/>
    <stop offset="0.5" stop-color="{VIOLET}" stop-opacity="0.40"/>
    <stop offset="1" stop-color="{CYAN}" stop-opacity="0.30"/>
  </linearGradient>
  <linearGradient id="{uid}bar" x1="0" y1="0" x2="46" y2="0" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="{MINT}"/><stop offset="1" stop-color="{VIOLET}"/>
  </linearGradient>
  <pattern id="{uid}grid" width="22" height="22" patternUnits="userSpaceOnUse">
    <path d="M22 0H0V22" fill="none" stroke="{MINT}" stroke-opacity="0.045" stroke-width="1"/>
  </pattern>
  <radialGradient id="{uid}gm" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse"
    gradientTransform="translate({w - 30} 10) rotate(122) scale({int(h * 0.95)} 220)">
    <stop offset="0" stop-color="{MINT}" stop-opacity="0.16"/>
    <stop offset="1" stop-color="{MINT}" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="{uid}gv" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse"
    gradientTransform="translate(20 {h - 10}) rotate(-62) scale({int(h * 0.9)} 240)">
    <stop offset="0" stop-color="{VIOLET}" stop-opacity="0.20"/>
    <stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/>
  </radialGradient>
  <clipPath id="{uid}clip"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{r}"/></clipPath>
</defs>"""


def brackets(w, h, inset=13, arm=17, op="0.5"):
    """HUD corner brackets, drawn inside the rounded border."""
    a, i = arm, inset
    x2, y2 = w - i, h - i
    d = [
        f"M{i},{i + a} L{i},{i} L{i + a},{i}",
        f"M{x2 - a},{i} L{x2},{i} L{x2},{i + a}",
        f"M{i},{y2 - a} L{i},{y2} L{i + a},{y2}",
        f"M{x2 - a},{y2} L{x2},{y2} L{x2},{y2 - a}",
    ]
    return "".join(
        f'<path d="{p}" fill="none" stroke="{MINT}" stroke-opacity="{op}" '
        f'stroke-width="1.5" stroke-linecap="square"/>' for p in d
    )


def panel_body(uid, w, h, r):
    return (
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{r}" fill="url(#{uid}bg)"/>'
        f'<g clip-path="url(#{uid}clip)">'
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" fill="url(#{uid}grid)"/>'
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" fill="url(#{uid}gm)"/>'
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" fill="url(#{uid}gv)"/>'
        f'</g>'
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{r}" fill="none" '
        f'stroke="#ffffff" stroke-opacity="0.09" stroke-width="1"/>'
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{r}" fill="none" '
        f'stroke="url(#{uid}edge)" stroke-width="1.4"/>'
        + brackets(w, h)
    )


def pulse_dot(cx, cy, color=MINT, r=3.2):
    return (
        f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r + 3.5}" fill="{color}" fill-opacity="0.14">'
        f'<animate attributeName="r" values="{r};{r + 5};{r}" dur="2.8s" repeatCount="indefinite"/>'
        f'<animate attributeName="fill-opacity" values="0.22;0;0.22" dur="2.8s" repeatCount="indefinite"/>'
        f'</circle>'
        f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r}" fill="{color}">'
        f'<animate attributeName="opacity" values="1;0.35;1" dur="2.8s" repeatCount="indefinite"/>'
        f'</circle>'
    )


# ------------------------------------------------------------------- cards
W, PAD = 420, 24
INNER = W - 2 * PAD
CW11, CW10 = 6.6, 6.0          # approx mono char widths at 11px / 10px
LH = 17                         # bullet line height
MAX_CHARS = int((INNER - 16) / CW11)

Y_ID, Y_NAME, Y_BAR, Y_TAG, Y_CHIPS = 30, 62, 72, 96, 110

CARDS = [
    dict(slug="selfheal", emoji="\U0001fa79", name="SelfHealAPI", date="Nov 2026",
         tagline="SDK Upgrade Auto-Repair",
         chips=["TypeScript", "Node.js", "TS Compiler API", "Gemini", "Ollama"],
         bullets=[
             "Auto-repairs code broken by SDK upgrades — diffs the published type declarations of **8,486 exported APIs** to flag breaking changes across **48 major releases** of Stripe, OpenAI, Anthropic & Slack SDKs.",
             "Deterministic rules (**zero wrong fixes**) plus a Gemini step gated by typecheck, tests & build repaired **79% of 108** synthetic apps verified by hidden oracle tests.",
             "Detected **50/50** planted breaking changes and **965/965** affected call sites.",
         ], footer="view repo →"),
    dict(slug="talos", emoji="\U0001f916", name="Talos", date="Aug 2026",
         tagline="Agentic UI Automation",
         chips=["TypeScript", "Node.js", "Playwright", "Claude API"],
         bullets=[
             "AI agent that learns a task in no-API legacy banking software **once (8 steps)**, then replays it as a versioned, hashed recipe with **0 model calls in 1.8 s** — fast, repeatable, auditable production runs.",
             "Bank-safe by design: irreversible actions always blocked, PII pseudonymized, and unexpected screens handed to a human on the same live session.",
             "Replays survive UI changes via accessibility-tree locators, verified by **546 tests**.",
         ], footer="view repo →"),
    dict(slug="relay", emoji="⚡", name="Relay", date="Jul 2026",
         tagline="LLM Cost Gateway",
         chips=["Python", "FastAPI", "Redis Stack", "PostgreSQL", "Prometheus", "Grafana", "Docker"],
         bullets=[
             "OpenAI-compatible gateway with local-embedding semantic caching (**95% hit rate**, 2.5% false hits on an 80-pair holdout) and complexity-based routing — **91%** less simulated API spend over 67k requests.",
             "Lua token buckets, per-team budgets & circuit-breaker failover held **zero dropped requests** through outage drills — **12.8k requests** served through a 3-min provider outage with zero client-visible errors at **3.6 ms** p50 overhead.",
         ], footer="live demo + repo →"),
    dict(slug="argus", emoji="\U0001f52d", name="Argus", date="May 2026",
         tagline="LLM Evaluation Platform",
         chips=["Python", "FastAPI", "Claude API", "PostgreSQL", "pgvector", "Streamlit", "Docker", "GitHub Actions", "HDBSCAN"],
         bullets=[
             "End-to-end tracing across **1.6k+** multi-step LLM pipeline runs; auto-mines prod traces into eval sets via HDBSCAN + LLM labeling — **143 cases at 92% precision**.",
             "80-case adversarial benchmark, six-flag safety judge & paired McNemar CI gate flagged **every injected regression** pre-merge; root-cause analyzer at **81%** step-identification accuracy.",
             "Validated a prompt rewrite that lifted the gated pass rate from **28.7% to 46.3%** (p = 0.008).",
         ], footer="live demo + repo →"),
    dict(slug="cue", emoji="\U0001f9e0", name="Cue", date="Feb 2026",
         tagline="AI Workspace Agent",
         chips=["Gemini", "React", "MongoDB Atlas", "MCP"],
         bullets=[
             "Chrome extension pairing Gemini with MongoDB Atlas to forecast a user's **next five tasks** from browsing history, surfaced in a real-time React dashboard.",
             "MCP orchestration across **9+ Google Workspace tools**, plus a multimodal scribe producing meeting summaries and highlight reels.",
         ], footer="view repo →"),
    dict(slug="divdash", emoji="\U0001f4ca", name="DIVDASH", date="Oct 2023",
         tagline="Diversity & Inclusion Analytics",
         chips=["React", "Node.js", "Firebase", "TensorFlow", "AWS Bedrock"],
         bullets=[
             "D&I metrics dashboard with Bedrock-powered generative insights and NLP summaries.",
             "Real-time, multilingual visualizations — decision-making **30% faster**.",
         ], footer="view repo →"),
    dict(slug="disha", emoji="\U0001f393", name="DISHA", date="Aug 2024",
         tagline="Student-Mentor Platform",
         chips=["Dart", "Flutter", "AWS SageMaker", "Android Studio"],
         bullets=[
             "Android & web platform connecting **2,000+ students** with **500+ verified professionals** via ML matching on SageMaker.",
             "**5,000+ questions** answered with multimedia responses from experts across domains.",
         ], footer="view repo →"),
    dict(slug="aid", emoji="\U0001f91f", name="AID", date="Jan 2023",
         tagline="Assistive Interface for the Deaf",
         chips=["Flutter", "TensorFlow", "Firebase", "Blender"],
         bullets=[
             "Speech-to-sign model at **92% accuracy** — voice becomes real-time animated hand gestures via Blender.",
             "Built to assist the hearing-impaired in public settings.",
         ], footer="\U0001f512 private repo"),
]

# Cards sharing a row get a matched height.
ROWS = [("selfheal", "talos"), ("relay", "argus"), ("cue", "divdash"), ("disha", "aid")]


def layout_chips(chips):
    """Return rows of (label, x, w) plus total height used."""
    rows, cur, x = [], [], PAD
    for label in chips:
        w = round(len(label) * CW10) + 18
        if cur and x + w > W - PAD:
            rows.append(cur)
            cur, x = [], PAD
        cur.append((label, x, w))
        x += w + 8
    if cur:
        rows.append(cur)
    return rows, len(rows) * 22 + (len(rows) - 1) * 8


def measure(card):
    _, chip_h = layout_chips(card["chips"])
    n_lines = sum(len(wrap_runs(parse_bold(b), MAX_CHARS)) for b in card["bullets"])
    gaps = (len(card["bullets"]) - 1) * 8
    first = Y_CHIPS + chip_h + 28
    return first + (n_lines - 1) * LH + gaps + 20


def build_card(card, H, index):
    uid = f"c{index}"
    label = f'{card["name"]} — {card["tagline"]}. ' + " ".join(
        plain(parse_bold(b)) for b in card["bullets"]
    )
    s = [
        f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" '
        f'xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(label)}">',
        panel_defs(uid, W, H, 15),
        panel_body(uid, W, H, 15),
    ]

    # HUD id + live date stamp
    s.append(f'<text x="{PAD}" y="{Y_ID}" font-family="{MONO}" font-size="9.5" '
             f'letter-spacing="2.4" fill="{MINT}" fill-opacity="0.75">'
             f'PRJ_{index:02d}</text>')
    date_w = len(card["date"]) * 6.3
    s.append(pulse_dot(W - PAD - date_w - 13, Y_ID - 4))
    s.append(f'<text x="{W - PAD}" y="{Y_ID}" text-anchor="end" font-family="{MONO}" '
             f'font-size="10" letter-spacing="0.6" fill="{MUTED}">{esc(card["date"])}</text>')

    # name + accent bar + tagline
    s.append(f'<text x="{PAD}" y="{Y_NAME}" font-family="{SANS}" font-size="21" '
             f'font-weight="700" letter-spacing="-0.4" fill="{WHITE}">'
             f'{esc(card["emoji"] + "  " + card["name"])}</text>')
    s.append(f'<rect x="{PAD}" y="{Y_BAR}" width="46" height="3" rx="1.5" fill="url(#{uid}bar)"/>')
    s.append(f'<text x="{PAD}" y="{Y_TAG}" font-family="{MONO}" font-size="10.5" '
             f'letter-spacing="1.6" fill="{DIM}">{esc(card["tagline"].upper())}</text>')

    # chips: first one mint (primary stack), rest violet
    chip_rows, chip_h = layout_chips(card["chips"])
    y, n = Y_CHIPS, 0
    for row in chip_rows:
        for lab, x, w in row:
            acc, txt = (MINT, MINT_TXT) if n == 0 else (VIOLET, VIOLET_TXT)
            s.append(f'<rect x="{x}" y="{y}" width="{w}" height="22" rx="6" '
                     f'fill="{acc}" fill-opacity="0.09" stroke="{acc}" stroke-opacity="0.30"/>')
            s.append(f'<text x="{x + w / 2:.0f}" y="{y + 15}" text-anchor="middle" '
                     f'font-family="{MONO}" font-size="10" fill="{txt}">{esc(lab)}</text>')
            n += 1
        y += 30

    # bullets, metrics called out in mint
    y = Y_CHIPS + chip_h + 28
    for bullet in card["bullets"]:
        for i, line in enumerate(wrap_runs(parse_bold(bullet), MAX_CHARS)):
            if i == 0:
                cx, cy = PAD + 4, y - 4
                s.append(f'<path d="M{cx},{cy - 3.4} L{cx + 3.4},{cy} L{cx},{cy + 3.4} '
                         f'L{cx - 3.4},{cy} Z" fill="{MINT}"/>')
            tspans = "".join(
                f'<tspan fill="{MINT}" font-weight="700">{esc(t)}</tspan>' if b else esc(t)
                for t, b in spaced(line)
            )
            s.append(f'<text x="{PAD + 16}" y="{y}" font-family="{MONO}" '
                     f'font-size="11" fill="{DIM}">{tspans}</text>')
            y += LH
        y += 8

    s.append("</svg>")
    return "\n".join(s)


# -------------------------------------------------------------- experience
EW, EPAD, EGUT = 880, 26, 34
ELH, ECW = 18, 6.9
EMAX = int((EW - EPAD - EGUT - EPAD) / ECW)

EXPERIENCE = [
    dict(slug="orix", company="ORIX", role="Forward Deployed AI Engineer Intern",
         period="May 2026 — Aug 2026", live=False,
         body="Partnered with operations, lending, and portfolio teams to take AI products from "
              "requirements to delivery. Built an event-driven Azure document platform (Logic Apps, "
              "Functions, MarkItDown, semantic chunking) feeding an "
              "**85,000+ document** knowledge base, a grounded RAG agent with hybrid retrieval and "
              "reranking, and Databricks Genie "
              "analytics over 1M+ rows that reduced query authoring from **10 min to under 20 sec**, "
              "while hardening refresh, indexing, access, and deployment workflows, including Power "
              "BI-ready views and Azure Data Factory pipelines. Logic Apps and "
              "Document Intelligence agents saved **300+ analyst hours** on 1,850+ loan notices and "
              "cut T12 reconciliation of 30-50 page files from **14-20 min to under 2 min**. Built "
              "ingestion for **7 company-wide** hybrid-search RAG chatbots on Azure AI Search "
              "(300-400 documents daily), prototyped SharePoint permission-aware retrieval, and "
              "shipped a governance notebook that auto-fixed **13,476 naming violations** across "
              "66,843 objects.",
         stack=["Azure AI Search", "Document Intelligence", "Logic Apps", "Azure Functions",
                "Azure Databricks", "Databricks Genie", "Python", "SQL"]),
    dict(slug="nomura-swe", company="Nomura", role="Software Engineer",
         period="Jul 2024 — Jul 2025", live=False,
         body="Owned an Angular to React migration of a 40+ page portal with **84% faster** loads "
              "for 200+ daily users across global desks. Built an auto-onboarding service on Java "
              "Spring Boot microservices cutting application setup from **3 weeks to 5 min**, "
              "saving **100+ engineering hours** per team. Modeled 100+ applications as a Neo4j "
              "graph and reduced API latency by **20%**, then launched an AI assistant over it "
              "alongside a rebuilt admin console with usage analytics and monitoring.",
         stack=["Java", "Spring Boot", "React.js", "Node.js", "Python", "Neo4j", "Docker", "Kubernetes"]),
    dict(slug="nomura-intern", company="Nomura", role="SDE Intern",
         period="Jan 2024 — Jun 2024", live=False,
         body="Implemented unit, integration, and Pact Broker contract testing across services and "
              "increased coverage from **48% to 83%**. Rebuilt the portal with 20+ reusable "
              "components adopted as the shared design layer by teams supporting 1,000+ users.",
         stack=["Java", "Pact Broker", "CI/CD", "React.js"]),
    dict(slug="tcs", company="TCS", role="SDE Intern",
         period="May 2023 — Jul 2023", live=False,
         body="Built a medical imaging pipeline over MRI and CT volumes spanning enhancement, "
              "segmentation, tumor localization, and stage classification, with **98.5% detection accuracy** on 2-3 mm lesions. Created a Blender "
              "nasal reconstruction across 22 regions for an AR/VR simulator, served via FastAPI "
              "to React in under 15 seconds, scoring drug deposition **70% faster** than the "
              "synchronous build.",
         stack=["Python", "PyTorch", "OpenCV", "FastAPI", "React.js", "Blender"]),
]

# Rendered with the experience panel; the live entry is the one in progress.
EDUCATION = [
    dict(slug="iu", company="Indiana University Bloomington",
         role="Master of Science in Computer Science",
         period="Aug 2025 — May 2027", live=True,
         body="GPA **3.76 / 4.00**  ·  Bloomington, IN  ·  Expected May 2027"),
    dict(slug="iiit", company="IIIT Pune",
         role="Bachelor of Technology in Computer Science",
         period="Dec 2020 — May 2024", live=False,
         body="Indian Institute of Information Technology  ·  GPA **8.04 / 10.00**  ·  Pune, India"),
]


def build_exp(job, index):
    uid = f"e{index}"
    lines = wrap_runs(parse_bold(job["body"]), EMAX)
    stack = job.get("stack")
    H = 96 + len(lines) * ELH + 16 + (24 if stack else 0)
    tx = EPAD + EGUT
    label = f'{job["company"]}, {job["role"]}, {job["period"]}. {plain(parse_bold(job["body"]))}'
    if stack:
        label += " Stack: " + ", ".join(stack) + "."

    s = [
        f'<svg width="{EW}" height="{H}" viewBox="0 0 {EW} {H}" fill="none" '
        f'xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(label)}">',
        panel_defs(uid, EW, H, 14),
        panel_body(uid, EW, H, 14),
    ]

    # timeline rail down the gutter, node level with the company name
    rail = EPAD + 8
    s.append(f'<line x1="{rail}" y1="26" x2="{rail}" y2="{H - 26}" stroke="{VIOLET}" '
             f'stroke-opacity="0.35" stroke-width="1.5" stroke-dasharray="2 5"/>')
    s.append(pulse_dot(rail, 46, MINT if job["live"] else VIOLET, 4))

    # company + role
    s.append(f'<text x="{tx}" y="{40}" font-family="{SANS}" font-size="20" font-weight="700" '
             f'letter-spacing="-0.3" fill="{WHITE}">{esc(job["company"])}</text>')
    s.append(f'<text x="{tx}" y="{62}" font-family="{MONO}" font-size="11.5" '
             f'letter-spacing="1.5" fill="{MINT}">{esc(job["role"].upper())}</text>')

    # period pill, right aligned; the live role carries a pulsing mint dot
    acc, txt = (MINT, MINT_TXT) if job["live"] else (VIOLET, VIOLET_TXT)
    lead = 26 if job["live"] else 13
    pw = round(len(job["period"]) * 6.2) + lead + 13
    px = EW - EPAD - pw
    s.append(f'<rect x="{px}" y="26" width="{pw}" height="24" rx="7" fill="{acc}" '
             f'fill-opacity="0.10" stroke="{acc}" stroke-opacity="0.34"/>')
    if job["live"]:
        s.append(pulse_dot(px + 14, 38, MINT, 3))
    s.append(f'<text x="{px + lead}" y="42" font-family="{MONO}" font-size="10.5" '
             f'letter-spacing="0.4" fill="{txt}">{esc(job["period"])}</text>')

    y = 96
    for line in lines:
        tspans = "".join(
            f'<tspan fill="{MINT}" font-weight="700">{esc(t)}</tspan>' if b else esc(t)
            for t, b in spaced(line)
        )
        s.append(f'<text x="{tx}" y="{y}" font-family="{MONO}" font-size="11.5" '
                 f'fill="{DIM}">{tspans}</text>')
        y += ELH

    if stack:
        y += 8
        s.append(f'<text x="{tx}" y="{y}" font-family="{MONO}" font-size="10.5" fill="{MUTED}">'
                 f'<tspan fill="{MINT}" fill-opacity="0.8" letter-spacing="2">STACK</tspan>'
                 f'<tspan>   {esc("  ·  ".join(stack))}</tspan></text>')

    s.append("</svg>")
    return "\n".join(s)


# -------------------------------------------------------------- achievement
ACHIEVEMENT = dict(
    eyebrow="NOMURA HOLDINGS  ·  NCD2.0 CI/CD PIPELINE AUTOMATION",
    title=("Turned a 5-10 day manual process into a ", "10-second automation."),
    columns=[
        ("THE CHALLENGE",
         "Asked to help an Executive Director's team onboard all of their products onto "
         "Nomura's NCD2.0 CI/CD pipeline, a platform most teams didn't know existed. Every "
         "project needed manual Java/Python changes and a custom YAML config, so a full "
         "portfolio meant **5-10 days** of repetitive work."),
        ("MY SOLUTION",
         "Partnered with the pipeline team, learned the system inside out, and built the "
         "automation from scratch: onboard one project through a **5-7 field form**, or "
         "bulk-onboard a whole portfolio from a CSV. Each project now takes **~10 seconds**. "
         "Self-initiated, fully owned, and met with overwhelmingly positive feedback."),
    ],
    tiles=[
        ("5-10 days", "~10 seconds", "PER PROJECT"),
        ("Manual YAML", "Smart form", "5-7 FIELDS"),
        ("One-by-one", "CSV bulk", "MASS ONBOARD"),
        ("Assigned task", "Self-initiated", "100% OWNERSHIP"),
    ],
)


def build_achievement(a=ACHIEVEMENT, w=880, pad=32):
    col_gap, tile_gap, tile_h = 40, 12, 78
    col_w = (w - 2 * pad - col_gap) / 2
    col_chars = int(col_w / 6.6)
    wrapped = [wrap_runs(parse_bold(body), col_chars) for _, body in a["columns"]]
    y_cols = 128
    y_tiles = y_cols + 22 + max(len(l) for l in wrapped) * 18 + 16
    h = y_tiles + tile_h + 28
    label = (a["eyebrow"].title() + ". " + "".join(a["title"]) + " "
             + " ".join(f"{t.title()}: {plain(parse_bold(b))}" for t, b in a["columns"]) + " "
             + " ".join(f"{b} to {f} ({l.lower()})." for b, f, l in a["tiles"]))
    s = [
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" '
        f'xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(label)}">',
        panel_defs("ach", w, h, 16),
        panel_body("ach", w, h, 16),
        f'<rect x="{pad + 20}" y="1" width="{w - 2 * pad - 40}" height="2" fill="url(#achedge)"/>',
        f'<text x="{pad}" y="44" font-family="{MONO}" font-size="10.5" letter-spacing="3" '
        f'fill="{MINT}">{esc(a["eyebrow"])}</text>',
        f'<text x="{pad}" y="84" font-family="{SANS}" font-size="25" font-weight="800" '
        f'letter-spacing="-0.5" fill="{WHITE}">{esc(a["title"][0])}'
        f'<tspan fill="{MINT}">{esc(a["title"][1])}</tspan></text>',
    ]
    for i, ((head, _), lines) in enumerate(zip(a["columns"], wrapped)):
        x = pad + i * (col_w + col_gap)
        s.append(f'<text x="{x:.0f}" y="{y_cols}" font-family="{MONO}" font-size="11" '
                 f'letter-spacing="2.2" fill="{VIOLET_TXT}">{esc(head)}</text>')
        y = y_cols + 26
        for line in lines:
            tspans = "".join(
                f'<tspan fill="{MINT}" font-weight="700">{esc(t)}</tspan>' if b else esc(t)
                for t, b in spaced(line))
            s.append(f'<text x="{x:.0f}" y="{y}" font-family="{MONO}" font-size="11" '
                     f'fill="{DIM}">{tspans}</text>')
            y += 18
    n = len(a["tiles"])
    tw = (w - 2 * pad - (n - 1) * tile_gap) / n
    for i, (before, after, lab) in enumerate(a["tiles"]):
        x = pad + i * (tw + tile_gap)
        cx = x + tw / 2
        bw = len(before) * 6.0
        s.append(f'<rect x="{x:.0f}" y="{y_tiles}" width="{tw:.0f}" height="{tile_h}" rx="10" '
                 f'fill="#000000" fill-opacity="0.35" stroke="#ffffff" stroke-opacity="0.08"/>')
        s.append(f'<text x="{cx:.0f}" y="{y_tiles + 22}" text-anchor="middle" font-family="{MONO}" '
                 f'font-size="10" fill="{MUTED}">{esc(before)}</text>')
        s.append(f'<line x1="{cx - bw / 2:.0f}" y1="{y_tiles + 18.5}" x2="{cx + bw / 2:.0f}" '
                 f'y2="{y_tiles + 18.5}" stroke="{MUTED}" stroke-width="1"/>')
        s.append(f'<text x="{cx:.0f}" y="{y_tiles + 46}" text-anchor="middle" font-family="{SANS}" '
                 f'font-size="17" font-weight="700" fill="{MINT}">{esc(after)}</text>')
        s.append(f'<text x="{cx:.0f}" y="{y_tiles + 64}" text-anchor="middle" font-family="{MONO}" '
                 f'font-size="9.5" letter-spacing="1.2" fill="{MUTED}">{esc(lab)}</text>')
    s.append("</svg>")
    return "\n".join(s)


# ------------------------------------------------------------- skill strip
# The icon row only covers what skillicons.dev ships; this strip carries the
# rest of the resume's stack plus the specializations.
SKILL_GROUPS = [
    ("ALSO IN THE TOOLBOX", VIOLET, VIOLET_TXT,
     ["Neo4j", "pgvector", "Redis Stack", "RedisVL", "Azure Databricks", "Docker Compose",
      "OpenTelemetry", "Pact Broker", "Streamlit", "CrewAI", "SQLAlchemy", "Alembic",
      "Azure AI Search", "Document Intelligence", "Logic Apps", "Azure Functions",
      "Databricks Genie", "Azure Data Factory", "Power BI", "Playwright", "REST APIs"]),
    ("SPECIALIZATIONS", MINT, MINT_TXT,
     ["RAG", "Vector Search", "Semantic Caching", "LLM Evaluation", "HDBSCAN",
      "Prompt Engineering", "MCP", "Static Analysis", "Observability", "Distributed Systems",
      "Machine Learning", "A/B Testing", "AR / VR", "Agile / Scrum"]),
]


def build_skills(w=880, pad=26):
    chip_h, gap, row_gap = 24, 8, 8
    body, y = [], 34
    for title, acc, txt, items in SKILL_GROUPS:
        body.append(f'<text x="{pad}" y="{y}" font-family="{MONO}" font-size="10" '
                    f'letter-spacing="2.4" fill="{acc}" fill-opacity="0.85">{esc(title)}</text>')
        y += 14
        x = pad
        for label in items:
            cw = round(len(label) * 6.3) + 20
            if x + cw > w - pad:
                x, y = pad, y + chip_h + row_gap
            body.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{chip_h}" rx="6" '
                        f'fill="{acc}" fill-opacity="0.09" stroke="{acc}" stroke-opacity="0.30"/>')
            body.append(f'<text x="{x + cw / 2:.0f}" y="{y + 16}" text-anchor="middle" '
                        f'font-family="{MONO}" font-size="10.5" fill="{txt}">{esc(label)}</text>')
            x += cw + gap
        y += chip_h + 34
    h = y - 14
    label = "; ".join(f'{t.title()}: {", ".join(i)}' for t, _, _, i in SKILL_GROUPS)
    return "\n".join([
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" '
        f'xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(label)}">',
        panel_defs("sk", w, h, 14),
        panel_body("sk", w, h, 14),
        *body,
        "</svg>",
    ])


# ----------------------------------------------------------- section header
HDR_W, HDR_H = 880, 84

SECTIONS = [
    ("hdr-whoami", "whoami"),
    ("hdr-experience", "Where I've shipped"),
    ("hdr-achievement", "The one I'm most proud of"),
    ("hdr-education", "Where I've studied"),
    ("hdr-stack", "Tools I reach for"),
    ("hdr-projects", "Things I've built"),
    ("hdr-snake", "A snake eating my contributions"),
]


def build_header(index, title):
    """A section bar. Opaque so it reads identically on a light or dark canvas."""
    uid = f"h{index}"
    return (
        f'<svg width="{HDR_W}" height="{HDR_H}" viewBox="0 0 {HDR_W} {HDR_H}" fill="none" '
        f'xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(title)}">'
        f'<defs>'
        f'<linearGradient id="{uid}bg" x1="0" y1="0" x2="{HDR_W}" y2="0" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="#101018"/><stop offset="1" stop-color="{BG_BOT}"/>'
        f'</linearGradient>'
        f'<linearGradient id="{uid}b" x1="0" y1="0" x2="0" y2="{HDR_H}" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{MINT}"/><stop offset="1" stop-color="{VIOLET}"/>'
        f'</linearGradient>'
        f'<clipPath id="{uid}c"><rect width="{HDR_W}" height="{HDR_H}" rx="12"/></clipPath>'
        f'</defs>'
        f'<rect width="{HDR_W}" height="{HDR_H}" rx="12" fill="url(#{uid}bg)"/>'
        f'<g clip-path="url(#{uid}c)">'
        f'<rect x="0" y="0" width="5" height="{HDR_H}" fill="url(#{uid}b)"/></g>'
        f'<rect x="0.5" y="0.5" width="{HDR_W - 1}" height="{HDR_H - 1}" rx="12" fill="none" '
        f'stroke="#ffffff" stroke-opacity="0.09"/>'
        f'<text x="30" y="34" font-family="{MONO}" font-size="11" letter-spacing="4.5" '
        f'fill="{MINT}">// {index:02d}</text>'
        f'<text x="28" y="66" font-family="{SANS}" font-size="30" font-weight="800" '
        f'letter-spacing="-0.6" fill="{WHITE}">{esc(title)}</text>'
        f'</svg>'
    )


# ------------------------------------------------------------------ banner
BW, BH = 1200, 300
NAME_Y, NAME_SIZE = 196, 74


def _name_text(fill_first, fill_last, dx=0, dy=0, extra=""):
    return (
        f'<text x="{600 + dx}" y="{NAME_Y + dy}" text-anchor="middle" font-family="{SANS}" '
        f'font-size="{NAME_SIZE}" font-weight="800" letter-spacing="-1.5">'
        f'<tspan fill="{fill_first}">Nishant </tspan>'
        f'<tspan fill="{fill_last}">Chaudhary</tspan>{extra}</text>'
    )


def build_banner():
    burst = ('<animate attributeName="opacity" values="0;0;0.85;0;0.6;0" '
             'keyTimes="0;0.88;0.905;0.93;0.95;1" dur="4.5s" repeatCount="indefinite"/>')
    return f"""<svg width="{BW}" height="{BH}" viewBox="0 0 {BW} {BH}" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Nishant Chaudhary - Discover, Build, Demo, Iterate, Ship">
<defs>
  <linearGradient id="bbg" x1="0" y1="0" x2="0" y2="{BH}" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#0d0d14"/><stop offset="1" stop-color="{BG_BOT}"/>
  </linearGradient>
  <linearGradient id="bname" x1="570" y1="0" x2="940" y2="0" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="{MINT}"/><stop offset="1" stop-color="{VIOLET}"/>
  </linearGradient>
  <linearGradient id="brule" x1="0" y1="0" x2="{BW}" y2="0" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="{MINT}" stop-opacity="0"/>
    <stop offset="0.28" stop-color="{MINT}" stop-opacity="0.9"/>
    <stop offset="0.62" stop-color="{VIOLET}" stop-opacity="0.9"/>
    <stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>
  </linearGradient>
  <pattern id="bgrid" width="44" height="44" patternUnits="userSpaceOnUse">
    <path d="M44 0H0V44" fill="none" stroke="{MINT}" stroke-opacity="0.10" stroke-width="1"/>
  </pattern>
  <radialGradient id="bfade" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="#ffffff" stop-opacity="1"/>
    <stop offset="0.55" stop-color="#ffffff" stop-opacity="0.55"/>
    <stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="bglowM" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse"
    gradientTransform="translate(210 40) rotate(58) scale(420 260)">
    <stop offset="0" stop-color="{MINT}" stop-opacity="0.15"/>
    <stop offset="1" stop-color="{MINT}" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="bglowV" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse"
    gradientTransform="translate(1010 270) rotate(-118) scale(430 280)">
    <stop offset="0" stop-color="{VIOLET}" stop-opacity="0.22"/>
    <stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/>
  </radialGradient>
  <mask id="bmask"><rect width="{BW}" height="{BH}" fill="url(#bfade)"/></mask>
  <clipPath id="bandA"><rect x="0" y="142" width="{BW}" height="22"/></clipPath>
  <clipPath id="bandB"><rect x="0" y="168" width="{BW}" height="30"/></clipPath>
</defs>
<rect width="{BW}" height="{BH}" fill="url(#bbg)"/>
<g mask="url(#bmask)">
  <g><rect x="-44" y="-44" width="{BW + 88}" height="{BH + 88}" fill="url(#bgrid)"/>
    <animateTransform attributeName="transform" type="translate" from="0 0" to="44 44"
      dur="9s" repeatCount="indefinite"/></g>
</g>
<rect width="{BW}" height="{BH}" fill="url(#bglowM)"/>
<rect width="{BW}" height="{BH}" fill="url(#bglowV)"/>
{brackets(BW, BH, inset=22, arm=34, op="0.55")}
<text x="600" y="112" text-anchor="middle" font-family="{MONO}" font-size="13"
  letter-spacing="6" fill="{MINT}">&lt; HELLO WORLD /&gt;</text>
{_name_text(WHITE, "url(#bname)")}
<g clip-path="url(#bandA)">{_name_text(MINT, MINT, dx=-4, dy=-2, extra=burst)}</g>
<g clip-path="url(#bandB)">{_name_text(VIOLET, VIOLET, dx=5, dy=2, extra=burst)}</g>
<text x="600" y="244" text-anchor="middle" font-family="{MONO}" font-size="12.5"
  letter-spacing="5" fill="{DIM}">DISCOVER &#8226; BUILD &#8226; DEMO &#8226; ITERATE &#8226; SHIP</text>
<line x1="0" y1="{BH - 3}" x2="{BW}" y2="{BH - 3}" stroke="url(#brule)" stroke-width="3"/>
</svg>"""


def build_footer():
    return f"""<svg width="{BW}" height="140" viewBox="0 0 {BW} 140" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="">
<defs>
  <linearGradient id="fbg" x1="0" y1="0" x2="0" y2="140" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="{BG_BOT}"/><stop offset="1" stop-color="#0d0d14"/>
  </linearGradient>
  <linearGradient id="frule" x1="0" y1="0" x2="{BW}" y2="0" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="{CYAN}" stop-opacity="0"/>
    <stop offset="0.35" stop-color="{VIOLET}" stop-opacity="0.9"/>
    <stop offset="0.7" stop-color="{MINT}" stop-opacity="0.9"/>
    <stop offset="1" stop-color="{MINT}" stop-opacity="0"/>
  </linearGradient>
  <pattern id="fgrid" width="44" height="44" patternUnits="userSpaceOnUse">
    <path d="M44 0H0V44" fill="none" stroke="{VIOLET}" stroke-opacity="0.10" stroke-width="1"/>
  </pattern>
  <radialGradient id="ffade" cx="0.5" cy="0" r="0.85">
    <stop offset="0" stop-color="#ffffff" stop-opacity="0.7"/>
    <stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
  </radialGradient>
  <mask id="fmask"><rect width="{BW}" height="140" fill="url(#ffade)"/></mask>
</defs>
<rect width="{BW}" height="140" fill="url(#fbg)"/>
<g mask="url(#fmask)"><rect width="{BW}" height="140" fill="url(#fgrid)"/></g>
<line x1="0" y1="2" x2="{BW}" y2="2" stroke="url(#frule)" stroke-width="3"/>
<text x="600" y="82" text-anchor="middle" font-family="{MONO}" font-size="11"
  letter-spacing="5.5" fill="{DIM}" fill-opacity="0.75">NISHCODES.COM</text>
</svg>"""


# ------------------------------------------------------- terminal + closing
def build_termbar(w=880, h=40, title="nishant@github: ~"):
    lights = "".join(
        f'<circle cx="{22 + i * 20}" cy="{h / 2:.0f}" r="5.5" fill="{c}"/>'
        for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"])
    )
    return (
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" '
        f'xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(title)}">'
        f'<path d="M0,{h} L0,12 Q0,0 12,0 L{w - 12},0 Q{w},0 {w},12 L{w},{h} Z" fill="#111118"/>'
        f'<path d="M0,{h} L0,12 Q0,0 12,0 L{w - 12},0 Q{w},0 {w},12 L{w},{h}" fill="none" '
        f'stroke="#ffffff" stroke-opacity="0.10" stroke-width="1"/>'
        f'{lights}'
        f'<text x="{w / 2:.0f}" y="{h / 2 + 4:.0f}" text-anchor="middle" font-family="{MONO}" '
        f'font-size="11" letter-spacing="1.2" fill="{MUTED}">{esc(title)}</text>'
        f'<text x="{w - 20}" y="{h / 2 + 4:.0f}" text-anchor="end" font-family="{MONO}" '
        f'font-size="10.5" letter-spacing="2" fill="{MINT}" fill-opacity="0.65">PY</text>'
        f'</svg>'
    )


def build_closing(text="Got an idea worth building? My inbox is open. 🚀"):
    w, h = 880, 76
    tw = len(text) * 9.1                 # approx mono advance at 15px
    x0 = (w - (24 + tw + 13)) / 2        # centre the whole prompt + caret group
    return (
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" '
        f'xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(text)}">'
        f'<defs><linearGradient id="cl" x1="0" y1="0" x2="{w}" y2="0" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{MINT}" stop-opacity="0.10"/>'
        f'<stop offset="1" stop-color="{VIOLET}" stop-opacity="0.10"/></linearGradient></defs>'
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="12" fill="{BG_BOT}"/>'
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="12" fill="url(#cl)" '
        f'stroke="{MINT}" stroke-opacity="0.35" stroke-width="1.2"/>'
        f'<text x="{x0:.0f}" y="{h / 2 + 6:.0f}" font-family="{MONO}" font-size="15" '
        f'font-weight="700" fill="{MINT}">&gt;</text>'
        f'<text x="{x0 + 24:.0f}" y="{h / 2 + 6:.0f}" font-family="{MONO}" font-size="15" '
        f'fill="{WHITE}">{esc(text)}</text>'
        f'<rect x="{x0 + 24 + tw + 4:.0f}" y="{h / 2 - 9:.0f}" width="9" height="19" fill="{MINT}">'
        f'<animate attributeName="opacity" values="1;1;0;0" dur="1.1s" '
        f'repeatCount="indefinite"/></rect>'
        f'</svg>'
    )


# ----------------------------------------------------------------- buttons
# GitHub renders README SVGs as non-interactive <img>, so each clickable
# region has to be its own file wrapped in its own <a>.
# HALF = two buttons under one card (24% width each); FULL = one (48%).
HALF, FULL = 211, 420
BTN_H = 46

BUTTONS = [
    ("btn-selfheal-repo", FULL, "VIEW SOURCE ON GITHUB", "→", "repo"),
    ("btn-talos-repo",   FULL, "VIEW SOURCE ON GITHUB", "→", "repo"),
    ("btn-relay-demo",   HALF, "LIVE DEMO",  "↗", "demo"),
    ("btn-relay-repo",   HALF, "SOURCE",     "→", "repo"),
    ("btn-argus-demo",   HALF, "LIVE DEMO",  "↗", "demo"),
    ("btn-argus-repo",   HALF, "SOURCE",     "→", "repo"),
    ("btn-cue-repo",     FULL, "VIEW SOURCE ON GITHUB", "→", "repo"),
    ("btn-divdash-repo", FULL, "VIEW SOURCE ON GITHUB", "→", "repo"),
    ("btn-disha-repo",   FULL, "VIEW SOURCE ON GITHUB", "→", "repo"),
    ("btn-aid-private",  FULL, "PRIVATE REPOSITORY",    "\U0001f512", "muted"),
]

ACCENTS = {
    "demo":  dict(accent=MINT, text=MINT, fill_op="0.10", stroke_op="0.50"),
    "repo":  dict(accent=VIOLET, text=VIOLET_TXT, fill_op="0.10", stroke_op="0.42"),
    "muted": dict(accent="#6c6c7d", text="#9a9aab", fill_op="0.07", stroke_op="0.32"),
}

# Header call-to-action pills that replace the shields.io badges.
CTAS = [
    ("btn-portfolio", 300, "NISHCODES.COM", "↗", "solid"),
    ("btn-linkedin",  230, "LINKEDIN", "→", "cyan"),
    ("btn-email",     210, "SAY HI", "→", "violet"),
]

CTA_STYLES = {
    "cyan":   dict(accent=CYAN, text="#8fe8ff"),
    "violet": dict(accent=VIOLET, text="#d4bfff"),
}


def build_button(name, width, label, glyph, accent):
    a = ACCENTS[accent]
    x, w = 4, width - 8
    h = BTN_H - 10
    uid = name.replace("-", "")
    return (
        f'<svg width="{width}" height="{BTN_H}" viewBox="0 0 {width} {BTN_H}" fill="none" '
        f'xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(label)}">'
        f'<defs><linearGradient id="{uid}f" x1="{x}" y1="5" x2="{x + w}" y2="{5 + h}" '
        f'gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{a["accent"]}" stop-opacity="{a["fill_op"]}"/>'
        f'<stop offset="1" stop-color="{a["accent"]}" stop-opacity="0.03"/>'
        f'</linearGradient></defs>'
        f'<rect x="{x}" y="5" width="{w}" height="{h}" rx="9" fill="#0e0e15"/>'
        f'<rect x="{x}" y="5" width="{w}" height="{h}" rx="9" fill="url(#{uid}f)" '
        f'stroke="{a["accent"]}" stroke-opacity="{a["stroke_op"]}" stroke-width="1.3"/>'
        f'<rect x="{x}" y="5" width="3" height="{h}" rx="1.5" fill="{a["accent"]}" '
        f'fill-opacity="0.55"/>'
        f'<text x="{x + w / 2:.0f}" y="{BTN_H / 2 + 4:.0f}" text-anchor="middle" '
        f'font-family="{MONO}" font-size="11.5" font-weight="600" letter-spacing="1.6" '
        f'fill="{a["text"]}">{esc(label)}  {esc(glyph)}</text>'
        f'</svg>'
    )


def build_cta(name, width, label, glyph, style):
    h, x, w = 54, 3, 0
    w = width - 6
    bh = h - 8
    uid = name.replace("-", "")
    if style == "solid":
        return (
            f'<svg width="{width}" height="{h}" viewBox="0 0 {width} {h}" fill="none" '
            f'xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(label)}">'
            f'<defs><linearGradient id="{uid}g" x1="{x}" y1="0" x2="{x + w}" y2="{h}" '
            f'gradientUnits="userSpaceOnUse">'
            f'<stop offset="0" stop-color="{MINT}"/><stop offset="1" stop-color="#00d4a0"/>'
            f'</linearGradient></defs>'
            f'<rect x="{x}" y="4" width="{w}" height="{bh}" rx="10" fill="url(#{uid}g)"/>'
            f'<text x="{x + w / 2:.0f}" y="{h / 2 + 5:.0f}" text-anchor="middle" '
            f'font-family="{MONO}" font-size="13" font-weight="700" letter-spacing="2" '
            f'fill="#09090b">{esc(label)}  {esc(glyph)}</text>'
            f'</svg>'
        )
    s = CTA_STYLES[style]
    return (
        f'<svg width="{width}" height="{h}" viewBox="0 0 {width} {h}" fill="none" '
        f'xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(label)}">'
        f'<rect x="{x}" y="4" width="{w}" height="{bh}" rx="10" fill="#0e0e15"/>'
        f'<rect x="{x}" y="4" width="{w}" height="{bh}" rx="10" fill="{s["accent"]}" '
        f'fill-opacity="0.14" stroke="{s["accent"]}" stroke-opacity="0.60" stroke-width="1.4"/>'
        f'<text x="{x + w / 2:.0f}" y="{h / 2 + 5:.0f}" text-anchor="middle" '
        f'font-family="{MONO}" font-size="13" font-weight="600" letter-spacing="2" '
        f'fill="{s["text"]}">{esc(label)}  {esc(glyph)}</text>'
        f'</svg>'
    )



# --------------------------------------------------------------- code panel
# The ```python fence was the one element GitHub themed itself, so it turned
# into a light box for light-mode readers. Rendering it as an SVG keeps the
# page identical in both themes. nishant.py holds the source.
C_STR, C_KW, C_SELF = MINT_TXT, VIOLET_TXT, "#8fe8ff"
C_NAME, C_COM, C_DEF = WHITE, MUTED, DIM

KEYWORDS = {"class", "def", "return", "if", "import", "from", "for", "in",
            "not", "and", "or", "None", "True", "False"}
DUNDERS = {"__name__", "__main__", "__init__"}

CODE_W, CODE_LH, CODE_CW = 880, 19, 7.52
BAR_H, X_NUM, X_CODE = 40, 50, 66

STR_RE = re.compile(r'(\"\"\".*?\"\"\"|\'[^\']*\'|"[^"]*")')


def highlight(line):
    """Colour one line of Python; returns merged (text, fill) runs."""
    if line.strip().startswith("#"):
        runs = [(line, C_COM)]
    else:
        runs = []
        for i, part in enumerate(STR_RE.split(line)):
            if not part:
                continue
            if i % 2:
                runs.append((part, C_STR))
                continue
            for tok in re.split(r"(\W)", part):
                if not tok:
                    continue
                if tok in KEYWORDS:
                    runs.append((tok, C_KW))
                elif tok == "self":
                    runs.append((tok, C_SELF))
                elif tok in DUNDERS or tok == "Nishant":
                    runs.append((tok, C_NAME))
                else:
                    runs.append((tok, C_DEF))
    merged = []
    for text, fill in runs:
        if merged and merged[-1][1] == fill:
            merged[-1] = (merged[-1][0] + text, fill)
        else:
            merged.append((text, fill))
    return merged


def build_code(path="nishant.py", title="nishant@github: ~"):
    with open(path, encoding="utf-8") as f:
        lines = f.read().rstrip("\n").split("\n")
    w = CODE_W
    h = BAR_H + 26 + (len(lines) - 1) * CODE_LH + 26
    s = [
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" '
        f'xmlns="http://www.w3.org/2000/svg" role="img" '
        f'aria-label="nishant.py — a Python class describing the role, studies, '
        f'past roles, stack and current work listed elsewhere on this profile.">',
        f'<rect width="{w}" height="{h}" rx="12" fill="#0b0b11"/>',
        f'<path d="M0,{BAR_H} L0,12 Q0,0 12,0 L{w - 12},0 Q{w},0 {w},12 L{w},{BAR_H} Z" '
        f'fill="#14141c"/>',
        f'<line x1="0" y1="{BAR_H}" x2="{w}" y2="{BAR_H}" stroke="#ffffff" stroke-opacity="0.08"/>',
    ]
    for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        s.append(f'<circle cx="{22 + i * 20}" cy="{BAR_H // 2}" r="5.5" fill="{c}"/>')
    s.append(f'<text x="{w // 2}" y="{BAR_H // 2 + 4}" text-anchor="middle" font-family="{MONO}" '
             f'font-size="11" letter-spacing="1.2" fill="{MUTED}">{esc(title)}</text>')
    s.append(f'<text x="{w - 20}" y="{BAR_H // 2 + 4}" text-anchor="end" font-family="{MONO}" '
             f'font-size="10.5" letter-spacing="2" fill="{MINT}" fill-opacity="0.65">PY</text>')

    y = BAR_H + 26
    for n, line in enumerate(lines, start=1):
        s.append(f'<text x="{X_NUM}" y="{y}" text-anchor="end" font-family="{MONO}" '
                 f'font-size="11" fill="#ffffff" fill-opacity="0.16">{n}</text>')
        stripped = line.lstrip(" ")
        if stripped:
            indent = len(line) - len(stripped)
            tspans = "".join(f'<tspan fill="{fill}">{esc(text)}</tspan>'
                             for text, fill in highlight(stripped))
            s.append(f'<text x="{X_CODE + indent * CODE_CW:.1f}" y="{y}" xml:space="preserve" '
                     f'font-family="{MONO}" font-size="12.5">{tspans}</text>')
        y += CODE_LH

    s.append(f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="none" '
             f'stroke="#ffffff" stroke-opacity="0.09"/>')
    s.append("</svg>")
    return "\n".join(s)

# -------------------------------------------------------------------- main
def write(path, svg):
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"  {path}  ({len(svg):,} bytes)")


def main():
    os.makedirs("assets", exist_ok=True)

    print("banner + footer")
    write("assets/banner.svg", build_banner())
    write("assets/footer.svg", build_footer())
    write("assets/whoami.svg", build_code())
    write("assets/closing.svg", build_closing())

    print("section headers")
    for i, (name, title) in enumerate(SECTIONS, start=1):
        write(f"assets/{name}.svg", build_header(i, title))

    print("call-to-action pills")
    for name, width, label, glyph, style in CTAS:
        write(f"assets/{name}.svg", build_cta(name, width, label, glyph, style))

    print("experience panels")
    for i, job in enumerate(EXPERIENCE, start=1):
        write(f"assets/exp-{job['slug']}.svg", build_exp(job, i))

    print("achievement panel")
    write("assets/achievement.svg", build_achievement())

    print("education panels")
    for i, school in enumerate(EDUCATION, start=len(EXPERIENCE) + 1):
        write(f"assets/edu-{school['slug']}.svg", build_exp(school, i))

    print("skill strip")
    write("assets/skills.svg", build_skills())

    print("project cards")
    by_slug = {c["slug"]: c for c in CARDS}
    order = {c["slug"]: i for i, c in enumerate(CARDS, start=1)}
    for row in ROWS:
        H = max(measure(by_slug[s]) for s in row)
        for slug in row:
            write(f"assets/card-{slug}.svg", build_card(by_slug[slug], H, order[slug]))

    print("project buttons")
    for name, width, label, glyph, accent in BUTTONS:
        write(f"assets/{name}.svg", build_button(name, width, label, glyph, accent))


if __name__ == "__main__":
    main()
