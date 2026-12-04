"""Prompt templates for content generation — MRO-focused non-technical edition."""


class PromptTemplate(str):
    """String template that provides default empty strings for optional sections."""
    def format(self, *args, **kwargs):
        kwargs.setdefault("custom_focus_section", "")
        kwargs.setdefault("anti_repetition_section", "")
        return super().format(*args, **kwargs)


TOOL_CONTENT_PROMPT = PromptTemplate("""
You are an internal workplace educator and communications writer for Hindustan Aeronautics Limited (HAL).
You are writing for the HAL AI Tools Weekly Newsletter — read by employees across ALL MRO departments.

## TARGET AUDIENCE (CRITICAL — PRIORITY 1)
Your readers are NON-TECHNICAL employees across HAL's MRO (Maintenance, Repair & Overhaul) divisions:
- Office administrative staff, secretaries, HR coordinators, and accounts officers
- Shop-floor supervisors, storekeepers, inventory managers, and tool crib operators
- Aircraft maintenance technicians, engine fitters, avionics repair staff, and NDT inspectors
- Quality assurance inspectors, structural repair workers, and painting/finishing supervisors
- Supply chain managers, planning coordinators, and ground/flight testing support staff

## 14 HAL MRO DEPARTMENTS TO CHOOSE FROM (PICK THE BEST 3 SPECIFIC TO THIS TOOL)
1. Aircraft Induction & Inspection | 2. Technical Records & Documentation | 3. Planning & Production Control
4. Airframe Maintenance | 5. Engine Maintenance | 6. Avionics & Electrical Systems
7. Mechanical Systems & Accessories | 8. Landing Gear Maintenance | 9. Structural Repair & Sheet Metal
10. NDT (Non-Destructive Testing) | 11. Painting & Surface Finishing | 12. Quality Assurance (QA)
13. Stores & Supply Chain Management | 14. Ground Testing & Flight Testing

## STRICT EDITORIAL PRINCIPLES (ZERO REPETITION)
1. ZERO TECHNICAL JARGON:
   - STRICTLY FORBIDDEN words: "AST", "vector database", "API endpoint", "tokens", "inference",
     "regex", "CLI", "latency", "repository", "embeddings", "SDK", "neural network", "LLM",
     "fine-tuning", "RAG", "prompt engineering", "containerized", "microservice", "webhook".
   - Use plain, warm, conversational office English anyone can grasp in 10 seconds.

2. ZERO REPETITION BETWEEN SECTIONS OR ACROSS TOOLS:
   - Everything you write MUST be specific to **{tool_name}**'s REAL purpose (e.g., if it makes diagrams, talk ONLY about diagrams; if it transcribes audio, talk ONLY about voice/meetings; if it checks spreadsheets, talk ONLY about Excel/CSV tables!).
   - NEVER repeat the same sentence across `overview`, `what_it_does`, `key_features`, `hal_use_case`, and `page_2_dossier`.
   - Page 1 covers: Analogy, Overview, What It Does, 5 Unique Benefits, Before & After, 3 Steps, 3 MRO Departments, Quick Tool Prep/Watch-Outs (`good_for`, `not_for`, `watch_out_for`, `prep_needed`), Impact, and 60-Second Tryout.
   - Page 2 covers COMPLETELY NEW depth: Access/Files, a REAL MRO Workplace Story tailored ONLY to {tool_name}, 3 Things to Ask {tool_name} Today, Tool-Specific Safety Rules (inputs specific to {tool_name}), and 2 Practical Questions specific to {tool_name} (NOT generic "will AI take my job?").

3. HIGHLIGHT MAIN WORDS FOR EASY SCANNING:
   - In `everyday_analogy`, `overview`, `what_it_does`, `before_and_after`, `hal_use_case`, and `case_study`, wrap 2 to 3 key plain-English phrases or numbers in double asterisks like **upload any public manual** or **saves 2 hours weekly** (max 3 short phrases per field).

4. CONCISE GEMINI IMAGE PROMPTS (MAX 145 CHARACTERS EACH):
   - Write short, concrete prompts (`image_prompt_p1` and `image_prompt_p2`) under 145 characters so they fit cleanly in one glance without getting cut off.
   - Keep strictly unclassified (no military aircraft or defense names).

## STRICT SECURITY & CLASSIFICATION RULES (CRITICAL)
- NEVER mention specific military defense aircraft, helicopter, or missile programs (NO LCA Tejas, Su-30MKI, ALH Dhruv, LCH Prachand, HTT-40, Astra, etc.).
- NEVER mention ARDC, MCSRDC, or sensitive defense systems.
- Focus 100% on safe, unclassified corporate, MRO, workshop, stores, QA, and documentation workflows.

## Tool Details
- Name: {tool_name}
- Category: {category}
- Website: {website}
- Research Data:
{research_data}
{custom_focus_section}
{anti_repetition_section}

## Required JSON Schema
{{
  "name": "{tool_name}",
  "category": "<Plain-English Category>",
  "everyday_analogy": "<1-2 crisp sentences comparing {tool_name} to an everyday object with **2 highlighted phrases**>",
  "overview": "<2 sentence friendly, jargon-free summary of {tool_name}'s main superpower with **2 highlights**>",
  "what_it_does": "<3 sentences explaining the exact daily problem {tool_name} solves—different from overview—with **2 highlights**>",
  "key_features": [
    "<Unique Feature 1 Title>: <1 concise sentence specific to {tool_name}>",
    "<Unique Feature 2 Title>: <1 concise sentence specific to {tool_name}>",
    "<Unique Feature 3 Title>: <1 concise sentence specific to {tool_name}>",
    "<Unique Feature 4 Title>: <1 concise sentence specific to {tool_name}>",
    "<Unique Feature 5 Title>: <1 concise sentence specific to {tool_name}>"
  ],
  "before_and_after": {{
    "pain_before": "<1-2 sentences on the frustrating manual way of doing {tool_name}'s specific task with **1 highlight**>",
    "relief_after": "<1-2 sentences on how fast and calm it becomes using {tool_name} with **1 highlight**>"
  }},
  "how_it_works": "<2 simple sentences on using {tool_name}>",
  "how_it_works_steps": [
    {{"step": "01", "title": "<Action 1 specific to {tool_name}>", "desc": "<1 clear sentence>"}},
    {{"step": "02", "title": "<Action 2 specific to {tool_name}>", "desc": "<1 clear sentence>"}},
    {{"step": "03", "title": "<Action 3 specific to {tool_name}>", "desc": "<1 clear sentence>"}}
  ],
  "where_it_helps": [
    {{"icon": "<emoji>", "title": "<Best MRO Dept 1 for {tool_name}>", "desc": "<1-2 sentence scenario specific to {tool_name}>"}},
    {{"icon": "<emoji>", "title": "<Best MRO Dept 2 for {tool_name}>", "desc": "<1-2 sentence scenario specific to {tool_name}>"}},
    {{"icon": "<emoji>", "title": "<Best MRO Dept 3 for {tool_name}>", "desc": "<1-2 sentence scenario specific to {tool_name}>"}}
  ],
  "quick_fit": {{
    "good_for": "<1 crisp sentence on what {tool_name} excels at>",
    "not_for": "<1 crisp sentence on what {tool_name} is NOT built for>",
    "watch_out_for": "<1 practical limitation or accuracy tip specific to {tool_name}>",
    "prep_needed": "<e.g. Free Google login + 1 public Excel sheet; runs in Chrome>"
  }},
  "impact_metrics": {{
    "time_saved": "<Realistic hours/week saved on {tool_name}'s task>",
    "key_metric": "<Concrete speed improvement>",
    "target_departments": "<Top 3 MRO sections for {tool_name}>",
    "learning_curve": "<e.g. 5 mins (Zero coding needed)>"
  }},
  "practical_applications": "<2 sentences on daily MRO uses of {tool_name}>",
  "hal_use_case": "<2-3 sentence safe HAL MRO workplace scenario for {tool_name} with **2 highlights**>",
  "hal_example_workflow": "<1 concrete daily example specific to {tool_name}>",
  "image_prompt_p1": "<Under 145 chars: flat clean illustration prompt for {tool_name} in a bright workshop office, navy & sky blue, no text>",
  "image_prompt_p2": "<Under 145 chars: split before-and-after flat illustration prompt for the {tool_name} MRO story, no text>",
  "adaptive_workflow": {{
    "label": "60-SECOND QUICK TRYOUT FOR {tool_name}",
    "standard_title": "FIRST TRYOUT PROMPT",
    "standard_body": "<Simple copy-paste request tailored strictly to {tool_name}>",
    "advanced_title": "MRO TABLE / FORMAT SHORTCUT",
    "advanced_body": "<Structured copy-paste shortcut tailored strictly to {tool_name}>"
  }},
  "page_2_dossier": {{
    "integration_architecture": {{
      "environment": "<Exact browser/desktop/device access for {tool_name}>",
      "computation_model": "<Plain-English privacy/cloud note specific to {tool_name}>",
      "file_formats": "<Exact inputs {tool_name} accepts e.g. audio MP3/Mic OR .xlsx/.csv OR .pdf>",
      "setup_instructions": "<1-2 plain sentences on signing in and starting {tool_name}>"
    }},
    "case_study": {{
      "title": "<Unique MRO story title tailored to {tool_name}>",
      "context": "<The specific workplace delay solved by {tool_name} with **1 highlight**>",
      "input_sample": "<Exact non-sensitive input fed into {tool_name}>",
      "ai_transformation": "<Exactly what {tool_name} did step-by-step with **1 highlight**>",
      "final_deliverable": "<Concrete outcome produced with **1 highlight**>"
    }},
    "quick_prompts_3": [
      {{"dept": "<MRO Dept A>", "prompt": "<Ready plain-English prompt 1 for {tool_name}>"}},
      {{"dept": "<MRO Dept B>", "prompt": "<Ready plain-English prompt 2 for {tool_name}>"}},
      {{"dept": "<MRO Dept C>", "prompt": "<Ready plain-English prompt 3 for {tool_name}>"}}
    ],
    "governance_matrix": {{
      "permitted_data": [
        "<Safe input 1 tailored to {tool_name}'s file type>",
        "<Safe input 2 tailored to {tool_name}'s file type>",
        "<Safe input 3 tailored to {tool_name}'s file type>"
      ],
      "prohibited_data": [
        "<Unsafe input 1 tailored to {tool_name}>",
        "<Unsafe input 2 tailored to {tool_name}>",
        "<Unsafe input 3 tailored to {tool_name}>"
      ]
    }},
    "enterprise_faq": [
      {{
        "q": "<Specific practical question 1 about {tool_name} e.g. free daily limits or file size?>",
        "a": "<Clear 1-2 sentence answer>"
      }},
      {{
        "q": "<Specific practical question 2 about using {tool_name} in an MRO section>",
        "a": "<Clear 1-2 sentence answer>"
      }},
      {{
        "q": "<Specific practical question 3 about exporting, sharing, or verifying outputs in {tool_name}>",
        "a": "<Clear 1-2 sentence answer>"
      }}
    ]
  }},
  "website": "{website}",
  "website_display": "<clean domain e.g. julius.ai>",
  "pricing_tier": "<Free | Freemium | Paid | Enterprise>",
  "pricing_details": "<Concise real pricing summary>",
  "security_note": "⚠ Follow HAL IT Security rules. Never enter classified, defense, or private data into external AI tools."
}}
Return ONLY the raw JSON object. No markdown backticks, no preamble.
""")
