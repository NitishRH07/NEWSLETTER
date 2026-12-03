"""Tool discovery and deep research using Gemini AI & Web Search — HAL MRO Edition."""

import json
import logging
import re

from backend.research.web_search import WebSearcher
from backend.config.settings import settings
from backend.content_generation.gemini_client import GeminiClient

logger = logging.getLogger(__name__)

# The 14 HAL MRO Functional Departments / Sections (internal discovery reference)
HAL_MRO_DEPARTMENTS = [
    "Aircraft Induction & Inspection",
    "Technical Records & Documentation",
    "Planning & Production Control",
    "Airframe Maintenance",
    "Engine Maintenance",
    "Avionics & Electrical Systems",
    "Mechanical Systems & Accessories",
    "Landing Gear Maintenance",
    "Structural Repair & Sheet Metal",
    "NDT (Non-Destructive Testing)",
    "Painting & Surface Finishing",
    "Quality Assurance (QA)",
    "Stores & Supply Chain Management",
    "Ground Testing & Flight Testing",
]

# 5 MRO-Specific Newsletter Theme Tracks (displayed on Closing Page & Dashboard Quick Topics)
MRO_NEWSLETTER_THEMES = [
    {
        "code": "THEME A",
        "title": "Paperwork & Technical Records",
        "departments": "Technical Records, Airframe & Engine Docs",
        "focus_summary": "Turn thick vendor booklets, service bulletins, and SOPs into crisp 1-page checklists.",
        "custom_prompt": "Focus on easy AI tools for Technical Records, maintenance manuals, and SOP flowchart creation",
    },
    {
        "code": "THEME B",
        "title": "Stores & Supply Chain",
        "departments": "Stores, Procurement & Spares Inventory",
        "focus_summary": "Compare supplier quotes, spot delivery delays, and sort Excel part lists without formulas.",
        "custom_prompt": "Focus on plain-English AI helpers for Stores & Supply Chain inventory tracking and vendor quote comparison",
    },
    {
        "code": "THEME C",
        "title": "Shop-Floor Handover & Briefings",
        "departments": "Induction, Engine, Avionics & Landing Gear",
        "focus_summary": "Capture shift handover meetings, action items, and bay progress notes automatically.",
        "custom_prompt": "Focus on AI tools for Engine, Avionics, Landing Gear, and Mechanical Maintenance shift handover notes",
    },
    {
        "code": "THEME D",
        "title": "Quality Assurance & NDT Reporting",
        "departments": "QA, NDT, Structural Repair & Surface Finishing",
        "focus_summary": "Format inspection findings, polish non-conformance summaries, and prepare audit briefs.",
        "custom_prompt": "Focus on easy AI tools for Aircraft Induction, NDT inspection checklists, and Quality Assurance reporting",
    },
    {
        "code": "THEME E",
        "title": "Planning, Testing & Training",
        "departments": "Planning & Production, Ground & Flight Testing",
        "focus_summary": "Break big overhaul milestones into visual step-by-step charts and onboarding slides.",
        "custom_prompt": "Focus on easy AI tools for Planning & Production Control, visual SOP diagrams, and Ground/Flight Testing reports",
    },
]

