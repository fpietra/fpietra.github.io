"""Fetch publications from Google Scholar and generate publications.qmd."""

from pathlib import Path

from scholarly import ProxyGenerator, scholarly

SCHOLAR_ID = "6IByG08AAAAJ"
OUTPUT_FILE = Path(__file__).parent.parent / "publications.qmd"

HEADER = """\
---
title: "[Publications](https://scholar.google.it/citations?user=6IByG08AAAAJ&hl=en)"
---

*Last update: {date}*

"""


def setup_proxy():
    """Try to set up free proxy to avoid Scholar rate-limiting. Non-fatal if it fails."""
    try:
        pg = ProxyGenerator()
        success = pg.FreeProxies()
        if success:
            scholarly.use_proxy(pg)
            print("Proxy configured successfully")
        else:
            print("No working proxy found, continuing without proxy")
    except Exception as e:
        print(f"Proxy setup failed ({e}), continuing without proxy")


def fetch_publications() -> list[dict]:
    """Fetch all publications for the configured Scholar ID."""
    author = scholarly.search_author_id(SCHOLAR_ID)
    author = scholarly.fill(author, sections=["publications"])

    publications = []
    for pub in author.get("publications", []):
        pub_filled = scholarly.fill(pub)
        bib = pub_filled.get("bib", {})
        publications.append(
            {
                "title": bib.get("title", "Untitled"),
                "authors": bib.get("author", ""),
                "venue": bib.get("journal", bib.get("conference", bib.get("venue", ""))),
                "year": bib.get("pub_year", ""),
                "citations": pub_filled.get("num_citations", 0),
                "url": pub_filled.get("pub_url", ""),
            }
        )

    # Sort by year (newest first), then by citations
    publications.sort(key=lambda p: (-(int(p["year"]) if p["year"] else 0), -p["citations"]))
    return publications


def generate_qmd(publications: list[dict]) -> str:
    """Generate the Quarto markdown content for publications."""
    from datetime import date

    lines = [HEADER.format(date=date.today().isoformat())]

    for pub in publications:
        title = pub["title"]
        if pub["url"]:
            title = f"[{pub['title']}]({pub['url']})"

        lines.append(f"**{title}**\\\n")
        lines.append(f"  {pub['authors']}\\\n")
        venue_parts = []
        if pub["venue"]:
            venue_parts.append(f"*{pub['venue']}*")
        if pub["year"]:
            venue_parts.append(str(pub["year"]))
        if pub["citations"]:
            venue_parts.append(f"Citations: {pub['citations']}")
        if venue_parts:
            lines.append(f"  {' — '.join(venue_parts)}\n")
        lines.append("\n")

    return "".join(lines)


def main():
    print("Setting up proxy...")
    setup_proxy()

    print(f"Fetching publications for Scholar ID: {SCHOLAR_ID}")
    publications = fetch_publications()
    print(f"Found {len(publications)} publications")

    content = generate_qmd(publications)
    OUTPUT_FILE.write_text(content)
    print(f"Written to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
