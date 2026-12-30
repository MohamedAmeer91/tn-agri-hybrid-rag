import sys

import requests
from bs4 import BeautifulSoup, NavigableString
from pathlib import Path

URL = "https://agritech.tnau.ac.in/expert_system/paddy/Schemes.html"
OUTPUT = Path(__file__).resolve().parent.parent / "data" / "schemes.md"


def load_html():
    """Read a saved HTML file if one is given, otherwise download the page."""
    if len(sys.argv) > 1:
        with open(sys.argv[1], "rb") as f:
            return f.read()
    response = requests.get(URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    response.raise_for_status()
    return response.content


def clean(cell):
    """Get the cell text with extra spaces and line breaks removed."""
    return " ".join(cell.get_text(" ", strip=True).split())


def table_to_grid(table):
    """Turn an HTML table into a list of rows, handling merged cells."""
    grid = {}
    rows = table.find_all("tr")
    for r, tr in enumerate(rows):
        c = 0
        for cell in tr.find_all(["td", "th"], recursive=False):
            while (r, c) in grid:
                c += 1
            rowspan = int(cell.get("rowspan", 1))
            colspan = int(cell.get("colspan", 1))
            for i in range(rowspan):
                for j in range(colspan):
                    grid[(r + i, c + j)] = clean(cell)
            c += colspan
    width = max((c for _, c in grid), default=-1) + 1
    return [[grid.get((r, c), "") for c in range(width)] for r in range(len(rows))]


def find_header(grid):
    """Find the row that holds the column names."""
    for i, row in enumerate(grid):
        text = " ".join(row).lower()
        is_short = all(len(cell) < 60 for cell in row)
        if is_short and len(set(row)) > 1 and "scheme" in text and ("eligib" in text or "objective" in text):
            return i
    return None

def table_to_markdown(grid):
    header_index = find_header(grid)

    # No column names found: keep each row as a bullet so nothing is lost
    if header_index is None:
        lines = []
        for row in grid:
            cells = list(dict.fromkeys(c for c in row if c))
            if cells:
                lines.append("- " + ": ".join(cells))
        return lines

    headers = grid[header_index]
    name_col = next(
        (i for i, h in enumerate(headers) if "scheme" in h.lower() or "name" in h.lower()), 0
    )

    # Keep any title rows above the column names
    lines = [f"## {' '.join(dict.fromkeys(r))}" for r in grid[:header_index] if any(r)]
    lines.append(" | ".join(dict.fromkeys(h for h in headers if h)))
    previous_name = None

    for row in grid[header_index + 1:]:
        values = set(v for v in row if v)
        if not values:
            continue
        if len(values) == 1:  # a full-width row is a section title
            lines.append(f"\n## {values.pop()}")
            previous_name = None
            continue

        name = row[name_col]
        if name != previous_name:
            lines.append(f"\n### {name}")
            previous_name = name

        for i, value in enumerate(row):
            is_serial = headers[i].lower().startswith(("s.", "sl", "s no"))
            if i != name_col and value and not is_serial:
                line = f"- **{headers[i] or 'Details'}:** {value}"
                if line not in lines[-len(headers):]:
                    lines.append(line)
    return lines


BLOCKS = {"p", "li", "ul", "ol", "div", "table", "tr", "td", "th", "br",
          "center", "blockquote", "h1", "h2", "h3", "h4", "h5", "h6"}


def flush(lines, buffer, prefix=""):
    """Write the collected text as one line."""
    text = " ".join("".join(buffer).split())
    if text:
        lines.append(prefix + text)
    buffer.clear()


def walk(node, lines, buffer):
    """Go through the page in order so no text is skipped."""
    for child in node.children:
        if isinstance(child, NavigableString):
            if type(child) is NavigableString:  # ignore comments
                buffer.append(str(child))
        elif child.name == "table" and not child.find("table"):
            flush(lines, buffer)
            lines.append("")
            lines.extend(table_to_markdown(table_to_grid(child)))
            lines.append("")
        elif child.name in BLOCKS:
            flush(lines, buffer)
            walk(child, lines, buffer)
            is_heading = child.name in ("h1", "h2", "h3", "h4", "h5", "h6")
            flush(lines, buffer, "## " if is_heading else "")
        else:
            walk(child, lines, buffer)


def main():
    soup = BeautifulSoup(load_html(), "html.parser")
    for tag in soup(["script", "style", "title"]):
        tag.decompose()

    lines = ["# Tamil Nadu Paddy Schemes", f"Source: {URL}"]
    buffer = []
    walk(soup, lines, buffer)
    flush(lines, buffer)

    with open(OUTPUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Saved {len(lines)} lines to {OUTPUT}")


if __name__ == "__main__":
    main()