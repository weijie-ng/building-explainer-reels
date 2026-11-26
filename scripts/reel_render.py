"""Shot renderers: each visual type becomes an exact-length 30 fps video file."""

from functools import partial

from reel_common import *  # noqa: F401,F403
from reel_background import background as story_background
from reel_pointer import CARD_W, preview_card


def canvas(scene):
    """A flat shot's base layer: transparent when the shot is drawn over the
    reel's story background (set by the planner as "_background"), else the
    reel's blue. Transparent pixels carry the blue, so edges blend toward it."""
    from PIL import Image
    if scene.get("_background"):
        return Image.new("RGBA", (W, H), BG + (0,))
    return Image.new("RGB", (W, H), BG)


# --- shared overlay text -----------------------------------------------------

def source_label(scene):
    if scene.get("social"):
        from reel_social import social_label
        return social_label(scene)
    mat = scene.get("material")
    if mat == "ai":
        return AI_MAP_LABEL if scene.get("schematic") else AI_LABEL
    if scene.get("timeline"):
        return scene.get("image_source") or "TIMELINE · TIMES UTC"
    if mat == "diagram":
        label = scene.get("image_source") or DIAGRAM_LABEL
        if (scene.get("diagram") or {}).get("motion_clip"):
            label += " · AI MOTION"
        return label
    if scene.get("stat"):
        label = scene["stat"].get("source", "")
        if scene["stat"].get("motion_clip"):
            label += " · AI MOTION"
        return label
    if mat == "recreated":
        return ""   # a quote shows its outlet and photo credit itself
    return scene.get("image_source", "")


TAG_SIZE, TAG_NOTE_SIZE = 26, 20    # the tag pill's text, and its note beside it
TAG_H, TAG_PAD = 44, 18              # pill height (one line) and side padding


def draw_tag(ov, y, text, color, note=None):
    """The tag: a rounded pill with text in white, and its note ("flagged
    by CNA Verify") in white beside the pill, or on the line under it when
    it doesn't fit beside it, so neither is broken mid-phrase. The pill
    wraps only when its own text is wider than the headline column. Drawn
    on the RGBA layer ov; returns the y below the tag."""
    from PIL import Image, ImageDraw
    d = ImageDraw.Draw(ov)
    f = font(BOLD, TAG_SIZE)
    lines = wrap(d, text, f, HEADLINE_WRAP - 2 * TAG_PAD)
    lh = TAG_SIZE + 10
    tw = round(max(d.textlength(ln, font=f) for ln in lines)) + 2 * TAG_PAD
    th = TAG_H + lh * (len(lines) - 1)
    s = 4                                # drawn larger and scaled down: smooth ends
    pill = Image.new("L", (tw * s, th * s), 0)
    ImageDraw.Draw(pill).rounded_rectangle([0, 0, tw * s - 1, th * s - 1],
                                           radius=TAG_H // 2 * s, fill=255)
    ov.paste(color + (255,), (40, y, 40 + tw, y + th),
             pill.resize((tw, th), Image.LANCZOS))
    for i, ln in enumerate(lines):
        d.text((40 + TAG_PAD, y + TAG_H / 2 + i * lh), ln, font=f, fill=WHITE, anchor="lm")
    y_end = y + th
    if note:
        fn = font(BOLD, TAG_NOTE_SIZE)
        kw = dict(font=fn, fill=WHITE, stroke_width=2, stroke_fill=(0, 0, 0, 160))
        nx = 40 + tw + 14
        if nx + d.textlength(note, font=fn) <= 40 + HEADLINE_WRAP and len(lines) == 1:
            d.text((nx, y + TAG_H / 2), note, anchor="lm", **kw)
        else:
            for ln in wrap(d, note, fn, HEADLINE_WRAP):
                d.text((40, y_end + 6), ln, **kw)
                y_end += 6 + TAG_NOTE_SIZE + 4
    return y_end + 14


def draw_headline(d, y, text, yellow_words=None, size=None):
    """Wrapped at 640px; single-word yellow highlights; black stroke so it
    stays readable over busy photos. Without an explicit size, a headline
    that needs two lines is set smaller (HEADLINE_SIZES_2) so the captions
    keep their place at y=300."""
    if size is None:
        size, lines = headline_lines(text)
    else:
        lines = [ln for part in text.split("\n")
                 for ln in wrap(d, part, font(BOLD, size), HEADLINE_WRAP)]
    f = font(BOLD, size)
    def norm(w):
        return w.strip(".,!?:;\"'()…“”").upper()
    yellow = {norm(w) for w in yellow_words} if yellow_words else None
    first = True
    for line in lines:
        x = 40
        for w in line.split():
            hit = (norm(w) in yellow) if yellow is not None else first
            d.text((x, y), w, font=f, fill=YELLOW if hit else WHITE,
                   stroke_width=3, stroke_fill=BLACK)
            x += d.textlength(w + " ", font=f)
            first = False
        y += size + 10
    return y


def text_layer(scene, with_source=True):
    """Transparent RGBA layer: tags, source line, headline. Returns
    (layer, y_after_text). Used unchanged for every frame of a shot.

    The source line sits in small muted type between the tags and the
    headline, like an outlet name on a card, above the caption band, so it
    never reads as a second caption."""
    from PIL import Image, ImageDraw
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    y = SAFE_TOP
    if scene.get("disinformation"):
        y = draw_tag(ov, y, "DISINFORMATION POST", RED, note=f"flagged by {scene['disinformation']}")
    elif scene.get("social"):
        from reel_social import social_tagged
        if social_tagged(scene):
            y = draw_tag(ov, y, "DISINFORMATION POST", RED)
    src = source_label(scene) if with_source else ""
    if src:
        f = font(MONO_BOLD, 18)
        for line in wrap(d, src, f, HEADLINE_WRAP):
            d.text((40, y), line, font=f, fill=SOURCE_TEXT,
                   stroke_width=2, stroke_fill=(0, 0, 0, 220))
            y += 26
        y += 8
    if scene.get("headline"):
        y = draw_headline(d, y, scene["headline"], scene.get("yellow_words"))
    return ov, y


def header_bottom(scene):
    """Lowest y of a shot's locked top text (tag, source line, headline;
    a quote's outlet and headline): the caption goes below it."""
    from PIL import Image, ImageDraw
    if scene.get("quote"):
        return quote_header(scene)[1]
    if scene.get("summary"):
        d = ImageDraw.Draw(Image.new("RGB", (W, H)))
        return SAFE_TOP + 62 * len(wrap(d, summary_title(scene), font(BOLD, 52), HEADLINE_WRAP))
    return text_layer(scene)[1]


def content_top(scene):
    """Where a shot's own content may start: below the caption band (two
    caption lines under the beat's caption position) and below the header."""
    cap = scene.get("_caption_top", CAPTION_TOP)
    return cap + CAPTION_LINES * CAPTION_LINE_H + CAPTION_CLEAR


def compose(base, layer):
    out = base.convert("RGBA")
    out.alpha_composite(layer)
    return out.convert("RGB")


# --- scene renderers: each returns [(base, overlay_or_None, start), ...] ----

def keep_layout(iw, ih, keep, band_top, band_bottom):
    """Zoom as far as the keep box allows (see references/visual-spec.md, Layout).

    keep: (x0, y0, x1, y1) as fractions of the image: the part that makes
    the image relevant. Returns (scale, x_off, y_off, mode). The keep box
    stays inside the frame horizontally and inside the band between the
    caption band and the bottom safe area vertically, even at the end of the creep
    (which scales the frame by 1 + CREEP_SCALE about its centre). The image
    zooms in up to filling the screen; it is never shown smaller than
    whole-image-fits-the-band."""
    c, cx, cy = 1 + CREEP_SCALE, W / 2, H / 2
    sx0, sx1 = cx - (cx - EDGE) / c, cx + (cx - EDGE) / c
    sy0, sy1 = cy + (band_top - cy) / c, cy + (band_bottom - cy) / c
    kx0, ky0, kx1, ky1 = [v * d for v, d in zip(keep, (iw, ih, iw, ih))]
    s_cover = max(W / iw, H / ih)
    s_whole = min((sx1 - sx0) / iw, (sy1 - sy0) / ih)
    # A zero-area keep box (an AI image with no keep) means: fill the screen.
    s = min(s_cover, (sx1 - sx0) / max(kx1 - kx0, 1e-9), (sy1 - sy0) / max(ky1 - ky0, 1e-9))
    s = max(s, s_whole)

    def place(img_len, frame_len, k0, k1, safe0, safe1):
        # Offsets that keep the keep box inside [safe0, safe1], and offsets
        # that make the image cover the whole frame.
        lo_k, hi_k = safe0 - s * k0, safe1 - s * k1
        lo_f, hi_f = frame_len - s * img_len, 0.0
        centre = (safe0 + safe1) / 2 - s * (k0 + k1) / 2
        lo, hi = max(lo_k, lo_f), min(hi_k, hi_f)
        if lo <= hi:                       # can fill and keep: prefer centred keep
            return min(max(centre, lo), hi)
        return min(max(centre, lo_k), hi_k)  # keep wins over filling

    x = place(iw, W, kx0, kx1, sx0, sx1)
    y = place(ih, H, ky0, ky1, sy0, sy1)
    # If the whole image fits in the band at this scale, keep all of it in
    # the band: parts outside the keep box shouldn't sit under the headline
    # or the captions when nothing is gained by it.
    if s * ih <= (sy1 - sy0) + 1:
        y = (sy0 + sy1) / 2 - s * ih / 2
    if s * iw <= (sx1 - sx0) + 1:
        x = (sx0 + sx1) / 2 - s * iw / 2
    full = x <= 0 and y <= 0 and x + s * iw >= W and y + s * ih >= H
    mode = "full-bleed" if full else ("whole" if s <= s_whole + 1e-6 else "zoomed")
    return s, x, y, mode


def still_layout(scene, size, warnings):
    """Where a still image lands: (text layer, band_top, keep, scale, x, y,
    mode). Pure (the planner calls it to tell whether two shots of one image
    are laid out identically); render_still draws from it."""
    layer, text_bottom = text_layer(scene)
    band_top = max(text_bottom + 16, content_top(scene))
    hook_fill = bool(scene.get("_hook"))      # validation rejects "full_bleed": false here
    if hook_fill:
        # Hook stills fill the whole frame, centred on the keep box: the
        # first second has to read as footage, not a picture on a card.
        k = scene.get("keep") or (0, 0, 1, 1)
        keep = ((k[0] + k[2]) / 2, (k[1] + k[3]) / 2) * 2
    elif scene.get("material") == "ai" or scene.get("full_bleed"):
        keep = scene.get("keep", (0.5, 0.5, 0.5, 0.5))   # AI art: fill the screen
    else:
        keep = scene.get("keep")
        if not keep:
            keep = (0, 0, 1, 1)
            warnings.append(f"scene {scene.get('id')}: no 'keep' box, so the whole image is "
                            "shown; add one to let it zoom (see references/visual-spec.md, Layout).")
    s, x, y, mode = keep_layout(size[0], size[1], keep, band_top, KEEP_BOTTOM)
    if hook_fill and scene.get("keep"):
        k = scene["keep"]
        kx0, ky0 = x + s * k[0] * size[0], y + s * k[1] * size[1]
        kx1, ky1 = x + s * k[2] * size[0], y + s * k[3] * size[1]
        if kx0 < 0 or ky0 < 0 or kx1 > W or ky1 > H:
            warnings.append(f"scene {scene.get('id')}: hook still fills the frame and crops its "
                            "keep box. Tighten the keep box to the one subject the hook needs "
                            "(a wide photo keeps a 9:16 slice of it), pick a taller photo, or "
                            "use a clip; the hook never shows a picture on blurred fill.")
    return layer, band_top, keep, s, x, y, mode


# An image shown on blurred fill is a card, like a posted clip (make_composite.py):
# rounded corners, a soft shadow under it and a faint light edge just outside it.
STILL_RADIUS, STILL_RADIUS_SMALL = 18, 12   # corner radius; the small one for a small image
STILL_SHADOW_BLUR, STILL_SHADOW_DROP, STILL_SHADOW_ALPHA = 12, 6, 130
STILL_EDGE_ALPHA = 80
STILL_SS = 4                  # drawn this many times larger, then scaled down: smooth curves


def paste_card(base, pic, x, y):
    """Paste pic onto base at (x, y) as a card lifted off the background. The
    picture's own pixels are untouched apart from the rounded corners; the
    shadow and the light edge are drawn around it, so they sit in the base and
    move with it. Done with masks, so a card partly off the frame is fine."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    w, h = pic.size
    r = STILL_RADIUS if min(w, h) >= 300 else STILL_RADIUS_SMALL
    r = max(1, min(r, w // 2, h // 2))
    ss = STILL_SS
    ring = 2                                   # light edge width, outside the picture
    pad = 3 * STILL_SHADOW_BLUR + STILL_SHADOW_DROP + ring

    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], radius=r * ss, fill=255)
    shape = m.resize((w, h), Image.LANCZOS)
    # Shadow: the shape dropped and blurred, on a canvas padded for its spread.
    sh = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
    sh.paste(shape, (pad, pad + STILL_SHADOW_DROP))
    sh = sh.filter(ImageFilter.GaussianBlur(STILL_SHADOW_BLUR)).point(
        lambda v: v * STILL_SHADOW_ALPHA // 255)
    base.paste(Image.new("RGB", sh.size, BLACK), (x - pad, y - pad), sh)
    # Light edge: a ring hugging the outside of the rounded picture.
    big = Image.new("L", ((w + 2 * ring) * ss, (h + 2 * ring) * ss), 0)
    ImageDraw.Draw(big).rounded_rectangle([0, 0, big.width - 1, big.height - 1],
                                          radius=(r + ring) * ss, fill=255)
    outer = big.resize((w + 2 * ring, h + 2 * ring), Image.LANCZOS)
    inner = Image.new("L", outer.size, 0)
    inner.paste(shape, (ring, ring))
    edge = ImageChops.subtract(outer, inner).point(lambda v: v * STILL_EDGE_ALPHA // 255)
    base.paste(Image.new("RGB", edge.size, WHITE), (x - ring, y - ring), edge)
    base.paste(pic, (x, y), shape)


def render_still(scene, warnings):
    from PIL import Image, ImageFilter
    pic = Image.open(scene["image"]).convert("RGB")
    layer, band_top, keep, s, x, y, mode = still_layout(scene, pic.size, warnings)
    scene["_mode"] = mode
    # Where the keep box lands on screen, so a move ("push", "pan") keeps it whole.
    k = keep if keep[2] > keep[0] and keep[3] > keep[1] else (0.5, 0.5, 0.5, 0.5)
    scene["_keep_rect"] = (x + s * k[0] * pic.width, y + s * k[1] * pic.height,
                           x + s * k[2] * pic.width, y + s * k[3] * pic.height)
    scene["_band_top"] = band_top
    if mode == "full-bleed":
        base = Image.new("RGB", (W, H), BG)
    else:
        # Blurred copy of the image, tinted with the reel's blue, fills the
        # space the image leaves, so the background stays one colour family.
        blur = cover_crop(pic, W, H).filter(ImageFilter.GaussianBlur(36))
        base = Image.blend(blur, Image.new("RGB", (W, H), BG), BLUR_TINT)
    scaled = pic.resize((max(1, round(pic.width * s)), max(1, round(pic.height * s))),
                        Image.LANCZOS)
    if mode == "full-bleed" or scene.get("_hook"):
        base.paste(scaled, (round(x), round(y)))
    else:
        paste_card(base, scaled, round(x), round(y))
    # A dark gradient behind the header and caption band keeps the tags,
    # headline and captions readable over whatever sits behind them (the
    # same fade a clip gets in clip_to_video).
    base.paste(Image.new("RGB", (W, H), BLACK), (0, 0), header_fade(scene).getchannel("A"))
    return [(base, layer, 0.0)]


# --- highlighted statement: a real screenshot with the quoted words marked ----------

HIGHLIGHT_SWEEP = 0.18       # seconds a word takes to be marked
HIGHLIGHT_DIM_LEAD = 0.35    # the dim starts this long before the first word
HIGHLIGHT_DIM_TIME = 0.3
HIGHLIGHT_DIM_ALPHA = 105    # black veil over everything outside the boxes (of 255)
HIGHLIGHT_HOLE, HIGHLIGHT_HOLE_RADIUS = 8, 10


def is_dark(pic, box_px):
    """True when the boxed region is mostly dark (light text on a dark page)."""
    import numpy as np
    x0, y0, x1, y1 = (int(round(v)) for v in box_px)
    g = np.asarray(pic.crop((x0, y0, x1, y1)).convert("L"))
    return bool(g.size and g.mean() < 110)


def ink_mask(pic, box_px, dark):
    """The ink of a region of the screenshot as a boolean array (rows, columns):
    light pixels on a dark page, dark pixels on a light one."""
    import numpy as np
    x0, y0, x1, y1 = (int(round(v)) for v in box_px)
    g = np.asarray(pic.crop((x0, y0, x1, y1)).convert("L"))
    return (g > 128) if dark else (g < 128)


def box_px(pic, b):
    """A highlight box (fractions of the image) in whole image pixels."""
    return tuple(int(round(v)) for v in (b[0] * pic.width, b[1] * pic.height,
                                         b[2] * pic.width, b[3] * pic.height))


def highlight_words(pic, boxes, text):
    """Where each word of `text` sits in the screenshot: (box index, x0, x1) in
    image pixels, in reading order. With one box per word, each box is one word
    (no search). Otherwise words are found from the ink profile of each box
    (columns with ink, split at gaps wider than a fifth of the line height);
    ValueError when the count differs from the words of `text`."""
    import numpy as np
    words = text.split()
    if len(boxes) == len(words):
        return [(bi, px[0], px[2]) for bi, px in enumerate(box_px(pic, b) for b in boxes)]
    found = []
    for bi, b in enumerate(boxes):
        x0, y0, x1, y1 = box_px(pic, b)
        if x1 <= x0 or y1 <= y0:
            continue
        ink = ink_mask(pic, (x0, y0, x1, y1), is_dark(pic, (x0, y0, x1, y1)))
        cols = np.flatnonzero(ink.any(axis=0))
        min_gap = max(4, (y1 - y0) // 5)
        start = prev = None
        for c in cols:
            if start is not None and c - prev - 1 > min_gap:
                found.append((bi, x0 + int(start), x0 + int(prev) + 1))
                start = None
            if start is None:
                start = c
            prev = c
        if start is not None:
            found.append((bi, x0 + int(start), x0 + int(prev) + 1))
    if len(found) == len(words):
        return found
    raise ValueError(f"highlight: found {len(found)} words in the boxes but 'text' has {len(words)}. "
                     "Draw one box per line, tight to the line, or one box per word.")


UNDERLINE_CLEAR = 2          # screen px kept free between the ink and a dark screenshot's underline


def underline_rows(pic, box, span, dark, s, y, thick):
    """Where a dark screenshot's underline goes, as (top screen row, thickness):
    just below the lowest ink row of the box (the same ink profile as the word
    search), in the gap down to the next ink across the underline's columns,
    so below the box when the gap inside it is too small. The line keeps
    UNDERLINE_CLEAR px free of ink above and below and thins to fit a narrow
    gap, so it never covers an ink pixel; None when the gap has no room."""
    import math
    import numpy as np
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    rows = np.flatnonzero(ink_mask(pic, (x0, y0, x1, y1), dark).any(axis=1))
    first = y0 + int(rows[-1]) + 1 if len(rows) else y0     # the first row under the ink
    ux0, ux1 = max(0, math.floor(span[0]) - 2), min(pic.width, math.ceil(span[1]) + 2)
    limit = min(pic.height, y1 + 2 * (y1 - y0))
    below = ink_mask(pic, (ux0, first, ux1, limit), dark).any(axis=1) if limit > first else []
    hits = np.flatnonzero(below)
    top = math.ceil(y + s * first) + UNDERLINE_CLEAR
    if len(hits):           # the next ink below: the line ends clear of it
        room = math.floor(y + s * (first + int(hits[0]))) - UNDERLINE_CLEAR - top
    else:                   # nothing below within reach (or the image ends)
        room = thick
    room = min(room, thick)
    return (top, room) if room >= 2 else None


def highlight_timing(scene, dur):
    """(key word times, dim start, dim end) of a highlight, in shot time. The
    dim is on from the first frame when the previous shot already finished it
    (_statement_settled)."""
    kt = key_times(scene, scene["highlight"]["text"], dur)
    if scene.get("_statement_settled"):
        return kt, 0.0, 0.0
    t_dim = max(kt[0] - HIGHLIGHT_DIM_LEAD, 0.0)
    return kt, t_dim, t_dim + HIGHLIGHT_DIM_TIME


def render_highlight(scene, dur, warnings):
    """Stages for a still whose quoted words are marked like a highlighter on the
    spoken times while the rest of the image dims. Drawn into the still's base, so
    it moves with the image."""
    from PIL import Image, ImageChops, ImageDraw
    hl = scene["highlight"]
    stages = render_still(scene, warnings)
    base, layer = stages[0][0], stages[0][1]
    with Image.open(scene["image"]) as im:
        pic = im.convert("RGB")
    _, _, _, s, x, y, _ = still_layout(scene, pic.size, [])
    boxes = [(b[0] * pic.width, b[1] * pic.height, b[2] * pic.width, b[3] * pic.height)
             for b in hl["boxes"]]
    words = highlight_words(pic, hl["boxes"], hl["text"])
    dark = [is_dark(pic, b) for b in boxes]
    kt, t_dim, _ = highlight_timing(scene, dur)
    settled = bool(scene.get("_statement_settled"))
    lit0 = min(int(scene.get("_statement_lit", 0)), len(words))
    under = {}                 # dark boxes: the underline's (top row, thickness) on screen
    for bi, b in enumerate(boxes):
        mine = [w for w in words if w[0] == bi]
        if dark[bi] and mine:
            under[bi] = underline_rows(pic, b, (mine[0][1] - 4, mine[-1][2] + 4), True, s, y,
                                       max(4, round(0.08 * s * (b[3] - b[1]))))
            if under[bi] is None:
                warnings.append(f"{scene_tag(scene)}highlight box {bi + 1} is on a dark screenshot with "
                                "no ink-free row under its text, so its words get no underline; capture "
                                "the statement with space below each line.")

    def scr(px, py):
        return x + s * px, y + s * py

    hole = Image.new("L", (W, H), 255)         # 255 where the veil falls
    hd = ImageDraw.Draw(hole)
    for b in boxes:
        (a, c), (d, e) = scr(b[0], b[1]), scr(b[2], b[3])
        hd.rounded_rectangle([a - HIGHLIGHT_HOLE, c - HIGHLIGHT_HOLE, d + HIGHLIGHT_HOLE,
                              e + HIGHLIGHT_HOLE], HIGHLIGHT_HOLE_RADIUS, fill=0)
    black = Image.new("RGB", (W, H), BLACK)

    def frame(t):
        im = base.copy()
        dim = 1.0 if settled else prog(t, t_dim, HIGHLIGHT_DIM_TIME)
        if dim > 0:
            im.paste(black, (0, 0), hole.point(lambda v: round(v * HIGHLIGHT_DIM_ALPHA * dim / 255)))
        for bi, b in enumerate(boxes):
            mine = [(i, w) for i, w in enumerate(words) if w[0] == bi]
            end = None             # how far the marker has swept, in image x
            for n, (i, (_, wx0, wx1)) in enumerate(mine):
                q = 1.0 if i < lit0 else prog(t, kt[i], HIGHLIGHT_SWEEP)
                if q <= 0:
                    break
                start = mine[n - 1][1][2] + 4 if n else mine[0][1][1] - 4
                end = start + (wx1 + 4 - start) * q
            if end is None:
                continue
            first = mine[0][1][1] - 4
            if dark[bi]:           # no yellow band behind light text: underline it
                if under.get(bi):
                    top, thick = under[bi]
                    (a, _), (c, _) = scr(first, 0), scr(end, 0)
                    ImageDraw.Draw(im).rectangle([round(a), top, round(c), top + thick - 1], fill=YELLOW)
                continue
            (a, c), (d, e) = scr(first, b[1] + 4), scr(end, b[3] - 4)
            a, c, d, e = (int(round(v)) for v in (a, c, d, e))
            if d > a and e > c:    # a real highlighter: multiply, so the ink stays dark
                region = im.crop((a, c, d, e))
                marked = ImageChops.multiply(region, Image.new("RGB", region.size, YELLOW))
                m = Image.new("L", (region.width * 4, region.height * 4), 0)
                ImageDraw.Draw(m).rounded_rectangle([0, 0, m.width - 1, m.height - 1],
                                                    radius=region.height, fill=255)
                im.paste(marked, (a, c), m.resize(region.size, Image.LANCZOS))
        return im

    windows = [(t, t + HIGHLIGHT_SWEEP) for t in kt]
    if not settled:
        windows.append((t_dim, t_dim + HIGHLIGHT_DIM_TIME))
    times = sample_times(dur, [t_dim] + kt, windows)
    return [(partial(frame, t), layer, t) for t in times]


def _norm_word(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def ease(p):
    """Cubic ease-out, with p clamped to 0-1."""
    p = min(max(p, 0.0), 1.0)
    return 1 - (1 - p) ** 3


def prog(t, start, length):
    """Eased progress of an animation that starts at `start` and lasts `length`."""
    return ease((t - start) / length) if length > 0 else float(t >= start)


def sample_times(dur, events, windows):
    """Sorted unique stage start times for a shot of `dur` seconds: 0.0, each
    event time in [0, dur), and every frame time inside each (start, end)
    animation window, clipped to [0, dur). Event times are kept exactly as
    given: a stage that counts the words due by its start (time <= start)
    must start on each word's own time, or a word rounded past lights late,
    and the last one never."""
    import math
    ts = {0.0}
    ts |= {t for t in events if 0 <= t < dur}
    for a, b in windows:
        k = max(0, math.ceil(a * FPS - 1e-9))
        while k / FPS <= b + 1e-9 and k / FPS < dur:
            ts.add(k / FPS)
            k += 1
    return sorted(ts)


def word_time(scene, word, dur, default):
    """Shot time at which `word` is spoken in the shot's narration, where this
    shot says it (_said_at): the beat's measured word time minus the shot's
    start, never below 0 (past `dur` when only said after the shot); `default`
    when the word is absent or the word times do not line up with the narration."""
    a = _said_at(scene, [_norm_word(word)], dur)
    if a is None:
        return default
    return max(scene["_word_times"][a] - scene.get("_shot_start", 0.0), 0.0)


def _said_at(scene, kn, dur):
    """The narration word index where the normalised words kn are said in a
    row, choosing the time this shot says them: the first run that starts
    inside the shot ([0, dur) in shot time), else the last one said before
    it, else the first said after it. None when absent, or when the word
    times do not line up with the narration."""
    words = [_norm_word(w) for w in scene.get("narration", "").split()]
    wt = scene.get("_word_times")
    n = len(kn)
    if not (n and all(kn) and wt and len(wt) == len(words)):
        return None
    off = scene.get("_shot_start", 0.0)
    before = after = None
    for a in range(len(words) - n + 1):
        if words[a:a + n] == kn:
            t = wt[a] - off
            if -1e-9 <= t < dur:
                return a
            if t < 0:
                before = a
            elif after is None:
                after = a
    return before if before is not None else after


def phrase_time(scene, phrase, dur, default):
    """Shot time at which the whole `phrase` is spoken, its words in a row
    (normalised as key_times does), where this shot says it (_said_at): 0.0
    when only said before the shot starts; `default` when only said after it
    ends, absent, or the word times do not line up with the narration."""
    a = _said_at(scene, [_norm_word(w) for w in (phrase or "").split()], dur)
    if a is None:
        return default
    t = scene["_word_times"][a] - scene.get("_shot_start", 0.0)
    return default if t >= dur else max(t, 0.0)


def key_times(scene, text, dur):
    """When each word of `text` lights, in shot time (0.0 = lit from the first
    frame). Timed from the beat's measured word times (minus the shot's start)
    when the sentence is found in the narration, where this shot says it
    (_said_at: a sentence said before the shot is lit from the first frame,
    one said only after it doesn't light in it); otherwise at 0.25s a word,
    finishing within 60% of the shot. A shot that continues the same statement
    starts with the words the previous shot ended with already lit
    ("_statement_lit")."""
    key = text.split()
    n = len(key)
    lit0 = min(int(scene.get("_statement_lit", 0)), n)
    times = None
    a = _said_at(scene, [_norm_word(w) for w in key], dur)
    if a is not None:
        off, wt = scene.get("_shot_start", 0.0), scene["_word_times"]
        times = [max(wt[a + k] - off, 0.0) for k in range(n)]
    if times is None:
        step = min(0.25, 0.6 * dur / max(n - lit0, 1))
        times = [max(k + 1 - lit0, 0) * step for k in range(n)]
    for k in range(n):
        if k < lit0:
            times[k] = 0.0
        elif k:
            times[k] = max(times[k], times[k - 1])
    return times


def lit_count(times, dur):
    """How many statement words are lit on the shot's last frame."""
    last = (frames_for(dur) - 1) / FPS
    return sum(1 for t in times if t <= last + 1e-9)


def marker_band(im, box, color=YELLOW, ss=4):
    """Paint one highlighter stroke: a yellow band with softly rounded ends
    covering box = (x0, y0, x1, y1). Drawn at `ss` times the size and scaled
    down so the ends are smooth."""
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return
    mask = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w * ss - 1, h * ss - 1],
                                           radius=min(h, w) * ss * 0.28, fill=255)
    mask = mask.resize((w, h), Image.LANCZOS)
    im.paste(Image.new("RGB", (w, h), color), (x0, y0), mask)


