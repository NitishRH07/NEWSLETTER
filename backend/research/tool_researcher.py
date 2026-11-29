"""Tool discovery and deep research using Gemini AI & Web Search — HAL MRO Edition."""

import json
import logging
import re

from backend.research.web_search import WebSearcher
from backend.config.settings import settings
from backend.content_generation.gemini_client import GeminiClient

logger = logging.getLogger(__name__)

# The 14 HAL MRO Functional Departments / Sections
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

# Curated catalog of accessible, non-technical AI tools relevant to HAL MRO departments
CURATED_AI_TOOLS = [
    {
        "name": "ChatPDF",
        "category": "Document Reader & Manual Helper",
        "website": "https://chatpdf.com",
        "description": "Upload long equipment manuals, inspection booklets, or vendor service bulletins and ask questions in everyday English to find answers and create checklists in seconds.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free tier handles up to 2 PDFs per day (120 pages each); Plus plan at $5/month.",
    },
    {
        "name": "NotebookLM",
        "category": "Multi-Manual Study & Briefing Helper",
        "website": "https://notebooklm.google.com",
        "description": "Free Google tool that reads multiple standard operating procedures, maintenance logs, or supplier PDFs together and builds clear summaries and inspection guides with exact page references.",
        "pricing_tier": "Free",
        "pricing_details": "Completely free with a standard Google account.",
    },
    {
        "name": "Julius AI",
        "category": "Smart Spreadsheets & Parts Tracking",
        "website": "https://julius.ai",
        "description": "Upload Excel sheets of spare parts, tool calibration dates, or vendor deliveries and ask in plain words to spot delays, compare quotes, or draw clear charts—no Excel formulas needed.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free basic tier; Pro plan available for larger spreadsheet uploads.",
    },
    {
        "name": "Otter.ai",
        "category": "Shift Handover & Meeting Notes",
        "website": "https://otter.ai",
        "description": "Turns daily shift briefings, quality review meetings, and supplier calls into clean written notes and action checklists automatically so nothing gets missed.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free plan includes 300 monthly transcription minutes; Pro plan available.",
    },
    {
        "name": "Gamma.app",
        "category": "Quick Audit & Briefing Slides",
        "website": "https://gamma.app",
        "description": "Turns rough bullet points or inspection findings into neat, ready-to-present quality review slides and safety briefings in under 2 minutes without formatting hassle.",
        "pricing_tier": "Freemium",
        "pricing_details": "400 free AI credits on signup; Plus plan available for unlimited decks.",
    },
    {
        "name": "Napkin AI",
        "category": "Visual Flowchart & SOP Diagram Maker",
        "website": "https://napkin.ai",
        "description": "Paste plain-text workshop instructions or inspection steps and automatically turn them into clear visual flowcharts and diagrams for shop-floor notice boards and manuals.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free starter plan available for creating and exporting diagrams.",
    },
    {
        "name": "DeepL Write",
        "category": "Clear Report & Letter Writing",
        "website": "https://deepl.com/write",
        "description": "Polishes rough inspection notes, vendor emails, and technical records into clear, polite, error-free English so every report is easy for anyone to read.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free web version for daily writing; Pro plans available for teams.",
    },
    {
        "name": "Perplexity AI",
        "category": "Verified Standards & Datasheet Search",
        "website": "https://perplexity.ai",
        "description": "Smart search assistant that answers questions about industrial safety standards, surface coatings, NDT procedures, and material properties with clickable source links.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free daily searches; Pro plan available for deeper document lookups.",
    },
    {
        "name": "Goblin Tools",
        "category": "Simple Step-by-Step Checklist Maker",
        "website": "https://goblin.tools",
        "description": "Ultra-simple, zero-login web helper that breaks large overwhelming tasks—like preparing an audit packet or organizing a stores count—into clear, bite-sized checklist steps.",
        "pricing_tier": "Free",
        "pricing_details": "Free on the web with no account or setup needed.",
    },
    {
        "name": "Notion AI",
        "category": "Workshop Knowledge & Log Organizer",
        "website": "https://notion.so",
        "description": "Helps organize shift handover notes, tool crib checklists, and maintenance follow-ups into tidy, searchable tables and action lists.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free workspace tier with AI trial; paid add-on for unlimited AI use.",
    },
    {
        "name": "Microsoft Copilot",
        "category": "Everyday Office & Document Helper",
        "website": "https://copilot.microsoft.com",
        "description": "Friendly everyday assistant for drafting official memos, summarizing long documents, and organizing supply lists directly in your web browser.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free web version available; Microsoft 365 Enterprise plan for Office apps.",
    },
    {
        "name": "Tactiq",
        "category": "Online Supplier & Planning Call Notes",
        "website": "https://tactiq.io",
        "description": "Automatically writes down key decisions, part numbers mentioned, and follow-up dates during online supplier and production planning meetings.",
        "pricing_tier": "Freemium",
        "pricing_details": "Free tier includes 10 meeting transcripts per month; Pro plan available.",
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
        Return `count` unique AI tool dicts: {name, website, category, description}.
        Prioritizes dynamic AI discovery via Gemini tailored for HAL MRO departments;
        falls back to curated MRO-relevant catalog.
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
                f"- Prioritize tools for reading manuals/PDFs, building inspection checklists, tracking spare parts/stores spreadsheets, "
                f"writing QA/NDT reports, summarizing shift handovers, making SOP flowcharts, or planning schedules.\n"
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
        """Gather research data for a specific tool."""
        snippets: list[str] = []
        try:
            results = await self.searcher.search(f"{tool_name} features review", num_results=3)
            for r in results:
                s = r.get("snippet", "").strip()
                if s:
                    snippets.append(s)
        except Exception:
            pass

        research_data = "\n\n".join(snippets) if snippets else f"{tool_name} is an accessible workplace AI tool available at {website}."

        return {
            "name": tool_name,
            "website": website,
            "research_data": research_data,
        }
