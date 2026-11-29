"""Jinja2 HTML renderer for newsletter pages."""

from jinja2 import Environment, FileSystemLoader, select_autoescape


class HTMLRenderer:
    """Renders the full multi-page newsletter HTML using the consolidated modern MRO template."""

    def __init__(self, templates_dir: str = "templates"):
        self.env = Environment(
            loader=FileSystemLoader(templates_dir),
            autoescape=select_autoescape(["html"]),
        )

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
        return template.render(**render_ctx)
