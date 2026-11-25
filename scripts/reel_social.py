"""Facebook and Instagram social shots: the data helpers, the cards and the
renderers.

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
  card drawing               circle, card_plate, word_layout, draw_words, footer,
                             name_lines, head_row, false_line
  social_timing(sh, dur)     when each post's card rises and its words light
  post_layout, render_post   one post filling the band
  rumour_card, rumours_layout, render_rumours   rumours going round
  social_fit(sh)             raises the shot's layout error, if any
  render_social(sh, dur)     the shot's stages, by form
"""

import math
import os
import re
from functools import partial

from PIL import Image, ImageDraw, ImageFilter

import reel_render as R
from reel_common import BLACK, BOLD, KEEP_BOTTOM, REG, WHITE, font, text_font, wrap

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
        for g in _dicts(soc.get("groups")):      # the same posts social_posts walks
            n += len(_dicts(g.get("posts")))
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


# --- the cards ---------------------------------------------------------------

INK = (17, 17, 17)            # post text and names
MUTED = (101, 103, 107)       # dates, "Translated from", the action row
RULE = (218, 221, 225)        # hairlines across a card
FALSE_RED = (196, 30, 30)     # a debunked post's FALSE line

RISE = 36                     # px a card rises as it fades in...
RISE_T = 0.35                 # ...over this many seconds
FIRST_IN = -0.12              # s: the first card starts rising before frame 0, so it is almost in
CUE_LEAD = 0.1                # s: a card on a cue starts rising this long before the cue is said
BAND_CLEAR = 8                # the cards end this far above KEEP_BOTTOM (room for their shadow)

NAME_GAP, ICON_GAP = 14, 12   # px: avatar to name, name to the platform icon
NAME_MAX_LINES = 2
TRANS_SIZE, TRANS_H = 19, 34  # the "Translated from" line under a post's text
FALSE_SIZE, FALSE_LH, FALSE_H = 18, 22, 40   # the FALSE line's type, line pitch, one-line height
FALSE_TEXT_X = 22             # the FALSE text starts this far right of its red dot's left edge

POST_W, POST_PX = 640, 28     # the one-post card's width and side padding
POST_SIZES = (42, 38, 36, 34, 32, 30)
POST_SIZES_PHOTO = (30, 28, 26)
POST_PHOTO_H = (220, 560)     # the one-post photo's height range
POST_FOOT = 70                # the content's end to the card's end: the action row
POST_FALSE_AT = 66            # the content's end to the FALSE line's rule, under the action row
POST_FIT_ERROR = ("social post: the text doesn't fit above y=1030 at the smallest size; show an "
                  "excerpt (cut words marked …).")
RUMOUR_W, RUMOUR_GAP = 640, 22
RUMOURS_FIT_ERROR = ("social rumours: the cards don't fit above y=1030; show shorter excerpts or "
                     "fewer posts.")


def _probe():
    return ImageDraw.Draw(Image.new("RGB", (8, 8)))


def _band(sh):
    """(top, bottom) of the room the cards may take."""
    return R.content_top(sh), KEEP_BOTTOM - BAND_CLEAR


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


def card_plate(w, h, radius=22):
    """A white rounded card w x h with a soft shadow: (RGBA plate, pad), the
    card's face starting pad px in from the plate's top-left."""
    pad = 26
    out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    m = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 4 - 1, h * 4 - 1], radius=radius * 4, fill=255)
    m = m.resize((w, h), Image.LANCZOS)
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


def heart(d, x, y, s, color, width=3):
    """An outlined heart centred on (x, y), about s px across."""
    pts = []
    for k in range(64):
        t = 2 * math.pi * k / 64
        pts.append((x + s * 16 * math.sin(t) ** 3 / 34,
                    y - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t)
                             - math.cos(4 * t)) / 34))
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


def _false_lines(who, w):
    return wrap(_probe(), f"FALSE: {who}", font(BOLD, FALSE_SIZE), w - FALSE_TEXT_X)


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


def _translated(im, x, y, language):
    """The muted "Translated from <language>" line, under the text ending at y."""
    ImageDraw.Draw(im).text((x, y + 6), f"Translated from {language}", font=font(REG, TRANS_SIZE),
                            fill=MUTED)


# --- timing and stages -------------------------------------------------------

def social_timing(sh, dur):
    """When each post of social_posts moves, in shot time: [{"rise", "times"}].
    times: when each of its light words lights (key_times); the words a
    continued shot left lit (_social_lit) are lit from the start. rise: when
    its card starts rising in; -1.0, in from the first frame, for the posts a
    continued shot already showed (_social_shown). Otherwise the first card
    starts at FIRST_IN, almost in on frame 0; a later rumour starts CUE_LEAD
    before its cue is said, or without one RISE_T before its first light word,
    never before 0."""
    form = sh["social"].get("form")
    lit = sh.get("_social_lit") or []
    shown = sh.get("_social_shown", 0)
    out = []
    for k, p in enumerate(social_posts(sh)):
        lit0 = lit[k] if k < len(lit) else 0
        times = R.key_times({**sh, "_statement_lit": lit0}, post_light(sh, k), dur)
        if k < shown:
            rise = -1.0
        elif form == "rumours" and k > 0:
            said = R.phrase_time(sh, p.get("cue") or "", dur, None)
            first = times[0] if times else 0.0
            rise = max(said - CUE_LEAD if said is not None else first - RISE_T, 0.0)
        else:
            rise = FIRST_IN
        out.append({"rise": rise, "times": times})
    return out


