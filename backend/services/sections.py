import html
import re
from pathlib import Path

MD_FILE = Path(__file__).resolve().parent.parent / "data" / "schemes.md"
STATES = {"Tamil Nadu", "Kerala", "Karnataka", "Central Schemes"}
NUMBERED = re.compile(r"^[1-9]\.\s*[A-Z]")
TABLE_ROW = re.compile(r"^- \d+\.: (.+?): ")


def load_sections():
    """Group the Markdown into one section per scheme, tagged with its state."""
    sections, state, in_list = [], None, False

    for raw in MD_FILE.read_text(encoding="utf-8").splitlines():
        line = html.unescape(raw).strip()
        text = line.lstrip("# ").strip()

        if text in STATES:
            state = text
            continue
        if state is None or not text or text.startswith("Copyright ©"):
            continue
        if text == "Top":
            in_list = False
            continue

        title = None
        row = TABLE_ROW.match(line)
        if row:
            title = row.group(1)
        elif not in_list and (NUMBERED.match(text) or text.startswith("Promoting SRI")):
            title = text
        elif state == "Central Schemes" and line.startswith("### "):
            title = text

        if title:
            sections.append({"state": state, "scheme": title[:100], "lines": []})
        if sections and sections[-1]["state"] == state:
            sections[-1]["lines"].append(text)
        if text.endswith("given below: -"):
            in_list = True

    return sections