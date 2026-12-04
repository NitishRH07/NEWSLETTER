# Stitch UI/UX Design Prompt — HAL AI Tools Weekly (MRO Edition)

Use this document as the complete product and UI/UX specification prompt in **Google Stitch** to generate the web application interface for **HAL AI Tools Weekly — MRO Newsletter Generator**.

---

## 1. Master Prompt (Paste Directly Into Stitch)

Design a modern, crisp, enterprise SaaS web application UI/UX for **"HAL AI Tools Weekly — MRO Edition"**, an internal AI newsletter compiler and editorial workspace built for **Hindustan Aeronautics Limited (HAL)** Aircraft Maintenance, Repair & Overhaul (MRO) teams.

### Product Purpose & Target Users
- **Users:** Internal newsletter editors, engineering coordinators, and MRO supervisors at HAL who curate weekly plain-English AI tool guides for non-technical shop-floor and office staff across 14 MRO functional departments (Inspection, Technical Records, Planning, Airframe, Engine, Avionics, Mechanical, Landing Gear, Structural Repair, NDT, Painting, QA, Stores & Supply Chain, Ground/Flight Testing).
- **Workflow:** Configure issue depth -> trigger automated AI tool discovery, URL verification, plain-English content synthesis, and A4 PDF + Word (`.docx`) compilation -> watch real-time pipeline telemetry -> review/edit/regenerate individual tool cards -> preview the multi-page A4 newsletter (including the live OpenRouter AI usage bar graph closing page) -> approve & export PDF/Word.
- **Editorial Constraints:** Plain-English, zero-jargon outputs; strictly unclassified MRO workflows only (security guard indicator always visible).

---

## 2. Visual Identity & Design System

- **Aesthetic Direction:** Aerospace-grade enterprise precision — deep executive **Navy** structural headers/cockpit paired with a clean, high-contrast **Light Slate Workspace** canvas for effortless daily reading and editing.
- **Color Palette:**
  - Primary Brand Navy: `#0C2340` (dark sidebar & cockpit gradient `#071527` -> `#0C2340` -> `#16365F`)
  - HAL Accent Crimson Red: `#C5221F`
  - Interactive Sky / Cyan Accent: `#0284C7` / `#38BDF8`
  - Success Emerald: `#059669` (backgrounds `#F0FDF4`)
  - Warning Amber: `#D97706` (backgrounds `#FFFBEB`)
  - Canvas Background: `#F1F5F9` with `#FFFFFF` crisp elevated cards (`1px solid #E2E8F0` borders, subtle shadows, `10px–14px` border radius).
- **Typography:** Clean geometric sans-serif (`Inter` / `Plus Jakarta Sans` / system sans-serif), tabular numbers for issue numbers and metrics, monospace (`JetBrains Mono`) for execution telemetry logs and CLI commands.
- **Persistent App Shell (`Layout`):**
  - **Left Sidebar (`260px`):**
    - Top badge: `Defence & Aerospace AI`
    - Brand lockup: Official HAL logo square + `"HAL AI Tools"` / `"Weekly Newsletter · CPSE"`
    - Navigation (`Workspace`):
      1. `Dashboard` (`/`)
      2. `Issue Archive` (`/history`)
      3. `System Settings` (`/settings`)
    - Sidebar footer: Green live indicator pill (`Engine Ready`), organization footer (`Hindustan Aeronautics Ltd · Internal Enterprise Edition`).
  - **Top Utility Bar:**
    - Left: Current Date badge + `"A4 PRINT READY"` edition pill
    - Right: Security Tier indicator badge (`RESTRICTED INTERNAL`)

---

## 3. Screens to Generate (4 Core Views + 2 Modals)

### Screen 1: Dashboard — Edition Compiler (`/`)
Primary workspace for generating, monitoring, reviewing, and exporting the current week's newsletter.