def _stages(sh, dur, cards):
    """The stages of a shot of cards, [(draw, y, boxes)] in social_posts order:
    draw(lit) -> (plate, pad) draws the card (its face at x = 40) with its
    first lit words lit, y is its top at rest, and boxes are its avatar and
    photo in frame coordinates at rest. Each card rises in from its
    social_timing rise; the grain leaves out the boxes of each card a stage
    shows, where it shows them (holes)."""
    layer = R.text_layer(sh)[0]
    timing = social_timing(sh, dur)

    def placed(t):
        """(draw, y, boxes, opacity, lit) of each card visible at t."""
        out = []
        for (draw, y, boxes), tm in zip(cards, timing):
            q = R.prog(t, tm["rise"], RISE_T)
            if q > 0:
                dy = round(RISE * (1 - q))
                out.append((draw, y + dy, [(x0, y0 + dy, x1, y1 + dy) for x0, y0, x1, y1 in boxes],
                            q, sum(1 for k in tm["times"] if k <= t)))
        return out

    def frame(t):
        im = R.canvas(sh)
        for draw, y, _, q, lit in placed(t):
            plate, pad = draw(lit)
            R.lay(im, plate, (40 - pad, y - pad), q)
        return im

    def holes(t):
        return [b for _, _, boxes, _, _ in placed(t) for b in boxes]

    events = [k for tm in timing for k in tm["times"]] + [tm["rise"] for tm in timing if tm["rise"] >= 0]
    windows = [(max(tm["rise"], 0.0), tm["rise"] + RISE_T) for tm in timing]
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
    the name doesn't fit."""
    p = social_posts(sh)[0]
    top, bottom = _band(sh)
    d = _probe()
    ax, ay = POST_PX - 6, 22                  # the avatar, from the card's top-left
    try:
        head = _head(d, p, ax, ay, 64, 26, 20, POST_W - POST_PX, 44)
    except ValueError as e:
        raise ValueError(R.scene_tag(sh) + "social post: " + str(e)) from None
    ig = p["platform"] == "instagram"
    photo = bool(p.get("photo"))
    words = ([p["name"]] if ig else []) + p["text"].split()
    max_w = POST_W - 2 * POST_PX
    trans_h = TRANS_H if p.get("translated_from") else 0
    tail = (POST_FALSE_AT + _false_h(p.get("debunked_by", ""), max_w) if p.get("kind") == "false"
            else POST_FOOT)
    for size in POST_SIZES_PHOTO if photo else POST_SIZES:
        fr = font(REG, size)
        fb = text_font(BOLD, size, p["name"]) if ig else fr
        lh = round(size * 1.36)
        lines = word_layout(d, words, p.get("light", ""), lambda i: fb if ig and i == 0 else fr, max_w)
        fixed = ay + head["h"] + 18 + len(lines) * lh + trans_h + tail
        photo_h = bottom - top - fixed - 14 if photo else 0
        if _widest(lines) <= max_w and (photo_h >= POST_PHOTO_H[0] if photo else fixed <= bottom - top):
            break
    else:
        raise ValueError(R.scene_tag(sh) + POST_FIT_ERROR)
    photo_h = min(photo_h, POST_PHOTO_H[1])
    h = fixed + (photo_h + 14 if photo else 0)
    y = ay + head["h"] + 18
    photo_y = None
    if photo and ig:
        photo_y, y = y, y + photo_h + 14
    text_y = y
    trans_y = y = y + len(lines) * lh
    y += trans_h
    if photo and not ig:
        photo_y, y = y + 14, y + 14 + photo_h
    y0 = top + (bottom - top - h) // 2
    return {"size": size, "lh": lh, "lines": lines, "height": h, "card": (40, y0, 40 + POST_W, y0 + h),
            "photo_box": (40, y0 + photo_y, 40 + POST_W, y0 + photo_y + photo_h) if photo else None,
            "photo_h": photo_h, "avatar_box": (40 + ax, y0 + ay, 40 + ax + 64, y0 + ay + 64),
            "icon_box": (40 + POST_W - POST_PX - 44, y0 + ay + 10, 40 + POST_W - POST_PX, y0 + ay + 54),
            "name_x": 40 + head["x"], "name_lines": head["lines"], "head_h": head["h"],
            "photo_y": photo_y, "text_y": text_y, "trans_y": trans_y, "end": y}


