"""Render the static profile cards (hero, stack, links) from profile.json."""
import json
import os
import sys

from cards import THEMES, esc, frame, hexagon, pill, text_width, wrap, write_variants

PAD, LINE = 20, 17
STACK_LABEL_WIDTH = 140
ROW = 30


def hero(profile, theme, width):
    compact = width < 600
    body = [hexagon(52, 52, 32, theme["chip"], profile["initials"], 16),
            f'<text x="100" y="46" class="hero" fill="{theme["text"]}">{esc(profile["name"])}</text>',
            f'<text x="100" y="68" class="body" fill="{theme["muted"]}">{esc(profile["title"])}</text>']
    left = PAD if compact else 100
    lines = wrap(profile["summary"], width - left - PAD, 12)
    for i, line in enumerate(lines):
        body.append(f'<text x="{left}" y="{102 + i * LINE}" class="body" fill="{theme["text"]}">{esc(line)}</text>')
    if compact:
        body[1] = body[1].replace('class="hero"', 'class="name"')
    return frame(width, 102 + len(lines) * LINE + 8, theme, "".join(body), profile["name"])


def stack_row(label, items, theme, width, y):
    compact = width < 600
    parts = [f'<text x="{PAD}" y="{y + 15}" class="small" style="font-weight:700" '
             f'fill="{theme["muted"]}">{esc(label.upper())}</text>']
    start = PAD if compact else PAD + STACK_LABEL_WIDTH
    x, y = start, y + (24 if compact else 0)
    for item in items:
        if x + text_width(item, 11) + 18 > width - PAD:
            x, y = start, y + ROW
        used, shape = pill(x, y, item, theme)
        parts.append(shape)
        x += used + 6
    return "".join(parts), y + ROW


def stack(profile, theme, width):
    body, y = [], 16
    for label, items in profile["stack"]:
        part, y = stack_row(label, items, theme, width, y)
        body.append(part)
        y += 4
    return frame(width, y + 8, theme, "".join(body), "Stack")


def link_chip(link, theme):
    width = int(text_width(link["label"], 13) + 70)
    body = (hexagon(24, 22, 14, theme["chip"], link["icon"], 9) +
            f'<text x="46" y="27" class="name" style="font-size:13px" fill="{theme["text"]}">'
            f'{esc(link["label"])}</text>')
    return frame(width, 44, theme, body, link["label"])


def write_links(profile, out_dir):
    for link in profile["links"]:
        for theme_name, theme in THEMES.items():
            path = os.path.join(out_dir, f'link-{link["name"]}-{theme_name}.svg')
            with open(path, "w", encoding="utf-8") as chip:
                chip.write(link_chip(link, theme))


def main():
    profile = json.load(open(sys.argv[1], encoding="utf-8"))
    out_dir = sys.argv[2]
    write_variants(out_dir, "hero", lambda theme, width: hero(profile, theme, width))
    write_variants(out_dir, "stack", lambda theme, width: stack(profile, theme, width))
    write_links(profile, out_dir)


if __name__ == "__main__":
    main()
