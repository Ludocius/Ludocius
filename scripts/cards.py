"""Shared drawing pieces for the profile's Codewars-style SVG cards."""
import html
import os

THEMES = {
    "dark": {"bg": "#262729", "text": "#e6e6e6", "muted": "#9a9a9a", "chip": "#b1361e", "sep": "#3d3f42",
             "pill": "#323437"},
    "light": {"bg": "#f6f8fa", "text": "#1f2328", "muted": "#59636e", "chip": "#b1361e", "sep": "#d1d9e0",
              "pill": "#eaeef2"},
}
# Wide fills a desktop README column; compact is drawn for phones and scaled to the screen width.
WIDTHS = {"": 840, "-compact": 420}
STYLE = ("text{font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}"
         ".value{font-size:17px;font-weight:700;text-anchor:middle}"
         ".label{font-size:10.5px;text-anchor:middle}.name{font-size:15px;font-weight:700}"
         ".hero{font-size:20px;font-weight:700}.body{font-size:12px}.small{font-size:11px}"
         ".chip{font-size:11px;font-weight:700;text-anchor:middle}")
# Average glyph width as a share of font size; system sans fonts stay under it.
GLYPH = 0.56


def esc(text):
    return html.escape(str(text), quote=True)


def hexagon(cx, cy, r, fill, label="", size=11):
    offsets = [(0, -1), (0.87, -0.5), (0.87, 0.5), (0, 1), (-0.87, 0.5), (-0.87, -0.5)]
    points = " ".join(f"{cx + r * dx:.1f},{cy + r * dy:.1f}" for dx, dy in offsets)
    text = (f'<text x="{cx}" y="{cy + size * 0.36:.1f}" class="chip" style="font-size:{size}px" '
            f'fill="#ffffff">{esc(label)}</text>') if label else ""
    return f'<polygon points="{points}" fill="{fill}"/>{text}'


def text_width(text, size):
    return len(text) * size * GLYPH


def wrap(text, width, size):
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and text_width(candidate, size) > width:
            lines.append(line)
            candidate = word
        line = candidate
    return lines + ([line] if line else [])


def pill(x, y, label, theme, fill=None, color=None):
    width = text_width(label, 11) + 18
    shape = f'<rect x="{x}" y="{y}" width="{width:.0f}" height="22" rx="11" fill="{fill or theme["pill"]}"/>'
    text = (f'<text x="{x + width / 2:.1f}" y="{y + 15}" class="small" style="text-anchor:middle" '
            f'fill="{color or theme["text"]}">{esc(label)}</text>')
    return width, shape + text


def rank_badge(x, y, width, label, theme):
    """Codewars rank look: a long outlined hexagon, in the colors of the other cards."""
    tip, height = 9, 22
    points = [(x, y + height / 2), (x + tip, y), (x + width - tip, y), (x + width, y + height / 2),
              (x + width - tip, y + height), (x + tip, y + height)]
    outline = " ".join(f"{px:.1f},{py:.1f}" for px, py in points)
    return (f'<polygon points="{outline}" fill="{theme["pill"]}" stroke="{theme["chip"]}" stroke-width="2" stroke-linejoin="round"/>'
            f'<text x="{x + width / 2:.1f}" y="{y + 15}" class="chip" fill="{theme["text"]}">{esc(label)}</text>')


def frame(width, height, theme, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height:.0f}" '
            f'viewBox="0 0 {width} {height:.0f}" role="img" aria-label="{esc(label)}">\n'
            f'<style>{STYLE}</style>\n<rect width="{width}" height="{height:.0f}" rx="8" '
            f'fill="{theme["bg"]}"/>\n{body}\n</svg>\n')


def write_variants(out_dir, name, draw):
    """draw(theme, width) returns SVG text; writes every theme and width variant."""
    os.makedirs(out_dir, exist_ok=True)
    for theme_name, theme in THEMES.items():
        for suffix, width in WIDTHS.items():
            path = os.path.join(out_dir, f"{name}-{theme_name}{suffix}.svg")
            with open(path, "w", encoding="utf-8") as card:
                card.write(draw(theme, width))


def picture(path_prefix, alt, title="", link=""):
    """Responsive, theme-aware <picture> markup for a card written by write_variants."""
    hover = f' title="{esc(title)}"' if title else ""
    tag = (f'<picture>\n'
           f'  <source media="(max-width: 640px) and (prefers-color-scheme: dark)" '
           f'srcset="{path_prefix}-dark-compact.svg" />\n'
           f'  <source media="(max-width: 640px)" srcset="{path_prefix}-light-compact.svg" />\n'
           f'  <source media="(prefers-color-scheme: dark)" srcset="{path_prefix}-dark.svg" />\n'
           f'  <img alt="{esc(alt)}"{hover} width="100%" src="{path_prefix}-light.svg" />\n'
           f'</picture>')
    return f'<a href="{esc(link)}">\n{tag}\n</a>' if link else tag