def _post_draw(p, L):
    """draw(lit) -> (plate, pad) for the one-post card laid out as L. All but
    the words is drawn once, on the first call."""
    done = []

    def draw(lit):
        if not done:
            plate, pad = card_plate(POST_W, L["height"])
            head_row(plate, p, pad + POST_PX - 6, pad + 22, 64, 26, 20, pad + POST_W - POST_PX, 44)
            if L["photo_box"]:
                pic = R.cover_on_keep(p["photo"], p.get("keep"), POST_W, L["photo_h"])
                plate.alpha_composite(pic.convert("RGBA"), (pad, pad + L["photo_y"]))
            if p.get("translated_from"):
                _translated(plate, pad + POST_PX, pad + L["trans_y"], p["translated_from"])
            footer(plate, p["platform"], pad, pad + L["end"] + 10, POST_W)
            if p.get("kind") == "false":
                false_line(plate, pad + POST_PX, pad + L["end"] + POST_FALSE_AT, POST_W - 2 * POST_PX,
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
    return _stages(sh, dur, [(_post_draw(social_posts(sh)[0], L), L["card"][1], boxes)])


# --- rumours going round -----------------------------------------------------

def rumour_card(p, w):
    """A compact post card w wide: the head, the text at 32 with its light
    words, the translated line, and the FALSE line on a false post. Returns
    (draw, h, boxes): draw(lit) -> (plate, pad), the card's height, and its
    avatar's box from the card's top-left. Raises ValueError when the name or
    a word doesn't fit."""
    d = _probe()
    px, size, d_av = 24, 32, 54
    ax, ay = px - 4, 20
    f = font(REG, size)
    lh = round(size * 1.34)
    head = _head(d, p, ax, ay, d_av, 23, 18, w - px, 38)
    lines = word_layout(d, p["text"].split(), p.get("light", ""), lambda i: f, w - 2 * px)
    if _widest(lines) > w - 2 * px:
        raise ValueError(f"{p['name']}'s post has a word too wide for its card; show an excerpt "
                         "(cut words marked …).")
    false = p.get("kind") == "false"
    text_y = ay + head["h"] + 14
    trans_y = text_y + len(lines) * lh
    end = trans_y + (TRANS_H if p.get("translated_from") else 0)
    h = end + (12 + _false_h(p.get("debunked_by", ""), w - 2 * px) if false else 10)
    done = []

    def draw(lit):
        if not done:
            plate, pad = card_plate(w, h)
            head_row(plate, p, pad + ax, pad + ay, d_av, 23, 18, pad + w - px, 38)
            if p.get("translated_from"):
                _translated(plate, pad + px, pad + trans_y, p["translated_from"])
            if false:
                false_line(plate, pad + px, pad + end + 12, w - 2 * px, p.get("debunked_by", ""))
            done.append((plate, pad))
        plate, pad = done[0]
        plate = plate.copy()
        draw_words(plate, lines, pad + px, pad + text_y, lh, lit)
        return plate, pad
    return draw, h, [(ax, ay, ax + d_av, ay + d_av)]


def rumours_layout(sh):
    """The rumour cards, stacked RUMOUR_GAP apart and centred in the band:
    [(draw, y, boxes)] with boxes in frame coordinates. Raises ValueError when
    a card can't be drawn or the stack doesn't fit."""
    top, bottom = _band(sh)
    try:
        cards = [rumour_card(p, RUMOUR_W) for p in social_posts(sh)]
    except ValueError as e:
        raise ValueError(R.scene_tag(sh) + "social rumours: " + str(e)) from None
    total = sum(h for _, h, _ in cards) + RUMOUR_GAP * (len(cards) - 1)
    if total > bottom - top:
        raise ValueError(R.scene_tag(sh) + RUMOURS_FIT_ERROR)
    y = top + (bottom - top - total) // 2
    out = []
    for draw, h, boxes in cards:
        out.append((draw, y, [(40 + x0, y + y0, 40 + x1, y + y1) for x0, y0, x1, y1 in boxes]))
        y += h + RUMOUR_GAP
    return out


def render_rumours(sh, dur):
    """Stages of a rumours shot: the first card is in from the first frame;
    each later one rises as the narration reaches it; each lights its own
    words."""
    return _stages(sh, dur, rumours_layout(sh))


# --- dispatch ----------------------------------------------------------------

LAYOUTS = {"post": post_layout, "rumours": rumours_layout}
RENDERERS = {"post": render_post, "rumours": render_rumours}


def social_fit(sh):
    """Lay the shot out; raises its layout's ValueError (naming the shot) when
    it doesn't fit."""
    LAYOUTS[sh["social"]["form"]](sh)


def render_social(sh, dur):
    """The stages of a social shot, [(base, layer, start, holes)], by form."""
    return RENDERERS[sh["social"]["form"]](sh, dur)