1. **Page Header Row:**
   - Breadcrumb: `AEROSPACE AI DASHBOARD / EDITION COMPILER`
   - Title: `HAL AI Tools Weekly`
   - Subtitle: Dynamic current week label + `"Automated Discovery, Research, Verification & A4 PDF Compilation"`
   - Right status pill (when an issue is loaded): Status badge (`DRAFT` or `APPROVED`) + `Issue #XX`
2. **KPI Stats Ribbon (4 equal cards):**
   - **Active Edition:** `Issue #XX` (current week sublabel)
   - **Archive Depth:** `N Issues` (Recorded in PostgreSQL / SQLite)
   - **Edition Focus:** `HAL MRO Staff` (`14 Functional Departments · Plain English`)
   - **Security Protocol:** `Enforced` in emerald green (`HAL IT Classification Guard`)
3. **Generator Cockpit Card (Hero Dark Navy Gradient Card):**
   - Top pill badge: `PIPELINE ORCHESTRATOR`
   - Heading & concise description: *"Weekly Newsletter Generator — Discover plain-English AI tools tailored for HAL's 14 Aircraft MRO departments, verify live URLs, and compile an easy-to-read A4 PDF with the weekly OpenRouter usage chart."*
   - **Control 1 — Issue Page Count & Tools (3 segmented pill cards):**
     - `1 Tool` (`1-Page Spotlight`)
     - `2 Tools` (`2-Page Brief`)
     - `3 Tools (Standard)` (`Full Issue` — default active)
   - **Control 2 — Editorial Depth per Tool (2 wide toggle cards + live total badge e.g. `Total: 7 Pages A4 PDF (incl. AI Pulse Graph)`):**
     - `1 Page per Tool (Executive Spotlight)`
     - `2 Pages per Tool (Deep-Dive Dossier)` (includes MRO Story, 3 Dept Prompts & Weekly General AI Corner)
   - **Control 3 — Select Generation Strategy (2 tab cards):**
     - `Direct Auto-Generate`: Automated discovery of active MRO-friendly AI tools.
     - `Custom Topic / Focus`: Opens a clean dark-glass textarea + **5 clickable MRO Theme Track chips** aligned with the Closing Page roadmap:
       - `Theme A: Technical Records`
       - `Theme B: Stores & Supply Chain`
       - `Theme C: Shop-Floor Handover`
       - `Theme D: QA & NDT Reporting`
       - `Theme E: Planning & Training`
   - **Primary CTA & Live 5-Stage Progress Stepper (`GenerateButton`):**
     - Prominent glowing CTA button: `Generate This Week's Newsletter` (changes to spinner while running, or `Retry Newsletter Generation` on error).
     - Connected horizontal 5-node pipeline stepper shown during generation:
       1. `Discovering Tools`
       2. `Researching`
       3. `Verifying URLs`
       4. `Synthesizing Content`
       5. `Compiling A4 PDF`
4. **Telemetry & Execution Stream Card (`StatusLog`):**
   - Clean dark/light terminal log panel showing timestamped `INFO`, `DONE`, `WARN`, `FAIL` badges and event counter (`N events logged`).
5. **Documented AI Tools & Review Section (visible after issue loads/generates):**
   - Section header with action toolbar on the right:
     - `Full Preview` (outline button)
     - `Download PDF` (navy primary button)
     - `Download Word (.docx)` (royal blue button)
     - `Approve Newsletter` (emerald green button, hidden once approved)
   - **3-Column Tool Review Grid (`ToolCard` cards):**
     - Top bar: `A4 PAGE 01` dot indicator + `Edit` and `Regen` icon buttons.
     - Header: Letter avatar badge + Tool Name + Category pill (red) + Pricing Tier badge (`Free` green / `Freemium` amber / `Enterprise` navy).
     - Overview summary + Core Capabilities mini-list (2 bullets) + `HAL Context` callout pill + synced website link & `Synced to PDF` status.
