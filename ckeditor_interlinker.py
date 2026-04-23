#!/usr/bin/env python3
"""
CKEditor Interlinker
====================
Replaces the manual Notepad + CKEditor workflow described in the SOP.

What it does (Phase 1 + Phase 2 from SOP):
  1. Reads your raw CKEditor HTML source
  2. Runs ALL Phase 1 global replacements:
       - Font size pt → px
       - Table width → 100%
       - Links → open in new tab (_blank)
  3. Extracts every H2 heading text automatically (excluding 🔗 Quick Links itself)
  4. Converts each H2 text to an anchor slug:
       - spaces → hyphens (matches CKEditor anchor tool convention)
       - removes quotes (' and ")
       - preserves casing (matches example: #Clinic-Overview not #clinic_overview)
  5. Injects id="slug" attributes on every <h2> tag
  6. Finds the "🔗 Quick Links" H2 and inserts the bullet list IMMEDIATELY AFTER IT
       matching the exact style shown in the example HTML
  7. Links every Quick Link bullet to its matching #anchor

Usage:
  python ckeditor_interlinker.py                        # interactive paste mode
  python ckeditor_interlinker.py input.html             # file mode
  python ckeditor_interlinker.py input.html output.html # file mode with output

  --no-qlblock       skip generating the Quick Links block
  --no-quicklinks    skip Quick Links interlinking
  --no-fontfix       skip font size pt→px replacements
  --no-tablefix      skip table width fix
  --no-newwindow     skip adding target="_blank" to links
"""

import re
import sys
import os
import argparse

# ──────────────────────────────────────────────────────────────────────────────
#  PHASE 1 REPLACEMENTS
# ──────────────────────────────────────────────────────────────────────────────

FONT_SIZE_MAP = [
    ("17pt", "22px"),
    ("13pt", "20px"),
    ("11pt", "18px"),
    ("10pt", "16px"),
    ("9pt",  "14px"),
]

TABLE_WIDTH_REPLACEMENTS = [
    (
        'style="border:none; border-collapse:collapse; table-layout:fixed; width:624px"',
        'style="border:none; border-collapse:collapse; table-layout:fixed; width:100%"',
    ),
    (
        'style="border:none; border-collapse:collapse"',
        'style="border:none; border-collapse:collapse; width:100%"',
    ),
]


def fix_font_sizes(html: str) -> tuple[str, int]:
    count = 0
    for pt, px in FONT_SIZE_MAP:
        pattern = re.compile(r'(font-size\s*:\s*)' + re.escape(pt), re.IGNORECASE)
        new_html, n = pattern.subn(lambda m, px=px: m.group(1) + px, html)
        if n:
            count += n
            html = new_html
    return html, count


def fix_table_widths(html: str) -> tuple[str, int]:
    count = 0
    for old, new in TABLE_WIDTH_REPLACEMENTS:
        occurrences = html.count(old)
        if occurrences:
            html = html.replace(old, new)
            count += occurrences
    return html, count


def fix_new_window_links(html: str) -> tuple[str, int]:
    pattern = re.compile(r'<a(?!\s[^>]*target=)(\s[^>]*href)', re.IGNORECASE)
    new_html, count = pattern.subn(r'<a target="_blank"\1', html)
    return new_html, count


# ──────────────────────────────────────────────────────────────────────────────
#  PHASE 2: ANCHOR & JUMP LINKS
# ──────────────────────────────────────────────────────────────────────────────

