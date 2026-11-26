"""Facebook and Instagram social shots: the data helpers, the cards and the
renderers.

Produces:
  constants PLATFORMS, FORMS, KINDS, ICON_DIR, ICON_FILES, DATE_RE
  icon(platform, size)       the platform's icon, scaled, as RGBA
  like_count(n), like_icon(size), like_pill(platform, n)   a camp chip's like badge
  social_posts(sh)           the posts the shot shows, in screen order
  social_files(sh)           every file the shot draws
  social_tagged(sh)          whether any post (the outlet's too) is false or unchecked
  date_range(dates)          "20-24 OCT 2026" style range of post dates
  social_label(sh)           the header source label (voices and camps only)
  post_light(sh, k)          the phrase to light for post k
  missing_glyphs(text, fnt)  the characters a font can't draw
  card drawing               circle, card_plate, word_layout, draw_words, footer,
                             name_lines, head_row, false_line
  social_timing(sh, dur)     when each post's card rises and its words light
  post_layout, render_post   one post filling the band
  rumour_card, rumours_layout, render_rumours   rumours going round
  comments_layout, render_comments              comments under the news
  comments_hold(sh, dur)     how long a comments shot's chips stay fully on screen
  chip_layout, chip_plate    a short post as a chip
  voices_layout, render_voices                  one story, many voices
  camps_layout, render_camps                    two camps
  social_fit(sh)             raises the shot's layout error, if any
  render_social(sh, dur)     the shot's stages, by form
"""

import math
import os
import re
from collections import namedtuple
from functools import partial

from PIL import Image, ImageDraw, ImageFilter

import reel_render as R
from reel_common import BLACK, BOLD, FPS, KEEP_BOTTOM, REG, WHITE, font, frames_for, text_font, wrap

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

LIKE_FILE = "like.png"
# Wikimedia Commons "Font Awesome 5 solid thumbs-up.svg" (Font Awesome Free
# 5.2.0 by @fontawesome - https://fontawesome.com, CC BY 4.0), tinted white.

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
    post's too, the icon file of each platform shown, and the like icon when
    a post carries likes."""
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
    if any(p.get("likes") for p in posts):
        files.append(os.path.join(ICON_DIR, LIKE_FILE))
    return files


def social_tagged(sh):
    """True when any post shown has kind false or unchecked: the shot's posts,
    or the outlet's post when it carries the claim itself."""
    soc = sh.get("social") if isinstance(sh, dict) else None
    outlet = _dicts([soc.get("outlet_post")]) if isinstance(soc, dict) else []
    return any(p.get("kind") in ("false", "unchecked") for p in social_posts(sh) + outlet)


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
    """The phrase to light for post k: the shot's shared light for voices,
    otherwise the post's own light. (A camp group's light is a narration
    phrase that times when its posts' words light; social_timing.)"""
    soc = sh["social"]
    if soc.get("form") == "voices":
        return soc.get("light", "")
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


# --- the cards ---------------------------------------------------------------

INK = (17, 17, 17)            # post text and names
MUTED = (101, 103, 107)       # dates, "Translated from", the action row
RULE = (218, 221, 225)        # hairlines across a card
FALSE_RED = (196, 30, 30)     # a debunked post's FALSE line

RISE = 36                     # px a card rises as it fades in...
RISE_T = 0.35                 # ...over this many seconds
CHIP_RISE = 22                # px a chip (and a camp's name tag) rises
FIRST_IN = -0.12              # s: the first card starts rising before frame 0, so it is almost in
ALREADY_IN = -1.0             # s: a rise long before frame 0: in from the first frame
CUE_LEAD = 0.1                # s: a card on a cue starts rising this long before the cue is said
VOICE_STEP = 0.22             # s: voice k >= 1 rises this long after voice k - 1, from the cue
CAMP_STEP = 0.18              # s: a camp's chip k rises CAMP_STEP * (k + 1) after its name tag
BAND_CLEAR = 8                # the cards end this far above KEEP_BOTTOM (room for their shadow)
CARD_RADIUS = 22              # a card's corner radius

NAME_GAP, ICON_GAP = 14, 12   # px: avatar to name, name to the platform icon
NAME_MAX_LINES = 2
TRANS_SIZE, TRANS_H = 19, 34  # the "Translated from" line under a post's text...
TRANS_LH = 24                 # ...and the pitch of its lines when it wraps
FALSE_SIZE, FALSE_LH, FALSE_H = 18, 22, 40   # the FALSE line's type, line pitch, one-line height
FALSE_TEXT_X = 22             # the FALSE text starts this far right of its red dot's left edge
FALSE_AT = 12                 # a compact card's text (or translated line) to its FALSE line's rule

# A card's head row, from the card's top-left: the avatar's top-left (x, y)
# and diameter d, the name's and date's type sizes, and the platform icon's
# size; the icon's right edge sits `inset` px in from the card's right edge.
Head = namedtuple("Head", "x y d name meta icon inset")

POST_W, POST_PX = 640, 28     # the one-post card's width and side padding
POST_HEAD = Head(POST_PX - 6, 22, 64, 26, 20, 44, POST_PX)
POST_SIZES = (42, 38, 36, 34, 32, 30)
POST_SIZES_PHOTO = (30, 28, 26)
POST_PHOTO_H = (220, 560)     # the one-post photo's height range
POST_FOOT = 70                # the content's end to the card's end: the action row
POST_FALSE_AT = 66            # the content's end to the FALSE line's rule, under the action row
POST_FIT_ERROR = ("social post: the text doesn't fit above y=1030 at the smallest size; show an "
                  "excerpt (cut words marked …).")
RUMOUR_W, RUMOUR_PX, RUMOUR_GAP = 640, 24, 22
RUMOUR_HEAD = Head(20, 20, 54, 23, 18, 38, RUMOUR_PX)
FIT_ERROR = "social {}: the cards don't fit above y=1030; show shorter excerpts or fewer posts."

# Comments under the news: the outlet's post as a card showing its picture,
# its comments as chips (the voices' look) laid over the picture's lower half.
OUTLET_W, OUTLET_PX = 640, 24
OUTLET_HEAD = Head(20, 16, 48, 22, 17, 34, OUTLET_PX)
OUTLET_SIZE, OUTLET_LH = 25, 32     # the outlet's text, bold
OUTLET_GAP = 12               # the head to the text, the text (or its last line under it) to the photo
OUTLET_FOOT = 14              # the picture's bottom to the card's bottom
COMMENTS_HANG = 40            # the chips end this far under the card, when that keeps
                              # them on the picture's lower half
COMMENTS_FIT_ERROR = ("social comments: the comments don't fit over the lower half of the picture above "
                      "y=1030; show fewer or shorter comments, or an excerpt of the outlet's post "
                      "(cut words marked …).")

