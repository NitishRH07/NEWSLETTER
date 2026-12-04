"""Orchestrates Gemini content generation, tool-specific fallbacks, and rotating AI Corner."""

import json
import logging
import re

from backend.content_generation.gemini_client import GeminiClient
from backend.content_generation.prompt_templates import TOOL_CONTENT_PROMPT

logger = logging.getLogger(__name__)

# 8 Rotating Weekly General AI Corner Topics (used on Page 2 — rotates per tool & issue)
GENERAL_AI_CORNER_TOPICS = [
    {
        "badge": "AI BASICS · #01",
        "title": "AI Myths vs. Reality at HAL",
        "body": "AI does **not read HAL's internal computers** or secret drives. Just like a pocket calculator, it only sees the **non-sensitive words or file you type into it**—and you always decide what to keep.",
        "takeaway": "Golden Habit: Think of AI as an offline assistant inside your browser window—if you don't paste it in, AI cannot see it.",
    },
    {
        "badge": "ASKING BETTER · #02",
        "title": "The 3-Part Formula for Asking AI Clearly",
        "body": "Get great results on the first try by typing **3 simple things**: (1) **Your role** ('I am a stores supervisor'), (2) **Your material** ('Here are 10 notes'), and (3) **Desired output** ('Make a 3-column table').",
        "takeaway": "Try It Now: End every request with how you want it shaped—e.g., 'Give me 5 short bullet points' or 'Make a checklist table'.",
    },
    {
        "badge": "ACCURACY HABIT · #03",
        "title": "Why AI Sometimes Guesses Wrong",
        "body": "AI predicts likely words rather than checking physical facts, so it can **sound confident while getting a number wrong**. Treat it like an **eager new trainee** whose draft you always inspect against official manuals.",
        "takeaway": "Verification Rule: Trust AI for structure and wording speed, but always verify part numbers, tolerances, and dates yourself.",
    },
    {
        "badge": "DATA SAFETY · #04",
        "title": "The Traffic-Light Rule for Workplace Data",
        "body": "**Green (Safe):** Public booklets, blank templates, generic emails. **Yellow (Ask Lead):** General schedules after removing part IDs. **Red (Never):** Aircraft specs, defense programs, CAD drawings, salaries, or passwords.",
        "takeaway": "Quick Pause Before Paste: Ask yourself—'Would it be safe if this text were printed on a public brochure?' If no, stop immediately.",
    },
    {
        "badge": "PLAIN DECODER · #05",
        "title": "What 'Tokens' & 'Prompts' Actually Mean",
        "body": "A **Prompt** is simply the everyday question or file you type in. A **Token** is a small piece of a word (~4 letters) used to count how busy global AI engines are on the **OpenRouter chart** on the last page.",
        "takeaway": "Why It Matters: Longer manuals use more tokens, which is why free plans limit how many pages you can upload per day.",
    },
    {
        "badge": "SEARCH VS AI · #06",
        "title": "Regular Web Search vs. an AI Helper",
        "body": "**Google Search** hands you 10 blue links and leaves the reading to you. An **AI Helper** reads the material you give it and **turns it straight into a tidy checklist, email, or comparison table**.",
        "takeaway": "When to Use Which: Use Google to find an official website; use an AI helper to organize notes, draft letters, or summarize booklets.",
    },
    {
        "badge": "COST GUIDE · #07",
        "title": "What You Can Do Free Without Paying a Rupee",
        "body": "Almost every workplace AI helper offers a **generous Free Tier** for daily tasks (usually 5–10 summaries or 1–2 manuals a day). Test free plans on unclassified tasks before ever requesting paid seats.",
        "takeaway": "Smart Tip: Split big public booklets into smaller chapters or rotate across 2 free tools if you hit a daily upload limit.",
    },
    {
        "badge": "PAPER TO DIGITAL · #08",
        "title": "Turning Whiteboard Notes into Tidy Tables",
        "body": "Instead of retyping handwritten meeting points at the end of a shift, paste rough bullet notes into an AI tool and ask: **'Turn this into an Action, Owner, and Deadline table'** in 15 seconds.",
        "takeaway": "Daily Time-Saver: Even messy phone-dictated voice notes can be pasted straight in and turned into clean handover minutes.",
    },
]