def cover_geometry(iw, ih, keep, w=W, h=H):
    """How cover_on_keep fits an iw x ih image to w x h: (scale, left, top),
    the crop's top-left in the scaled image."""
    k = keep or (0, 0, 1, 1)
    s = max(w / iw, h / ih)
    cx = min(max((k[0] + k[2]) / 2 * iw * s, w / 2), iw * s - w / 2)
    cy = min(max((k[1] + k[3]) / 2 * ih * s, h / 2), ih * s - h / 2)
    return s, round(cx - w / 2), round(cy - h / 2)


def cover_on_keep(path, keep, w=W, h=H):
    """The image cover-cropped to w x h (the full frame by default), centred on
    its keep box so the relevant part stays in view."""
    from PIL import Image
    with Image.open(path) as im:
        pic = im.convert("RGB")
    iw, ih = pic.size
    s, left, top = cover_geometry(iw, ih, keep, w, h)
    pic = pic.resize((max(w, round(iw * s)), max(h, round(ih * s))), Image.LANCZOS)
    return pic.crop((left, top, left + w, top + h))


KEEP_POINT_MARGIN = 8        # a push centre stays this far inside the safe frame


def keep_point(path, keep):
    """Where a full-frame cover crop puts its keep box's centre on screen, as a
    zero-size keep rect (x, y, x, y) for move_transform. It is held inside the
    safe frame (x EDGE to W - EDGE, y SAFE_TOP to KEEP_BOTTOM), so a push about
    it always has its full room; a cover crop never shows past the photo."""
    from PIL import Image
    with Image.open(path) as im:
        iw, ih = im.size
    k = keep or (0, 0, 1, 1)
    s, left, top = cover_geometry(iw, ih, k)
    m = KEEP_POINT_MARGIN
    x = min(max((k[0] + k[2]) / 2 * iw * s - left, EDGE + m), W - EDGE - m)
    y = min(max((k[1] + k[3]) / 2 * ih * s - top, SAFE_TOP + m), KEEP_BOTTOM - m)
    return (x, y, x, y)


def scrim(head_end, block_top):
    """Dark gradients behind the top text and the bottom text, leaving the
    middle of the picture clear."""
    from PIL import Image
    grad = Image.new("L", (1, H))
    for yy in range(H):
        top_a = 185 if yy <= head_end else max(0, 185 * (1 - (yy - head_end) / 110))
        bot_a = 205 if yy >= block_top else max(0, 205 * (1 - (block_top - yy) / 150))
        grad.putpixel((0, yy), int(max(top_a, bot_a)))
    return grad.resize((W, H))


# --- statement-shot drawing helpers ------------------------------------------

GLASS_ALPHA = 180            # a see-through panel over the story background (of 255)
GLASS_ALPHA_PHOTO = 225      # ...over a photo, which can be any brightness
GLASS_RADIUS = 22