# A short post as a chip: the avatar at the top-left, the name and icon on the
# first row, the text under them, wrapped to at most CHIP_MAX_LINES.
CHIP_AV, CHIP_IN = 42, 14     # the avatar, inset CHIP_IN from the chip's top-left
CHIP_TEXT_X, CHIP_RIGHT = 66, 22    # the text column's left edge; the padding right of it
CHIP_NAME_SIZE, CHIP_NAME_LH = 19, 24
CHIP_ICON, CHIP_ICON_GAP = 22, 10
CHIP_SIZE, CHIP_LH = 27, 36
CHIP_FOOT = 12                # under the text, without a FALSE line
CHIP_RADIUS = 20
CHIP_MAX_LINES = 2
VOICES_W, CAMPS_W = 470, 500  # the chips' text width at most
CHIP_GAP = 10                 # between voices
VOICE_STAGGER = 26            # each voice steps this far in from its side, in turn
CAMP_CHIP_X = 64              # a camp's chips sit indented under its name tag (at x = 40)
TAG_GAP, CAMP_CHIP_GAP, CAMP_GAP = 12, 12, 30   # tag to chips; between chips; between camps
FB_BLUE, IG_RED = (8, 102, 255), (255, 48, 64)   # the like pill's badge colours
LIKE_H = 28                   # the like pill's height
LIKE_ROOM = 16                # a chip with likes is this much taller: the pill, centred on its bottom edge, reaches 14 above it
LIKE_INSET = 14               # the pill's right edge, in from the chip's right edge


def _probe():
    return ImageDraw.Draw(Image.new("RGB", (8, 8)))


def _band(sh):
    """(top, bottom) of the room the cards may take: from under the captions
    (or a run's lowest such top, _social_top) to the bottom safe area."""
    return sh.get("_social_top", R.content_top(sh)), KEEP_BOTTOM - BAND_CLEAR


def _run_shot(sh):
    """The shot as its layout places it. A shot whose list a later shot of
    its run carries on (reel_continuity) is placed as the run's last, longest
    list (_social_run), so the posts it shows sit where they stay after the
    cut; it still shows only its own posts."""
    run = sh.get("_social_run")
    return {**sh, "social": run} if run else sh