class ContentGenerator:
    """Uses GeminiClient to generate and validate non-repeating MRO newsletter content."""

    def __init__(self):
        self.gemini = GeminiClient()

    async def generate_tool_content(
        self,
        tool_data: dict,
        custom_focus: str | None = None,
        issue_number: int = 1,
        tool_index: int = 1,
        prior_tools_summary: list[str] | None = None,
    ) -> dict:
        """
        Generate structured, non-repeating content for a single AI tool.
        """
        custom_focus_section = ""
        if custom_focus:
            custom_focus_section = (
                f"\n## Editorial Direction / Custom Focus\n"
                f"Tailor all examples and MRO scenarios towards: {custom_focus}\n"
            )

        anti_repetition_section = ""
        if prior_tools_summary:
            joined = "\n".join(f"- {item}" for item in prior_tools_summary)
            anti_repetition_section = (
                f"\n## CROSS-TOOL ANTI-REPETITION DIRECTIVE (CRITICAL)\n"
                f"Earlier tools in THIS SAME issue already used these analogies, MRO departments, and case study scenarios:\n"
                f"{joined}\n"
                f"You MUST pick a COMPLETELY DIFFERENT analogy, DIFFERENT primary MRO departments, and a COMPLETELY NEW real MRO case study & tryout prompt for {tool_data.get('name', 'this tool')}.\n"
            )

        prompt = TOOL_CONTENT_PROMPT.format(
            tool_name=tool_data.get("name", "Unknown Tool"),
            category=tool_data.get("category", "AI Tool"),
            website=tool_data.get("website", ""),
            research_data=tool_data.get("research_data", "No research data available."),
            custom_focus_section=custom_focus_section,
            anti_repetition_section=anti_repetition_section,
        )

        raw = await self.gemini.generate(prompt)
        try:
            content = self._parse_json(raw)
        except ValueError:
            logger.warning("Retrying Gemini generation after JSON parse issue for %s", tool_data.get("name"))
            raw = await self.gemini.generate(prompt)
            content = self._parse_json(raw)
        content = self._validate_and_patch(
            content,
            tool_data,
            issue_number=issue_number,
            tool_index=tool_index,
        )
        return content

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _parse_json(self, raw: str) -> dict:
        """Extract JSON from Gemini response cleanly (tolerates fences and control chars)."""
        cleaned = re.sub(r"^```(?:json)?\s*", "", raw.strip(), flags=re.MULTILINE)
        cleaned = re.sub(r"```\s*$", "", cleaned.strip(), flags=re.MULTILINE).strip()
        # Strip ASCII control chars (except tab/newline/CR handled by strict=False)
        cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", cleaned)
        try:
            return json.loads(cleaned, strict=False)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", cleaned, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(), strict=False)
                except json.JSONDecodeError:
                    pass
            logger.error("Could not parse JSON from Gemini response:\n%s", raw[:500])
            raise ValueError("Gemini did not return valid JSON.")

    def _validate_and_patch(
        self,
        content: dict,
        tool_data: dict,
        issue_number: int = 1,
        tool_index: int = 1,
    ) -> dict:
        """Ensure all fields are populated with tool-specific defaults (avoiding duplicate generic text)."""
        tool_name = content.get("name") or tool_data.get("name", "AI Tool")
        category = content.get("category") or tool_data.get("category", "Workplace Productivity")
        cat_lower = category.lower()

        # Rotate MRO departments per tool index so even offline fallbacks vary cleanly across Tools 1, 2, 3
        dept_rotations = [
            [
                {"icon": "📋", "title": "Technical Records & Documentation", "desc": f"Use {tool_name} to organize service circulars and daily documentation tasks cleanly."},
                {"icon": "📦", "title": "Stores & Supply Chain Management", "desc": f"Speed up vendor follow-ups and routine parts lists using {tool_name}."},
                {"icon": "✅", "title": "Quality Assurance (QA)", "desc": f"Prepare cleaner inspection review summaries and audit checklists with {tool_name}."},
            ],
            [
                {"icon": "🔧", "title": "Airframe & Engine Maintenance", "desc": f"Simplify shop-floor shift notes and non-sensitive maintenance logs with {tool_name}."},
                {"icon": "🔍", "title": "NDT (Non-Destructive Testing)", "desc": f"Turn public equipment procedures into concise quick-reference notes using {tool_name}."},
                {"icon": "📊", "title": "Planning & Production Control", "desc": f"Track bay schedules and action items faster with {tool_name}."},
            ],
            [
                {"icon": "✈", "title": "Aircraft Induction & Inspection", "desc": f"Organize morning handover notes and induction checklists cleanly via {tool_name}."},
                {"icon": "🎨", "title": "Painting & Surface Finishing", "desc": f"Reference public coating datasheets and prep steps quickly with {tool_name}."},
                {"icon": "⚙", "title": "Mechanical & Landing Gear Shops", "desc": f"Keep workshop tool-crib logs and repair reminders structured with {tool_name}."},
            ],
        ]
        rot_idx = (tool_index - 1) % len(dept_rotations)

        # Pull rich curated fallbacks from tool_data if available
        defaults = {
            "name": tool_name,
            "category": category,
            "everyday_analogy": tool_data.get("everyday_analogy") or f"Think of {tool_name} like a **fast digital assistant** built specifically for **{cat_lower}**, without requiring coding skills.",
            "overview": tool_data.get("description") or f"{tool_name} helps HAL MRO staff handle **{cat_lower}** faster in everyday English.",
            "what_it_does": tool_data.get("what_it_does") or f"{tool_name} takes routine {cat_lower} tasks—organizing rough inputs into **clear checklists, notes, or summaries**—so employees spend **less time on repetitive typing**.",
            "how_it_works": f"Open {tool_name} in Chrome or Edge, provide your non-sensitive material, request what you need in plain words, and verify the output.",
            "practical_applications": f"Ideal for accelerating {cat_lower} across MRO workshops, stores counters, and QA review desks.",
            "hal_use_case": f"Teams in {dept_rotations[rot_idx][0]['title']} and {dept_rotations[rot_idx][1]['title']} can use {tool_name} to **cut routine {cat_lower} paperwork** and **keep daily handovers clear**.",
            "hal_example_workflow": tool_data.get("hal_example_workflow") or f"Using {tool_name} to streamline a daily {cat_lower} task in under 5 minutes.",
            "website": tool_data.get("website", ""),
            "pricing_tier": tool_data.get("pricing_tier", "Freemium"),
            "pricing_details": tool_data.get("pricing_details", "Free basic tier available; check official site for team plans."),
            "security_note": "⚠ Follow HAL IT Security rules. Never enter classified, defense, or private data into external AI tools.",
        }

        for field, fallback_val in defaults.items():
            if not content.get(field):
                content[field] = fallback_val

        if not content.get("website_display"):
            w = content.get("website") or tool_data.get("website", "")
            content["website_display"] = w.replace("https://", "").replace("http://", "").rstrip("/")

        # Concise Gemini Image Prompts (kept <= 145 chars so nothing clips visually)
        if not content.get("image_prompt_p1"):
            p1 = f"Flat illustration of an MRO staff member using {tool_name} ({cat_lower}) on a screen in a bright office, navy and sky-blue, no text."
            content["image_prompt_p1"] = p1[:145]
        else:
            content["image_prompt_p1"] = str(content["image_prompt_p1"])[:155]

        if not content.get("image_prompt_p2"):
            p2 = f"Split flat visual: messy paperwork on left vs clean organized screen with {tool_name} on right, green and navy colors, no text."
            content["image_prompt_p2"] = p2[:145]
        else:
            content["image_prompt_p2"] = str(content["image_prompt_p2"])[:155]

        # Before & After
        bna = content.get("before_and_after")
        if not isinstance(bna, dict):
            bna = {}
        bna.setdefault("pain_before", f"Spending **hours manually handling {cat_lower}** across scattered emails, printouts, and sheets.")
        bna.setdefault("relief_after", f"With {tool_name}, complete the same {cat_lower} draft cleanly **in under 2 minutes**.")
        content["before_and_after"] = bna

        # Key features (5 items)
        kf = content.get("key_features")
        if not isinstance(kf, list) or len(kf) < 5:
            existing = [str(f) for f in (kf or [])]
            fallback_features = [
                f"{tool_name} Automation: Automates repetitive {cat_lower} work in plain English.",
                "Browser Ready: Opens directly in Chrome or Edge with minimal setup.",
                "Clear Formatting: Outputs structured points, lists, or clean sections immediately.",
                "Quick Iteration: Refine any answer simply by asking a follow-up question.",
                "Full Employee Control: You inspect, edit, and approve every word before sharing.",
            ]
            while len(existing) < 5:
                existing.append(fallback_features[len(existing)])
            content["key_features"] = existing[:5]
        else:
            content["key_features"] = [str(f) for f in kf[:5]]

        # How it works steps (3 steps)
        steps = content.get("how_it_works_steps")
        if not isinstance(steps, list) or len(steps) < 3:
            content["how_it_works_steps"] = [
                {"step": "01", "title": f"Open {tool_name}", "desc": f"Visit {content['website_display'] or tool_name} and add your non-sensitive input."},
                {"step": "02", "title": "State Your Goal", "desc": f"Ask {tool_name} in plain words what layout or summary you need."},
                {"step": "03", "title": "Verify & Export", "desc": "Check dates, part IDs, and numbers against originals before sharing."},
            ]
        else:
            patched_steps = []
            for i, s in enumerate(steps[:3]):
                num = f"0{i+1}"
                title = s.get("title") if isinstance(s, dict) and s.get("title") else f"Step {num}"
                desc = s.get("desc") if isinstance(s, dict) and s.get("desc") else "Complete workflow step."
                patched_steps.append({"step": num, "title": title, "desc": desc})
            content["how_it_works_steps"] = patched_steps

        # Where it helps (3 distinct MRO cards)
        wih = content.get("where_it_helps")
        if not isinstance(wih, list) or len(wih) < 3:
            content["where_it_helps"] = dept_rotations[rot_idx]
        else:
            patched_wih = []
            default_icons = ["📋", "📦", "🔧"]
            for i, item in enumerate(wih[:3]):
                if isinstance(item, dict):
                    patched_wih.append({
                        "icon": item.get("icon") or default_icons[i],
                        "title": item.get("title") or dept_rotations[rot_idx][i]["title"],
                        "desc": item.get("desc") or dept_rotations[rot_idx][i]["desc"],
                    })
                else:
                    patched_wih.append({"icon": default_icons[i], "title": f"MRO Section {i+1}", "desc": str(item)})
            content["where_it_helps"] = patched_wih

        # Quick Fit & Watch-Outs (Column 3 on Page 1 — replaces duplicate Step 1-2-3 snapshot!)
        qf = content.get("quick_fit")
        if not isinstance(qf, dict):
            qf = {}
        qf.setdefault("good_for", tool_data.get("good_for") or f"Quick {cat_lower} tasks with everyday text or public files.")
        qf.setdefault("not_for", "Restricted defense schematics, confidential salaries, or signed flight approvals.")
        qf.setdefault("watch_out_for", tool_data.get("watch_out_for") or "Always double-check part numbers and figures against your original file.")
        qf.setdefault("prep_needed", f"{content['pricing_tier']} plan · Standard web browser · Zero coding")
        content["quick_fit"] = qf

        # Impact Metrics
        im = content.get("impact_metrics")
        if not isinstance(im, dict):
            im = {}
        im.setdefault("time_saved", f"~2 to 4 hrs/week saved on {cat_lower}")
        im.setdefault("key_metric", "Up to 65% faster first drafts")
        im.setdefault("target_departments", ", ".join(d["title"].split("&")[0].strip() for d in content["where_it_helps"]))
        im.setdefault("learning_curve", "5 mins (Plain English only)")
        content["impact_metrics"] = im

        # Adaptive Workflow (60-second tryout)
        aw = content.get("adaptive_workflow")
        sample_p = tool_data.get("sample_prompt") or f"Help me organize this {cat_lower} task into a clear 5-point checklist."
        if not isinstance(aw, dict):
            aw = {
                "label": f"60-SECOND TRYOUT FOR {tool_name.upper()}",
                "standard_title": "FIRST TRYOUT PROMPT",
                "standard_body": sample_p,
                "advanced_title": "MRO TABLE SHORTCUT",
                "advanced_body": f"Arrange these {cat_lower} details into a neat table with Item, Action, and Status columns.",
            }
        else:
            aw.setdefault("label", f"60-SECOND TRYOUT FOR {tool_name.upper()}")
            aw.setdefault("standard_title", "FIRST TRYOUT PROMPT")
            aw.setdefault("standard_body", sample_p)
            aw.setdefault("advanced_title", "MRO TABLE SHORTCUT")
            aw.setdefault("advanced_body", f"Arrange these {cat_lower} details into a neat table with Item, Action, and Status columns.")
        content["adaptive_workflow"] = aw

        # Rotating Weekly General AI Corner (unique per issue + tool_index so tools never share the same tip!)
        if not isinstance(content.get("general_ai_corner"), dict) or not content["general_ai_corner"].get("title"):
            topic_idx = ((max(1, issue_number) - 1) + (max(1, tool_index) - 1)) % len(GENERAL_AI_CORNER_TOPICS)
            content["general_ai_corner"] = GENERAL_AI_CORNER_TOPICS[topic_idx].copy()

        # Page 2 Dossier
        p2 = content.get("page_2_dossier")
        if not isinstance(p2, dict):
            p2 = {}

        ia = p2.get("integration_architecture") if isinstance(p2.get("integration_architecture"), dict) else {}
        ia.setdefault("environment", f"Chrome / Edge web browser via {content['website_display'] or tool_name}")
        ia.setdefault("computation_model", "Runs in browser without needing special workshop hardware.")
        ia.setdefault("file_formats", "Standard public text, PDF, Word, Excel, or audio depending on tool mode")
        ia.setdefault("setup_instructions", f"Open {content['website_display'] or tool_name}, sign in with an approved account, and start with an unclassified sample.")
        p2["integration_architecture"] = ia

        # Case Study (honor curated tool-specific case study if available)
        cs = p2.get("case_study") if isinstance(p2.get("case_study"), dict) else {}
        tool_cs = tool_data.get("case_study") if isinstance(tool_data.get("case_study"), dict) else {}
        cs.setdefault("title", tool_cs.get("title") or f"How an MRO Team Used {tool_name} in {dept_rotations[rot_idx][0]['title']}")
        cs.setdefault("context", tool_cs.get("context") or f"Staff spent **hours manually organizing {cat_lower}** before weekly review meetings.")
        cs.setdefault("input_sample", tool_cs.get("input_sample") or f"Unclassified daily notes and standard reference guidelines fed into {tool_name}.")
        cs.setdefault("ai_transformation", tool_cs.get("ai_transformation") or f"{tool_name} **structured the messy details in under 3 minutes** under supervisor oversight.")
        cs.setdefault("final_deliverable", tool_cs.get("final_deliverable") or f"A **clean, verified brief** ready for section review.")
        p2["case_study"] = cs

        qp = p2.get("quick_prompts_3")
        if not isinstance(qp, list) or len(qp) < 3:
            p2["quick_prompts_3"] = [
                {"dept": dept_rotations[rot_idx][0]["title"], "prompt": sample_p},
                {"dept": dept_rotations[rot_idx][1]["title"], "prompt": f"Sort these {cat_lower} items by urgency and highlight missing details."},
                {"dept": dept_rotations[rot_idx][2]["title"], "prompt": f"Turn these workshop notes into 4 clear action points with blank owner fields."},
            ]

        gm = p2.get("governance_matrix") if isinstance(p2.get("governance_matrix"), dict) else {}
        gm.setdefault("permitted_data", [
            f"Public manuals or sample inputs suited to {tool_name}",
            "Unclassified training guides and blank checklist templates",
            "Routine shift reminders with no sensitive identifiers",
        ])
        gm.setdefault("prohibited_data", [
            "Classified defense project parameters or aircraft telemetry",
            "Proprietary CAD drawings, private salaries, or login passwords",
            "Signed regulatory airworthiness certificates or ITAR files",
        ])
        p2["governance_matrix"] = gm

        faq = p2.get("enterprise_faq")
        if not isinstance(faq, list) or len(faq) < 3:
            p2["enterprise_faq"] = [
                {
                    "q": f"What is {tool_name}'s free-plan limit for daily use?",
                    "a": f"{content['pricing_details']} You can try core {cat_lower} tasks free before requesting any team plan.",
                },
                {
                    "q": f"Can {tool_name} make mistakes on workshop part codes?",
                    "a": "Yes—like any AI helper, always compare numbers and part references against your original manual.",
                },
                {
                    "q": f"How do I share results created in {tool_name} with my team?",
                    "a": f"Copy or export your finished {cat_lower} output into Word, Excel, or PowerPoint only after reviewing every detail.",
                },
            ]
        content["page_2_dossier"] = p2

        return content