def glass(im, box, alpha=GLASS_ALPHA, radius=GLASS_RADIUS):
    """A rounded dark panel, partly see-through, so faint text reads over the
    background; a light hairline edge keeps it from sinking into dark photos."""
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    w, h = x1 - x0, y1 - y0
    s = 4
    m = Image.new("L", (w * s, h * s), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * s - 1, h * s - 1], radius=radius * s, fill=255)
    m = m.resize((w, h), Image.LANCZOS)
    panel = Image.new("RGBA", (w, h), PANEL + (0,))
    panel.putalpha(m.point(lambda v: v * alpha // 255))
    edge = Image.new("L", (w * s, h * s), 0)
    ImageDraw.Draw(edge).rounded_rectangle([0, 0, w * s - 1, h * s - 1], radius=radius * s,
                                           outline=255, width=2 * s)
    light = Image.new("RGBA", (w, h), WHITE + (0,))
    light.putalpha(edge.resize((w, h), Image.LANCZOS).point(lambda v: v * 50 // 255))
    panel.alpha_composite(light)
    lay(im, panel, (x0, y0))


NAME_TAG_SIZE = 24


def name_tag_width(text):
    """How wide the speaker's name tag is, in px."""
    from PIL import Image, ImageDraw
    tw = ImageDraw.Draw(Image.new("RGB", (8, 8))).textlength(text, font=font(BOLD, NAME_TAG_SIZE))
    return int(tw + 34 + 22)


def name_tag(text):
    """The speaker's name tag: a pill in the panel colour with a yellow dot."""
    from PIL import Image, ImageDraw
    size = NAME_TAG_SIZE
    f = font(BOLD, size)
    h = size + 20
    w = name_tag_width(text)
    s = 4
    m = Image.new("L", (w * s, h * s), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * s - 1, h * s - 1], radius=h * s // 2, fill=255)
    out = Image.new("RGBA", (w, h), PANEL + (0,))
    out.putalpha(m.resize((w, h), Image.LANCZOS))
    dd = ImageDraw.Draw(out)
    dd.ellipse([17, h / 2 - 6, 29, h / 2 + 6], fill=YELLOW)
    dd.text((39, h / 2), text, font=f, fill=WHITE, anchor="lm")
    return out


def para_layout(d, body, key, size, max_w):
    """Body words (regular) then the key sentence (bold) as one paragraph: lines
    of (word, is_key, x, width). The key sentence moves to a new line when its
    first two words wouldn't fit on the line it would start."""
    fb, fk = font(REG, size), font(BOLD, size)
    kw = key.split()
    nb = len(body.split())
    two = d.textlength(" ".join(kw[:2]), font=fk)
    lines, cur, x = [], [], 0.0
    for n, (w, k) in enumerate([(w, False) for w in body.split()] + [(w, True) for w in kw]):
        f = fk if k else fb
        wl = d.textlength(w, font=f)
        first_key = n == nb
        if cur and (x + wl > max_w or (first_key and x + two > max_w)):
            lines.append(cur)
            cur, x = [], 0.0
        cur.append((w, k, x, wl))
        x += wl + d.textlength(" ", font=f)
    return lines + ([cur] if cur else [])


def draw_para(im, lines, x0, y0, size, lh, lit):
    """Draw the paragraph; the first `lit` key words sit on one highlighter band
    per line, black on yellow. Returns the centre y of the key's first line."""
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    fb, fk = font(REG, size), font(BOLD, size)
    k, key_y = 0, None
    for n, line in enumerate(lines):
        y = y0 + n * lh
        spans = []
        for w, is_key, x, wl in line:
            on = is_key and k < lit
            if is_key:
                k += 1
                if key_y is None:
                    key_y = y + size * 0.62
            spans.append((w, is_key, x, wl, on))
        lit_spans = [s for s in spans if s[4]]
        if lit_spans:
            marker_band(im, (x0 + lit_spans[0][2] - 6, y - 3,
                             x0 + lit_spans[-1][2] + lit_spans[-1][3] + 6, y + size * 1.25))
        for w, is_key, x, wl, on in spans:
            d.text((x0 + x, y), w, font=fk if is_key else fb,
                   fill=BLACK if on else (WHITE if is_key else FAINT))
    return key_y


def grow_line(im, x, y0, y1, p, dot=True):
    """The line-and-dot, grown a share p of the way from y0 to y1."""
    from PIL import ImageDraw
    if p <= 0:
        return
    d = ImageDraw.Draw(im)
    ye = y0 + (y1 - y0) * p
    d.line([(x, y0), (x, ye)], fill=YELLOW, width=4)
    if dot:
        d.ellipse([x - 11, ye - 11, x + 11, ye + 11], fill=YELLOW)


# --- quote with speaker ------------------------------------------------------

QUOTE_PAD = 24               # panel padding
QUOTE_TEXT_X = 104           # the paragraph starts right of the line-and-dot
QUOTE_LINE_X = 76
QUOTE_LINE_TIME = 0.35       # the line-and-dot grows over this, arriving with the key sentence
QUOTE_PHOTO_H = (220, 380)   # the inset photo's height range
QUOTE_SIZES = (30, 28, 26, 24)
QUOTE_FIT_ERROR = "quote: the body and key sentence don't fit above y=1030; shorten 'body'."
QUOTE_TAG_X = {False: 56, True: 40}    # the name tag's left edge: inset, full-bleed
CREDIT_SIZE, CREDIT_LH = 18, 23        # the photo credit's type and line height
CREDIT_STROKE = 2
STROKE_MARGIN = 3                      # kept free beside a line drawn with a 2px stroke
CREDIT_INSET = 14                      # the inset credit's distance from the photo's edges
CREDIT_MAX_LINES = 2


def scene_tag(scene):
    """How a layout error names its shot."""
    return f"scene {scene.get('id', '?')}: "


def quote_room(full_bleed):
    """(name tag room, credit width) of a quote, in px. Inset: the tag runs from
    its x to the photo's right edge, and the credit sits inside the photo's top
    right corner. Full-bleed: both have the column, x 40-680."""
    if full_bleed:
        return 680 - QUOTE_TAG_X[True], 640
    return 680 - QUOTE_TAG_X[False], 640 - 2 * CREDIT_INSET


def credit_lines(text, width):
    """The photo credit wrapped to lines that fit `width` with their stroke."""
    from PIL import Image, ImageDraw
    return wrap(ImageDraw.Draw(Image.new("RGB", (8, 8))), text or "", font(REG, CREDIT_SIZE),
                width - 2 * STROKE_MARGIN)


def credit_overflows(text, width):
    """True when the credit needs more than CREDIT_MAX_LINES lines in `width`
    (or has a word too long for it)."""
    from PIL import Image, ImageDraw
    d, f = ImageDraw.Draw(Image.new("RGB", (8, 8))), font(REG, CREDIT_SIZE)
    lines = credit_lines(text, width)
    return len(lines) > CREDIT_MAX_LINES or any(
        d.textlength(ln, font=f) > width - 2 * STROKE_MARGIN for ln in lines)


def quote_header(scene):
    """Outlet and date on the source line, then the article headline in
    quotation marks, so it reads as quoted, not as the reel's own super.
    Returns (layer, y below the text)."""
    from PIL import Image, ImageDraw
    q = scene["quote"]
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    y = SAFE_TOP
    f = font(MONO_BOLD, 22)
    for line in wrap(d, f"{q['outlet']} • {q['date']}", f, HEADLINE_WRAP):
        d.text((40, y), line, font=f, fill=SOURCE_TEXT, stroke_width=2, stroke_fill=(0, 0, 0, 220))
        y += 30
    y = draw_headline(d, y + 8, f"“{q['headline']}”", q.get("yellow_words"))
    return ov, y


def quote_layout(scene):
    """Where everything of a quote shot sits: dict with size, lines, lh, panel,
    photo (None in full-bleed), tag (x, y), line_from and credit (the photo
    credit's lines as (text, right x, y), in frame coordinates: inside the inset
    photo's top-right corner, or right-aligned above the full-bleed name tag).
    Raises ValueError when the paragraph can't sit above KEEP_BOTTOM."""
    from PIL import Image, ImageDraw
    q = scene["quote"]
    full = bool(q.get("full_bleed"))
    probe = ImageDraw.Draw(Image.new("RGB", (W, H)))
    max_w = 680 - QUOTE_PAD - QUOTE_TEXT_X
    ct = content_top(scene)
    bottom = KEEP_BOTTOM - 14
    tag_h = NAME_TAG_SIZE + 20
    credit = credit_lines(q.get("image_source", ""), quote_room(full)[1])
    above = CREDIT_LH * max(len(credit) - 1, 0)     # the credit's lines above its last
    for size in QUOTE_SIZES:
        lines = para_layout(probe, q.get("body", ""), q["key_sentence"], size, max_w)
        lh = round(size * 1.42)
        panel_h = len(lines) * lh + 2 * QUOTE_PAD
        if full:
            panel_top = bottom - panel_h
            tag_y = panel_top - 14 - tag_h
            if tag_y - 30 - above >= ct:     # room above the tag for the photo credit
                return {"size": size, "lines": lines, "lh": lh, "photo": None,
                        "panel": (40, panel_top, 680, bottom), "tag": (QUOTE_TAG_X[True], tag_y),
                        "line_from": tag_y + tag_h,
                        "credit": [(ln, 680 - STROKE_MARGIN, tag_y - 30 - above + CREDIT_LH * k)
                                   for k, ln in enumerate(credit)]}
        else:
            ph_h = bottom - ct - panel_h - tag_h // 2 - 22
            if ph_h >= QUOTE_PHOTO_H[0]:
                ph_h = min(ph_h, QUOTE_PHOTO_H[1])
                panel_top = ct + ph_h + tag_h // 2 + 22
                tag_y = ct + ph_h - tag_h // 2
                return {"size": size, "lines": lines, "lh": lh,
                        "photo": (40, ct, 680, ct + ph_h),
                        "panel": (40, panel_top, 680, panel_top + panel_h),
                        "tag": (QUOTE_TAG_X[False], tag_y), "line_from": tag_y + tag_h,
                        "credit": [(ln, 680 - CREDIT_INSET, ct + CREDIT_INSET - 4 + CREDIT_LH * k)
                                   for k, ln in enumerate(credit)]}
    raise ValueError(scene_tag(scene) + QUOTE_FIT_ERROR)


def photo_credit(im, credit, dx=0, dy=0):
    """Draw the photo credit's lines, (text, right x, y) in frame coordinates
    with im's top-left at (dx, dy): regular 18px, right-aligned, solid dark
    stroke (on an RGBA layer too)."""
    from PIL import ImageDraw
    f = font(REG, CREDIT_SIZE)
    d = ImageDraw.Draw(im)
    for text, right, y in credit:
        d.text((right - dx - d.textlength(text, font=f), y - dy), text, font=f, fill=SOURCE_TEXT,
               stroke_width=CREDIT_STROKE, stroke_fill=BLACK)


def photo_card(q, box, credit):
    """The inset photo as a lifted card, cover-cropped to its box on the quote's
    keep point, with the credit drawn on it: (layer, pad)."""
    from PIL import Image
    w, h = box[2] - box[0], box[3] - box[1]
    pic = cover_on_keep(q["image"], q.get("keep"), w, h)
    photo_credit(pic, credit, box[0], box[1])
    pad = 48
    layer = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    paste_card(layer, pic, pad, pad)
    return layer, pad


def quote_timing(scene, dur):
    """When a quote shot's parts move, in shot time: dict with times (each key
    word lights), speaker (the photo and name tag start rising: when the whole
    speaker is named, but early enough to be in before the line reaches the key
    sentence; from the first frame when the speaker isn't named), rise (how long
    they take), line (the line-and-dot starts growing), end (all of them in) and
    settled. All start at 0.0, already in, when the previous shot finished them
    (_statement_settled)."""
    q = scene["quote"]
    times = key_times(scene, q["key_sentence"], dur)
    rise = 0.3 if q.get("full_bleed") else 0.4
    if scene.get("_statement_settled"):
        return {"times": times, "speaker": 0.0, "rise": rise, "line": 0.0, "end": 0.0, "settled": True}
    t_said = phrase_time(scene, q.get("speaker") or "", dur, None)
    t_speaker = 0.0 if t_said is None else t_said - 0.1
    t_speaker = max(min(t_speaker, max(times[0] - 0.5, 0.0)), 0.0)
    t_line = max(times[0] - QUOTE_LINE_TIME, 0.0)
    return {"times": times, "speaker": t_speaker, "rise": rise, "line": t_line,
            "end": max(t_speaker + rise, t_line + QUOTE_LINE_TIME), "settled": False}


def statement_settled(scene, dur):
    """True when the shot's last frame shows its highlight's dim, or its quote's
    photo, name tag and line, finished: a shot continuing the statement then
    starts with them in place (reel_continuity)."""
    end = quote_timing(scene, dur)["end"] if scene.get("quote") else highlight_timing(scene, dur)[2]
    return end <= (frames_for(dur) - 1) / FPS + 1e-9


def render_quote(scene, dur):
    """Stages of a quote shot: the photo rises in when the speaker is named, a
    line grows from the name tag to the key sentence, key words light on the
    voice. Full-bleed, the photo alone is the base, so a push or pan ("move")
    moves it under text that stays put: the scrim, credit, name tag and panel
    ride the unmoved layer with the header."""
    from PIL import Image
    q = scene["quote"]
    full = bool(q.get("full_bleed"))
    L = quote_layout(scene)
    header, head_y = quote_header(scene)
    tm = quote_timing(scene, dur)
    times, t_speaker, t_line, rise_len = tm["times"], tm["speaker"], tm["line"], tm["rise"]
    settled = tm["settled"]                   # the previous shot showed this quote set up
    rise = 20 if full else 40
    tag = name_tag(q["speaker"])
    ty = L["tag"][1]
    text_y = L["panel"][1] + QUOTE_PAD
    if full:
        photo = cover_on_keep(q["image"], q.get("keep"))
        scene["_keep_rect"] = keep_point(q["image"], q.get("keep"))
        scene["_band_top"] = SAFE_TOP
        under = Image.new("RGBA", (W, H), BLACK + (0,))
        under.putalpha(scrim(max(head_y + 50, content_top(scene)), ty - 34))
        credit = Image.new("RGBA", (W, H), (0, 0, 0, 0))   # its own layer, so its
        photo_credit(credit, L["credit"])                  # dark outline lies over
        under.alpha_composite(credit)                      # the scrim, not into it
    else:
        card, cpad = photo_card(q, L["photo"], L["credit"])

    def p_of(t, start, length):
        return 1.0 if settled else prog(t, start, length)

    def holes(t):
        """The inset photo and its name tag where this stage draws them: the
        grain leaves out the real photo and the tag that crosses its edge."""
        r = p_of(t, t_speaker, rise_len)
        if r <= 0:
            return []
        dy = rise * (1 - r)
        px0, py0, px1, py1 = L["photo"]
        tx, tw, th = L["tag"][0], tag.width, tag.height
        return [(px0, py0 + dy, px1, py1 + dy), (tx, ty + dy, tx + tw, ty + th + dy)]

    def draw(im, t):
        r = p_of(t, t_speaker, rise_len)
        if not full and r > 0:
            lay(im, card, (40 - cpad, L["photo"][1] + rise * (1 - r) - cpad), r)
        if r > 0:
            lay(im, tag, (L["tag"][0], ty + rise * (1 - r)), r)
        glass(im, L["panel"], GLASS_ALPHA_PHOTO if full else GLASS_ALPHA)
        lit = sum(1 for k in times if k <= t)
        key_y = draw_para(im, L["lines"], QUOTE_TEXT_X, text_y, L["size"], L["lh"], lit)
        grow_line(im, QUOTE_LINE_X, L["line_from"], key_y, p_of(t, t_line, QUOTE_LINE_TIME))
        return im

    def inset_frame(t):
        return draw(canvas(scene), t)

    def text_over_photo(t):
        im = draw(under.copy(), t)
        im.alpha_composite(header)
        return im

    events = list(times) + [t_speaker, t_line]
    windows = [] if settled else [(t_speaker, t_speaker + rise_len), (t_line, t_line + QUOTE_LINE_TIME)]
    times_shown = sample_times(dur, events, windows)
    if full:
        return [(photo, partial(text_over_photo, t), t) for t in times_shown]
    return [(partial(inset_frame, t), header, t, holes(t)) for t in times_shown]


# --- claim vs denial ----------------------------------------------------------

VERSUS_PAD = 24              # the denial panel's own padding
VERSUS_KEY_SIZE, VERSUS_KEY_LH = 40, 54
VERSUS_KEY_WRAP = 560
VERSUS_MIN_CLAIM_H = 140
VERSUS_BADGE = 96
VERSUS_FIT_ERROR = ("versus: the claim would show under 140px tall; crop it with 'claim.keep' "
                    "or shorten the key sentence.")
VERSUS_LEAD = 0.15           # the denial panel starts rising this long before its words
VERSUS_RISE = 0.4
VERSUS_X_DELAY, VERSUS_X_STAMP = 0.2, 0.25    # the ✗ stamps this long after the last word, over this


def versus_layout(scene):
    """Where everything of a claim-vs-denial shot sits: dict with tag_bottom (y
    under the tag, None without 'flagged'), claim (box), crop (the part of the
    claim image shown, in its pixels), src_lines, src_y, denial (box),
    outlet_lines, key_lines, key_y and speaker_y (relative to the denial box).
    Raises ValueError when the claim can't be shown 140px tall."""
    from PIL import Image, ImageDraw
    v = scene["versus"]
    claim, den = v["claim"], v["denial"]
    d = ImageDraw.Draw(Image.new("RGB", (W, H)))
    inner = 640 - 2 * VERSUS_PAD
    outlet_lines = wrap(d, f"{den['outlet']} • {den['date']}", font(MONO_BOLD, 20), inner)
    key_lines = para_layout(d, "", den["key_sentence"], VERSUS_KEY_SIZE, VERSUS_KEY_WRAP)
    speaker_lines = wrap(d, f"— {den['speaker']}", font(BOLD, 24), inner)
    key_y = VERSUS_PAD + 30 * len(outlet_lines) + 10
    speaker_y = key_y + VERSUS_KEY_LH * len(key_lines) + 12
    den_h = speaker_y + 34 + 30 * (len(speaker_lines) - 1) + 22
    den_top = KEEP_BOTTOM - 14 - den_h
    top = content_top(scene)
    tag_bottom = None
    if claim.get("flagged"):
        tag_bottom = draw_tag(Image.new("RGBA", (W, H)), top, "DISINFORMATION POST", RED,
                              note=f"flagged by {claim['flagged']}")
        top = tag_bottom - 4
    with Image.open(claim["image"]) as im:
        iw, ih = im.size
    k = claim.get("keep") or (0, 0, 1, 1)
    crop = (round(k[0] * iw), round(k[1] * ih), round(k[2] * iw), round(k[3] * ih))
    cw0, ch0 = crop[2] - crop[0], crop[3] - crop[1]
    # The source line starts at the claim's left edge and wraps before x 680.
    # A narrower claim leaves it less room, and more lines leave the claim less
    # height (so it narrows): rewrap until the two agree.
    room = 640
    for _ in range(10):
        src_lines = wrap(d, claim["source"], font(MONO_BOLD, 18), room - STROKE_MARGIN)
        src_h = 26 * len(src_lines)
        avail = den_top - 14 - src_h - 10 - top
        scale = min(640 / cw0, avail / ch0)
        w, h = round(cw0 * scale), round(ch0 * scale)
        x = 40 + (640 - w) // 2
        if 680 - x >= room:
            break
        room = 680 - x
    if h < VERSUS_MIN_CLAIM_H:
        raise ValueError(scene_tag(scene) + VERSUS_FIT_ERROR)
    box = (x, top, x + w, top + h)
    return {"tag_bottom": tag_bottom, "claim": box, "crop": crop, "src_lines": src_lines,
            "src_y": box[3] + 10, "denial": (40, den_top, 680, den_top + den_h),
            "outlet_lines": outlet_lines, "key_lines": key_lines, "key_y": key_y,
            "speaker_lines": speaker_lines, "speaker_y": speaker_y}


def render_versus(scene, dur):
    """Stages of a claim-vs-denial shot: the claim under its tag; the denial
    panel rises in as the denial is spoken and its words light on the voice;
    then the claim dims and takes a red X."""
    from PIL import Image, ImageDraw
    v = scene["versus"]
    L = versus_layout(scene)
    layer, _ = text_layer(scene)
    if v["claim"].get("flagged"):
        draw_tag(layer, content_top(scene), "DISINFORMATION POST", RED,
                 note=f"flagged by {v['claim']['flagged']}")
    ld = ImageDraw.Draw(layer)
    for n, line in enumerate(L["src_lines"]):
        ld.text((L["claim"][0], L["src_y"] + 26 * n), line, font=font(MONO_BOLD, 18), fill=SOURCE_TEXT,
                stroke_width=2, stroke_fill=(0, 0, 0, 220))
    box = L["claim"]
    with Image.open(v["claim"]["image"]) as im:
        pic = im.convert("RGB").crop(L["crop"]).resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS)
    r = max(1, min(STILL_RADIUS if min(pic.size) >= 300 else STILL_RADIUS_SMALL,
                   pic.width // 2, pic.height // 2))
    veil = Image.new("RGBA", pic.size, (0, 0, 0, 120))
    shape = Image.new("L", (pic.width * 4, pic.height * 4), 0)
    ImageDraw.Draw(shape).rounded_rectangle([0, 0, shape.width - 1, shape.height - 1], radius=r * 4, fill=255)
    veil.putalpha(shape.resize(pic.size, Image.LANCZOS).point(lambda a: a * 120 // 255))

    den_box = L["denial"]
    pw, ph = den_box[2] - den_box[0], den_box[3] - den_box[1]
    plate = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    glass(plate, (0, 0, pw, ph), alpha=215)
    pd = ImageDraw.Draw(plate)
    for n, line in enumerate(L["outlet_lines"]):
        pd.text((VERSUS_PAD, VERSUS_PAD + 30 * n), line, font=font(MONO_BOLD, 20), fill=SOURCE_TEXT)
    for n, line in enumerate(L["speaker_lines"]):
        pd.text((VERSUS_PAD, L["speaker_y"] + 30 * n), line, font=font(BOLD, 24), fill=(210, 220, 235))

    kt, t_den, t_x = versus_timing(scene, dur)
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2

    def frame(t):
        im = canvas(scene)
        paste_card(im, pic, box[0], box[1])
        x = prog(t, t_x, VERSUS_X_STAMP)
        if x > 0:
            lay(im, veil, box[:2], x)
            dia = round(VERSUS_BADGE * (1.35 - 0.35 * x))
            badge, bpad = deny_badge(dia)
            lay(im, badge, (round(cx - dia / 2) - bpad, round(cy - dia / 2) - bpad))
        q = prog(t, t_den, VERSUS_RISE)
        if q > 0:
            p = plate.copy()
            draw_para(p, L["key_lines"], VERSUS_PAD, L["key_y"], VERSUS_KEY_SIZE, VERSUS_KEY_LH,
                      sum(1 for k in kt if k <= t))
            lay(im, p, (den_box[0], den_box[1] + 50 * (1 - q)), q)
        return im

    windows = [(t_den, t_den + VERSUS_RISE), (t_x, t_x + VERSUS_X_STAMP)]
    holes = [box]                      # a real screenshot: the grain leaves it out
    return [(partial(frame, t), layer, t, holes)
            for t in sample_times(dur, list(kt) + [t_den, t_x], windows)]


def versus_timing(scene, dur):
    """(key word times, panel rise start, ✗ stamp start) of a claim-vs-denial
    shot, in shot time. The panel rises as the speaker is named (the whole
    `speaker`, else the key sentence's first word), and never later than just
    before its first word lights; the ✗ stamps after the last word."""
    den = scene["versus"]["denial"]
    kt = key_times(scene, den["key_sentence"], dur)
    t_said = phrase_time(scene, den.get("speaker") or "", dur, None)
    t_den = max(min(kt[0] if t_said is None else t_said, kt[0]) - VERSUS_LEAD, 0.0)
    return kt, t_den, kt[-1] + VERSUS_X_DELAY


def versus_payoff(scene, dur):
    """When the claim's ✗ is fully stamped, in shot time."""
    return versus_timing(scene, dur)[2] + VERSUS_X_STAMP


NODE_STEP, NODE_H = 140, 64


def diagram_geometry(scene):
    """(top, step) of the diagram's node column: it starts below the caption
    band, and the step shrinks so every node ends above the bottom safe area."""
    # A run of shots of one diagram shares the geometry of its longest node
    # list ("_diagram_n"), so earlier nodes never shift when later ones appear.
    n = max(len(scene["diagram"]["nodes"]), scene.get("_diagram_n", 0))
    top = max(text_layer(scene)[1] + 20, content_top(scene) + 20)
    step = NODE_STEP if n < 2 else min(NODE_STEP, (KEEP_BOTTOM - top - NODE_H) / (n - 1))
    if step < NODE_H + 40:
        raise ValueError(f"scene {scene.get('id')}: {n} diagram nodes don't fit between the "
                         "captions and the bottom safe area; show fewer nodes per shot.")
    return top, step


def diagram_plate(scene):
    """The text-free start frame Muse animates for a diagram's motion clip:
    the background blue, a faint guide line where the arrows run and soft
    glows where the nodes will sit. No words, boxes or arrows: those are
    drawn by the build on top, exactly and on the narrated word."""
    from PIL import Image, ImageDraw, ImageFilter
    n = len(scene["diagram"]["nodes"])
    top, step = diagram_geometry(scene)
    glow = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(glow)
    y0, y1 = top + NODE_H // 2, top + (n - 1) * step + NODE_H // 2
    d.line([(W // 2, y0), (W // 2, y1)], fill=(70, 130, 220), width=10)
    for i in range(n):
        cy = top + i * step + NODE_H // 2
        d.ellipse([W // 2 - 120, cy - 45, W // 2 + 120, cy + 45], fill=(40, 105, 200))
    return glow.filter(ImageFilter.GaussianBlur(18))


# Diagram nodes and timeline dots share the summary panels' look (panel_plate):
# rounded, a gentle top-to-bottom shade, a soft shadow. Each is drawn once as a
# small RGBA plate (face + shadow, shadow pixels black with their own alpha) and
# cached, then laid on a frame: alpha-composited onto a transparent or RGBA
# frame, pasted through its alpha onto an opaque one, so no dark halos either way.
NODE_RADIUS = 14
NODE_SHADOW_BLUR, NODE_SHADOW_DROP, NODE_SHADOW_ALPHA = 5, 5, 120
NODE_SHADE_UP, NODE_SHADE_DOWN = 0.06, 0.12     # lighten the top / darken the bottom by this share
LINE_SHADOW_BLUR, LINE_SHADOW_DROP, LINE_SHADOW_ALPHA = 3, 3, 110
_PLATES = {}


def lay(im, plate, xy, opacity=1.0):
    """Lay an RGBA plate on im (RGB or RGBA) with its top-left at xy; opacity
    scales the plate's own alpha."""
    if opacity < 1.0:
        plate = plate.copy()
        plate.putalpha(plate.getchannel("A").point(lambda v: int(v * opacity)))
    if im.mode == "RGBA":
        im.alpha_composite(plate, (int(xy[0]), int(xy[1])))
    else:
        im.paste(plate, (int(xy[0]), int(xy[1])), plate)


def shadow_of(im, mask, blur=LINE_SHADOW_BLUR, drop=LINE_SHADOW_DROP, alpha=LINE_SHADOW_ALPHA):
    """Lay a soft black shadow of mask (an "L" image the size of im: what was
    drawn crisp) under it, offset down by drop. Call before drawing the shapes."""
    from PIL import Image, ImageChops, ImageFilter
    m = ImageChops.offset(mask, 0, drop).filter(ImageFilter.GaussianBlur(blur))
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    layer.putalpha(m.point(lambda v: v * alpha // 255))
    lay(im, layer, (0, 0))


def lifted_plate(w, h, fill, radius, blur, drop, shadow_alpha, shape="rect", outline=None):
    """(RGBA plate, pad): a w x h box or ellipse of fill, shaded (a little
    lighter on top, darker below) with a light top edge and a soft shadow, drawn
    4x and scaled down; pad pixels are added on every side for the shadow."""
    key = (w, h, fill, radius, blur, drop, shadow_alpha, shape, outline)
    if key in _PLATES:
        return _PLATES[key]
    from PIL import Image, ImageDraw, ImageFilter
    s = SUPERSAMPLE
    pad = 3 * blur + drop

    def mask(**kw):
        m = Image.new("L", (w * s, h * s), 0)
        dr = ImageDraw.Draw(m)
        if shape == "ellipse":
            dr.ellipse([0, 0, w * s - 1, h * s - 1], **kw)
        else:
            dr.rounded_rectangle([0, 0, w * s - 1, h * s - 1], radius=radius * s, **kw)
        return m.resize((w, h), Image.LANCZOS)

    shape_m = mask(fill=255)
    shade = Image.linear_gradient("L").resize((w, h), Image.BILINEAR)    # 0 top, 255 bottom
    top = tuple(round(c + (255 - c) * NODE_SHADE_UP) for c in fill)
    bottom = tuple(round(c * (1 - NODE_SHADE_DOWN)) for c in fill)
    out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("L", out.size, 0)
    sh.paste(shape_m, (pad, pad + drop))
    out.putalpha(sh.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: v * shadow_alpha // 255))
    face = Image.composite(Image.new("RGB", (w, h), bottom), Image.new("RGB", (w, h), top),
                           shade).convert("RGBA")
    face.putalpha(shape_m)
    out.alpha_composite(face, (pad, pad))
    edge = mask(outline=255, width=int(1.5 * s))
    fade = shade.point(lambda v: 60 - 50 * v // 255)                     # light edge, strongest on top
    light = Image.new("RGBA", (w, h), WHITE + (0,))
    light.putalpha(Image.composite(fade, Image.new("L", (w, h), 0), edge))
    out.alpha_composite(light, (pad, pad))
    if outline:                                   # a crisp dark ring (timeline dots)
        ring = mask(outline=255, width=2 * s)
        dark = Image.new("RGBA", (w, h), outline + (0,))
        dark.putalpha(ring)
        out.alpha_composite(dark, (pad, pad))
    _PLATES[key] = (out, pad)
    return out, pad


# Diagram links. An arrow is a rounded stroke with a notched ("stealth") head,
# stopping LINK_CLEAR short of both boxes. When the denial lands, the denied
# link's arrow gives way to a round red badge with a white X, centred in the
# gap and sized to it so it never touches a box. All drawn SUPERSAMPLE times
# larger, then scaled down.
LINK_W = 6                   # arrow stroke
LINK_HEAD_W, LINK_HEAD_L = 28, 22    # arrowhead width and length
LINK_CLEAR = 10              # space between an arrow and the boxes it joins
DENY_RED = (214, 40, 40)
DENY_MAX, DENY_MIN = 58, 30          # the badge's diameter, fitted to the gap


def _round_line(dr, p0, p1, width, fill):
    """A line with round caps (PIL lines have square ends)."""
    dr.line([p0, p1], fill=fill, width=width)
    r = width / 2
    for x, y in (p0, p1):
        dr.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def link_plate(length, color):
    """(RGBA plate, pad): a downward arrow `length` px long, tip at the
    bottom, with a soft shadow."""
    key = ("link", length, color)
    if key in _PLATES:
        return _PLATES[key]
    from PIL import Image, ImageDraw, ImageFilter
    s = SUPERSAMPLE
    w = LINK_HEAD_W + 4
    pad = 3 * LINE_SHADOW_BLUR + LINE_SHADOW_DROP
    m = Image.new("L", (w * s, length * s), 0)
    dr = ImageDraw.Draw(m)
    cx, lw = w * s / 2, LINK_W * s
    hl, hw = LINK_HEAD_L * s, LINK_HEAD_W * s / 2
    tip = length * s - 1
    notch = tip - hl * 0.72
    _round_line(dr, (cx, lw / 2), (cx, notch), lw, 255)
    dr.polygon([(cx, tip), (cx - hw, tip - hl), (cx, notch), (cx + hw, tip - hl)], fill=255)
    m = m.resize((w, length), Image.LANCZOS)
    out = Image.new("RGBA", (w + 2 * pad, length + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("L", out.size, 0)
    sh.paste(m, (pad, pad + LINE_SHADOW_DROP))
    out.putalpha(sh.filter(ImageFilter.GaussianBlur(LINE_SHADOW_BLUR))
                 .point(lambda v: v * LINE_SHADOW_ALPHA // 255))
    face = Image.new("RGBA", (w, length), color + (0,))
    face.putalpha(m)
    out.alpha_composite(face, (pad, pad))
    _PLATES[key] = (out, pad)
    return out, pad


def deny_badge(dia):
    """(RGBA plate, pad): the denial mark, a red disc with a white ring and
    a white X with round ends, over a soft shadow."""
    key = ("deny", dia)
    if key in _PLATES:
        return _PLATES[key]
    from PIL import Image, ImageDraw, ImageFilter
    s = SUPERSAMPLE
    pad = 3 * NODE_SHADOW_BLUR + NODE_SHADOW_DROP
    big = Image.new("RGBA", (dia * s, dia * s), (0, 0, 0, 0))
    dr = ImageDraw.Draw(big)
    ring = max(2, round(dia * 0.06)) * s
    dr.ellipse([0, 0, dia * s - 1, dia * s - 1], fill=WHITE + (255,))
    dr.ellipse([ring, ring, dia * s - 1 - ring, dia * s - 1 - ring], fill=DENY_RED + (255,))
    c, r = dia * s / 2, dia * s * 0.2
    sw = round(dia * 0.12 * s)
    _round_line(dr, (c - r, c - r), (c + r, c + r), sw, WHITE + (255,))
    _round_line(dr, (c - r, c + r), (c + r, c - r), sw, WHITE + (255,))
    face = big.resize((dia, dia), Image.LANCZOS)
    out = Image.new("RGBA", (dia + 2 * pad, dia + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("L", out.size, 0)
    sh.paste(face.getchannel("A"), (pad, pad + NODE_SHADOW_DROP))
    out.putalpha(sh.filter(ImageFilter.GaussianBlur(NODE_SHADOW_BLUR))
                 .point(lambda v: v * NODE_SHADOW_ALPHA // 255))
    out.alpha_composite(face, (pad, pad))
    _PLATES[key] = (out, pad)
    return out, pad


QUOTE_MARK_PAIRS = {'"': '"', "'": "'", "“": "”", "‘": "’"}
DENY_CALLOUT_DELAY, DENY_CALLOUT_SLIDE = 0.15, 0.3   # the callout follows the ✗ by this, sliding in over this


def callout_quote(text):
    """The callout's quote in curly quotation marks: one pair of marks the
    manifest already typed around it is replaced, and any other mark (a
    trailing apostrophe) stays."""
    t = text.strip()
    if len(t) >= 2 and QUOTE_MARK_PAIRS.get(t[0]) == t[-1]:
        t = t[1:-1].strip()
    return "“" + t + "”"


def callout_window(t_cross):
    """(start, end) of the deny callout sliding in after the ✗ lands at t_cross."""
    return t_cross + DENY_CALLOUT_DELAY, t_cross + DENY_CALLOUT_DELAY + DENY_CALLOUT_SLIDE


def deny_payoff(scene, dur):
    """When the deny callout is fully in, in shot time; 0.0 when the previous
    shot of the diagram already showed it."""
    _, t_cross = x_stage(scene, dur)
    return 0.0 if t_cross <= 0 else callout_window(t_cross)[1]


def deny_callout(scene):
    """(plate, x0, y, line_from, cy): the denial's callout beside the crossed
    link, as an RGBA plate with its left edge at x0 and top at y. It hangs from
    the gap, right of the badge and of the next node's box, so it covers no box
    or arrow: the quote (yellow, bold, in curly quotes added here) over who said
    it and where it was reported. line_from and cy are where the yellow line
    joining the badge to the callout starts. The quote shrinks from 34px to 26
    and the attribution from 18 to 16 until the callout ends inside the column
    (x 680); below that, or past the bottom safe area, it raises (naming the
    next node when its width is what leaves no room)."""
    from PIL import Image, ImageDraw
    d = scene["diagram"]
    deny = d["deny"]
    nodes = d["nodes"]
    top, step = diagram_geometry(scene)
    box_h = 65
    gap = step - box_h
    cross_at = d.get("cross_after", 1 if len(nodes) > 2 else 0)
    dia = int(max(DENY_MIN, min(DENY_MAX, gap - 18)))
    probe = ImageDraw.Draw(Image.new("RGB", (W, H)))
    nxt_right = 0
    if cross_at + 1 < len(nodes):
        nxt_right = W / 2 + (probe.textlength(nodes[cross_at + 1], font=font(BOLD, 34)) + 37) / 2
    x_badge = W / 2 + dia / 2 + 18
    x0 = max(x_badge, nxt_right + 18)
    quote = callout_quote(deny["quote"])
    lines = [deny["who"], deny["source"]]

    def fit(left):
        """(quote font, attribution font, width) of the largest size that ends
        inside x 680 when the callout starts at `left`, or None."""
        for k in range(0, 9):
            fq, fs = font(BOLD, 34 - k), font(MONO_BOLD, max(16, 18 - k // 2))
            tw = max([probe.textlength(quote, font=fq)] + [probe.textlength(t, font=fs) for t in lines])
            if left + tw + 28 <= 680:
                return fq, fs, tw
        return None

    sized = fit(x0)
    ph = 14 + 38 + 8 + 24 * len(lines) + 10
    y = top + cross_at * step + box_h + 6
    if sized is None and x0 > x_badge and fit(x_badge) is not None:
        raise ValueError(scene_tag(scene) + "diagram deny: the callout doesn't fit beside the next node "
                         f"{nodes[cross_at + 1]!r} at 26px; shorten that node or 'quote' or 'who'.")
    if sized is None or y + ph > KEEP_BOTTOM:
        raise ValueError(scene_tag(scene) + "diagram deny: the callout doesn't fit beside the chain at "
                         "26px; shorten 'quote' or 'who'.")
    fq, fs, tw = sized
    pw = int(tw + 28)
    plate = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    glass(plate, (0, 0, pw, ph), alpha=235, radius=14)
    pd = ImageDraw.Draw(plate)
    pd.text((14, 12), quote, font=fq, fill=YELLOW)
    for n, t in enumerate(lines):
        pd.text((14, 12 + 38 + 8 + 24 * n), t, font=fs, fill=SOURCE_TEXT)
    cy = top + cross_at * step + box_h + gap / 2
    return plate, x0, y, W / 2 + dia / 2 + 2, cy


def render_diagram(scene, dur):
    """Diagram stages. With "motion_clip" the stages are transparent
    overlays, drawn over the AI motion clip by render_shot."""
    from PIL import Image, ImageDraw
    transparent = bool(scene["diagram"].get("motion_clip"))
    nodes = scene["diagram"]["nodes"]
    stage = scene["diagram"].get("stage", len(nodes))
    reveal = scene["diagram"].get("reveal", False)
    # Index of the node whose outgoing arrow gets the denial X; default is
    # the second arrow (e.g. SINGAPORE / GIC / TEMASEK -> MSCI).
    cross_at = scene["diagram"].get("cross_after", 1 if len(nodes) > 2 else 0)
    top, step = diagram_geometry(scene)

    deny = scene["diagram"].get("deny")

    def frame(count, cross, q=None):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)) if transparent else Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(im)
        f = font(BOLD, 34)

        # The links first, then the boxes, the denial badge and the words, each
        # plate with its own cached shadow: every frame is drawn fresh, so
        # shadows never stack from one stage to the next.
        box_h = 65
        gap = step - box_h
        length = max(int(round(gap - 2 * LINK_CLEAR)), LINK_HEAD_L + 6)
        for i in range(count - 1):
            if cross and i == cross_at:
                continue                 # the denial badge takes this link's place
            plate, pad = link_plate(length, YELLOW)
            lay(im, plate, (round((W - plate.width) / 2),
                            round(top + i * step + box_h + (gap - length) / 2) - pad))
        y, boxes = top, []
        for i, name in enumerate(nodes[:count]):
            tw = d.textlength(name, font=f)
            x = (W - tw) / 2 - 18
            plate, pad = lifted_plate(round(tw + 37), 65, YELLOW if i == 0 else WHITE, NODE_RADIUS,
                                      NODE_SHADOW_BLUR, NODE_SHADOW_DROP, NODE_SHADOW_ALPHA)
            lay(im, plate, (round(x) - pad, round(y) - pad))
            boxes.append((name, x, y))
            y += step
        if cross:
            dia = int(max(DENY_MIN, min(DENY_MAX, gap - 18)))
            badge, bpad = deny_badge(dia)
            cy = top + cross_at * step + box_h + gap / 2            # mid-link
            lay(im, badge, (round(W / 2 - dia / 2) - bpad, round(cy - dia / 2) - bpad))
        for name, x, y in boxes:
            d.text((x + 18, y + 14), name, font=f, fill=BLACK)
        if cross and deny and q:
            plate, cx0, cy0, line_from, cy = deny_callout(scene)
            d.line([(line_from, cy), (line_from + (cx0 - line_from) * q, cy)], fill=YELLOW, width=3)
            lay(im, plate, (cx0 - 14 * (1 - q), cy0), q)
        return im

    layer = text_layer(scene)[0]
    shown = min(int(scene["diagram"].get("from", scene.get("_diagram_shown", 0))), len(nodes))
    if stage == "X":
        first, t_cross = x_stage(scene, dur)
        if t_cross <= 0:      # the previous shot of this diagram already showed the X
            return [(frame(len(nodes), True, 1.0), layer, 0.0)]
        out = [(frame(c, False), layer, t) for c, t in first] + [(frame(len(nodes), True), layer, t_cross)]
        if deny:        # the callout follows the X, sliding in
            t_c, t_in = callout_window(t_cross)
            out += [(partial(frame, len(nodes), True, prog(t, t_c, DENY_CALLOUT_SLIDE)), layer, t)
                    for t in sample_times(dur, [t_in], [(t_c, t_in)]) if t > t_cross]
        return out
    count = int(stage)
    # Nodes already on screen from an earlier shot of this diagram stay put;
    # the reveal continues from there instead of rebuilding from node 1.
    shown = min(shown, count)
    if reveal and count > max(shown, 1):
        times = node_times(scene, nodes[:count], dur)
        start = max(shown, 1)
        return [(frame(start, False), layer, 0.0)] +                [(frame(i, False), layer, times[i - 1]) for i in range(start + 1, count + 1)]
    return [(frame(count, False), layer, 0.0)]


def x_stage(scene, dur):
    """Stage "X": ([(node count, start time), ...], cross time). Nodes already
    shown by an earlier shot of the diagram are drawn at once (the rest are
    revealed on their words when "reveal" is on, else all at once). The red X
    snaps on when the denial's word ("deny.word") is spoken, where this shot
    says it (word_time), but never before the frame after the last revealed
    node nor past the shot's last frame; with no such word it lands at 40% of
    the shot, or just after the last node.
    Cross time 0.0 means the previous shot already showed the X: it is drawn
    from frame 0."""
    d = scene["diagram"]
    nodes = d["nodes"]
    if scene.get("_diagram_cross"):
        return [(len(nodes), 0.0)], 0.0
    shown = min(int(d.get("from", scene.get("_diagram_shown", 0))), len(nodes))
    word = (d.get("deny") or {}).get("word")
    t_word = word_time(scene, word, dur, None) if word else None
    last = (frames_for(dur) - 1) / FPS
    t_cross = 0.4 * dur
    first = [(len(nodes), 0.0)]
    if d.get("reveal") and 1 <= shown < len(nodes):
        times = node_times(scene, nodes, dur)
        first = [(max(shown, 1), 0.0)] + [(i, times[i - 1]) for i in range(shown + 1, len(nodes) + 1)]
        if t_word is None:
            t_cross = max(min(max(t_cross, times[-1] + 0.3), 0.9 * dur), times[-1] + 1 / FPS)
        else:
            t_cross = max(t_word, times[-1] + 1 / FPS)
    elif t_word is not None:
        t_cross = max(t_word, 1 / FPS)     # 0.0 would mean "already drawn"
    return first, min(t_cross, last)


def node_times(scene, nodes, dur):
    """When each node appears, in shot time. A node appears when its first
    word is spoken, using the same word times as the captions (measured
    by Whisper on the narration, so the node and its caption word light up
    on the same frame). Nodes not named in the narration fall back to
    even spacing over the first 70% of the shot."""
    def norm(w):
        return re.sub(r"[^a-z0-9]", "", w.lower())
    words = [norm(w) for w in scene.get("narration", "").split()]
    scene_dur = scene.get("_scene_dur", dur)
    word_times = scene.get("_word_times")
    if not word_times or len(word_times) != len(words):
        word_times = [n / max(len(words), 1) * scene_dur for n in range(len(words))]
    offset = scene.get("_shot_start", 0.0)
    latest = max(0.0, dur - 0.5)
    times = []
    for k, node in enumerate(nodes):
        first = norm(node.split()[0])
        hit = next((n for n, w in enumerate(words) if first and w.startswith(first)), None)
        if k == 0:
            times.append(0.0)
        elif hit is not None and words:
            times.append(min(max(word_times[hit] - offset, 0.0), latest))
        else:
            times.append(None)     # not named: placed between its neighbours below
    # Nodes the narration never names go evenly between the named ones
    # around them (or toward 70% of the shot at the end).
    k = 1
    while k < len(times):
        if times[k] is None:
            j = k
            while j < len(times) and times[j] is None:
                j += 1
            t0 = times[k - 1]
            t1 = times[j] if j < len(times) else min(latest, max(0.7 * dur, t0 + 0.6 * (j - k)))
            for n in range(k, j):
                times[n] = t0 + (t1 - t0) * (n - k + 1) / (j - k + 1)
            k = j
        k += 1
    # Keep nodes in order even if the narration names them out of order.
    for k in range(1, len(times)):
        times[k] = max(times[k], times[k - 1] + 1 / FPS)
    return times


def timeline_layout(scene):
    """(text layer, blocks, spacing) of a timeline shot. A shot that
    continues an earlier one keeps that shot's spacing ("_timeline_extra",
    unless it no longer fits), so the events already shown stay where they were."""
    from PIL import Image, ImageDraw
    events = scene["timeline"]["events"]
    layer, top = text_layer(scene)
    f_text = font(BOLD, 30)
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    blocks, y = [], max(top + 30, content_top(scene))
    for ev in events:
        lines = wrap(probe, ev["text"], f_text, 590)
        h = 34 + len(lines) * 38 + 30 + 36
        blocks.append((y, lines, ev))
        y += h
    if y > KEEP_BOTTOM:
        raise ValueError(f"scene {scene.get('id')}: timeline runs to y={y}, past the "
                         f"bottom safe area ({KEEP_BOTTOM}); split it into more shots.")
    # Spread the events over the free space above the bottom safe area (up to 90px
    # extra between events), so the frame doesn't end in an empty half.
    extra = min(90, (KEEP_BOTTOM - 40 - y) / max(len(events) - 1, 1))
    if scene.get("_timeline_extra") is not None:
        extra = min(extra, scene["_timeline_extra"])
    blocks = [(by + k * extra, lines, ev) for k, (by, lines, ev) in enumerate(blocks)]
    return layer, blocks, extra


def render_timeline(scene, dur):
    """Vertical timeline: a line with one dot per event; each event shows
    its time, what happened, and its source. Events appear one at a time
    over the first 75% of the shot, then hold. A shot that continues an
    earlier one (or has "from": n) draws the events already shown at once
    and reveals only the new ones. Fits about 3 events per shot; split a
    longer timeline into shots."""
    from PIL import Image, ImageDraw
    events = scene["timeline"]["events"]
    layer, blocks, _ = timeline_layout(scene)
    f_time, f_src = font(MONO_BOLD, 24), font(MONO_BOLD, 18)
    f_text = font(BOLD, 30)

    def frame(n):
        im = canvas(scene)
        d = ImageDraw.Draw(im)
        if n:
            last_y = blocks[n - 1][0] + 12
            lm = Image.new("L", (W, H), 0)           # the line's soft shadow, under it
            ImageDraw.Draw(lm).line([(58, blocks[0][0] + 12), (58, last_y)], fill=255, width=4)
            shadow_of(im, lm, blur=2, drop=2, alpha=100)
            d.line([(58, blocks[0][0] + 12), (58, last_y)], fill=YELLOW, width=4)
        dot, dpad = lifted_plate(23, 23, YELLOW, 0, 3, 3, 140, shape="ellipse", outline=BLACK)
        for k, (by, lines, ev) in enumerate(blocks[:n]):
            lay(im, dot, (47 - dpad, round(by) + 1 - dpad))
            d.text((90, by), ev["time"], font=f_time, fill=YELLOW)
            yy = by + 34
            for line in lines:
                d.text((90, yy), line, font=f_text, fill=WHITE)
                yy += 38
            d.text((90, yy + 4), ev.get("source", ""), font=f_src, fill=SOURCE_TEXT)
        return im

    shown = min(int(scene["timeline"].get("from", scene.get("_timeline_shown", 0))), len(events))
    if shown >= 1:
        new = len(events) - shown
        step = 0.75 * dur / (new + 1)
        return [(frame(shown), layer, 0.0)] +                [(frame(shown + j), layer, j * step) for j in range(1, new + 1)]
    step = 0.75 * dur / max(len(events), 1)
    return [(frame(k), layer, (k - 1) * step) for k in range(1, len(events) + 1)]


# The end card's vertical rhythm, tight enough that the full card's tallest
# top block (16:9) fits under a two-line closing line with a two-line
# disclosure.
END_POINTER_TOP_GAP = 28    # px between the closing line and the preview card
POINTER_READ_GAP = 20       # px between the preview card and its "READ THE FULL STORY" line
POINTER_READ_H = 40         # the "READ THE FULL STORY" line, at its usual one line
DISCLOSURE_GAP = 22         # px above the disclosure line


def read_line(d, outlet):
    """(font, lines, line height, height) for "READ THE FULL STORY — <outlet>":
    26px on one line when it fits, else shrunk to 18px and wrapped onto a
    second line, never past the content edge."""
    text = f"READ THE FULL STORY — {outlet}"
    r = fit_lines(d, text, BOLD, 26, 18, 640, 2 * 26 * 1.18)
    if not r:
        raise RuntimeError(f"the end card's line {text!r} doesn't fit on two lines; use the "
                           "outlet's usual short name in pointer 'outlet'.")
    f, lines, lh = r
    return f, lines, lh, max(POINTER_READ_H, round(lh * len(lines)) + 10)


def pointer_height(scene, compact):
    """Height draw_pointer will take, from the top of the preview card to the
    bottom of the disclosure line."""
    from PIL import Image, ImageDraw
    d = ImageDraw.Draw(Image.new("RGB", (W, H)))
    p = scene.get("pointer")
    h = 0
    if p:
        h += preview_card(p, compact)[0].height + POINTER_READ_GAP + read_line(d, p["outlet"])[3]
    if scene.get("disclosure"):
        h += DISCLOSURE_GAP + 24 * len(wrap(d, scene["disclosure"],
                                            text_font(REG, 17, scene["disclosure"]), 640))
    return h


def draw_pointer(im, d, scene, y, compact):
    """The pointer to the full story (a link preview the build draws; see
    reel_pointer.py), its "READ THE FULL STORY" line and the disclosure line
    under it, from y down. Returns the y below them and the boxes on im where
    the article's photo sits (none without one), for the grain to leave out.
    compact: the form for the end card with summary panels (photo on the left)."""
    p = scene.get("pointer")
    holes = []
    if p:
        card, photo = preview_card(p, compact)
        x0 = (W - CARD_W) // 2
        if im.mode == "RGBA":
            im.alpha_composite(card, dest=(x0, y))
        else:
            im.paste(card, (x0, y), card)
        if photo:
            holes.append((x0 + photo[0], y + photo[1], x0 + photo[2], y + photo[3]))
        y += card.height + POINTER_READ_GAP
        f, lines, lh, read_h = read_line(d, p["outlet"])
        for k, ln in enumerate(lines):
            d.text((40, y + k * lh), ln, font=f, fill=YELLOW)
        y += read_h
    if scene.get("disclosure"):
        # Small and muted, directly under the pointer.
        f = text_font(REG, 17, scene["disclosure"])
        yy = y + DISCLOSURE_GAP
        for line in wrap(d, scene["disclosure"], f, 640):
            d.text((40, yy), line, font=f, fill=SOURCE_TEXT)
            yy += 24
        y = yy
    return y, holes


def render_end_card(scene, warnings):
    """The end card without summary panels: closing line, pointer and
    disclosure line, and no captions, so nothing competes with the pointer."""
    from PIL import ImageDraw
    im = canvas(scene)
    d = ImageDraw.Draw(im)
    y = draw_headline(d, SAFE_TOP, scene.get("headline", "CHECK BEFORE YOU SHARE"),
                      scene.get("yellow_words"), size=HEADLINE_SIZE)
    y, holes = draw_pointer(im, d, scene, y + END_POINTER_TOP_GAP, compact=False)
    if y > KEEP_BOTTOM:
        raise RuntimeError(f"beat {scene.get('id')}: the end card runs to y={y}, into the bottom "
                           f"safe area (below {KEEP_BOTTOM}). Shorten the closing line or the "
                           "disclosure line; the pointer's title is the article's headline and "
                           "is never shortened.")
    return [(im, None, 0.0, holes)]


def captioned(sh):
    """Whether a shot carries captions: every shot but an end card without
    summary panels, where nothing competes with the pointer. With panels, the
    loop-back narration is long and the panels need it, so it stays captioned."""
    return not (sh.get("end_card") and not sh.get("summary"))


def summary_title(scene):
    """The top line of the end card: its closing line."""
    return scene.get("headline") or "CHECK BEFORE YOU SHARE"


def half_panel(p):
    """A plain figure or a donut sits two to a row; a proportion bar, a
    compare chart and a distinction each take a full row."""
    return "value" in p and "bar" not in p and "compare" not in p


def summary_rows(panels):
    """Figures and donuts go two to a row; every other panel takes a full row."""
    rows, pend = [], []
    for p in panels:
        if half_panel(p):
            pend.append(p)
            if len(pend) == 2:
                rows.append(pend)
                pend = []
            continue
        if pend:
            rows.append(pend)
            pend = []
        rows.append([p])
    if pend:
        rows.append(pend)
    return rows


def card_rows(scene):
    """The summary panels of a shot, in rows as the card lays them out."""
    return summary_rows(scene["summary"].get("panels", []))


CHART_FILL_STEPS = 4         # a chart panel's fill grows in this many steps as it lands
TRACK = (52, 86, 160)        # the unfilled part of a bar or ring, lighter than PANEL
# A summary panel has depth, so the card reads as panels lifted off the
# background rather than flat boxes: a top-to-bottom shade around PANEL, a
# light edge strongest along the top, and a soft shadow below.
PANEL_TOP, PANEL_BOTTOM = (30, 58, 124), (14, 30, 72)
PANEL_RADIUS = 14
PANEL_SHADOW_BLUR, PANEL_SHADOW_DROP, PANEL_SHADOW_ALPHA = 6, 6, 120
PANEL_EDGE_TOP, PANEL_EDGE_BOTTOM = 70, 15     # light edge's alpha, top and bottom
SUPERSAMPLE = 4              # drawn this many times larger, then scaled down: smooth curves


def panel_plate(w, h):
    """A summary panel's face, w x h, on a transparent RGBA image padded by
    the returned pad on every side for its shadow: (image, pad)."""
    from PIL import Image, ImageDraw, ImageFilter
    s = SUPERSAMPLE
    pad = 3 * PANEL_SHADOW_BLUR + PANEL_SHADOW_DROP

    def rounded(**kw):
        m = Image.new("L", (w * s, h * s), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, w * s - 1, h * s - 1],
                                            radius=PANEL_RADIUS * s, **kw)
        return m.resize((w, h), Image.LANCZOS)

    shape = rounded(fill=255)
    shade = Image.linear_gradient("L").resize((w, h), Image.BILINEAR)   # 0 top, 255 bottom
    out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    shadow = Image.new("L", out.size, 0)
    shadow.paste(shape, (pad, pad + PANEL_SHADOW_DROP))
    out.putalpha(shadow.filter(ImageFilter.GaussianBlur(PANEL_SHADOW_BLUR))
                 .point(lambda v: v * PANEL_SHADOW_ALPHA // 255))
    face = Image.composite(Image.new("RGB", (w, h), PANEL_BOTTOM),
                           Image.new("RGB", (w, h), PANEL_TOP), shade).convert("RGBA")
    face.putalpha(shape)
    out.alpha_composite(face, (pad, pad))
    edge = rounded(outline=255, width=int(1.5 * s))
    fade = shade.point(lambda v: PANEL_EDGE_TOP + (PANEL_EDGE_BOTTOM - PANEL_EDGE_TOP) * v // 255)
    light = Image.new("RGBA", (w, h), WHITE + (0,))
    light.putalpha(Image.composite(fade, Image.new("L", (w, h), 0), edge))
    out.alpha_composite(light, (pad, pad))
    return out, pad


def is_chart(p):
    return any(k in p for k in ("bar", "compare", "donut"))


END_SUMMARY_ROWS = 2         # rows of panels that fit on the end card above the pointer


def end_summary_layout(scene, top):
    """Row height for the end card with summary panels. The pointer's
    compact card takes the height its title needs (150px or more); the panel
    rows give way, from 150px down to 120px. Raises when they still don't
    fit above the bottom safe area."""
    sid = scene.get("id")
    rows = card_rows(scene)
    if len(rows) > END_SUMMARY_ROWS:
        raise RuntimeError(f"beat {sid}: the end card has {len(rows)} rows of summary panels; "
                           f"{END_SUMMARY_ROWS} fit above the pointer (up to 4 figures, or 2 "
                           "figures and one distinction). Cut panels.")
    gap = 12
    ptr_h = pointer_height(scene, compact=True)
    for row_h in range(150, 119, -2):
        panels_h = len(rows) * row_h + gap * (len(rows) - 1) + 24
        if top + panels_h + ptr_h <= KEEP_BOTTOM:
            return row_h
    raise RuntimeError(f"beat {sid}: the summary panels, pointer and disclosure line don't fit "
                       f"on the end card above y={KEEP_BOTTOM}. Cut a row of panels, or shorten "
                       "the disclosure line or the closing line.")


def render_summary(scene, dur, warnings):
    """The end card with summary panels ("end_card": true with "summary"):
    the closing line on top, the captions under it, the reel's key figures
    and distinctions (at most two rows), then the pointer and disclosure line,
    on the background blue. Readable at a glance and in a screenshot: equal
    panels, fixed margins, no clipped text. The pointer and disclosure line
    are there from the first frame; the panels appear one after another
    (SUMMARY_STAGGER apart, tighter in a short shot so all are in by
    SUMMARY_BUILD_SHARE of it), then the card holds.

    summary: {"panels": [...]}
    A panel is a figure {"value": "$6.3B", "label": "...", "source": "..."}
    or a distinction {"pair": [{"title": "REAL", "text": "..."},
    {"title": "FALSE", "text": "..."}]}."""
    from PIL import Image, ImageDraw
    sid = scene.get("id")
    base = canvas(scene)
    d = ImageDraw.Draw(base)
    y = draw_headline(d, SAFE_TOP, summary_title(scene), scene.get("yellow_words"),
                      size=HEADLINE_SIZE)
    rows = card_rows(scene)
    top = max(y + 24, content_top(scene))
    gap, margin, pad = 12, 40, 14
    row_h = end_summary_layout(scene, top)
    panels_bottom = top + len(rows) * row_h + gap * (len(rows) - 1)
    _, holes = draw_pointer(base, d, scene, panels_bottom + 24, compact=True)
    boxes = []
    for r, row in enumerate(rows):
        ry = top + r * (row_h + gap)
        cw = (W - 2 * margin - gap * (len(row) - 1)) / len(row)
        for c, p in enumerate(row):
            x0 = margin + c * (cw + gap)
            boxes.append((x0, ry, x0 + cw, ry + row_h, p))
    # Every panel uses the same type sizes: the largest that fits the
    # fullest panel (first pass measures on a scratch image, second draws).
    defaults = {"value": (72, 34), "label": (26, 17), "title": (34, 20), "body": (26, 17),
                "ring": (30, 14), "side": (24, 15), "name": (22, 15), "amount": (26, 16)}
    cap = {role: hi for role, (hi, _) in defaults.items()}
    src_size = 15

    def fit(dd, role, text, path, max_w, max_h, fixed):
        hi, lo = defaults[role]
        size = cap[role] if fixed else hi
        r = fit_lines(dd, text, path, size, size if fixed else lo, max_w, max_h)
        if r and not fixed:
            cap[role] = min(cap[role], r[0].size)
        return r

    def source(dd, p, x, x1, y1, max_w, right=None):
        """The panel's source line at the bottom, shrunk (never clipped) to max_w."""
        if not p.get("source"):
            return
        r = fit_lines(dd, p["source"], MONO, src_size, 12, max_w, src_size * 1.3)
        if not r:
            raise RuntimeError(f"beat {sid}: summary source {p['source']!r} doesn't fit; "
                               "shorten it.")
        dd.text((x, y1 - pad - src_size - 2), r[1][0], font=r[0], fill=SOURCE_TEXT)
        if right:
            f = font(MONO, src_size)
            dd.text((x1 - pad - dd.textlength(right, font=f), y1 - pad - src_size - 2),
                    right, font=f, fill=SOURCE_TEXT)

    under = {}      # what lay under each panel before it first landed

    def face(im, x0, y0, x1, y1):
        """The panel's face and shadow (panel_plate) on im. A chart panel is
        drawn again as it fills: the pixels under it are put back first, so
        its shadow and soft edges never build up."""
        ix, iy = round(x0), round(y0)
        plate, ppad = panel_plate(round(x1) - ix, round(y1) - iy)
        at = (ix - ppad, iy - ppad)
        if at in under:
            im.paste(under[at], at)
        else:
            under[at] = im.crop(at + (at[0] + plate.width, at[1] + plate.height))
        if im.mode == "RGBA":
            im.alpha_composite(plate, dest=at)
        else:
            im.paste(plate, at, plate)

    def panel(dd, box, fixed, t=1.0, im=None):
        x0, y0, x1, y1, p = box
        if im is not None:
            face(im, x0, y0, x1, y1)
        iw, ih = x1 - x0 - 2 * pad, y1 - y0 - 2 * pad
        src_h = src_size + 8 if p.get("source") else 0
        if "bar" in p:
            # Proportion bar: the figure and its label on one line, then a bar
            # from 0 to 100% filled to the share, then the source with "100%"
            # at the bar's end so the scale is on screen.
            v = fit(dd, "value", p["value"], BOLD, iw * 0.4, ih * 0.42, fixed)
            if not v:
                raise RuntimeError(f"beat {sid}: summary bar {p['value']!r} doesn't fit; "
                                   "shorten its value.")
            vw = max(dd.textlength(ln, font=v[0]) for ln in v[1])
            line_h = v[2] * len(v[1])
            lx = x0 + pad + vw + 14
            lab = fit(dd, "side", p.get("label", ""), REG, x1 - pad - lx, line_h, fixed) \
                if p.get("label") else (None, [], 0)
            bar_h = 16
            if not lab or line_h + 8 + bar_h + 6 + src_h > ih:
                raise RuntimeError(f"beat {sid}: summary bar {p['value']!r} doesn't fit "
                                   "without clipping; shorten its label.")
            yy = y0 + pad
            for ln in v[1]:
                dd.text((x0 + pad, yy), ln, font=v[0], fill=YELLOW)
                yy += v[2]
            ly = y0 + pad + (line_h - lab[2] * len(lab[1])) / 2
            for ln in lab[1]:
                dd.text((lx, ly), ln, font=lab[0], fill=WHITE)
                ly += lab[2]
            by = y0 + pad + line_h + 8
            bx0, bx1 = x0 + pad, x1 - pad
            dd.rounded_rectangle([bx0, by, bx1, by + bar_h], radius=bar_h // 2, fill=TRACK)
            share = max(0.0, min(1.0, float(p["bar"])))
            fw = (bx1 - bx0) * share * t
            if fw > 0:
                # A tiny share still shows as a sliver, never as nothing.
                dd.rounded_rectangle([bx0, by, bx0 + max(fw, 4), by + bar_h],
                                     radius=bar_h // 2, fill=YELLOW)
            source(dd, p, x0 + pad, x1, y1, iw * 0.7, right="100%")
            return
        if "compare" in p:
            # Compare bars: two or three amounts in one unit on one scale that
            # starts at zero, each with its name on the left and its figure at
            # the bar's end.
            items = p["compare"]
            rh = (ih - src_h) / len(items)
            names = []
            for it in items:
                r = fit(dd, "name", it.get("label", ""), REG, 200, rh, fixed)
                if not r or len(r[1]) > 1:
                    raise RuntimeError(f"beat {sid}: compare label {it.get('label')!r} doesn't "
                                       "fit on one line; shorten it.")
                names.append(r)
            f_name = names[0][0]
            nx = x0 + pad + max(dd.textlength(r[1][0], font=f_name) for r in names) + 14
            amts = []
            for it in items:
                r = fit(dd, "amount", it.get("value", ""), BOLD, 150, rh, fixed)
                if not r:
                    raise RuntimeError(f"beat {sid}: compare value {it.get('value')!r} doesn't "
                                       "fit; shorten it.")
                amts.append(r)
            vw = max(dd.textlength(r[1][0], font=r[0]) for r in amts) + 10
            span = x1 - pad - vw - nx
            top_amt = max(float(it["amount"]) for it in items) or 1.0
            bar_h = max(10, min(22, rh * 0.55))
            for k, (it, nm, am) in enumerate(zip(items, names, amts)):
                cy = y0 + pad + rh * k + rh / 2
                dd.text((x0 + pad, cy - nm[2] / 2), nm[1][0], font=nm[0], fill=WHITE)
                w = span * float(it["amount"]) / top_amt * t
                dd.rounded_rectangle([nx, cy - bar_h / 2, nx + span, cy + bar_h / 2],
                                     radius=4, fill=TRACK)
                if w > 0:
                    dd.rounded_rectangle([nx, cy - bar_h / 2, nx + max(w, 4), cy + bar_h / 2],
                                         radius=4, fill=YELLOW if k == 0 else WHITE)
                dd.text((nx + span + 10, cy - am[2] / 2), am[1][0], font=am[0], fill=YELLOW)
            source(dd, p, x0 + pad, x1, y1, iw)
            return
        if "donut" in p:
            # Donut: one share as a ring filled clockwise from the top, the
            # figure in its middle, the label beside it, the source along the
            # bottom as on every panel.
            avail = ih - src_h
            dia = min(avail, 100)
            rx0, ry0 = x0 + pad, y0 + pad + (avail - dia) / 2
            ring = max(10, dia * 0.15)
            dd.ellipse([rx0, ry0, rx0 + dia, ry0 + dia], outline=TRACK, width=int(ring))
            share = max(0.0, min(1.0, float(p["donut"])))
            if share * t > 0:
                dd.arc([rx0, ry0, rx0 + dia, ry0 + dia], -90, -90 + 360 * share * t,
                       fill=YELLOW, width=int(ring))
            inner = dia - 2 * ring
            v = fit(dd, "ring", p["value"], BOLD, inner * 0.85, inner * 0.6, fixed)
            if not v or len(v[1]) > 1:
                raise RuntimeError(f"beat {sid}: donut value {p['value']!r} doesn't fit "
                                   "inside the ring; shorten it.")
            tw = dd.textlength(v[1][0], font=v[0])
            dd.text((rx0 + dia / 2 - tw / 2, ry0 + dia / 2 - v[0].size * 0.62), v[1][0],
                    font=v[0], fill=YELLOW)
            sx = rx0 + dia + 14
            sw = x1 - pad - sx
            lab = fit(dd, "side", p.get("label", ""), REG, sw, avail, fixed) \
                if p.get("label") else (None, [], 0)
            if not lab:
                raise RuntimeError(f"beat {sid}: donut label {p.get('label')!r} doesn't fit "
                                   "beside the ring; shorten it.")
            yy = y0 + pad + (avail - lab[2] * len(lab[1])) / 2
            for ln in lab[1]:
                dd.text((sx, yy), ln, font=lab[0], fill=WHITE)
                yy += lab[2]
            source(dd, p, x0 + pad, x1, y1, iw)
            return
        if "value" in p:
            src_h = src_size + 8 if p.get("source") else 0
            v = fit(dd, "value", p["value"], BOLD, iw, ih * 0.42, fixed)
            used = v[2] * len(v[1]) if v else 0
            lab = fit(dd, "label", p.get("label", ""), REG, iw, ih - used - src_h - 6, fixed) \
                if p.get("label") else (None, [], 0)
            if not v or not lab:
                raise RuntimeError(f"beat {sid}: summary panel {p.get('value')!r} doesn't fit "
                                   "without clipping; shorten its value or label.")
            yy = y0 + pad
            for ln in v[1]:
                dd.text((x0 + pad, yy), ln, font=v[0], fill=YELLOW)
                yy += v[2]
            yy += 6
            for ln in lab[1]:
                dd.text((x0 + pad, yy), ln, font=lab[0], fill=WHITE)
                yy += lab[2]
            if p.get("source"):
                dd.text((x0 + pad, y1 - pad - src_size - 2), p["source"],
                        font=font(MONO, src_size), fill=SOURCE_TEXT)
            return
        hw = (x1 - x0 - gap) / 2
        for h, half in enumerate(p["pair"][:2]):
            hx0 = x0 + h * (hw + gap)
            if h:
                dd.line([(hx0 - gap / 2, y0 + pad), (hx0 - gap / 2, y1 - pad)],
                        fill=SOURCE_TEXT, width=2)
            t = fit(dd, "title", half.get("title", ""), BOLD, hw - 2 * pad, 50, fixed)
            body = fit(dd, "body", half.get("text", ""), REG, hw - 2 * pad, ih - 56, fixed)
            if not t or not body:
                raise RuntimeError(f"beat {sid}: summary distinction {half.get('title')!r} "
                                   "doesn't fit without clipping; shorten it.")
            yy = y0 + pad
            for ln in t[1]:
                dd.text((hx0 + pad, yy), ln, font=t[0], fill=YELLOW)
                yy += t[2]
            yy += 10
            for ln in body[1]:
                dd.text((hx0 + pad, yy), ln, font=body[0], fill=WHITE)
                yy += body[2]

    step = summary_stagger(scene, dur)
    scratch = ImageDraw.Draw(Image.new("RGB", (W, H)))
    for box in boxes:
        panel(scratch, box, fixed=False)
    stages = [(base.copy(), None, 0.0)]
    grow = [(base.copy(), None, 0.0)]       # the same, with charts filling in
    for k, box in enumerate(boxes):
        if is_chart(box[4]):
            # A chart fills over its own slot, ending as the panel lands, so
            # the finished card's hold is unchanged.
            for j in range(1, CHART_FILL_STEPS):
                panel(d, box, fixed=True, t=j / CHART_FILL_STEPS, im=base)
                grow.append((base.copy(), None, step * (k + j / CHART_FILL_STEPS)))
        panel(d, box, fixed=True, im=base)
        stages.append((base.copy(), None, step * (k + 1)))
        grow.append(stages[-1])
    stages_all = len(boxes)
    # A shot that continues the same summary starts with the panels the
    # previous shot ended with already shown.
    shown = min(int(scene.get("_summary_shown", 0)), stages_all)
    if shown:
        grow = [(stages[shown][0], None, 0.0)] + \
               [(stages[k][0], None, step * (k - shown)) for k in range(shown + 1, stages_all + 1)]
    return [st + (holes,) for st in grow]


def summary_stagger(scene, dur):
    """Seconds between panels: SUMMARY_STAGGER, tightened so the last panel
    is in by SUMMARY_BUILD_SHARE of the shot and the finished card holds."""
    n = sum(len(r) for r in card_rows(scene))
    todo = n - min(int(scene.get("_summary_shown", 0)), n)
    if todo <= 0:
        return SUMMARY_STAGGER
    return min(SUMMARY_STAGGER, SUMMARY_BUILD_SHARE * dur / todo)


def summary_hold(scene, dur):
    """(seconds the finished card is on screen, seconds it needs)."""
    n = sum(len(r) for r in card_rows(scene))
    todo = n - min(int(scene.get("_summary_shown", 0)), n)
    held = frames_for(dur) / FPS - todo * summary_stagger(scene, dur)
    return held, max(SUMMARY_HOLD_MIN, SUMMARY_HOLD_PER_PANEL * n)


def summary_panels_shown(scene, dur):
    """Panels on screen at the summary shot's last frame."""
    n = sum(len(r) for r in card_rows(scene))
    shown = min(int(scene.get("_summary_shown", 0)), n)
    last = (frames_for(dur) - 1) / FPS
    return min(n, shown + int(last / summary_stagger(scene, dur) + 1e-9))


STAT_COUNT_SECONDS = 0.6     # a numeric stat counts up over this, ease-out
STAT_POP = (0.72, 0.9, 1.06, 1.0)   # a non-numeric stat pops in over 4 steps (0.05s each)
STAT_GAP = 40                # px between stacked figures


def stat_figures(st):
    """A stat's figures, in the order they are said: "figures" (related
    figures sharing the shot), or the single "value"/"label"/"at"."""
    if st.get("figures"):
        return st["figures"]
    return [{k: st[k] for k in ("value", "label", "at") if k in st}]


def stat_times(scene, dur):
    """When each figure lands, in shot time: the narrated word that starts
    with the figure's digits (the same measured word times as the captions),
    searched after the previous figure's word, so a repeated number lands
    on its own mention; else the figure's "at"; else 0.3s into the shot for
    the first figure and one count-up after the previous one for the rest."""
    words = [_norm_word(w) for w in scene.get("narration", "").split()]
    wt = scene.get("_word_times")
    timed = bool(wt) and len(wt) == len(words)
    off = scene.get("_shot_start", 0.0)
    times, n0 = [], 0
    for i, fig in enumerate(stat_figures(scene["stat"])):
        t = None
        if "at" in fig:
            t = float(fig["at"])
        else:
            digits = _norm_word(str(fig["value"]))
            if digits and timed:
                for n in range(n0, len(words)):
                    w = words[n]
                    if w and (w.startswith(digits) or digits.startswith(w)) \
                            and wt[n] >= off - 0.05:
                        t, n0 = wt[n] - off, n + 1
                        break
        if t is None:
            t = min(0.3, dur / 4) if i == 0 else times[-1] + STAT_COUNT_SECONDS
        t = max(times[-1] if times else 0.0, min(t, dur - 0.3))
        times.append(max(0.0, t))
    return times


def render_stat(scene, dur):
    """A stat shot: one sourced figure, or up to STAT_MAX_FIGURES related
    ones stacked in the order they are said, each big with a short label
    under it and arriving on the word that says it. A plain number counts up
    to its value (STAT_COUNT_SECONDS, ease-out); anything else ("0 of 5",
    "21 OCT") pops in. The first figure's label shows from the first frame, so
    the shot is never empty while the voice leads up to it; each later figure
    arrives with its label, in a place kept for it from the start, so nothing
    moves when it lands. Over the story background (or the plain blue
    without one) with grain, or as transparent stages over an AI motion clip
    ("motion_clip"), like the diagram.

    stat: {"value": "9.2", "label": "severity score, 10 = most severe",
           "source": "PHP ADVISORY • 21 OCT 2026", "motion_clip": "...",
           "clip_start": 0, "at": 0.4}
    or    {"figures": [{"value": "~400", "label": "posts"},
                       {"value": "~12M", "label": "views", "at": 1.2}],
           "source": "CNA VERIFY • 29 OCT 2026"}"""
    from PIL import Image, ImageDraw
    st = scene["stat"]
    figs = stat_figures(st)
    transparent = bool(st.get("motion_clip"))
    layer = text_layer(scene)[0]
    values = [str(fg["value"]) for fg in figs]
    top, bottom = content_top(scene), KEEP_BOTTOM
    d0 = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    f_lab = font(BOLD, 40)
    labs = [wrap(d0, fg.get("label", ""), f_lab, W - 120) for fg in figs]

    def block(sz):
        return sum(sz + 30 + 50 * len(ln) for ln in labs) + STAT_GAP * (len(figs) - 1)

    # One size for every figure, so related figures read as one set.
    size = 230
    while size > 60 and (max(d0.textlength(v, font=font(BOLD, size)) for v in values) > W - 80
                         or block(size) > bottom - top):
        size -= 6
    ys, y = [], top + max(0, (bottom - top - block(size)) // 2) - 20
    for ln in labs:
        ys.append(y)
        y += size + 30 + 50 * len(ln) + STAT_GAP

    def frame(states):
        """states[i]: None (figure i not in yet), or (text, scale, label)."""
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)) if transparent else canvas(scene)
        d = ImageDraw.Draw(im)
        for y_val, lab_lines, s in zip(ys, labs, states):
            if s is None:
                continue
            text, scale, label = s
            f = font(BOLD, max(8, round(size * scale)))
            tw = d.textlength(text, font=f)
            yy = y_val + (size - f.size) / 2
            d.text(((W - tw) / 2, yy), text, font=f, fill=YELLOW, stroke_width=4,
                   stroke_fill=BLACK)
            if label:
                ly = y_val + size + 30
                for ln in lab_lines:
                    lw = d.textlength(ln, font=f_lab)
                    d.text(((W - lw) / 2, ly), ln, font=f_lab, fill=WHITE, stroke_width=3,
                           stroke_fill=BLACK)
                    ly += 50
        return im

    def steps_for(value, t0):
        """[(time, state)] for one figure arriving at t0."""
        m = re.fullmatch(r"([^\d]*)(\d+(?:\.\d+)?)([^\d]*)", value)
        if m and float(m.group(2)) > 0:
            pre, num, post = m.groups()
            dec = len(num.split(".")[1]) if "." in num else 0
            steps = max(2, round(STAT_COUNT_SECONDS * FPS / 2))
            out = []
            for k in range(steps + 1):
                p = k / steps
                e = 1 - (1 - p) ** 3
                shown = f"{pre}{float(num) * e:.{dec}f}{post}" if k < steps else value
                out.append((t0 + p * STAT_COUNT_SECONDS, (shown, 1.0, True)))
            return out
        return [(t0 + 0.05 * k, (value, sc, True)) for k, sc in enumerate(STAT_POP)]

    tracks = [steps_for(v, t) for v, t in zip(values, stat_times(scene, dur))]
    # Before its word: the first figure shows its label alone; later figures nothing.
    start = [("", 1.0, True) if i == 0 else None for i in range(len(figs))]
    times = sorted({0.0} | {t for tr in tracks for t, _ in tr})
    stages = []
    for t in times:
        states = []
        for tr, s0 in zip(tracks, start):
            s = s0
            for tt, st_ in tr:
                if tt <= t:
                    s = st_
            states.append(s)
        stages.append((frame(states), layer, t))
    return stages


WIPE_SECONDS = 0.5     # a graphic wipe: a blue panel with yellow edges crosses the frame
WIPE_EDGE = 18


def apply_wipe(path, prev_path, prev_frames, frames, direction, work, name):
    """Turn the first WIPE_SECONDS of a rendered shot into a graphic wipe from
    the previous shot: a panel in the reel's blue with yellow edges sweeps
    across (from the right for "left", from the bottom for "up"), covering the
    previous shot's last frame and uncovering this one. The shot keeps its
    exact frame count. Captions are burned over the joined reel afterwards,
    so the wipe never covers them."""
    from PIL import Image, ImageDraw
    last = os.path.join(work, f"{name}_wipe_prev.png")
    run(["ffmpeg", "-y", "-v", "error", "-i", prev_path, "-vf", f"select=eq(n\\,{prev_frames - 1})",
         "-fps_mode", "passthrough", "-frames:v", "1", last])
    vertical = direction == "up"
    pw, ph = (W, H + 2 * WIPE_EDGE) if vertical else (W + 2 * WIPE_EDGE, H)
    panel = Image.new("RGB", (pw, ph), BG)
    d = ImageDraw.Draw(panel)
    if vertical:
        d.rectangle([0, 0, W, WIPE_EDGE - 1], fill=YELLOW)
        d.rectangle([0, ph - WIPE_EDGE, W, ph], fill=YELLOW)
    else:
        d.rectangle([0, 0, WIPE_EDGE - 1, H], fill=YELLOW)
        d.rectangle([pw - WIPE_EDGE, 0, pw, H], fill=YELLOW)
    pnl = os.path.join(work, f"{name}_wipe_panel.png")
    panel.save(pnl)
    D = WIPE_SECONDS
    p = f"min(t/{D},1)"          # every expression below sits inside '...': plain commas
    e = f"({p}*{p}*(3-2*{p}))"                       # smoothstep ease in and out
    span = (H + ph) if vertical else (W + pw)
    k = (H if vertical else W) / span                # the panel covers the frame from here
    pos = f"{H if vertical else W}-{span}*{e}"
    xy = f"x=0:y='{pos}'" if vertical else f"x='{pos}':y=0"
    tmp = os.path.join(work, f"{name}_wipe.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-i", path,
         "-loop", "1", "-framerate", str(FPS), "-i", last,
         "-loop", "1", "-framerate", str(FPS), "-i", pnl,
         "-filter_complex",
         f"[0:v][1:v]overlay=0:0:enable='lt({e},{k:.4f})'[a];"
         f"[a][2:v]overlay={xy}:eval=frame:enable='lt(t,{D})',format=yuv420p",
         "-an", "-frames:v", str(frames), "-c:v", "libx264", tmp])
    os.replace(tmp, path)
    return path


def render_plain(scene):
    return [(canvas(scene), text_layer(scene)[0], 0.0)]


MOVES = ("push", "pan", "inset")
PUSH_MAX = 1.10      # push: up to 110%, toward the keep box
PAN_SCALE = 1.12     # pan: the image is shown at 112% so it has room to travel
INSET_START = 0.62   # inset: starts at 62% of the frame, grows to fill it
MOVE_SECONDS = {"push": 1.5, "pan": 1.5, "inset": 0.4}


def move_room(keep_rect, band_top):
    """The largest scale (about the keep box centre) that keeps the keep box
    inside the frame and between the caption band and the bottom safe area."""
    x0, y0, x1, y1 = keep_rect
    kx, ky = (x0 + x1) / 2, (y0 + y1) / 2
    hw, hh = max((x1 - x0) / 2, 1), max((y1 - y0) / 2, 1)
    return min((kx - EDGE) / hw, (W - EDGE - kx) / hw, (ky - band_top) / hh,
               (KEEP_BOTTOM - ky) / hh)


def move_transform(move, t, dur, keep_rect=None, band_top=SAFE_TOP):
    """(scale, centre x, centre y, shift x) of the base layer at time t, for
    a move on a still image; the text layer never moves. The move eases out
    over MOVE_SECONDS (at most 60% of the shot) and lands on the subject,
    then the shot holds with a slow creep so it stays readable."""
    md = min(MOVE_SECONDS[move], 0.6 * dur)
    u = min(t / md, 1.0) if md > 0 else 1.0
    e = 1 - (1 - u) ** 3
    creep = 1 + 0.01 * max(0.0, t - md) / max(dur - md, 1e-6)
    cx, cy = W / 2, H / 2
    if keep_rect is not None:
        cx, cy = (keep_rect[0] + keep_rect[2]) / 2, (keep_rect[1] + keep_rect[3]) / 2
    if move == "push":
        room = move_room(keep_rect, band_top) if keep_rect else PUSH_MAX
        top = max(1.0, min(PUSH_MAX, room / 1.01))
        return (1 + (top - 1) * e) * creep, cx, cy, 0.0
    if move == "pan":
        sc = PAN_SCALE
        travel = (sc - 1) * W / 2          # never shows past the image's edge
        return sc * creep, W / 2, H / 2, travel * (1 - e)
    # inset: grows from a card on the background blue to the full frame
    return (INSET_START + (1 - INSET_START) * e) * creep, W / 2, H / 2, 0.0


def resolve(x):
    """A stage's base or layer, drawn now if the renderer deferred it (a
    function of no arguments): a shot with a frame per animation step then
    holds one of them in memory at a time, not all of them."""
    return x() if callable(x) else x


def stage_at(stages, k, t):
    """The index of the stage in effect at shot time t, stepping on from k."""
    while k + 1 < len(stages) and t >= stages[k + 1][2]:
        k += 1
    return k


def shot_frames(stages, dur, creep="in", grain=False, move=None,
                keep_rect=None, band_top=SAFE_TOP, run_off=0, run_frames=None, hold=False,
                bg=None, bg_start=0.0):
    """A shot's frames, in order, as RGB images (exact frame count).

    stages: [(base, overlay_or_None, start_seconds[, holes]), ...]; a base or
    overlay may be a function that draws it (see resolve), called once, when
    its stage comes up. The base layer creeps (sub-pixel, so no jitter); the
    overlay (tags, headlines, source label) is composited on top unmoved.
    holes: boxes (x0, y0, x1, y1) on the base layer, where that stage shows a
    real photo (and what sits across its edge) that the grain leaves out; they
    creep or move with the base.
    creep: "in" = push in to 102% over the shot; "up" = drift up CREEP_UP_PX
    per second; "none" = static.
    grain: faint animated grain, for flat graphic backgrounds only.
    run_off, run_frames: this shot is one of a run of shots that continue the
    same visual (see reel_continuity): it starts run_off frames into a run of
    run_frames, and the creep or move is computed on run time, so the base layer
    carries on from where the previous shot ended instead of restarting.
    bg, bg_start: the reel's story background (reel_background) and the shot's
    start in reel seconds. The base layer, transparent where it would be plain
    blue, creeps or moves over the background, which keeps its own motion on
    reel time, so it carries on across cuts and through a hold."""
    from PIL import Image
    total = frames_for(dur)
    run_total = run_frames or total
    run_dur = run_total / FPS
    fill = BG + (0,) if bg is not None else BG
    noise = [Image.effect_noise((W // 2, H // 2), 40).resize((W, H)).convert("RGB")
             for _ in range(GRAIN_FRAMES)] if grain else []
    k, drawn = 0, None
    for f in range(total):
        k = stage_at(stages, k, f / FPS)
        if drawn is None or drawn[0] != k:
            base, layer = resolve(stages[k][0]), resolve(stages[k][1])
            if bg is not None and base.mode != "RGBA":
                base = base.convert("RGBA")
            drawn = (k, base, layer, stages[k][3] if len(stages[k]) > 3 else ())
        _, base, layer, holes = drawn
        g = 0 if hold else f       # a hold freezes the run's frame for the whole shot
        frac = (run_off + g) / max(run_total - 1, 1)
        t_run = (run_off + g) / FPS
        # The inverse affine map (a, 0, c, 0, e, f0): a frame pixel (X, Y)
        # shows the base's pixel (a X + c, e Y + f0).
        if move:
            sc, cx, cy, sx = move_transform(move, t_run, run_dur, keep_rect, band_top)
            # Scale by sc about (cx, cy), then shift right by sx.
            a = 1 / sc
            aff = (a, 0, cx - (cx + sx) * a, 0, a, cy - cy * a)
        elif creep == "in":
            a = 1 / (1 + CREEP_SCALE * frac)       # scale about the frame centre
            aff = (a, 0, W / 2 * (1 - a), 0, a, H / 2 * (1 - a))
        elif creep == "up":
            # Drift up, zoomed just enough that the drift never exposes a
            # blank strip at the bottom.
            a = 1 / (1 + CREEP_UP_PX * run_dur / H)
            aff = (a, 0, W / 2 * (1 - a), 0, a, CREEP_UP_PX * t_run * a)
        else:
            aff = None
        img = base if aff is None else base.transform(
            (W, H), Image.AFFINE, aff, resample=Image.BICUBIC,
            **({"fillcolor": fill} if move else {}))
        if bg is not None:
            img = compose(bg.frame(bg_start + f / FPS), img)
        if noise:
            grained = Image.blend(img, noise[(run_off + f) % len(noise)], GRAIN_ALPHA)
            a, c, e, f0 = (1, 0, 1, 0) if aff is None else (aff[0], aff[2], aff[4], aff[5])
            for x0, y0, x1, y1 in holes:      # where the base's box shows now
                hole = (max(0, round((x0 - c) / a)), max(0, round((y0 - f0) / e)),
                        min(W, round((x1 - c) / a)), min(H, round((y1 - f0) / e)))
                if hole[2] > hole[0] and hole[3] > hole[1]:
                    grained.paste(img.crop(hole), hole[:2])
            img = grained
        if layer is not None:
            img = compose(img, layer)
        yield img


def stages_to_video(stages, dur, work, name, **kw):
    """Render a shot frame by frame (shot_frames, which takes the same
    keywords) and pipe it to ffmpeg (exact frame count)."""
    total = frames_for(dur)
    out = os.path.join(work, f"{name}.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-frames:v", str(total), "-c:v", "libx264", "-pix_fmt", "yuv420p", out],
                         stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    for img in shot_frames(stages, dur, **kw):
        try:
            p.stdin.write(img.tobytes())
        except BrokenPipeError:
            break                     # ffmpeg died; its error is reported below
    try:
        p.stdin.close()
    except BrokenPipeError:
        pass
    err = p.stderr.read().decode(errors="replace")
    if p.wait() != 0:
        raise RuntimeError(f"Rendering {name} failed:\n{err[-2000:]}")
    return out


MOTION_TINT = 0.45    # an AI motion clip is blended 45% toward the reel's blue


def stages_over_clip(stages, clip, clip_start, dur, work, name):
    """A graphic's transparent stages drawn over an AI motion clip.

    The clip is the base layer: cover-scaled to 720x1280 at 30 fps (its own
    frame rate and audio dropped), tinted toward the background blue so the
    reel keeps one background colour and the graphic stays readable. Each
    stage's overlay (nodes, arrows, labels, the X) and the text layer are
    composited on top unmoved, switching at the stage times, which come from
    the narrated words. A clip shorter than the shot holds its last frame."""
    from PIL import Image
    total = frames_for(dur)
    out = os.path.join(work, f"{name}.mp4")
    dec = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-ss", f"{clip_start:.3f}", "-i", clip, "-an", "-vf",
         f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS},"
         f"tpad=stop_mode=clone:stop_duration={dur:.3f}",
         "-frames:v", str(total), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-frames:v", str(total), "-c:v", "libx264", "-pix_fmt", "yuv420p", out],
                           stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    blue = Image.new("RGB", (W, H), BG)
    size, last, k, drawn = W * H * 3, None, 0, None
    for f in range(total):
        raw = dec.stdout.read(size)
        if len(raw) == size:
            last = Image.frombytes("RGB", (W, H), raw)
        img = Image.blend(last if last is not None else blue, blue, MOTION_TINT)
        k = stage_at(stages, k, f / FPS)
        if drawn is None or drawn[0] != k:
            drawn = (k, resolve(stages[k][0]), resolve(stages[k][1]))
        _, overlay, layer = drawn
        if overlay.mode == "RGBA":
            img = compose(img, overlay)
        if layer is not None:
            img = compose(img, layer)
        enc.stdin.write(img.tobytes())
    dec.stdout.close()
    dec.wait()
    enc.stdin.close()
    err = enc.stderr.read().decode(errors="replace")
    if enc.wait() != 0:
        raise RuntimeError(f"Rendering {name} failed:\n{err[-2000:]}")
    return out


HEADER_FADE_ALPHA = 160      # darkest at the top of the frame


def header_fade(scene=None):
    """A transparent RGBA layer, black from HEADER_FADE_ALPHA at the top,
    easing to nothing just below the caption band (content_top + 20). The
    ease keeps it dark through the tag, label and headline and light by the
    captions, so the header reads over footage (the map's white post cards,
    a bright sky) without hiding the picture."""
    from PIL import Image
    fade = content_top(scene or {}) + 20
    grad = Image.new("L", (1, H), 0)
    for yy in range(min(fade, H)):
        grad.putpixel((0, yy), int(HEADER_FADE_ALPHA * (1 - (yy / fade) ** 2)))
    layer = Image.new("RGBA", (W, H), BLACK + (0,))
    layer.putalpha(grad.resize((W, H)))
    return layer


def clip_to_video(scene, dur, work, name):
    """A real or AI clip, cover-scaled to 720x1280 with no added zoom (the
    crop is centred on its 'keep' box, so a landscape AI video keeps its
    subject); its own audio dropped; its own caption/logo bands masked with delogo;
    text layer looped on top, over the same dark fade a still gets behind the
    header and caption band, so the tag, source or AI label, headline and
    captions read over any footage."""
    text, _ = text_layer(scene)
    layer = header_fade(scene)
    layer.alpha_composite(text)
    png = os.path.join(work, f"{name}_text.png")
    layer.save(png)
    k = scene.get("keep") or (0, 0, 1, 1)
    kx, ky = (k[0] + k[2]) / 2, (k[1] + k[3]) / 2
    crop_x = f"min(max({kx:.4f}*iw-{W // 2}\\,0)\\,iw-{W})"
    crop_y = f"min(max({ky:.4f}*ih-{H // 2}\\,0)\\,ih-{H})"
    # tpad holds the last frame if the clip is shorter than the shot (the
    # plan warns, since that is a freeze), so the shot always has exactly
    # frames_for(dur) frames.
    vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}:{crop_x}:{crop_y},"
          f"setsar=1,fps={FPS},tpad=stop_mode=clone:stop_duration={dur:.3f}")
    for x, y, w, h in scene.get("clip_mask", []):
        vf += f",delogo=x={x}:y={y}:w={w}:h={h}"
    out = os.path.join(work, f"{name}.mp4")
    # clip_end: stop at the last faithful frame of an AI animation (from
    # check_ai_animation.py); the shot holds that frame after it.
    span = ["-t", f"{max(float(scene['clip_end']) - float(scene.get('clip_start', 0)), 2 / FPS):.3f}"]         if scene.get("clip_end") else []
    run(["ffmpeg", "-y", "-v", "error", "-ss", str(scene.get("clip_start", 0)), *span,
         "-i", scene["clip"], "-loop", "1", "-i", png,
         "-filter_complex", f"[0:v]{vf}[c];[c][1:v]overlay=0:0,format=yuv420p",
         "-an", "-frames:v", str(frames_for(dur)), "-c:v", "libx264", out])
    return out


def render_shot(sh, dur, work, name, warnings):
    if sh.get("clip"):
        return clip_to_video(sh, dur, work, name)
    if sh.get("quote"):
        stages = render_quote(sh, dur)
    elif sh.get("versus"):
        stages = render_versus(sh, dur)
    elif sh.get("social"):
        from reel_social import render_social
        stages = render_social(sh, dur)
    elif sh.get("stat") and sh["stat"].get("motion_clip"):
        return stages_over_clip(render_stat(sh, dur), sh["stat"]["motion_clip"],
                                float(sh["stat"].get("clip_start", 0)), dur, work, name)
    elif sh.get("stat"):
        stages = render_stat(sh, dur)
    elif sh.get("diagram") and sh["diagram"].get("motion_clip"):
        return stages_over_clip(render_diagram(sh, dur), sh["diagram"]["motion_clip"],
                                float(sh["diagram"].get("clip_start", 0)), dur, work, name)
    elif sh.get("diagram"):
        stages = render_diagram(sh, dur)
    elif sh.get("timeline"):
        stages = render_timeline(sh, dur)
    elif sh.get("summary"):
        stages = render_summary(sh, dur, warnings)
    elif sh.get("end_card"):
        stages = render_end_card(sh, warnings)
    elif sh.get("image") and sh.get("highlight"):
        stages = render_highlight(sh, dur, warnings)
    elif sh.get("image"):
        stages = render_still(sh, warnings)
    else:
        stages = render_plain(sh)
    # Every shot creeps unless the manifest says otherwise.
    # Grain only on flat graphics: a full-frame photo gets none, and the grain
    # leaves out the holes a stage gives (an inset quote's photo and name tag,
    # a versus claim, the photo in the end card's link preview).
    # A still image or a full-bleed quote's photo may move ("move"). A shot
    # that continues the previous one's photo does not rerun its move:
    # "_run_move" (set by the planner) is the move of the first shot of the run.
    photo = sh.get("image") or (sh.get("quote") or {}).get("full_bleed")
    move = sh.get("_run_move", sh.get("move")) if photo else None
    bg = story_background(sh["_background"]) if sh.get("_background") else None
    return stages_to_video(stages, dur, work, name, creep=sh.get("_run_creep", sh.get("creep", "in")),
                           grain=not photo, move=move,
                           keep_rect=sh.get("_keep_rect"), band_top=sh.get("_band_top", SAFE_TOP),
                           run_off=sh.get("_run_off", 0), run_frames=sh.get("_run_frames"),
                           hold=bool(sh.get("_run_hold")), bg=bg, bg_start=sh.get("_reel_start", 0.0))