def text_to_slug(text: str) -> str:
    """
    Matches CKEditor anchor tool convention used in the example HTML:
      "Clinic Overview"              →  "Clinic-Overview"
      "Purpose & Executive Profile"  →  "Purpose-&-Executive-Profile"
      "Medical Philosophy – Med 3.0" →  "Medical-Philosophy-–-Med-3.0"
    Rules:
      - Strip HTML tags
      - Decode ALL HTML entities before slugifying (including &#8211; → –)
      - Remove single/double quotes
      - Replace spaces with hyphens
      - Keep alphanumeric, hyphen, underscore, &, comma, dot, –, —
      - Preserve original casing (CKEditor style)
    """
    # Strip inline HTML tags
    clean = re.sub(r'<[^>]+>', '', text)

    # Decode named and numeric HTML entities FIRST so &#8211; → – not &8211
    clean = clean.replace('&amp;',  '&')
    clean = clean.replace('&nbsp;', ' ')
    clean = clean.replace('&#39;',  '')
    clean = clean.replace('&quot;', '')
    clean = clean.replace('&#8211;', '–')   # en dash
    clean = clean.replace('&#8212;', '—')   # em dash
    clean = clean.replace('&#8216;', '')    # left single quote
    clean = clean.replace('&#8217;', '')    # right single quote / apostrophe
    clean = clean.replace('&#8220;', '')    # left double quote
    clean = clean.replace('&#8221;', '')    # right double quote
    clean = clean.replace('\u2018', '').replace('\u2019', '')
    clean = clean.replace('\u201C', '').replace('\u201D', '')
    clean = clean.replace('\u2013', '–').replace('\u2014', '—')

    # Remove straight quotes
    clean = clean.replace("'", '').replace('"', '')

    # Replace spaces with hyphens
    clean = re.sub(r'\s+', '-', clean.strip())

    # Keep: alphanumeric, hyphen, underscore, &, comma, dot, en/em dash
    clean = re.sub(r'[^\w\-&,.–—]', '', clean)
    return clean

def extract_h2_headings(html: str) -> tuple[list[dict], dict | None]:
    """
    Find all <h2> tags and extract text + position.
    Returns:
      - headings: list of H2 dicts excluding the Quick Links heading
      - ql_heading: the Quick Links H2 dict (or None if not found)
    """
    pattern = re.compile(r'<h2(\s[^>]*)?>(.+?)</h2>', re.IGNORECASE | re.DOTALL)
    headings = []
    ql_heading = None

    for m in pattern.finditer(html):
        attrs     = m.group(1) or ""
        inner     = m.group(2)
        text      = re.sub(r'<[^>]+>', '', inner).strip()
        # Decode emoji and entities for display
        text_clean = text.replace('&amp;', '&').replace('&nbsp;', ' ')
        slug      = text_to_slug(text)

        entry = {
            "full_match": m.group(0),
            "attrs":      attrs,
            "inner_html": inner,
            "text":       text_clean,
            "slug":       slug,
            "start":      m.start(),
            "end":        m.end(),
        }

        # Detect Quick Links H2 — flexible match on text content
        if 'Quick Links' in text_clean or 'Quick Links' in text:
            ql_heading = entry
        else:
            headings.append(entry)

    return headings, ql_heading


def inject_anchors_on_h2(html: str, headings: list[dict]) -> tuple[str, int]:
    """
    Wrap H2 inner content with <a id="slug" name="slug">...</a>.
    This is the CKEditor anchor convention — the anchor sits INSIDE
    the <h2>, wrapping all inner spans, not as an attribute on <h2>.

    Input:  <h2 style="..."><span ...>Clinic Overview</span></h2>
    Output: <h2><a id="Clinic-Overview" name="Clinic-Overview"><span ...>Clinic Overview</span></a></h2>

    If already wrapped with an anchor, replaces it so re-running is safe.
    """
    count = 0
    for h in headings:
        slug  = h["slug"]
        inner = h["inner_html"]

        # Strip any existing <a id/name> wrapper so re-running doesn't double-wrap
        inner_clean = re.sub(
            r'<a\s[^>]*(?:id|name)="[^"]*"[^>]*>(.*?)</a>',
            r'\1',
            inner,
            flags=re.IGNORECASE | re.DOTALL
        )

        # Bare <h2> with anchor wrapping all inner content — CKEditor convention
        new_tag = f'<h2><a id="{slug}" name="{slug}">{inner_clean}</a></h2>'
        html = html.replace(h["full_match"], new_tag, 1)
        count += 1
    return html, count


# ──────────────────────────────────────────────────────────────────────────────
#  QUICK LINKS BLOCK — styled to match example HTML exactly
# ──────────────────────────────────────────────────────────────────────────────

# These styles exactly match the example <ul> and <li> and <a> from the SOP
UL_STYLE   = ""  # bare <ul> — CKEditor manages list styles
LI_STYLE   = 'aria-level="1" style="list-style-type:disc"'
SPAN_STYLE = (
    'style="font-family:Avenir;">'
    '<span style="font-size:18px;">'
    '<span style="font-variant: normal; white-space: pre-wrap;">'
    '<span style="color:#000000">'
    '<span style="font-weight:400">'
    '<span style="font-style:normal">'
    '<span style="text-decoration:none">'
)
SPAN_CLOSE = '</span></span></span></span></span></span></span>'