# Curated catalog of accessible AI tools with unique, tool-tailored metadata & MRO defaults
CURATED_AI_TOOLS = [
    {
        "name": "ChatPDF",
        "category": "Document Reader & Manual Helper",
        "website": "https://chatpdf.com",
        "description": "Upload long equipment manuals, inspection booklets, or vendor service bulletins and ask questions in everyday English to find answers and create checklists in seconds.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free tier handles up to 2 PDFs per day (120 pages each); Plus plan at $5/month.",
        "everyday_analogy": "Think of ChatPDF like having a **colleague who reads a 100-page repair manual in 3 seconds** and points to the **exact page number** you need.",
        "what_it_does": "Instead of scrolling through long equipment PDFs line by line, upload any public vendor booklet and **ask normal questions** to pull out part checks, safety steps, or **clean summary lists**.",
        "good_for": "Reading long vendor catalogs, service manuals, and published safety standards.",
        "watch_out_for": "Verify quoted measurements directly against the clickable PDF page link.",
        "hal_example_workflow": "Extracting a 1-page pre-shift tool calibration checklist from a 48-page vendor PDF.",
        "sample_prompt": "List every daily safety and calibration check from this manual in order, with page numbers.",
    },
    {
        "name": "NotebookLM",
        "category": "Multi-Manual Study & Briefing Helper",
        "website": "https://notebooklm.google.com",
        "description": "Free Google tool that reads multiple standard operating procedures, maintenance logs, or supplier PDFs together and builds clear summaries and inspection guides with exact page references.",
        "pricing_tier": "Free",
        "pricing_details": "Completely free with a standard Google account.",
        "everyday_analogy": "Think of NotebookLM like a **study binder that only reads the exact manuals you put inside it**—so it **never pulls random internet guesses**.",
        "what_it_does": "Group up to 50 public training booklets, SOPs, or vendor guides in one place and **cross-compare rules across all of them** or generate **spoken audio study briefings** for trainees.",
        "good_for": "Cross-checking multiple SOP booklets and creating trainee refresher guides.",
        "watch_out_for": "Requires a Google sign-in and strictly unclassified reference documents.",
        "hal_example_workflow": "Combining 3 public workshop safety circulars into one onboarding Q&A sheet for apprentices.",
        "sample_prompt": "Compare these 3 public SOP guides and list any differences in storage temperature rules.",
    },
    {
        "name": "Julius AI",
        "category": "Smart Spreadsheets & Parts Tracking",
        "website": "https://julius.ai",
        "description": "Upload Excel sheets of spare parts, tool calibration dates, or vendor deliveries and ask in plain words to spot delays, compare quotes, or draw clear charts—no Excel formulas needed.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free basic tier; Pro plan available for larger spreadsheet uploads.",
        "everyday_analogy": "Think of Julius AI like an **Excel expert sitting next to you**—type what you want in plain words instead of writing **complicated VLOOKUP formulas**.",
        "what_it_does": "Drop in messy CSV or Excel spreadsheets of consumable inventory or vendor delivery dates and ask it to **flag overdue items**, **compare unit costs**, and draw ready-to-print charts.",
        "good_for": "Cleaning Excel stock tables, comparing supplier quotes, and making trend charts.",
        "watch_out_for": "Strip out vendor bank details or confidential pricing contracts before uploading.",
        "hal_example_workflow": "Highlighting every calibration tool due within 30 days from a 400-row Excel sheet.",
        "sample_prompt": "Find all items with stock below minimum reorder level and sort them by longest vendor lead time.",
    },
    {
        "name": "Otter.ai",
        "category": "Shift Handover & Meeting Notes",
        "website": "https://otter.ai",
        "description": "Turns daily shift briefings, quality review meetings, and supplier calls into clean written notes and action checklists automatically so nothing gets missed.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free plan includes 300 monthly transcription minutes; Pro plan available.",
        "everyday_analogy": "Think of Otter.ai like an **automatic note-taker at your morning briefing** who writes down **who promised what** while you focus on the discussion.",
        "what_it_does": "Records voice briefings or online planning calls in real time, labels different speakers, and produces a **clean 5-bullet action summary** ready to share with the next shift.",
        "good_for": "Shift handover talks, vendor coordination calls, and QA review minutes.",
        "watch_out_for": "Background workshop noise lowers accuracy; speak close to the mic and check part codes.",
        "hal_example_workflow": "Turning a 20-minute morning bay briefing into a typed 4-point action list for the afternoon shift.",
        "sample_prompt": "Pull out every action item, owner name, and deadline mentioned in today's briefing transcript.",
    },
    {
        "name": "Gamma.app",
        "category": "Quick Audit & Briefing Slides",
        "website": "https://gamma.app",
        "description": "Turns rough bullet points or inspection findings into neat, ready-to-present quality review slides and safety briefings in under 2 minutes without formatting hassle.",
        "pricing_tier": "Freemium",
        "pricing_details": "400 free AI credits on signup; Plus plan available for unlimited decks.",
        "everyday_analogy": "Think of Gamma.app like a **magic slide designer**—paste your rough bullet points and watch it build **neat, aligned presentation cards** automatically.",
        "what_it_does": "Skip dragging text boxes in PowerPoint: paste an outline of your monthly safety review or shop-floor update and get a **clean slide deck or handout** ready to export to PDF or PPT.",
        "good_for": "Monthly QA review decks, safety induction slides, and vendor briefing handouts.",
        "watch_out_for": "Review every generated chart or timeline box manually—AI layouts sometimes abbreviate long labels.",
        "hal_example_workflow": "Turning 12 rough safety audit bullet points into an 8-slide weekly management review deck.",
        "sample_prompt": "Create a 6-slide workshop safety refresher deck covering PPE, FOD checks, and tool control.",
    },
    {
        "name": "Napkin AI",
        "category": "Visual Flowchart & SOP Diagram Maker",
        "website": "https://napkin.ai",
        "description": "Paste plain-text workshop instructions or inspection steps and automatically turn them into clear visual flowcharts and diagrams for shop-floor notice boards and manuals.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free starter plan available for creating and exporting diagrams.",
        "everyday_analogy": "Think of Napkin AI like a **sketch artist for office instructions**—highlight any paragraph of steps and it draws **clean visual flowcharts in one click**.",
        "what_it_does": "Converts dense text procedures—like defect escalation paths or stores receiving checks—into **color-coded process graphics and timelines** you can paste straight into Word or notice boards.",
        "good_for": "Shop-floor notice board flowcharts, NDT inspection paths, and visual SOP cards.",
        "watch_out_for": "Verify all arrow directions and decision boxes match your official signed procedure.",
        "hal_example_workflow": "Turning a 6-step material receiving inspection note into a printable notice-board diagram.",
        "sample_prompt": "Turn these 5 incoming material check steps into a left-to-right visual decision flowchart.",
    },
    {
        "name": "DeepL Write",
        "category": "Clear Report & Letter Writing",
        "website": "https://deepl.com/write",
        "description": "Polishes rough inspection notes, vendor emails, and technical records into clear, polite, error-free English so every report is easy for anyone to read.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free web version for daily writing; Pro plans available for teams.",
        "everyday_analogy": "Think of DeepL Write like a **polite senior editor at your elbow** who fixes grammar slips and **turns rough notes into crisp official letters**.",
        "what_it_does": "Paste hastily typed observations, vendor follow-up emails, or draft audit notes and choose **Simple, Business, or Academic tone** to make every sentence clear without changing your meaning.",
        "good_for": "Polishing supplier emails, inspection observations, and training notices.",
        "watch_out_for": "Double-check that editing did not alter exact part numbers, tolerances, or unit symbols.",
        "hal_example_workflow": "Turning rough bulleted vendor delay notes into a clear, formal supplier follow-up email.",
        "sample_prompt": "Rewrite these rough inspection observations into clear, short, neutral sentences for a QA summary.",
    },
    {
        "name": "Perplexity AI",
        "category": "Verified Standards & Datasheet Search",
        "website": "https://perplexity.ai",
        "description": "Smart search assistant that answers questions about industrial safety standards, surface coatings, NDT procedures, and material properties with clickable source links.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free daily searches; Pro plan available for deeper document lookups.",
        "everyday_analogy": "Think of Perplexity AI like **Google Search minus the 10 pages of ads**—it reads top manuals and gives you **one clear answer with numbered source links**.",
        "what_it_does": "Ask plain questions about public industrial standards, paint curing times, or chemical safety datasheets and receive a **concise referenced brief** with links to verify every claim.",
        "good_for": "Looking up public ISO/ASTM specs, MSDS safety guidance, and material equivalents.",
        "watch_out_for": "Always click the numbered citation link to confirm the official latest standard edition.",
        "hal_example_workflow": "Finding standard drying precautions and PPE rules from public two-part epoxy coating datasheets.",
        "sample_prompt": "Summarize standard storage temperature and ventilation rules for industrial primer coatings with sources.",
    },
    {
        "name": "Goblin Tools",
        "category": "Simple Step-by-Step Checklist Maker",
        "website": "https://goblin.tools",
        "description": "Ultra-simple, zero-login web helper that breaks large overwhelming tasks—like preparing an audit packet or organizing a stores count—into clear, bite-sized checklist steps.",
        "pricing_tier": "Free",
        "pricing_details": "Free on the web with no account or setup needed.",
        "everyday_analogy": "Think of Goblin Tools like a **calm pocket checklist buddy** that takes a messy, stressful chore and **splits it into tiny 10-minute action ticks**.",
        "what_it_does": "Type one big goal (like *Prepare annual tool-crib calibration audit*) or paste a blunt email, and its **Magic To-Do** and **Formalizer** tools generate numbered micro-steps or polite wording instantly.",
        "good_for": "Breaking big audit prep, stock-takes, and bay cleanups into trackable steps.",
        "watch_out_for": "Too lightweight for analyzing multi-page PDFs or large Excel spreadsheets.",
        "hal_example_workflow": "Breaking down an upcoming annual stores inventory audit into 12 daily sub-tasks.",
        "sample_prompt": "Break down 'Organize workshop tool crib for monthly QA verification' into practical steps.",
    },
    {
        "name": "Notion AI",
        "category": "Workshop Knowledge & Log Organizer",
        "website": "https://notion.so",
        "description": "Helps organize shift handover notes, tool crib checklists, and maintenance follow-ups into tidy, searchable tables and action lists.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free workspace tier with AI trial; paid add-on for unlimited AI use.",
        "everyday_analogy": "Think of Notion AI like a **smart digital filing cabinet** where messy shift notes automatically **sort themselves into neat status tables**.",
        "what_it_does": "Paste scattered team updates, calibration follow-ups, or action notes and automatically **tag owners, due dates, and priority status** inside one searchable department board.",
        "good_for": "Shared department action trackers, training logs, and recurring shift notes.",
        "watch_out_for": "Cloud workspace only—keep classified defense task numbers off external boards.",
        "hal_example_workflow": "Converting a week of scattered shift messages into a clean 'Open / Waiting Parts / Done' table.",
        "sample_prompt": "Turn these unstructured shift notes into a table with columns: Task, Section, Priority, Status.",
    },
    {
        "name": "Microsoft Copilot",
        "category": "Everyday Office & Document Helper",
        "website": "https://copilot.microsoft.com",
        "description": "Friendly everyday assistant for drafting official memos, summarizing long documents, and organizing supply lists directly in your web browser.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free web version available; Microsoft 365 Enterprise plan for Office apps.",
        "everyday_analogy": "Think of Copilot like an **office assistant built straight into Edge and Windows** who helps draft letters, format tables, and clarify rules in seconds.",
        "what_it_does": "Helps draft official workplace notices, explain confusing Excel formulas in plain English, and summarize public industry articles side-by-side inside your Edge browser.",
        "good_for": "Daily office memos, quick Excel formula explanations, and Edge page summaries.",
        "watch_out_for": "Use enterprise-signed login only when permitted; keep sensitive files offline.",
        "hal_example_workflow": "Asking Copilot to write a clean Excel formula that flags calibration dates older than 180 days.",
        "sample_prompt": "Give me a simple Excel formula to highlight dates in Column D that are past due today.",
    },
    {
        "name": "Tactiq",
        "category": "Online Supplier & Planning Call Notes",
        "website": "https://tactiq.io",
        "description": "Automatically writes down key decisions, part numbers mentioned, and follow-up dates during online supplier and production planning meetings.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free tier includes 10 meeting transcripts per month; Pro plan available.",
        "everyday_analogy": "Think of Tactiq like **instant closed-captions with a highlighter** for Zoom, Teams, and Meet—capturing **every promised delivery date** automatically.",
        "what_it_does": "Runs quietly as a Chrome extension during online supplier or planning video calls, saves a timestamped transcript, and produces a **1-click summary of decisions and follow-ups**.",
        "good_for": "Online supplier review meetings, planning syncs, and vendor training webinars.",
        "watch_out_for": "Only runs on online video calls inside Chrome; tell attendees before recording notes.",
        "hal_example_workflow": "Creating a clean follow-up email with exact promised dispatch dates right after a supplier call.",
        "sample_prompt": "List every vendor commitment, part reference, and agreed delivery week from this call transcript.",
    },
]


