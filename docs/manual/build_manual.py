"""Assemble docs/manual/OptiFlow_User_Manual.{md,html,pdf} from its three parts.

usage: .venv\\Scripts\\python.exe docs\\manual\\build_manual.py
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
EDGE = Path(r"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")

CSS = """
@page { size: A4; margin: 16mm 15mm 16mm 15mm; }
body { font-family: "Segoe UI", Calibri, Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #111827; }
h1 { font-size: 20pt; border-bottom: 2px solid #1d4ed8; padding-bottom: 4px; margin-top: 28px; page-break-before: always; }
h1:first-of-type { page-break-before: avoid; }
h2 { font-size: 14.5pt; color: #1d4ed8; margin-top: 22px; page-break-after: avoid; }
h3 { font-size: 12pt; margin-top: 16px; page-break-after: avoid; }
h4 { font-size: 11pt; }
p, li { orphans: 3; widows: 3; }
img { max-width: 100%; max-height: 225mm; width: auto; height: auto; border: 1px solid #d1d5db; border-radius: 4px; margin: 6px 0; page-break-inside: avoid; }
table { border-collapse: collapse; margin: 8px 0; font-size: 9.5pt; page-break-inside: avoid; }
th, td { border: 1px solid #d1d5db; padding: 4px 7px; vertical-align: top; }
th { background: #eff6ff; }
code { font-family: Consolas, "Courier New", monospace; font-size: 9pt; background: #f3f4f6; padding: 0 3px; border-radius: 3px; }
pre { background: #f3f4f6; padding: 8px 10px; border-radius: 4px; font-size: 8.8pt; white-space: pre-wrap; page-break-inside: avoid; }
pre code { background: none; padding: 0; }
blockquote { border-left: 4px solid #1d4ed8; background: #eff6ff; margin: 10px 0; padding: 6px 12px; page-break-inside: avoid; }
blockquote p { margin: 4px 0; }
.cover { text-align: center; margin-top: 60px; }
"""


def part_b() -> str:
    """The concept write-up, demoted one heading level under 'Part B'."""
    text = (HERE / "part_b_concepts.md").read_text(encoding="utf-8")
    out = []
    for i, line in enumerate(text.splitlines()):
        if i == 0 and line.startswith("# "):
            out.append("# Part B. How it works")
            continue
        m = re.match(r"^(#{1,5}) (.*)$", line)
        out.append(f"#{m.group(1)} {m.group(2)}" if m else line)
    return "\n".join(out)


def main() -> None:
    parts = [(HERE / "part_a_walkthrough.md").read_text(encoding="utf-8"), part_b(),
             (HERE / "part_c_test_report.md").read_text(encoding="utf-8")]
    md_text = "\n\n".join(parts)
    (HERE / "OptiFlow_User_Manual.md").write_text(md_text, encoding="utf-8")

    body = markdown.markdown(md_text, extensions=["tables", "fenced_code", "sane_lists"])
    html = (f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>OptiFlow User Manual</title>"
            f"<style>{CSS}</style></head><body>{body}</body></html>")
    html_path = HERE / "OptiFlow_User_Manual.html"
    html_path.write_text(html, encoding="utf-8")

    pdf_path = HERE / "OptiFlow_User_Manual.pdf"
    subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--user-data-dir={HERE / '.edge_profile'}",
                    f"--print-to-pdf={pdf_path}", html_path.as_uri()], check=True, timeout=300)
    print("wrote", pdf_path, round(pdf_path.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
