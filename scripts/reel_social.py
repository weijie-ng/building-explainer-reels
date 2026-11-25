"""Facebook and Instagram social shots: the data helpers.

Produces:
  constants PLATFORMS, FORMS, KINDS, ICON_DIR, ICON_FILES, DATE_RE
  icon(platform, size)       the platform's icon, scaled, as RGBA
  social_posts(sh)           the posts the shot shows, in screen order
  social_files(sh)           every file the shot draws
  social_tagged(sh)          whether any post is false or unchecked
  date_range(dates)          "20-24 OCT 2026" style range of post dates
  social_label(sh)           the header source label (voices and camps only)
  post_light(sh, k)          the phrase to light for post k
  missing_glyphs(text, fnt)  the characters a font can't draw
"""

import os
import re

from PIL import Image

PLATFORMS = ("facebook", "instagram")
FORMS = ("post", "rumours", "comments", "voices", "camps")
KINDS = ("opinion", "false", "unchecked")

ICON_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "icons")
# Facebook: Wikimedia Commons "2023 Facebook icon.svg". Instagram: Wikimedia
# Commons "Instagram Glyph Gradient RGB logo.svg" (Meta brand resources).
# Both are public domain and both are Meta trademarks: used unaltered (scaled
# only) and only on social cards, for the post's own platform.
ICON_FILES = {"facebook": "facebook.png", "instagram": "instagram.png"}

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DATE_RE = re.compile(r"^(\d{1,2}) (%s) (\d{4})$" % "|".join(MONTHS))

_icons = {}


def icon(platform, size):
    """The platform's icon scaled to size x size (LANCZOS), as RGBA. Cached."""
    key = (platform, size)
    if key not in _icons:
        im = Image.open(os.path.join(ICON_DIR, ICON_FILES[platform])).convert("RGBA")
        _icons[key] = im.resize((size, size), Image.LANCZOS)
    return _icons[key]


def _dicts(items):
    """The dict entries of a list; anything else gives []."""
    return [p for p in items if isinstance(p, dict)] if isinstance(items, list) else []


def social_posts(sh):
    """The posts the shot shows, in screen order: the post for a post, the
    posts for rumours and voices, the comments for comments (the outlet's
    post isn't counted), each group's posts in turn for camps. Malformed
    input gives []; entries that aren't dicts are skipped."""
    soc = sh.get("social") if isinstance(sh, dict) else None
    if not isinstance(soc, dict):
        return []
    form = soc.get("form")
    if form == "post":
        return _dicts([soc.get("post")])
    if form in ("rumours", "voices"):
        return _dicts(soc.get("posts"))
    if form == "comments":
        return _dicts(soc.get("comments"))
    if form == "camps":
        return [p for g in _dicts(soc.get("groups")) for p in _dicts(g.get("posts"))]
    return []


def social_files(sh):
    """Every file the shot draws: each post's avatar and photo, the outlet
    post's too, and the icon file of each platform shown."""
    soc = sh.get("social") if isinstance(sh, dict) else None
    outlet = _dicts([soc.get("outlet_post")]) if isinstance(soc, dict) else []
    posts = social_posts(sh) + outlet
    files = []
    for p in posts:
        for key in ("avatar", "photo"):
            if p.get(key) and p[key] not in files:
                files.append(p[key])
    for plat in PLATFORMS:
        if any(p.get("platform") == plat for p in posts):
            files.append(os.path.join(ICON_DIR, ICON_FILES[plat]))
    return files


def social_tagged(sh):
    """True when any post shown has kind false or unchecked."""
    return any(p.get("kind") in ("false", "unchecked") for p in social_posts(sh))


def date_range(dates):
    """The dates as one label: "22 OCT 2026", "20-24 OCT 2026" (same month),
    "28 SEP - 3 OCT 2026" (same year), else "30 DEC 2025 - 2 JAN 2026".
    Days have no leading zero."""
    ds = sorted((int(y), MONTHS.index(m), int(d))
                for d, m, y in (DATE_RE.match(s).groups() for s in dates))
    (y0, m0, d0), (y1, m1, d1) = ds[0], ds[-1]
    a, b = f"{d0} {MONTHS[m0].upper()} {y0}", f"{d1} {MONTHS[m1].upper()} {y1}"
    if ds[0] == ds[-1]:
        return a
    if (y0, m0) == (y1, m1):
        return f"{d0}–{b}"
    if y0 == y1:
        return f"{d0} {MONTHS[m0].upper()} – {b}"
    return f"{a} – {b}"


def social_label(sh):
    """The header source label for voices and camps, such as "FACEBOOK AND
    INSTAGRAM • 20–24 OCT 2026". "" for other forms and for malformed input."""
    soc = sh.get("social") if isinstance(sh, dict) else None
    if not isinstance(soc, dict) or soc.get("form") not in ("voices", "camps"):
        return ""
    posts = social_posts(sh)
    dates = [p.get("date") for p in posts]
    if not posts or not all(isinstance(d, str) and DATE_RE.match(d) for d in dates):
        return ""
    names = [p.upper() for p in PLATFORMS if any(q.get("platform") == p for q in posts)]
    return " AND ".join(names) + " • " + date_range(dates) if names else ""


def post_light(sh, k):
    """The phrase to light for post k: the shot's light for voices, the
    group's light for camps, otherwise the post's own light."""
    soc = sh["social"]
    if soc.get("form") == "voices":
        return soc.get("light", "")
    if soc.get("form") == "camps":
        n = 0
        for g in soc["groups"]:
            n += len(g["posts"])
            if k < n:
                return g.get("light", "")
        return ""
    return social_posts(sh)[k].get("light", "")


def missing_glyphs(text, fnt):
    """The characters fnt can't draw, in order, without repeats. A character
    has no glyph when it renders the same as the font's .notdef."""
    nodef = fnt.getmask("\U0010FFFD")
    bad = []
    for ch in text:
        if ch.isspace() or ch in bad:
            continue
        m = fnt.getmask(ch)
        if m.size == nodef.size and bytes(m) == bytes(nodef):
            bad.append(ch)
    return bad
