"""Jinja2 HTML renderer for newsletter pages."""

import re
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup, escape
from backend.research.tool_researcher import MRO_NEWSLETTER_THEMES


def highlight_kw(text: str) -> Markup:
    """Escape HTML safely and turn **phrase** markers into highlighted spans."""
    if not text:
        return Markup("")
    escaped = str(escape(str(text)))
    highlighted = re.sub(
        r"\*\*(.+?)\*\*",
        r'<mark class="kw-hl">\1</mark>',
        escaped,
    )
    return Markup(highlighted)


class HTMLRenderer:
    """Renders the full multi-page newsletter HTML using the consolidated modern MRO template."""

    def __init__(self, templates_dir: str = "templates"):
        self.env = Environment(
            loader=FileSystemLoader(templates_dir),
            autoescape=select_autoescape(["html"]),
        )
        self.env.filters["highlight_kw"] = highlight_kw

    def render_newsletter(
        self,
        tools: list,
        issue_info: dict,
        template_name: str = "modern",
    ) -> str:
        """
        Render all tool pages into a single HTML document using newsletter_modern.html.

        Args:
            tools: list of tool content dicts
            issue_info: dict with keys: issue_number, week_label, pub_date, title, openrouter_rankings
            template_name: retained for backward compatibility; always renders newsletter_modern.html

        Returns:
            Complete HTML string ready for PDF conversion.
        """
        template = self.env.get_template("newsletter_modern.html")
        render_ctx = {
            "tools": tools,
            "issue": issue_info,
            **issue_info,
        }
        render_ctx.setdefault("pages_per_tool", 1)
        if not issue_info.get("mro_themes"):
            issue_info["mro_themes"] = MRO_NEWSLETTER_THEMES
        render_ctx.setdefault("mro_themes", issue_info["mro_themes"])
        return template.render(**render_ctx)
