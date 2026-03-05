import json
import markdown as md
from weasyprint import HTML


def sop_to_markdown(sop_title: str, content: dict, version: int) -> str:
    lines = [f"# SOP: {sop_title}", f"**Version:** {version}", ""]

    lines.append(f"## Purpose\n{content.get('purpose', '')}\n")
    lines.append(f"## Audience\n{content.get('audience', '')}\n")

    tools = content.get("tools", [])
    if tools:
        lines.append("## Tools You Need")
        for t in tools:
            lines.append(f"- {t}")
        lines.append("")

    prereqs = content.get("prerequisites", [])
    if prereqs:
        lines.append("## Starting Requirements\nBefore you start, make sure:")
        for p in prereqs:
            lines.append(f"- [ ] {p}")
        lines.append("")

    steps = content.get("steps", [])
    if steps:
        lines.append("## Step-by-Step Instructions\n")
        for i, step in enumerate(steps, 1):
            lines.append(f"### Step {i}: {step.get('title', '')}")
            for action in step.get("actions", []):
                lines.append(f"1. {action}")
            if step.get("expected_result"):
                lines.append(f"\n**What you should see:** {step['expected_result']}")
            if step.get("warning"):
                lines.append(f"\n**Warning:** {step['warning']}")
            lines.append("")

    checks = content.get("quality_checks", [])
    if checks:
        lines.append("## Quality Check\nAfter finishing, verify:")
        for c in checks:
            lines.append(f"- [ ] {c}")
        lines.append("")

    problems = content.get("common_problems", [])
    if problems:
        lines.append("## Common Problems and Fixes\n")
        lines.append("| Problem | Why It Happens | How to Fix |")
        lines.append("|---------|---------------|------------|")
        for p in problems:
            lines.append(f"| {p.get('problem', '')} | {p.get('cause', '')} | {p.get('fix', '')} |")
        lines.append("")

    return "\n".join(lines)


def sop_to_pdf(sop_title: str, content: dict, version: int) -> bytes:
    md_text = sop_to_markdown(sop_title, content, version)
    html_body = md.markdown(md_text, extensions=["tables"])
    html_full = f"""<!DOCTYPE html>
<html><head>
<style>
body {{ font-family: Arial, sans-serif; margin: 40px; line-height: 1.6; }}
h1 {{ color: #1a1a1a; border-bottom: 2px solid #333; padding-bottom: 8px; }}
h2 {{ color: #333; margin-top: 24px; }}
h3 {{ color: #555; }}
table {{ border-collapse: collapse; width: 100%; margin: 12px 0; }}
th, td {{ border: 1px solid #ccc; padding: 8px; text-align: left; }}
th {{ background: #f5f5f5; }}
</style>
</head><body>{html_body}</body></html>"""
    return HTML(string=html_full).write_pdf()