6. **Modals on Dashboard:**
   - **Edit Tool Modal:** Clean centered drawer/modal for editing `Overview Tagline`, `What It Does`, `Key Capabilities`, `Workflow Overview`, `HAL Potential Use Case`, `HAL Example Workflow`, `Sample Prompt`, and `Security Disclaimer`, with `Cancel` and `Save & Update Page`.
   - **Full A4 Preview Modal:** Full-height modal header showing Issue number, `HAL MRO EDITION` badge, `Download PDF`, `Download Word (.docx)`, close button, and embedded A4 newsletter viewer canvas.

---

### Screen 2: Full Document Viewer (`/preview/:id`)
Dedicated distraction-free document inspection page.
- **Sticky Top Action Bar:**
  - Left: `<- Dashboard` back button, `FULL DOCUMENT VIEWER` pill badge, `Issue #XX · Week XX, YYYY`
  - Right: `A4 PRINT VERIFIED` green badge, `Download PDF` button, `Download Word (.docx)` button
- **Canvas Area:** Neutral slate backdrop (`#475569` / `#CBD5E1`) framing centered portrait A4 paper sheets (`210mm x 297mm`) showing the rendered HTML newsletter (Tool Spotlight Page 1, Practical Workshop Page 2 with Rotating General AI Corner, and Closing Page featuring the live OpenRouter `#top-models` Maker Share stacked bar, `#leaderboard-table` horizontal bar chart with legend, and 5 MRO Newsletter Theme Tracks).

---

### Screen 3: Issue Archive & History (`/history`)
Historical ledger of all generated weekly issues.
- **Header Row:** Breadcrumb `AEROSPACE ARCHIVE / PAST EDITIONS`, title `Issue Archive & History`, top-right `+ Generate New Issue` button.
- **Metrics Summary Row (3 cards):** `Total Published Issues`, `Documented AI Tools` (deduplicated catalog depth), `Latest Issue` (`#XX`).
- **Published Editions Ledger Table (paginated, 10 rows/page):**
  - Columns: `Issue` (`#12` pill), `Week & Date`, `Edition` (`HAL MRO EDITION` cyan pill), `Status` (`draft` / `approved` / `published`), `Documented Tools` (pill chips for each tool), and `Actions` (`Preview`, `PDF`, `Word`, `JSON` action pills).
  - Empty state & loading/error states designed cleanly.

---

### Screen 4: System & Pipeline Settings (`/settings`)
Clean single-column stacked settings cards (`max-width: 880px`) with sticky/bottom `Save All Settings to .env` CTA and toast notifications.
1. **Card 1 — AI Engine & API Keys:**
   - Gemini API Key input (password visibility toggle eye button + `Active & Verified` / `Key Required` status badge)
   - Optional Fallback AI Keys note (OpenRouter / Groq for region resilience)
   - Search API Key (SerpAPI optional) + Primary Discovery Provider dropdown (`Gemini + Verified MRO Catalog` vs `SerpAPI`)
2. **Card 2 — Weekly Automation Schedule:**
   - Publication Day of Week dropdown (`Monday`–`Sunday`) + Target Execution Time picker
   - Copyable command snippet box (`auto_generate.py`) with `Copy Command` button
3. **Card 3 — Publication & Administrator Alerts:**
   - Newsletter Title, Administrator Email, SMTP Host, SMTP Port, SMTP Username, SMTP Password fields.

---

## 4. UX & Responsiveness Requirements for Stitch

- **Responsive Design:** Desktop-first layout (`1280px+`) with graceful tablet/mobile breakpoints where the sidebar collapses into a compact drawer/header and 3-column / 4-column grids stack cleanly into 1–2 columns.
- **Accessibility & Clarity:** Minimum `13px–14px` readable body text across forms and cards, clear `aria` labels on icon buttons, high contrast badges, and zero technical clutter exposed to non-technical editors.
- **Micro-interactions:** Subtle hover lift on Theme Track chips and count pills, live pulsing radar dot on the active pipeline step, and crisp toast feedback on save/approve/copy actions.
