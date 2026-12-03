"""
Tests for PDF creation, template rendering, content validation, and OpenRouter rankings.
"""
import sys
from pathlib import Path
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import pytest
from backend.template_engine.html_renderer import HTMLRenderer
from backend.pdf_generator.pdf_creator import PDFCreator
from backend.content_generation.content_generator import ContentGenerator
from backend.services.openrouter_service import DEFAULT_OPENROUTER_RANKINGS, DEFAULT_MARKET_SHARE
from backend.research.tool_researcher import MRO_NEWSLETTER_THEMES


SAMPLE_RAW_TOOL = {
    "name": "ChatPDF",
    "category": "Document Reader & Manual Helper",
    "website": "https://chatpdf.com",
    "pricing_tier": "Freemium",
    "pricing_details": "Free for 2 manuals per day",
    "research_data": "Upload PDF manuals and ask questions in plain English.",
}


def _build_validated_tool():
    gen = ContentGenerator()
    tool = gen._validate_and_patch({
        "name": "ChatPDF",
        "category": "Document Reader & Manual Helper",
        "everyday_analogy": "Think of it like having an experienced colleague who reads a 100-page repair booklet in 3 seconds and answers your question in plain words.",
        "overview": "ChatPDF helps HAL MRO staff read long equipment manuals and pull out exact inspection checklists in seconds.",
        "what_it_does": "Instead of flipping through hundreds of manual pages or vendor PDFs, you simply upload the non-sensitive file and ask questions like 'What torque check comes first?'.",
        "key_features": [
            "Plain-English Answers: Ask questions naturally without computer commands.",
            "Exact Page Links: Shows the exact page number where it found the answer.",
            "Instant Checklists: Turns long inspection steps into tidy bullet lists.",
            "Zero Setup: Opens straight inside Chrome or Edge browser.",
            "Human Verification: You always inspect and approve every answer."
        ],
        "before_and_after": {
            "pain_before": "Spending 90 minutes searching thick vendor manuals for one calibration figure.",
            "relief_after": "Upload the public PDF and get the exact answer with its page number in 15 seconds."
        },
        "where_it_helps": [
            {"icon": "📋", "title": "Technical Records & Documentation", "desc": "Summarize long vendor service bulletins into clean memos."},
            {"icon": "🔧", "title": "Airframe & Engine Maintenance", "desc": "Find inspection step order from unclassified tool guides."},
            {"icon": "✅", "title": "Quality Assurance (QA)", "desc": "Cross-check standard compliance checklists rapidly."}
        ],
    }, SAMPLE_RAW_TOOL)
    return tool


def test_html_renderer_single_template():
    renderer = HTMLRenderer(str(project_root / "templates"))
    tool = _build_validated_tool()
    html = renderer.render_newsletter(
        tools=[tool],
        issue_info={
            "issue_number": 99,
            "week_label": "Week 48, 2026",
            "pub_date": "29 November 2026",
            "title": "HAL AI TOOLS WEEKLY",
            "pages_per_tool": 2,
            "mro_themes": MRO_NEWSLETTER_THEMES,
            "openrouter_rankings": {
                "period": "This Week",
                "as_of_date": "Nov 28, 2026",
                "models": DEFAULT_OPENROUTER_RANKINGS,
                "market_share": DEFAULT_MARKET_SHARE,
            },
        },
    )
    assert "ChatPDF" in html
    assert 'class="kw-hl"' in html
    assert "justify-text" in html
    assert "How to Picture This Tool" in html
    assert "The Old Manual Way" in html
    assert "With This Tool" in html
    assert "GOOD FOR &amp; WATCH-OUTS" in html
    assert "WEEKLY GENERAL AI CORNER" in html
    assert "MRO-SPECIFIC NEWSLETTER THEME TOPICS" in html
    assert "WHERE AI HELPS ACROSS ALL 14 HAL MRO DEPARTMENTS" not in html
    assert "DeepSeek V4.1 Flash 1017" in html
    assert "TOP MODELS SHARE BY MAKER" in html
    assert "PAGE 01 OF 03" in html
    assert "PAGE 03 OF 03" in html


@pytest.mark.asyncio
async def test_pdf_generation(tmp_path):
    creator = PDFCreator()
    out_pdf = str(tmp_path / "test_newsletter.pdf")
    tool = _build_validated_tool()
    res = await creator.generate_pdf(
        tools_data=[tool],
        issue_info={
            "issue_number": 99,
            "week_label": "Week 48, 2026",
            "pub_date": "29 November 2026",
            "title": "HAL AI TOOLS WEEKLY",
            "pages_per_tool": 2,
            "openrouter_rankings": {
                "period": "This Week",
                "as_of_date": "Nov 29, 2026",
                "models": DEFAULT_OPENROUTER_RANKINGS,
            },
        },
        output_path=out_pdf,
    )
    assert Path(res).exists()
    assert Path(res).stat().st_size > 10000