class ToolResearcher:
    """Discovers new AI tools relevant to HAL MRO departments and gathers research data."""

    def __init__(self):
        self.searcher = WebSearcher(
            engine=settings.search_engine,
            serpapi_key=settings.search_api_key,
        )
        self.gemini = GeminiClient()

    async def discover_tools(
        self,
        count: int = 3,
        exclude_names: list[str] | None = None,
        custom_prompt: str | None = None,
    ) -> list[dict]:
        """
        Return `count` unique AI tool dicts tailored for HAL MRO departments.
        Prioritizes dynamic AI discovery via Gemini; falls back to curated MRO catalog.
        """
        exclude_lower = {n.lower() for n in (exclude_names or [])}
        discovered: list[dict] = []

        # 1. Dynamic AI discovery via Gemini
        try:
            custom_instruction = ""
            if custom_prompt and custom_prompt.strip():
                custom_instruction = (
                    f"\nUSER CUSTOM INSTRUCTION / FOCUS:\n"
                    f"The editor wants tools specifically focused on: \"{custom_prompt.strip()}\".\n"
                    f"If the user specified exact tool names in their instruction, prioritize researching those exact tools!\n"
                    f"Otherwise, select tools that best match this specified theme or MRO department need.\n"
                )

            dept_list = "\n".join(f"  {i+1}. {d}" for i, d in enumerate(HAL_MRO_DEPARTMENTS))
            prompt = (
                f"You are researching practical, easy-to-use AI tools for a weekly employee newsletter "
                f"at Hindustan Aeronautics Limited (HAL), specifically for Aircraft Maintenance, Repair and Overhaul (MRO) teams.\n"
                f"Recommend {count + 2} currently active, easy-to-learn AI tools that NON-TECHNICAL employees "
                f"can immediately use in these 14 HAL MRO departments:\n{dept_list}\n\n"
                f"IMPORTANT SELECTION RULES:\n"
                f"- Prioritize diverse tools across DIFFERENT tasks (e.g., manual PDF reading, Excel tracking, meeting audio notes, visual flowcharts, slide creation) so each tool is completely different.\n"
                f"- AVOID developer-only coding IDEs or command-line tools unless explicitly requested.\n"
                f"- Describe everything in simple, jargon-free everyday English.\n"
                f"- NEVER mention military aircraft names or classified projects.\n"
                f"{custom_instruction}\n"
                f"Do NOT include these previously published tools: {', '.join(exclude_names or ['none'])}\n\n"
                f"Return ONLY a valid JSON array with objects containing:\n"
                f"- name: official tool name\n"
                f"- website: official website URL (e.g. https://...)\n"
                f"- category: simple plain-English category (e.g. Document Reader & Manual Helper, Smart Spreadsheets & Parts Tracking)\n"
                f"- description: 2 sentence plain-English description of how it helps MRO staff save time\n"
                f"- pricing_tier: Free | Freemium | Paid | Enterprise\n"
                f"- pricing_details: 1 concise sentence pricing info\n"
            )
            raw = await self.gemini.generate(prompt)
            cleaned = re.sub(r"```(?:json)?\s*", "", raw).strip().rstrip("`").strip()
            match = re.search(r"\[.*\]", cleaned, re.DOTALL)
            if match:
                items = json.loads(match.group())
                for item in items:
                    if len(discovered) >= count:
                        break
                    if item.get("name") and item["name"].lower() not in exclude_lower:
                        discovered.append(item)
                        exclude_lower.add(item["name"].lower())
                logger.info("Discovered %d MRO-relevant tools via Gemini dynamic research.", len(discovered))
        except Exception as exc:
            logger.warning("Gemini dynamic tool discovery failed: %s — falling back to MRO catalog", exc)

        # 2. Fill remaining slots from curated MRO catalog if needed
        if len(discovered) < count:
            if custom_prompt:
                keywords = [w.lower() for w in re.findall(r"\w+", custom_prompt) if len(w) > 3]
                for tool in CURATED_AI_TOOLS:
                    if len(discovered) >= count:
                        break
                    if tool["name"].lower() not in exclude_lower:
                        text = (tool["name"] + " " + tool["category"] + " " + tool["description"]).lower()
                        if any(kw in text for kw in keywords):
                            discovered.append(tool.copy())
                            exclude_lower.add(tool["name"].lower())

            for tool in CURATED_AI_TOOLS:
                if len(discovered) >= count:
                    break
                if tool["name"].lower() not in exclude_lower:
                    discovered.append(tool.copy())
                    exclude_lower.add(tool["name"].lower())

        return discovered[:count]

    async def research_tool(self, tool_name: str, website: str) -> dict:
        """Gather research data for a specific tool, preserving curated metadata if available."""
        snippets: list[str] = []
        try:
            results = await self.searcher.search(f"{tool_name} features review", num_results=3)
            for r in results:
                s = r.get("snippet", "").strip()
                if s:
                    snippets.append(s)
        except Exception:
            pass

        catalog_match = next((t for t in CURATED_AI_TOOLS if t["name"].lower() == tool_name.lower()), None)
        base_desc = catalog_match["description"] if catalog_match else f"{tool_name} is an accessible workplace AI tool available at {website}."
        research_data = "\n\n".join(snippets) if snippets else base_desc

        out = {
            "name": tool_name,
            "website": website,
            "research_data": research_data,
        }
        if catalog_match:
            for k in ("everyday_analogy", "what_it_does", "good_for", "watch_out_for", "hal_example_workflow", "sample_prompt", "pricing_tier", "pricing_details"):
                if catalog_match.get(k):
                    out[k] = catalog_match[k]
        return out