LINK_STYLE = ''  # href set dynamically; rel mirrors href slug


def generate_quicklinks_block(headings: list[dict]) -> str:
    """
    Build a <ul> Quick Links block styled to exactly match the example HTML.
    Each <li> links to its H2 via href="#slug".
    """
    if not headings:
        return ""

    items = []
    for h in headings:
        items.append(
            f'\t<li {LI_STYLE}>'
            f'<a href="#{h["slug"]}" rel="{h["slug"]}" style="color:#000000; text-decoration-color:currentColor;">'
            f'<span {SPAN_STYLE}'
            f'{h["text"]}'
            f'{SPAN_CLOSE}'
            f'</a></li>'
        )

    return '<ul>\n' + '\n'.join(items) + '\n</ul>'


def insert_quicklinks_after_ql_heading(
    html: str,
    headings: list[dict],
    ql_heading: dict | None
) -> tuple[str, bool]:
    """
    Find the closing </h2> of the Quick Links heading and insert
    the bullet list immediately after it.

    Falls back to inserting before the first non-QuickLinks <h2>
    if the Quick Links heading isn't found.
    """
    block = generate_quicklinks_block(headings)
    if not block:
        return html, False

    if ql_heading:
        # Find the exact Quick Links </h2> closing tag position
        # We search for the full_match of the ql_heading in the (possibly modified) html
        # After anchor injection the ql_heading full_match may have changed —
        # so we search by the inner content instead
        ql_inner_escaped = re.escape(ql_heading["inner_html"])
        ql_pattern = re.compile(
            r'(<h2[^>]*>' + ql_inner_escaped + r'</h2>)',
            re.IGNORECASE | re.DOTALL
        )
        m = ql_pattern.search(html)
        if m:
            insert_pos = m.end()
            html = html[:insert_pos] + '\n' + block + '\n' + html[insert_pos:]
            return html, True

    # Fallback: insert before the first regular H2
    first_h2 = re.search(r'<h2[\s>]', html, re.IGNORECASE)
    if first_h2:
        pos = first_h2.start()
        html = html[:pos] + block + '\n\n' + html[pos:]
        return html, False

    html = html + '\n\n' + block
    return html, False


# ──────────────────────────────────────────────────────────────────────────────
#  REPORTING
# ──────────────────────────────────────────────────────────────────────────────

def print_report(headings, ql_heading, unmatched, counts):
    print("\n" + "═" * 60)
    print("  CKEditor Interlinker — Processing Report")
    print("═" * 60)

    print(f"\n📐 Phase 1 — Global Replacements")
    print(f"   Font sizes converted   : {counts.get('fonts', 0)}")
    print(f"   Table widths fixed     : {counts.get('tables', 0)}")
    print(f"   Links → new window     : {counts.get('links', 0)}")

    print(f"\n⚓ Phase 2 — Anchors & Jump Links")
    print(f"   H2 headings found      : {len(headings)}")
    print(f"   Quick Links H2 found   : {'✅  ' + repr(ql_heading['text']) if ql_heading else '❌  not found'}")
    print(f"   Anchors injected       : {counts.get('anchors', 0)}")

    print(f"\n🔗 Quick Links Block")
    if counts.get('ql_block_generated'):
        placement = "after 🔗 Quick Links H2" if counts.get('ql_block_after_ql') else "fallback position"
        print(f"   Generated & inserted   : ✅  ({placement})")
        print(f"   Items in block         : {len(headings)}")
    else:
        print(f"   Generated              : ⏭  skipped (--no-qlblock)")

    if headings:
        print(f"\n   H2 Anchor Map:")
        for h in headings:
            print(f"     #{h['slug']:<50}  ← \"{h['text'][:45]}\"")

    if unmatched:
        print(f"\n⚠️  Unmatched Quick Links ({len(unmatched)}):")
        for u in unmatched:
            print(f"     • \"{u}\"")

    print("\n" + "═" * 60 + "\n")