def circle(path, d):
    """The image at path, centre-cropped square and cut to a circle d across."""
    with Image.open(path) as im:
        pic = im.convert("RGB")
    s = min(pic.size)
    pic = pic.crop(((pic.width - s) // 2, (pic.height - s) // 2,
                    (pic.width + s) // 2, (pic.height + s) // 2)).resize((d, d), Image.LANCZOS)
    m = Image.new("L", (d * 4, d * 4), 0)
    ImageDraw.Draw(m).ellipse([0, 0, d * 4 - 1, d * 4 - 1], fill=255)
    out = pic.convert("RGBA")
    out.putalpha(m.resize((d, d), Image.LANCZOS))
    return out


def _rounded(w, h, radius):
    """A w x h mask of a rounded rectangle, drawn 4x and scaled down."""
    m = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 4 - 1, h * 4 - 1], radius=radius * 4, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def card_plate(w, h, radius=CARD_RADIUS):
    """A white rounded card w x h with a soft shadow: (RGBA plate, pad), the
    card's face starting pad px in from the plate's top-left."""
    pad = 26
    out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    m = _rounded(w, h, radius)
    shadow = Image.new("L", out.size, 0)
    shadow.paste(m, (pad, pad + 6))
    out.putalpha(shadow.filter(ImageFilter.GaussianBlur(8)).point(lambda v: v * 120 // 255))
    face = Image.new("RGBA", (w, h), WHITE + (255,))
    face.putalpha(m)
    out.alpha_composite(face, (pad, pad))
    return out, pad


def word_layout(d, words, light, fonts, max_w):
    """Wrap words (a list) into lines of (word, light_index or None, x, width,
    font). light: the phrase to mark (its first run of words); fonts(i) gives
    word i's font. A word wider than max_w gets a line of its own and
    overflows it: callers check (_widest)."""
    kn = [R._norm_word(w) for w in light.split()] if light else []
    start = None
    for a in range(len(words) - len(kn) + 1):
        if kn and [R._norm_word(w) for w in words[a:a + len(kn)]] == kn:
            start = a
            break
    lines, cur, x = [], [], 0.0
    for i, w in enumerate(words):
        f = fonts(i)
        wl = d.textlength(w, font=f)
        if cur and x + wl > max_w:
            lines.append(cur)
            cur, x = [], 0.0
        k = i - start if start is not None and start <= i < start + len(kn) else None
        cur.append((w, k, x, wl, f))
        x += wl + d.textlength(" ", font=f)
    return lines + ([cur] if cur else [])


def _widest(lines):
    """The widest word_layout line's width."""
    return max((ln[-1][2] + ln[-1][3] for ln in lines), default=0)


def draw_words(im, lines, x0, y0, lh, lit, ink=INK):
    """Draw word_layout lines; light words with index < lit sit on a yellow band."""
    d = ImageDraw.Draw(im)
    for n, line in enumerate(lines):
        y = y0 + n * lh
        on = [s for s in line if s[1] is not None and s[1] < lit]
        if on:
            size = on[0][4].size
            R.marker_band(im, (x0 + on[0][2] - 5, y - 2, x0 + on[-1][2] + on[-1][3] + 5, y + size * 1.22))
        for w, k, x, wl, f in line:
            d.text((x0 + x, y), w, font=f, fill=BLACK if (k is not None and k < lit) else ink)


def heart(d, x, y, s, color, width=3, fill=None):
    """A heart centred on (x, y), about s px across: outlined, or filled with
    fill when given."""
    pts = []
    for k in range(64):
        t = 2 * math.pi * k / 64
        pts.append((x + s * 16 * math.sin(t) ** 3 / 34,
                    y - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t)
                             - math.cos(4 * t)) / 34))
    if fill is not None:
        d.polygon(pts, fill=fill)
    else:
        d.line(pts + [pts[0]], fill=color, width=width, joint="curve")


def footer(im, platform, x0, y, w):
    """The action row under a rule at y: Like · Comment · Share (Facebook), or
    a heart, bubble and plane (Instagram). No counts."""
    d = ImageDraw.Draw(im)
    d.line([(x0 + 20, y), (x0 + w - 20, y)], fill=RULE, width=2)
    if platform == "facebook":
        f = font(BOLD, 20)
        for k, t in enumerate(("Like", "Comment", "Share")):
            cx = x0 + w * (k + 0.5) / 3
            d.text((cx, y + 26), t, font=f, fill=MUTED, anchor="mm")
    else:
        cy = y + 26
        heart(d, x0 + 38, cy, 30, INK)
        d.ellipse([x0 + 74, cy - 13, x0 + 100, cy + 13], outline=INK, width=3)
        d.line([(x0 + 78, cy + 9), (x0 + 74, cy + 16), (x0 + 84, cy + 12)], fill=INK, width=3)
        d.polygon([(x0 + 118, cy - 12), (x0 + 146, cy - 12), (x0 + 128, cy + 14)], outline=INK, width=3)


def name_lines(d, name, fnt, max_w):
    """The name wrapped to max_w, in at most NAME_MAX_LINES lines. Raises
    ValueError when it needs more, or has a word wider than max_w."""
    lines = wrap(d, name, fnt, max_w)
    if len(lines) > NAME_MAX_LINES or any(d.textlength(ln, font=fnt) > max_w for ln in lines):
        raise ValueError(f"the name {name!r} doesn't fit in {NAME_MAX_LINES} lines beside its "
                         "picture; cut it as an excerpt, joining the runs with \"…\".")
    return lines


def _head(d, p, x, y, d_av, name_size, meta_size, right, icon_size):
    """Where head_row puts the name and date: dict with x, font, lines, base
    (the first line's baseline), pitch, date_y and h (the head's height)."""
    nx = x + d_av + NAME_GAP
    fn = text_font(BOLD, name_size, p["name"])
    lines = name_lines(d, p["name"], fn, right - icon_size - ICON_GAP - nx)
    pitch = round(name_size * 1.2)
    base = y + d_av / 2 - 2
    date_y = base + pitch * (len(lines) - 1) + 8
    bottom = d.textbbox((nx, date_y), p["date"], font=font(REG, meta_size), anchor="lt")[3]
    return {"x": nx, "font": fn, "lines": lines, "base": base, "pitch": pitch, "date_y": date_y,
            "h": max(d_av, math.ceil(bottom - y))}


def head_row(im, p, x, y, d_av, name_size, meta_size, right, icon_size):
    """The avatar in a circle d_av across at (x, y); beside it the name in
    bold, wrapped (name_lines) in the room before the icon, with the date
    muted under it; the platform's icon at the top right, ending at x =
    right. Returns the head's height: d_av, or more when the name wraps."""
    g = _head(_probe(), p, x, y, d_av, name_size, meta_size, right, icon_size)
    R.lay(im, circle(p["avatar"], d_av), (x, y))
    R.lay(im, icon(p["platform"], icon_size), (right - icon_size, y + (d_av - icon_size) / 2))
    d = ImageDraw.Draw(im)
    for k, ln in enumerate(g["lines"]):
        d.text((g["x"], g["base"] + g["pitch"] * k), ln, font=g["font"], fill=INK, anchor="ls")
    d.text((g["x"], g["date_y"]), p["date"], font=font(REG, meta_size), fill=MUTED, anchor="lt")
    return g["h"]


def _card_head(p, hd, w):
    """_head for the head row hd of a card w wide, from the card's top-left."""
    return _head(_probe(), p, hd.x, hd.y, hd.d, hd.name, hd.meta, w - hd.inset, hd.icon)


def _draw_head(im, p, hd, w, x0, y0):
    """head_row for the head row hd of a card w wide whose face starts at (x0, y0)."""
    return head_row(im, p, x0 + hd.x, y0 + hd.y, hd.d, hd.name, hd.meta, x0 + w - hd.inset, hd.icon)


def _avatar_box(hd, x0, y0):
    """The avatar's box of head row hd on a card whose face starts at (x0, y0)."""
    return (x0 + hd.x, y0 + hd.y, x0 + hd.x + hd.d, y0 + hd.y + hd.d)


def _wrapped(text, fnt, w, error):
    """text wrapped to w; raises ValueError(error) when a word is wider than w."""
    d = _probe()
    lines = wrap(d, text, fnt, w)
    if any(d.textlength(ln, font=fnt) > w for ln in lines):
        raise ValueError(error)
    return lines


def _false_lines(who, w):
    """"FALSE: <who>" wrapped for a text column w wide. Raises ValueError when
    a word can't fit."""
    return _wrapped(f"FALSE: {who}", font(BOLD, FALSE_SIZE), w - FALSE_TEXT_X,
                    f"'debunked_by' {who!r} has a word too wide for the FALSE line on its card; "
                    "shorten it (who showed it false, and when).")


def _false_h(who, w):
    return FALSE_H + FALSE_LH * (len(_false_lines(who, w)) - 1)


def false_line(im, x, y, w, who):
    """A debunked post's closing line, for the text column x..x+w: a rule
    across the card at y, a red dot and "FALSE: <who>" in bold red, wrapped
    when long. Returns its height."""
    d = ImageDraw.Draw(im)
    d.line([(x - 8, y), (x + w + 8, y)], fill=RULE, width=2)
    d.ellipse([x, y + 14, x + 12, y + 26], fill=FALSE_RED)
    lines = _false_lines(who, w)
    for k, ln in enumerate(lines):
        d.text((x + FALSE_TEXT_X, y + 20 + FALSE_LH * k), ln, font=font(BOLD, FALSE_SIZE),
               fill=FALSE_RED, anchor="lm")
    return FALSE_H + FALSE_LH * (len(lines) - 1)


def _trans_lines(language, w):
    """"Translated from <language>" wrapped to w; [] without a language.
    Raises ValueError when a word can't fit."""
    if not language:
        return []
    return _wrapped(f"Translated from {language}", font(REG, TRANS_SIZE), w,
                    f"'translated_from' {language!r} has a word too wide for its card; give the "
                    "language's name.")


def _trans_h(language, w):
    n = len(_trans_lines(language, w))
    return TRANS_H + TRANS_LH * (n - 1) if n else 0


def _translated(im, x, y, language, w):
    """The muted "Translated from <language>" line, wrapped to w, under the
    text ending at y. Draws nothing without a language."""
    d = ImageDraw.Draw(im)
    for k, ln in enumerate(_trans_lines(language, w)):
        d.text((x, y + 6 + TRANS_LH * k), ln, font=font(REG, TRANS_SIZE), fill=MUTED)


def _per_lit(make):
    """draw(lit) -> make(lit), each lit count made once."""
    made = {}

    def draw(lit):
        if lit not in made:
            made[lit] = make(lit)
        return made[lit]
    return draw


# --- timing and stages -------------------------------------------------------

def social_timing(sh, dur):
    """When each post of social_posts moves, in shot time: [{"rise", "times"}].
    times: when each of its light words (post_light) lights: as the narration
    says them (key_times), or for a camp post all at once, when the narration
    says its group's light (_group_light_at). The words a continued shot left
    lit (_social_lit) are lit from the start. rise: when its card (or chip:
    a voice, a comment, a camp post) starts rising in (_rises); ALREADY_IN, in
    from the first frame, for the posts a continued shot already showed
    (_social_shown)."""
    lit = sh.get("_social_lit") or []
    shown = sh.get("_social_shown", 0)
    group_at = _group_light_at(sh, dur) if sh["social"].get("form") == "camps" else []
    times = []
    for k in range(len(social_posts(sh))):
        lit0 = lit[k] if k < len(lit) else 0
        light, at = post_light(sh, k), group_at[k] if k < len(group_at) else None
        times.append(R.key_times({**sh, "_statement_lit": lit0}, light, dur) if at is None
                     else [0.0 if j < lit0 else at for j in range(len(light.split()))])
    return [{"rise": ALREADY_IN if k < shown else rise, "times": tm}
            for k, (rise, tm) in enumerate(zip(_rises(sh, dur, times), times))]


def social_continues(cur, prev):
    """Whether a social shot carries on the one before it (both `social`
    blocks): the same form, and the same post (post); the same light and
    posts starting with the earlier ones (rumours, voices); the same
    outlet_post and comments starting with the earlier ones (comments);
    groups starting with the earlier groups, each whole and equal (camps)."""
    if not isinstance(cur, dict) or not isinstance(prev, dict):
        return False
    form = cur.get("form")
    if form is None or form != prev.get("form"):
        return False

    def starts(key):
        a, b = cur.get(key), prev.get(key)
        return isinstance(a, list) and isinstance(b, list) and a[:len(b)] == b

    if form == "post":
        return cur.get("post") == prev.get("post")
    if form in ("rumours", "voices"):
        return (form == "rumours" or cur.get("light") == prev.get("light")) and starts("posts")
    if form == "comments":
        return cur.get("outlet_post") == prev.get("outlet_post") and starts("comments")
    return form == "camps" and starts("groups")


def social_end(sh, dur):
    """What the shot shows on its last frame: (shown, lit). shown: how many
    leading posts have started rising in; lit: for each post, how many of its
    light words are lit (R.lit_count)."""
    last = (frames_for(dur) - 1) / FPS
    timing = social_timing(sh, dur)
    shown = 0
    for tm in timing:
        if tm["rise"] > last + 1e-9:
            break
        shown += 1
    return shown, [R.lit_count(tm["times"], dur) for tm in timing]


def _group_light_at(sh, dur):
    """For each camp post, in social_posts order, when the narration says its
    group's light, in shot time, where this shot says it (phrase_time: 0.0
    when only said before the shot starts). When it isn't said in the shot
    (only after it ends, or no word times to match), as key_times would time
    its first word: after the shot, so it doesn't light in it, or paced. None
    for a group without a light."""
    out = []
    for g in _dicts(sh["social"].get("groups")):
        light = g.get("light")
        at = None
        if isinstance(light, str) and light.split():
            at = R.phrase_time(sh, light, dur, None)
            if at is None:
                at = R.key_times({**sh, "_statement_lit": 0}, light, dur)[0]
        out += [at] * len(_dicts(g.get("posts")))
    return out


def _rises(sh, dur, times):
    """When each post's card starts rising in, by form, given each post's
    light times:
    - the first post, rumour or voice: at FIRST_IN, almost in on frame 0;
    - a later rumour: CUE_LEAD before its cue is said, or without one (or the
      cue not found) RISE_T before its first light word; never before 0;
    - a later voice: the first new one as the shot's cue is said (RISE_T
      before the shared light without it), each after it VOICE_STEP later; in
      a continued shot the first new one is the first it hadn't shown;
    - the comments: all at once, only on the shot's cue, so never before the
      narration names the post: CUE_LEAD before the cue is said in the shot
      (never before 0); at 0.0 when it was said before the shot; at dur, past
      the last frame, when it is said only after the shot ends, so they don't
      show in it (social_end) and the next shot of a run raises them. Only
      when the cue can't be timed (no word times lining up with the
      narration): RISE_T before the first comment's light, never before 0.
      The outlet's card is in from the first frame (render_comments);
    - a camp's chip k: CAMP_STEP * (k + 1) after its group starts (_camp_starts)."""
    soc = sh["social"]
    form = soc.get("form")
    posts = social_posts(sh)
    if form == "comments":
        cue = soc.get("cue") or ""
        if not _cue_timed(sh, dur):
            at = max(_first(times[0] if times else []) - RISE_T, 0.0)
        else:
            said = R.phrase_time(sh, cue, dur, None)            # None: said only after the shot ends
            at = float(dur) if said is None else max(said - CUE_LEAD, 0.0)
        return [at] * len(posts)
    if form == "camps":
        return [start + CAMP_STEP * (k + 1) for start, n in _camp_starts(sh, dur, times) for k in range(n)]
    if form == "voices":
        said = R.phrase_time(sh, soc.get("cue") or "", dur, None)
        base = said if said is not None else max(_first(times[0] if times else []) - RISE_T, 0.0)
        new = max(sh.get("_social_shown", 0), 1)          # the first voice that rises on the cue
        return [FIRST_IN] + [base + VOICE_STEP * (k - new) for k in range(1, len(posts))]
    out = [FIRST_IN]                                  # a post, rumours
    for k in range(1, len(posts)):
        said = R.phrase_time(sh, posts[k].get("cue") or "", dur, None)
        out.append(max(said - CUE_LEAD if said is not None else _first(times[k]) - RISE_T, 0.0))
    return out


def _cue_timed(sh, dur):
    """Whether a comments shot's cue can be timed: word times that line up
    with the narration, and the cue said in it (R._said_at)."""
    cue = sh["social"].get("cue") or ""
    return R._said_at(sh, [R._norm_word(w) for w in cue.split()], dur) is not None


def comments_hold(sh, dur):
    """How long a comments shot's chips are all fully on screen before its
    last frame, in seconds: 0.0 when they are still rising on it, negative
    when they never start rising in the shot (its cue is said only after the
    shot ends). None when the cue can't be timed (_rises then falls back on
    the comments' lights)."""
    if not _cue_timed(sh, dur):
        return None
    last = (frames_for(dur) - 1) / FPS
    rise = max((tm["rise"] for tm in social_timing(sh, dur)), default=ALREADY_IN)
    if rise > last + 1e-9:
        return last - rise
    return max(last - max(rise + RISE_T, 0.0), 0.0)


def _first(times):
    """When a post's first light word lights (0.0 without one)."""
    return times[0] if times else 0.0


def _camp_starts(sh, dur, times):
    """[(start, number of posts)] for each camp group, given each post's light
    times: when its name tag starts rising in. A group starts CUE_LEAD before
    its cue is said; without one (or the cue not found) the first group starts
    at FIRST_IN, and a later one RISE_T before its first post's words light
    (when the narration says the group's light). A later group never starts
    before 0."""
    out, n = [], 0
    for g_i, g in enumerate(_dicts(sh["social"].get("groups"))):
        k = len(_dicts(g.get("posts")))
        said = R.phrase_time(sh, g.get("cue") or "", dur, None)
        if said is not None:
            start = said - CUE_LEAD
        elif g_i == 0:
            start = FIRST_IN
        else:
            start = _first(times[n] if n < len(times) else []) - RISE_T
        out.append((max(start, 0.0) if g_i else start, k))
        n += k
    return out


# A laid-out piece of a shot: draw(lit) -> (plate, pad) draws it with its first
# lit light words lit, its face (w x h) at (x, y) at rest; boxes are its avatars
# and photos in frame coordinates at rest (the grain's holes).
Part = namedtuple("Part", "draw x y w h boxes")


def _timed(parts, timing, lift):
    """Pieces for _stages: parts in social_posts order, timed by social_timing."""
    return [(part, tm["rise"], tm["times"], lift) for part, tm in zip(parts, timing)]


def _stages(sh, dur, pieces):
    """The stages of a shot of parts, [(base, layer, start, holes)]. pieces:
    [(part, rise, times, lift)]: the part rises lift px into place as it fades
    in, from rise over RISE_T, and its light words light at times. The grain
    leaves out the boxes of each part a stage shows, where it shows them
    (holes)."""
    layer = R.text_layer(sh)[0]

    def placed(t):
        """(part, y offset, opacity, lit) of each part visible at t."""
        out = []
        for part, rise, times, lift in pieces:
            q = R.prog(t, rise, RISE_T)
            if q > 0:
                out.append((part, round(lift * (1 - q)), q, sum(1 for k in times if k <= t)))
        return out

    def frame(t):
        im = R.canvas(sh)
        for part, dy, q, lit in placed(t):
            plate, pad = part.draw(lit)
            R.lay(im, plate, (part.x - pad, part.y + dy - pad), q)
        return im

    def holes(t):
        return [(x0, y0 + dy, x1, y1 + dy) for part, dy, _, _ in placed(t) for x0, y0, x1, y1 in part.boxes]

    events = [k for _, _, times, _ in pieces for k in times] + [r for _, r, _, _ in pieces if r >= 0]
    windows = [(max(r, 0.0), r + RISE_T) for _, r, _, _ in pieces]
    return [(partial(frame, t), layer, t, holes(t)) for t in R.sample_times(dur, events, windows)]


# --- one post ----------------------------------------------------------------

def post_layout(sh):
    """Where the one-post card sits and how it is set, centred in the band:
    dict with size and lh (the text's), lines (word_layout), height, card (its
    frame box), photo_box (frame box, or None), photo_h, avatar_box, icon_box,
    name_x, name_lines, head_h, and the rows from the card's top photo_y,
    text_y, trans_y and end (the action row follows). Facebook: the text, then
    the photo; Instagram: the photo, then the caption after the name in bold.
    The text takes the largest size that fits (with a photo, the largest that
    leaves it POST_PHOTO_H[0] tall). Raises ValueError when none does, or when
    the name, translated line or FALSE line doesn't fit."""
    p = social_posts(sh)[0]
    top, bottom = _band(sh)
    d = _probe()
    hd = POST_HEAD
    max_w = POST_W - 2 * POST_PX
    try:
        head = _card_head(p, hd, POST_W)
        trans_h = _trans_h(p.get("translated_from"), max_w)
        tail = (POST_FALSE_AT + _false_h(p.get("debunked_by", ""), max_w) if p.get("kind") == "false"
                else POST_FOOT)
    except ValueError as e:
        raise ValueError(R.scene_tag(sh) + "social post: " + str(e)) from None
    ig = p["platform"] == "instagram"
    photo = bool(p.get("photo"))
    words = ([p["name"]] if ig else []) + p["text"].split()
    for size in POST_SIZES_PHOTO if photo else POST_SIZES:
        fr = font(REG, size)
        fb = text_font(BOLD, size, p["name"]) if ig else fr
        lh = round(size * 1.36)
        lines = word_layout(d, words, p.get("light", ""), lambda i: fb if ig and i == 0 else fr, max_w)
        fixed = hd.y + head["h"] + 18 + len(lines) * lh + trans_h + tail
        photo_h = bottom - top - fixed - 14 if photo else 0
        if _widest(lines) <= max_w and (photo_h >= POST_PHOTO_H[0] if photo else fixed <= bottom - top):
            break
    else:
        if ig and d.textlength(p["name"], font=fb) > max_w:     # it leads the caption, unbroken
            raise ValueError(R.scene_tag(sh) + f"social post: the name {p['name']!r} is wider than "
                             "the card, where it leads the caption; cut it as an excerpt, joining "
                             "the runs with \"…\".")
        raise ValueError(R.scene_tag(sh) + POST_FIT_ERROR)
    photo_h = min(photo_h, POST_PHOTO_H[1])
    h = fixed + (photo_h + 14 if photo else 0)
    y = hd.y + head["h"] + 18
    photo_y = None
    if photo and ig:
        photo_y, y = y, y + photo_h + 14
    text_y = y
    trans_y = y = y + len(lines) * lh
    y += trans_h
    if photo and not ig:
        photo_y, y = y + 14, y + 14 + photo_h
    y0 = top + (bottom - top - h) // 2
    ix, iy = 40 + POST_W - hd.inset - hd.icon, y0 + hd.y + (hd.d - hd.icon) // 2
    return {"size": size, "lh": lh, "lines": lines, "height": h, "card": (40, y0, 40 + POST_W, y0 + h),
            "photo_box": (40, y0 + photo_y, 40 + POST_W, y0 + photo_y + photo_h) if photo else None,
            "photo_h": photo_h, "avatar_box": _avatar_box(hd, 40, y0),
            "icon_box": (ix, iy, ix + hd.icon, iy + hd.icon),
            "name_x": 40 + head["x"], "name_lines": head["lines"], "head_h": head["h"],
            "photo_y": photo_y, "text_y": text_y, "trans_y": trans_y, "end": y}


def _post_draw(p, L):
    """draw(lit) -> (plate, pad) for the one-post card laid out as L. All but
    the words is drawn once, on the first call."""
    done = []
    col = POST_W - 2 * POST_PX

    def draw(lit):
        if not done:
            plate, pad = card_plate(POST_W, L["height"])
            _draw_head(plate, p, POST_HEAD, POST_W, pad, pad)
            if L["photo_box"]:
                pic = R.cover_on_keep(p["photo"], p.get("keep"), POST_W, L["photo_h"])
                plate.alpha_composite(pic.convert("RGBA"), (pad, pad + L["photo_y"]))
            _translated(plate, pad + POST_PX, pad + L["trans_y"], p.get("translated_from"), col)
            footer(plate, p["platform"], pad, pad + L["end"] + 10, POST_W)
            if p.get("kind") == "false":
                false_line(plate, pad + POST_PX, pad + L["end"] + POST_FALSE_AT, col,
                           p.get("debunked_by", ""))
            done.append((plate, pad))
        plate, pad = done[0]
        plate = plate.copy()
        draw_words(plate, L["lines"], pad + POST_PX, pad + L["text_y"], L["lh"], lit)
        return plate, pad
    return draw


def render_post(sh, dur):
    """Stages of a one-post shot: the card fills the band, in from the first
    frame, and its light words light on the voice."""
    L = post_layout(sh)
    boxes = [L["avatar_box"]] + ([L["photo_box"]] if L["photo_box"] else [])
    x0, y0, x1, y1 = L["card"]
    part = Part(_post_draw(social_posts(sh)[0], L), x0, y0, x1 - x0, y1 - y0, boxes)
    return _stages(sh, dur, _timed([part], social_timing(sh, dur), RISE))


# --- rumours going round -----------------------------------------------------

def rumour_card(p, w):
    """A compact post card w wide: the head, the text at 32 with its light
    words, the translated line, and the FALSE line on a false post. Returns
    (draw, h, boxes): draw(lit) -> (plate, pad), the card's height, and its
    avatar's box from the card's top-left. Raises ValueError when the name or
    a word doesn't fit."""
    d = _probe()
    hd, px, size = RUMOUR_HEAD, RUMOUR_PX, 32
    col = w - 2 * px
    f = font(REG, size)
    lh = round(size * 1.34)
    head = _card_head(p, hd, w)
    lines = word_layout(d, p["text"].split(), p.get("light", ""), lambda i: f, col)
    if _widest(lines) > col:
        raise ValueError(f"{p['name']}'s post has a word too wide for its card; show an excerpt "
                         "(cut words marked …).")
    false = p.get("kind") == "false"
    text_y = hd.y + head["h"] + 14
    trans_y = text_y + len(lines) * lh
    end = trans_y + _trans_h(p.get("translated_from"), col)
    h = end + (FALSE_AT + _false_h(p.get("debunked_by", ""), col) if false else 10)
    done = []

    def draw(lit):
        if not done:
            plate, pad = card_plate(w, h)
            _draw_head(plate, p, hd, w, pad, pad)
            _translated(plate, pad + px, pad + trans_y, p.get("translated_from"), col)
            if false:
                false_line(plate, pad + px, pad + end + FALSE_AT, col, p.get("debunked_by", ""))
            done.append((plate, pad))
        plate, pad = done[0]
        plate = plate.copy()
        draw_words(plate, lines, pad + px, pad + text_y, lh, lit)
        return plate, pad
    return draw, h, [_avatar_box(hd, 0, 0)]


def rumours_layout(sh):
    """The rumour cards, stacked RUMOUR_GAP apart and centred in the band
    (a run's cards: as its last list, _run_shot): [Part] in social_posts
    order. Raises ValueError when a card can't be drawn or the stack doesn't
    fit."""
    n = len(social_posts(sh))
    sh = _run_shot(sh)
    top, bottom = _band(sh)
    try:
        cards = [rumour_card(p, RUMOUR_W) for p in social_posts(sh)]
    except ValueError as e:
        raise ValueError(R.scene_tag(sh) + "social rumours: " + str(e)) from None
    total = sum(h for _, h, _ in cards) + RUMOUR_GAP * (len(cards) - 1)
    if total > bottom - top:
        raise ValueError(R.scene_tag(sh) + FIT_ERROR.format("rumours"))
    y = top + (bottom - top - total) // 2
    out = []
    for draw, h, boxes in cards:
        boxes = [(40 + x0, y + y0, 40 + x1, y + y1) for x0, y0, x1, y1 in boxes]
        out.append(Part(draw, 40, y, RUMOUR_W, h, boxes))
        y += h + RUMOUR_GAP
    return out[:n]


def render_rumours(sh, dur):
    """Stages of a rumours shot: the first card is in from the first frame;
    each later one rises as the narration reaches it; each lights its own
    words."""
    return _stages(sh, dur, _timed(rumours_layout(sh), social_timing(sh, dur), RISE))


# --- comments under the news -------------------------------------------------

def outlet_plate(o, L):
    """The outlet's post laid out as L (comments_layout), as a card: the head,
    its text in bold, the translated and FALSE lines, and its picture across
    the card, L["photo_h"] tall, cropped to its keep box. (plate, pad)."""
    col = OUTLET_W - 2 * OUTLET_PX
    plate, pad = card_plate(OUTLET_W, L["height"])
    pic = R.cover_on_keep(o["photo"], o.get("keep"), OUTLET_W, L["photo_h"]).convert("RGBA")
    face = _rounded(OUTLET_W, L["height"], CARD_RADIUS)    # the card's corners
    pic.putalpha(face.crop((0, L["photo_y"], OUTLET_W, L["photo_y"] + L["photo_h"])))
    plate.alpha_composite(pic, (pad, pad + L["photo_y"]))
    _draw_head(plate, o, OUTLET_HEAD, OUTLET_W, pad, pad)
    d = ImageDraw.Draw(plate)
    f = font(BOLD, OUTLET_SIZE)
    for k, ln in enumerate(L["text"]):
        d.text((pad + OUTLET_PX, pad + L["text_y"] + OUTLET_LH * k), ln, font=f, fill=INK)
    _translated(plate, pad + OUTLET_PX, pad + L["trans_y"], o.get("translated_from"), col)
    if L["false_y"] is not None:
        false_line(plate, pad + OUTLET_PX, pad + L["false_y"], col, o.get("debunked_by", ""))
    return plate, pad


def comments_layout(sh):
    """The outlet's post as a card showing its picture, and its comments as
    chips (text up to VOICES_W) stacked CHIP_GAP apart at the voices' x
    positions (_voice_x), laid over the picture's lower half; the card and
    the chips centred in the band as one group (a run's: placed as its last
    list, _run_shot). The picture is shown whole at the card's width when that
    fits, within POST_PHOTO_H (cropped to its keep box past it). The chips end
    COMMENTS_HANG under the card when that keeps them on the picture's lower
    half; otherwise they start at its middle. When the group doesn't fit the
    band, the picture gets shorter, down to POST_PHOTO_H[0]. dict with outlet
    (Part: the card, its avatar and picture as holes), comments ([Part] in
    social_posts order; a chip over the picture has its whole box as its
    hole), photo_box, photo_h, and the card's rows from its top
    text (lines), text_y, trans_y, false_y (None unless false), photo_y and
    height. Raises ValueError when a name, word or line doesn't fit, or with
    COMMENTS_FIT_ERROR."""
    n = len(social_posts(sh))
    sh = _run_shot(sh)
    o = sh["social"]["outlet_post"]
    posts = social_posts(sh)
    top, bottom = _band(sh)
    col = OUTLET_W - 2 * OUTLET_PX
    try:
        head = _card_head(o, OUTLET_HEAD, OUTLET_W)
        text = _wrapped(o["text"], font(BOLD, OUTLET_SIZE), col,
                        "the outlet's post has a word too wide for its card; show an excerpt "
                        "(cut words marked …).")
        trans_h = _trans_h(o.get("translated_from"), col)
        false_h = _false_h(o.get("debunked_by", ""), col) if o.get("kind") == "false" else None
        chips = [chip_layout(p, post_light(sh, k), VOICES_W) for k, p in enumerate(posts)]
    except ValueError as e:
        raise ValueError(R.scene_tag(sh) + "social comments: " + str(e)) from None
    text_y = OUTLET_HEAD.y + head["h"] + OUTLET_GAP
    trans_y = text_y + len(text) * OUTLET_LH
    end = trans_y + trans_h
    false_y = None
    if false_h is not None:
        false_y, end = end + FALSE_AT, end + FALSE_AT + false_h
    photo_y = end + OUTLET_GAP
    stack = sum(h for _, _, h in chips) + CHIP_GAP * max(len(chips) - 1, 0)
    with Image.open(o["photo"]) as im:
        iw, ih = im.size
    nat = round(OUTLET_W * ih / iw)                       # the whole picture at the card's width
    lo, hi = POST_PHOTO_H
    for ph in list(range(min(max(nat, lo), hi), lo, -2)) + [lo]:
        card_bottom = photo_y + ph + OUTLET_FOOT
        stack_top = max(photo_y + ph // 2, card_bottom + COMMENTS_HANG - stack)
        group = max(card_bottom, stack_top + stack)
        if group <= bottom - top:
            break
    else:
        raise ValueError(R.scene_tag(sh) + COMMENTS_FIT_ERROR)
    y0 = top + (bottom - top - group) // 2
    L = {"text": text, "text_y": text_y, "trans_y": trans_y, "false_y": false_y, "photo_y": photo_y,
         "photo_h": ph, "height": card_bottom,
         "photo_box": (40, y0 + photo_y, 40 + OUTLET_W, y0 + photo_y + ph)}
    L["outlet"] = Part(_per_lit(lambda lit: outlet_plate(o, L)), 40, y0, OUTLET_W, card_bottom,
                       [_avatar_box(OUTLET_HEAD, 40, y0), L["photo_box"]])
    y, parts = y0 + stack_top, []
    for k, (p, (lines, w, h)) in enumerate(zip(posts, chips)):
        part = _chip_part(p, lines, w, h, _voice_x(k, w), y)
        # A chip starting above the picture's bottom lies over it, and the picture is a grain
        # hole: the whole chip is one too, so no grain seam crosses its face.
        if y < L["photo_box"][3]:
            part = part._replace(boxes=[(part.x, y, part.x + w, y + h)])
        parts.append(part)
        y += h + CHIP_GAP
    L["comments"] = parts[:n]
    return L


def render_comments(sh, dur):
    """Stages of a comments shot: the outlet's card is in from the first
    frame, its picture whole until the chips rise in over its lower half, all
    together on the shot's cue (_rises); each chip lights its own words."""
    L = comments_layout(sh)
    return _stages(sh, dur, [(L["outlet"], ALREADY_IN, [], 0)]
                   + _timed(L["comments"], social_timing(sh, dur), CHIP_RISE))


# --- chips: many voices and two camps ----------------------------------------

def like_count(n):
    """A like count written short, truncated and never rounded up: 845, 1.2K,
    12K, 1M, 25M."""
    for div, unit in ((1000000, "M"), (1000, "K")):
        if n >= div:
            tenths = n * 10 // div
            return f"{tenths // 10}{unit}" if tenths >= 100 or tenths % 10 == 0 else f"{tenths / 10}{unit}"
    return str(n)


def like_icon(size):
    """The like thumb scaled to size x size, tinted white: white through the
    scaled icon's alpha, exactly (RGBA). Cached."""
    key = ("like", size)
    if key not in _icons:
        src = Image.open(os.path.join(ICON_DIR, LIKE_FILE)).convert("RGBA").resize((size, size), Image.LANCZOS)
        im = Image.new("RGBA", src.size, WHITE + (255,))
        im.putalpha(src.getchannel("A"))
        _icons[key] = im
    return _icons[key]


def like_pill(platform, n):
    """The reaction pill LIKE_H tall (RGBA): None for 0 likes. A white rounded
    pill with a hairline border holding the platform's badge (a blue circle
    with a white thumb, or a red heart) and the count."""
    if not n:
        return None
    f = font(BOLD, 16)
    txt = like_count(n)
    tw = math.ceil(_probe().textlength(txt, font=f))
    w = 10 + 20 + 6 + tw + 12
    pill = Image.new("RGBA", (w, LIKE_H), (0, 0, 0, 0))
    pill.paste(RULE + (255,), (0, 0), _rounded(w, LIKE_H, LIKE_H // 2))
    pill.paste(WHITE + (255,), (1, 1), _rounded(w - 2, LIKE_H - 2, LIKE_H // 2 - 1))
    k = 4
    badge = Image.new("RGBA", (20 * k, 20 * k), (0, 0, 0, 0))
    bd = ImageDraw.Draw(badge)
    if platform == "facebook":
        bd.ellipse([0, 0, 20 * k - 1, 20 * k - 1], fill=FB_BLUE + (255,))
    else:
        heart(bd, 10 * k, 10 * k + 1 * k, 18 * k, IG_RED, fill=IG_RED + (255,))
    badge = badge.resize((20, 20), Image.LANCZOS)
    pill.alpha_composite(badge, (10, (LIKE_H - 20) // 2))
    if platform == "facebook":
        pill.alpha_composite(like_icon(12), (14, (LIKE_H - 12) // 2))
    ImageDraw.Draw(pill).text((10 + 20 + 6, LIKE_H // 2), txt, font=f, fill=MUTED, anchor="lm")
    return pill


def _chip_rows(p, cw, n):
    """Where a chip's rows sit, from its top-left, for a text column cw wide
    holding n lines of text: dict with name_font, names (name_lines), text_y,
    trans_y, false_y (None unless false) and h."""
    d = _probe()
    fn = text_font(BOLD, CHIP_NAME_SIZE, p["name"])
    names = name_lines(d, p["name"], fn, cw - CHIP_ICON_GAP - CHIP_ICON)
    text_y = CHIP_IN + CHIP_NAME_LH * len(names) + 6
    trans_y = text_y + n * CHIP_LH
    end = trans_y + _trans_h(p.get("translated_from"), cw)
    false_y = end + FALSE_AT if p.get("kind") == "false" else None
    h = end + CHIP_FOOT if false_y is None else false_y + _false_h(p.get("debunked_by", ""), cw)
    h += LIKE_ROOM if p.get("likes") else 0
    return {"name_font": fn, "names": names, "text_y": text_y, "trans_y": trans_y, "false_y": false_y,
            "h": h}


def chip_layout(p, light, max_w):
    """A short post as a chip, its text wrapped to max_w with light marked:
    (lines, w, h), lines from word_layout. The chip is as wide as its widest
    row (name and icon, text, translated line, FALSE line, each wrapped to
    max_w), plus the avatar's column and padding. Raises ValueError when the
    text needs more than CHIP_MAX_LINES lines, or a name, word or line doesn't
    fit."""
    d = _probe()
    fc = font(REG, CHIP_SIZE)
    lines = word_layout(d, p["text"].split(), light, lambda i: fc, max_w)
    if _widest(lines) > max_w:
        raise ValueError(f"{p['name']}'s post has a word too wide for its chip; show an excerpt "
                         "(cut words marked …).")
    if len(lines) > CHIP_MAX_LINES:
        raise ValueError(f"{p['name']}'s post needs {len(lines)} lines on its chip; at most "
                         f"{CHIP_MAX_LINES}. Show an excerpt (cut words marked …).")
    fn = text_font(BOLD, CHIP_NAME_SIZE, p["name"])
    rows = [_widest(lines)]
    rows += [d.textlength(ln, font=fn) + CHIP_ICON_GAP + CHIP_ICON
             for ln in name_lines(d, p["name"], fn, max_w - CHIP_ICON_GAP - CHIP_ICON)]
    rows += [d.textlength(ln, font=font(REG, TRANS_SIZE))
             for ln in _trans_lines(p.get("translated_from"), max_w)]
    if p.get("kind") == "false":
        rows += [FALSE_TEXT_X + d.textlength(ln, font=font(BOLD, FALSE_SIZE))
                 for ln in _false_lines(p.get("debunked_by", ""), max_w)]
    cw = math.ceil(max(rows))
    return lines, cw + CHIP_TEXT_X + CHIP_RIGHT, _chip_rows(p, cw, len(lines))["h"]


def chip_plate(p, lines, w, h, lit):
    """The chip laid out by chip_layout, its first lit light words lit:
    (plate, pad). The avatar at the top-left; the name in bold with the
    platform's icon after it; the text; the translated and FALSE lines."""
    cw = w - CHIP_TEXT_X - CHIP_RIGHT
    r = _chip_rows(p, cw, len(lines))
    plate, pad = card_plate(w, h, radius=CHIP_RADIUS)
    R.lay(plate, circle(p["avatar"], CHIP_AV), (pad + CHIP_IN, pad + CHIP_IN))
    x = pad + CHIP_TEXT_X
    d = ImageDraw.Draw(plate)
    for k, ln in enumerate(r["names"]):
        d.text((x, pad + CHIP_IN + CHIP_NAME_LH * k), ln, font=r["name_font"], fill=INK)
    ix = x + d.textlength(r["names"][-1], font=r["name_font"]) + CHIP_ICON_GAP
    iy = pad + CHIP_IN - 1 + CHIP_NAME_LH * (len(r["names"]) - 1)     # after the name's last line
    R.lay(plate, icon(p["platform"], CHIP_ICON), (ix, iy))
    draw_words(plate, lines, x, pad + r["text_y"], CHIP_LH, lit)
    _translated(plate, x, pad + r["trans_y"], p.get("translated_from"), cw)
    if r["false_y"] is not None:
        false_line(plate, x, pad + r["false_y"], cw, p.get("debunked_by", ""))
    pill = like_pill(p["platform"], p.get("likes"))
    if pill is not None:
        R.lay(plate, pill, (pad + w - LIKE_INSET - pill.width, pad + h - LIKE_H // 2))
    return plate, pad


def _chip_part(p, lines, w, h, x, y):
    """A chip laid out by chip_layout as a Part at (x, y)."""
    return Part(_per_lit(partial(chip_plate, p, lines, w, h)), x, y, w, h,
                [(x + CHIP_IN, y + CHIP_IN, x + CHIP_IN + CHIP_AV, y + CHIP_IN + CHIP_AV)])


def _voice_x(k, w):
    """Where chip k of a stack of voices (or comments), w wide, starts:
    alternating left and right in x 40-680, each stepping in VOICE_STAGGER px
    from its side in turn."""
    return 40 + VOICE_STAGGER * (k % 3) if k % 2 == 0 else 680 - w - VOICE_STAGGER * ((k + 1) % 3)


def voices_layout(sh):
    """The voices as chips (text up to VOICES_W), stacked CHIP_GAP apart and
    centred in the band (a run's chips: as its last list, _run_shot),
    alternating left and right (_voice_x): [Part] in social_posts order.
    Raises ValueError when a chip can't be drawn or the stack doesn't fit."""
    n = len(social_posts(sh))
    sh = _run_shot(sh)
    top, bottom = _band(sh)
    posts = social_posts(sh)
    try:
        chips = [chip_layout(p, post_light(sh, k), VOICES_W) for k, p in enumerate(posts)]
    except ValueError as e:
        raise ValueError(R.scene_tag(sh) + "social voices: " + str(e)) from None
    total = sum(h for _, _, h in chips) + CHIP_GAP * (len(chips) - 1)
    if total > bottom - top:
        raise ValueError(R.scene_tag(sh) + FIT_ERROR.format("voices"))
    y = top + (bottom - top - total) // 2
    out = []
    for k, (p, (lines, w, h)) in enumerate(zip(posts, chips)):
        out.append(_chip_part(p, lines, w, h, _voice_x(k, w), y))
        y += h + CHIP_GAP
    return out[:n]


def render_voices(sh, dur):
    """Stages of a voices shot: the first chip is in from the first frame; the
    rest pop in one after another from the shot's cue; the shared light words
    light in every chip at once, on the voice."""
    return _stages(sh, dur, _timed(voices_layout(sh), social_timing(sh, dur), CHIP_RISE))


def _pill_gap(p):
    """The room a chip's like pill takes under it, past the chip's bottom edge."""
    return LIKE_H // 2 if p.get("likes") else 0


def camps_layout(sh):
    """The two camps stacked CAMP_GAP apart and centred in the band: each
    group's name tag (R.name_tag of its label) at x = 40 and its chips (text
    up to CAMPS_W) under it at x = CAMP_CHIP_X. dict with tags ([Part], one per
    group) and chips ([Part] in social_posts order). Raises ValueError when a
    label, name or word doesn't fit, or the groups don't."""
    top, bottom = _band(sh)
    groups, k = [], 0
    try:
        for g_i, g in enumerate(_dicts(sh["social"].get("groups"))):
            label = g.get("label")
            if not isinstance(label, str) or not label.strip():
                raise ValueError(f"group {g_i + 1} needs a 'label': what that side said, for its name tag.")
            if 40 + R.name_tag_width(label) > 680:
                raise ValueError(f"group {g_i + 1}'s label {label!r} is too wide for its name tag; "
                                 "shorten it.")
            chips = []
            for p in _dicts(g.get("posts")):
                chips.append((p,) + chip_layout(p, post_light(sh, k), CAMPS_W))
                k += 1
            groups.append((R.name_tag(label), chips))
    except ValueError as e:
        raise ValueError(R.scene_tag(sh) + "social camps: " + str(e)) from None
    heights = [tag.height + TAG_GAP + sum(c[3] + _pill_gap(c[0]) for c in chips)
               + CAMP_CHIP_GAP * max(len(chips) - 1, 0) for tag, chips in groups]
    total = sum(heights) + CAMP_GAP * (len(groups) - 1)
    if total > bottom - top:
        raise ValueError(R.scene_tag(sh) + FIT_ERROR.format("camps"))
    y = top + (bottom - top - total) // 2
    tags, parts = [], []
    for (tag, chips), gh in zip(groups, heights):
        tags.append(Part(lambda lit, tag=tag: (tag, 0), 40, y, tag.width, tag.height, []))
        cy = y + tag.height + TAG_GAP
        for p, lines, w, h in chips:
            parts.append(_chip_part(p, lines, w, h, CAMP_CHIP_X, cy))
            cy += h + CAMP_CHIP_GAP + _pill_gap(p)
        y += gh + CAMP_GAP
    return {"tags": tags, "chips": parts}


def render_camps(sh, dur):
    """Stages of a camps shot: each group's name tag rises in when the group
    starts (_camp_starts), its chips CAMP_STEP after each other; each chip
    lights its own words, all of a group's at once, when the narration says
    the group's light."""
    L = camps_layout(sh)
    timing = social_timing(sh, dur)
    shown = sh.get("_social_shown", 0)
    pieces, n = [], 0
    for tag, (start, k) in zip(L["tags"], _camp_starts(sh, dur, [tm["times"] for tm in timing])):
        pieces.append((tag, ALREADY_IN if n < shown else start, [], CHIP_RISE))
        n += k
    return _stages(sh, dur, pieces + _timed(L["chips"], timing, CHIP_RISE))


# --- dispatch ----------------------------------------------------------------

LAYOUTS = {"post": post_layout, "rumours": rumours_layout, "comments": comments_layout,
           "voices": voices_layout, "camps": camps_layout}
RENDERERS = {"post": render_post, "rumours": render_rumours, "comments": render_comments,
             "voices": render_voices, "camps": render_camps}


def social_fit(sh):
    """Lay the shot out; raises its layout's ValueError (naming the shot) when
    it doesn't fit."""
    LAYOUTS[sh["social"]["form"]](sh)


def render_social(sh, dur):
    """The stages of a social shot, [(base, layer, start, holes)], by form."""
    return RENDERERS[sh["social"]["form"]](sh, dur)
