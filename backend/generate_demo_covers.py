"""Generate original vector covers for the fictional demo catalog."""
from pathlib import Path
from textwrap import wrap
from xml.sax.saxutils import escape

from seed_demo import CATALOG

PALETTES = [
    ("#54338d", "#d4b9fa", "#f39a7b", "#fff1d8"),
    ("#a54147", "#f3b09b", "#f9d17e", "#fff2de"),
    ("#34488b", "#91a5ef", "#ee9f96", "#f6e7c9"),
    ("#793d76", "#dda5d4", "#f4b96f", "#fff1df"),
]
ART = [
    '<path d="M18 194 74 112 115 165 156 105 222 194Z" fill="{b}"/><path d="m42 159 32-47 25 34-23-10Z" fill="{d}"/><circle cx="180" cy="120" r="17" fill="{c}"/>',
    '<circle cx="157" cy="132" r="28" fill="{c}"/><path d="M18 173q32-24 67 0t67 0 70 0v35H18Z" fill="{b}"/><path d="M18 188q32-20 67 0t67 0 70 0" fill="none" stroke="{d}" stroke-width="3"/>',
    '<path d="M35 204v-55h22v55m9 0v-78h29v78m10 0v-49h22v49m9 0v-67h29v67m10 0v-40h29v40" fill="{b}"/><circle cx="169" cy="114" r="17" fill="{c}"/>',
    '<path d="M120 205v-75m0 51q-45-5-48-42 38 1 48 42m0-17q38-6 43-39-33 1-43 39" stroke="{b}" stroke-width="5" fill="{b}"/><circle cx="120" cy="124" r="14" fill="{c}"/>',
]


def main():
    out = Path(__file__).resolve().parent.parent / "frontend/public/demo-covers"
    out.mkdir(parents=True, exist_ok=True)
    for i, (slug, title, author, genre, _) in enumerate(CATALOG):
        a, b, c, d = PALETTES[i % len(PALETTES)]
        lines = wrap(title, width=16)
        lettering = "".join(
            f'<text x="120" y="{53 + n * 24}" text-anchor="middle" font-family="Georgia,serif" font-size="21" fill="{d}">{escape(line)}</text>'
            for n, line in enumerate(lines)
        )
        art = ART[i % len(ART)].format(b=b, c=c, d=d)
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 340">
<rect width="240" height="340" rx="5" fill="{a}"/>
<rect x="12" y="12" width="216" height="316" rx="2" fill="none" stroke="{d}" opacity=".55"/>
<path d="M22 24h196M22 310h196" stroke="{d}" opacity=".6"/>
{lettering}
<g transform="translate(0 34)">{art}</g>
<path d="M30 257h180" stroke="{d}" opacity=".55"/>
<text x="120" y="283" text-anchor="middle" font-family="Georgia,serif" font-size="16" fill="{d}">{escape(author)}</text>
<text x="120" y="302" text-anchor="middle" font-family="sans-serif" font-size="8" letter-spacing="2" fill="{d}">PUSTAK DEMO</text>
</svg>'''
        (out / f"{slug}.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