# ──────────────────────────────────────────────────────────────────────────────
#  MAIN
# ──────────────────────────────────────────────────────────────────────────────

def process_html(html: str, opts: dict) -> tuple[str, list[dict], dict | None, list[str], dict]:
    counts = {}
    unmatched = []

    # ── Phase 1 ──────────────────────────────────────────────
    if opts.get("fontfix", True):
        html, counts["fonts"] = fix_font_sizes(html)
    if opts.get("tablefix", True):
        html, counts["tables"] = fix_table_widths(html)
    if opts.get("newwindow", True):
        html, counts["links"] = fix_new_window_links(html)

    # ── Phase 2 ──────────────────────────────────────────────
    # Extract headings — ql_heading is the Quick Links H2, headings is everyone else
    headings, ql_heading = extract_h2_headings(html)

    # Inject id anchors on all non-QuickLinks H2s
    html, counts["anchors"] = inject_anchors_on_h2(html, headings)

    # ── Quick Links Block ─────────────────────────────────────
    if opts.get("ql_block", True) and headings:
        html, after_ql = insert_quicklinks_after_ql_heading(html, headings, ql_heading)
        counts["ql_block_generated"] = True
        counts["ql_block_after_ql"]  = after_ql
    else:
        counts["ql_block_generated"] = False
        counts["ql_block_after_ql"]  = False

    return html, headings, ql_heading, unmatched, counts


def main():
    parser = argparse.ArgumentParser(
        description="CKEditor Interlinker — automates Phase 1 + Phase 2 from the publishing SOP."
    )
    parser.add_argument("input",  nargs="?", help="Input HTML file (omit for interactive mode)")
    parser.add_argument("output", nargs="?", help="Output HTML file (optional)")
    parser.add_argument("--no-quicklinks", action="store_true", help="Skip Quick Links interlinking")
    parser.add_argument("--no-fontfix",    action="store_true", help="Skip font size pt→px conversion")
    parser.add_argument("--no-tablefix",   action="store_true", help="Skip table width fix")
    parser.add_argument("--no-newwindow",  action="store_true", help="Skip adding target=_blank")
    parser.add_argument("--no-qlblock",    action="store_true", help="Skip generating Quick Links block")
    args = parser.parse_args()

    opts = {
        "quicklinks": not args.no_quicklinks,
        "fontfix":    not args.no_fontfix,
        "tablefix":   not args.no_tablefix,
        "newwindow":  not args.no_newwindow,
        "ql_block":   not args.no_qlblock,
    }

    # ── Read input ────────────────────────────────────────────
    if args.input:
        if not os.path.exists(args.input):
            print(f"❌ File not found: {args.input}")
            sys.exit(1)
        with open(args.input, "r", encoding="utf-8") as f:
            raw_html = f.read()
        print(f"✅ Loaded: {args.input} ({len(raw_html):,} chars)")
    else:
        print("=" * 60)
        print("  CKEditor Interlinker — Interactive Mode")
        print("=" * 60)
        print("\nPaste your CKEditor Source Code HTML below.")
        print("When done, enter a line containing only:  END")
        print("-" * 60)
        lines = []
        while True:
            try:
                line = input()
            except EOFError:
                break
            if line.strip() == "END":
                break
            lines.append(line)
        raw_html = "\n".join(lines)
        if not raw_html.strip():
            print("❌ No HTML provided. Exiting.")
            sys.exit(1)
        print(f"\n✅ Received {len(raw_html):,} characters.")

    # ── Process ───────────────────────────────────────────────
    processed_html, headings, ql_heading, unmatched, counts = process_html(raw_html, opts)

    # ── Write output ──────────────────────────────────────────
    if args.output:
        out_path = args.output
    elif args.input:
        base, ext = os.path.splitext(args.input)
        out_path = base + "_interlinked" + (ext or ".html")
    else:
        out_path = None

    if out_path:
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(processed_html)
        print(f"\n✅ Saved to: {out_path}")
    else:
        print("\n" + "─" * 60)
        print("  PROCESSED HTML — copy everything between the lines:")
        print("─" * 60 + "\n")
        print(processed_html)
        print("\n" + "─" * 60)

    # ── Report ────────────────────────────────────────────────
    print_report(headings, ql_heading, unmatched, counts)


if __name__ == "__main__":
    main()