"""Manifest loading, beat/shot expansion and validation."""

from reel_common import *  # noqa: F401,F403


# Keys that belong to one visual. A shot never inherits these from its scene;
# headline and yellow_words do inherit, so shots can share the scene headline.
VISUAL_KEYS = ("image", "fit_image", "clip", "quote", "versus", "social", "diagram", "end_card",
               "timeline", "keep", "highlight",
               "image_source", "full_bleed", "clip_mask",
               "clip_start", "clip_end", "move", "summary", "schematic", "stat", "wipe",
               "planned")

# A shot whose asset isn't made yet carries its row from the approved plan
# instead of a visual (SKILL.md, "User in the loop"): {"kind", "placement",
# "visual"}. Only these stages accept one, because they render no shot: the
# dry run and narrate need the whole script, diagram-brief the whole timing.
PLANNED_KINDS = ("video", "built", "still", "end")
PLANNING_STAGES = ("check", "narrate", "diagram-brief")


def rendered_beats(scenes, args):
    """Indices of the beats this run renders, so a planned shot in one of
    them is refused. A preview has already cut the list at --through."""
    stage = "check" if getattr(args, "dry_run", False) else getattr(args, "stage", "all")
    if stage in PLANNING_STAGES:
        return set()
    if stage == "hook":
        return set(hook_indices(scenes))
    return set(range(len(scenes)))


def expand_shots(scene):
    """A scene's shots: each "shots" entry inherits the scene's non-visual
    keys (narration, headline, material...) and supplies its own visual."""
    if not scene.get("shots"):
        return [dict(scene)]
    base = {k: v for k, v in scene.items() if k not in VISUAL_KEYS + ("shots",)}
    shots = [{**base, **sh} for sh in scene["shots"]]
    if scene.get("wipe") and "wipe" not in shots[0]:
        shots[0]["wipe"] = scene["wipe"]     # a beat's wipe opens its first shot
    return shots


def image_problem(path):
    """Why an image asset is unusable, or None. Catches downloads a CDN served
    as AVIF/WebP under a .png name that this Pillow can't read, and screenshots
    taken before lazy images loaded (a flat grey or white box)."""
    from PIL import Image, ImageStat
    try:
        with Image.open(path) as im:
            im.load()
            gray = im.convert("L")
    except Exception as e:
        return (f"cannot be read ({type(e).__name__}). Re-download as JPEG or PNG "
                "(send 'Accept: image/jpeg', or use f_jpg instead of f_auto).")
    if ImageStat.Stat(gray).stddev[0] < 4:
        return ("is almost blank (one flat colour). Likely captured before its images "
                "loaded; scroll them into view, wait for them to load, and recapture.")
    return None


def keep_error(k, name, of="image"):
    """None, or why `k` isn't a keep box: [x0, y0, x1, y1] as fractions of the
    image with x0 < x1 and y0 < y1. `name` says which keep ("quote 'keep'")."""
    if isinstance(k, list) and len(k) == 4 and all(
            isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1 for v in k) \
            and k[0] < k[2] and k[1] < k[3]:
        return None
    return (f"{name} must be [x0, y0, x1, y1] as fractions of the {of} with x0 < x1 and "
            f"y0 < y1, got {k!r}.")


def versus_claim(s):
    """A shot's versus claim (a dict), or None when it has no well-formed one."""
    v = s.get("versus")
    c = v.get("claim") if isinstance(v, dict) else None
    return c if isinstance(c, dict) else None


def highlight_problems(s):
    """Why a still's 'highlight' can't be drawn, as messages (validate adds the scene)."""
    hl = s["highlight"]
    if not s.get("image") or s.get("clip"):
        return ["highlight marks words on a still image; give the shot an 'image' and no 'clip'."]
    problems = []
    if s.get("material") != "real":
        problems.append("a highlight marks a real screenshot; set material to \"real\".")
    if not isinstance(hl, dict) or not str(hl.get("text", "")).strip():
        return problems + ["highlight needs 'text': the quoted sentence, as written in the image."]
    boxes = hl.get("boxes")
    ok = (isinstance(boxes, list) and boxes and all(
        isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b)
        and 0 <= b[0] < b[2] <= 1 and 0 <= b[1] < b[3] <= 1 for b in boxes))
    if not ok:
        return problems + ["highlight needs 'boxes': a list of [x0, y0, x1, y1] fractions of the "
                           "image with x0 < x1 and y0 < y1, one per line of the sentence."]
    k = s.get("keep")
    if "keep" in s and not keep_error(k, "keep") and any(
            b[0] < k[0] or b[1] < k[1] or b[2] > k[2] or b[3] > k[3] for b in boxes):
        problems.append("every highlight box sits inside 'keep'; widen 'keep' or tighten the boxes.")
    if os.path.exists(s["image"]) and not image_problem(s["image"]):
        from PIL import Image
        from reel_render import highlight_words
        try:
            with Image.open(s["image"]) as im:
                highlight_words(im.convert("RGB"), boxes, hl["text"])
        except ValueError as e:
            problems.append(str(e))
    return problems


QUOTE_REQUIRED = ("outlet", "date", "headline", "key_sentence", "speaker", "image", "image_source")
QUOTE_MAX_HEADLINE_WORDS = 10
QUOTE_MAX = 2                # quote shots per reel
RETIRED_CARD = ("scene {sid}: 'card' (the headline card) is retired. Re-plan the shot from references/visual-spec.md "
                "\"Statement shots\": a clip of the statement; the statement highlighted on its "
                "screenshot (\"highlight\"); claim vs denial (\"versus\"); the denial on the chain "
                "(\"diagram\": {{\"deny\"}}); a quote over a real photo of who said it (\"quote\", "
                "with \"body\" in place of \"faint_body\"); else a labelled AI illustration.")
OTHER_VISUALS = ("image", "clip", "diagram", "stat", "timeline", "summary", "end_card", "versus",
                 "social")


def quote_problems(s, in_hook):
    """Why a shot's 'quote' can't be drawn, as messages (validate adds the scene)."""
    q = s["quote"]
    if not isinstance(q, dict):
        return ["quote must be an object: outlet, date, headline, key_sentence, speaker, image, "
                "image_source."]
    problems = []
    missing = [k for k in QUOTE_REQUIRED if not q.get(k)]
    if missing:
        problems.append(f"quote needs {', '.join(missing)}; a quote always shows a real photo; "
                        "with none, see references/visual-spec.md \"Statement shots\".")
    if q.get("headline"):
        n = len(q["headline"].replace("…", " ").split())
        if n > QUOTE_MAX_HEADLINE_WORDS:
            problems.append(f"quote headline has {n} words; the limit is {QUOTE_MAX_HEADLINE_WORDS}. "
                            "Trim it to a verbatim excerpt, marking cut words with an ellipsis.")
        else:
            _, hl = headline_lines(f"\u201c{q['headline']}\u201d")
            if len(hl) > HEADLINE_MAX_LINES:
                problems.append(f"quote headline {q['headline']!r} needs {len(hl)} lines in "
                                f"quotation marks; the limit is {HEADLINE_MAX_LINES}. Shorten the "
                                "excerpt.")
    if q.get("image") and not os.path.exists(q["image"]):
        problems.append(f"quote image not found: {q['image']}")
    from reel_render import quote_room, name_tag_width, credit_overflows, CREDIT_MAX_LINES
    tag_room, credit_width = quote_room(bool(q.get("full_bleed")))
    if q.get("speaker") and name_tag_width(str(q["speaker"])) > tag_room:
        problems.append(f"quote speaker {q['speaker']!r} makes a name tag "
                        f"{name_tag_width(str(q['speaker']))}px wide where {tag_room}px fit; "
                        "shorten 'speaker'.")
    if q.get("image_source") and credit_overflows(str(q["image_source"]), credit_width):
        problems.append(f"quote image_source {q['image_source']!r} doesn't fit the photo credit's "
                        f"{CREDIT_MAX_LINES} lines; shorten 'image_source'.")
    if s.get("material") != "recreated":
        problems.append("a quote is drawn from an article and its photo is credited; set material "
                        "to \"recreated\".")
    if "keep" in q and keep_error(q["keep"], "quote 'keep'"):
        problems.append(keep_error(q["keep"], "quote 'keep'"))
    if in_hook and not q.get("full_bleed"):
        problems.append("only a full-bleed quote may open the reel; add \"full_bleed\": true to "
                        "the quote, or open on something that fills the frame.")
    if "move" in q:
        problems.append("'move' goes on the shot, next to \"quote\", not inside it.")
    elif in_hook and q.get("full_bleed") and not s.get("move"):
        problems.append("a full-bleed quote that opens the reel is a still photo: give the shot a "
                        "'move' (push or pan) so the photo moves under its text, or open on a clip.")
    others = [k for k in OTHER_VISUALS if s.get(k)]
    if others:
        problems.append(f"a shot has one visual: quote can't share a shot with {', '.join(others)}.")
    return problems


VERSUS_DENIAL_REQUIRED = ("outlet", "date", "key_sentence", "speaker")


def versus_problems(s, in_hook):
    """Why a shot's 'versus' (a claim against its denial) can't be drawn, as
    messages (validate adds the scene)."""
    v = s["versus"]
    if not isinstance(v, dict) or not isinstance(v.get("claim"), dict) \
            or not isinstance(v.get("denial"), dict):
        return ["versus must be an object with 'claim' (image, source, flagged) and 'denial' "
                "(outlet, date, key_sentence, speaker)."]
    c, d = v["claim"], v["denial"]
    problems = []
    if not c.get("image"):
        problems.append("versus claim needs 'image': the claim post as a screenshot.")
    elif not os.path.exists(c["image"]):
        problems.append(f"versus claim image not found: {c['image']}")
    if not c.get("source"):
        problems.append("versus claim needs 'source' (account + date, or outlet + date).")
    missing = [k for k in VERSUS_DENIAL_REQUIRED if not d.get(k)]
    if missing:
        problems.append(f"versus denial needs {', '.join(missing)}.")
    if "keep" in c and keep_error(c["keep"], "versus claim 'keep'"):
        problems.append(keep_error(c["keep"], "versus claim 'keep'"))
    if s.get("material") != "real":
        problems.append("the claim is a real post; set material to \"real\".")
    if in_hook:
        problems.append("claim vs denial never opens the reel: it shows the claim. Open on "
                        "something that fills the frame.")
    if s.get("disinformation"):
        problems.append("put the tag on the claim: versus.claim.flagged, not a shot-level "
                        "'disinformation'.")
    others = [k for k in OTHER_VISUALS + ("quote",) if k != "versus" and s.get(k)]
    if others:
        problems.append(f"a shot has one visual: versus can't share a shot with {', '.join(others)}.")
    return problems


CHATTER = "chatter"
SOCIAL_MAX_WORDS = {"facebook": 40, "instagram": 25}    # one-post card: words of text
SOCIAL_FIELDS = ("platform", "name", "avatar", "date", "text", "kind")
# form: (least, most, how to say it)
SOCIAL_COUNTS = {"rumours": (2, 3, "2 or 3 posts"),
                 "comments": (2, 3, "2 or 3 comments"),
                 "voices": (3, 5, "3 to 5 posts")}
# form: where its cues go instead of on the shot
SOCIAL_CUE_WHERE = {"post": "a one-post card is in from the first frame and takes no cue",
                    "rumours": "give each later rumour its own 'cue'",
                    "camps": "give each group its own 'cue'"}


def _keys(text):
    """text's words normalised as the renderer matches them (reel_render.
    _norm_word: case and punctuation ignored). A word with no Latin letter or
    digit (a lone "-" or "&") stays, as an empty key, and breaks a run there."""
    from reel_render import _norm_word
    return [_norm_word(w) for w in str(text).split()]


def _words(text):
    """_keys without the empty ones: for a name, which only validation matches."""
    return [w for w in _keys(text) if w]


def _has_run(key, words):
    return bool(key) and any(words[k:k + len(key)] == key for k in range(len(words) - len(key) + 1))


def _run_in(phrase, text):
    """Whether phrase's words appear in text as a run, matched as the renderer
    matches a light or cue (_keys): a phrase holding a word with no Latin
    letter or digit never matches."""
    key = _keys(phrase)
    return all(key) and _has_run(key, _keys(text))


def _phrase_problem(what, phrase, text, where, fix):
    """Why phrase (a light or cue) can't be lit or timed in text as the renderer
    finds it, as a message, or None. what names it ("camp group 1 cue"), where
    is where it was looked for and fix what to give instead."""
    if not isinstance(phrase, str):
        return f"{what} {phrase!r} must be a string: the words, as one phrase."
    marks = [w for w in phrase.split() if not _words(w)]
    if marks:
        return (f"{what} {phrase!r} holds {', '.join(repr(w) for w in marks)}, with no Latin letter "
                "or digit, so the build can't time or light it; take it out.")
    if _run_in(phrase, text):
        return None
    gap = (" (a mark standing alone between its words there breaks the run: give words with "
           "nothing between them)" if _has_run(_words(phrase), _words(text)) else "")
    return f"{what} {phrase!r} not found in {where}{gap}; {fix}"


def _named_before(name, cue, text):
    """Whether the name's words appear in text in a row (the last may carry one
    extra trailing "s", from a possessive), starting before the first run of
    the cue's words. Words are normalised as _run_in does."""
    key, ckey, words = _words(name), _words(cue), _words(text)
    if not key or not ckey:
        return False
    first = next((k for k in range(len(words) - len(ckey) + 1) if words[k:k + len(ckey)] == ckey), None)
    if first is None:
        return False
    for k in range(first):
        run = words[k:k + len(key)]
        if len(run) == len(key) and run[:-1] == key[:-1] and run[-1] in (key[-1], key[-1] + "s"):
            return True
    return False


def _post_problems(p, label, narration, *, light, light_in=None, photo, platform=None, cue=False,
                   likes=False):
    """Why one social post can't be drawn. light: "post" (the post's own
    'light' is required), "none" (the outlet's post: it lights nothing) or
    "text" (a voice: it marks none; light_in, the voices' shared light, is
    checked against its text). photo: "one-post" (the one-post card:
    Instagram needs it), "outlet" (needs it; 'kind' is optional, as the
    outlet's own report is untagged) or "none". cue: whether the post may
    take a 'cue' (a later rumour). likes: whether the post may carry 'likes'
    (a camp post)."""
    from reel_social import PLATFORMS, KINDS, DATE_RE, FALSE_SIZE, TRANS_SIZE, missing_glyphs
    if not isinstance(p, dict):
        return [f"{label} must be an object: platform, name, avatar, date, text, kind."]
    out = []
    need = tuple(k for k in SOCIAL_FIELDS if k != "kind" or photo != "outlet")
    need += ("light",) if light == "post" else ()
    missing = [k for k in need if not p.get(k)]
    if missing:
        out.append(f"{label} needs {', '.join(missing)}.")
    if p.get("platform") and p["platform"] not in PLATFORMS:
        out.append(f"{label}: platform {p['platform']!r} must be facebook or instagram.")
    elif platform and p.get("platform") and p["platform"] != platform:
        out.append(f"{label}: platform {p['platform']!r} differs from the outlet's post "
                   f"({platform}); a comment sits on its own platform's post.")
    if p.get("kind") and p["kind"] not in KINDS:
        out.append(f"{label}: kind {p['kind']!r} must be one of {', '.join(KINDS)}.")
    if p.get("kind") == "false" and not p.get("debunked_by"):
        out.append(f"{label}: a false post needs 'debunked_by': who showed it false.")
    if p.get("debunked_by") and p.get("kind") != "false":
        out.append(f"{label}: 'debunked_by' goes only on a post of kind false.")
    if p.get("date") and not (isinstance(p["date"], str) and DATE_RE.match(p["date"])):
        out.append(f"{label}: date {p['date']!r} must be as posted, written like 22 Oct 2026.")
    for key in ("name", "text", "debunked_by", "translated_from"):
        if p.get(key) is not None and not isinstance(p[key], str):
            out.append(f"{label}: {key} {p[key]!r} must be a string, as the post or facts.md writes it.")
    text, name = str(p.get("text") or ""), str(p.get("name") or "")
    if light == "none" and "light" in p:
        out.append(f"{label}: the outlet's post lights no words (only its comments do); take "
                   "'light' out.")
    elif light == "text" and "light" in p:
        out.append(f"{label}: a voice lights the shot's shared 'light', not its own; take its "
                   "'light' out.")
    phrase = light_in if light == "text" else p.get("light") if light == "post" else None
    bad = _phrase_problem(f"{label}: light", phrase, text, "its text",
                          "light only the post's own words.") if phrase and text else None
    if bad:
        out.append(bad)
    if "cue" in p and not cue:
        out.append(f"{label}: a post's 'cue' is used only on a later rumour, to time its card; "
                   "take it out (a voices shot and a camp group take their own 'cue').")
    elif "cue" in p:
        bad = _phrase_problem(f"{label}: cue", p["cue"], narration, "the shot's narration",
                              "give the words the narrator says as this post shows.")
        if bad:
            out.append(bad)
    if "likes" in p and not likes:
        out.append(f"{label}: 'likes' shows only on a camp post; take it out.")
    elif "likes" in p:
        v = p["likes"]
        if not isinstance(v, int) or isinstance(v, bool) or v < 0:
            out.append(f"{label}: likes {v!r} must be a whole number of 0 or more, as the platform "
                       "showed it.")
    if p.get("photo") and photo == "none":
        out.append(f"{label}: only a one-post card or the outlet's post shows a photo; take "
                   "'photo' out.")
    elif "keep" in p and not p.get("photo"):
        out.append(f"{label}: 'keep' crops the post's photo, and it has none; take 'keep' out.")
    if photo == "outlet" and not p.get("photo"):
        out.append(f"{label} needs a photo: the outlet's post shows its picture.")
    if photo == "one-post" and p.get("platform") == "instagram" and not p.get("photo"):
        out.append(f"{label} needs a photo: an Instagram post is its picture.")
    bad_keep = keep_error(p["keep"], f"{label} 'keep'") if "keep" in p and p.get("photo") else None
    if bad_keep:
        out.append(bad_keep)
    if photo == "one-post" and p.get("platform") in SOCIAL_MAX_WORDS:
        n = len(text.replace("…", " ").split())
        if n > SOCIAL_MAX_WORDS[p["platform"]]:
            out.append(f"{label}: {n} words of text; a one-post {p['platform']} card holds "
                       f"{SOCIAL_MAX_WORDS[p['platform']]}. Cut it to an excerpt: runs of the "
                       "post's own words joined by \"…\".")
    # Text the card can't draw: show a translation, never boxes.
    if has_cjk(text) or has_cjk(str(p.get("light") or "")) or has_cjk(str(light_in or "")):
        out.append(f"{label}: Chinese, Japanese and Korean text in a post's words; show the "
                   "translation in the narration and quote a post in English.")
    else:
        bad = missing_glyphs(text, font(REG, 30))
        if bad:
            out.append(f"{label}: the card font can't draw {' '.join(bad)} in its text; cut "
                       "the post as an excerpt without them, joining the runs with \"…\".")
    if has_cjk(name) and not cjk_font_files():
        out.append(f"{label}: name {name!r}: {CJK_FONT_HELP}")
    else:
        bad = missing_glyphs(name, text_font(BOLD, 26, name))
        if bad:
            out.append(f"{label}: the card font can't draw {' '.join(bad)} in its name; cut it "
                       "as an excerpt without them, joining the runs with \"…\".")
    # The FALSE line and the "Translated from" line are drawn in DejaVu only.
    for key, fnt in (("debunked_by", font(BOLD, FALSE_SIZE)), ("translated_from", font(REG, TRANS_SIZE))):
        bad = missing_glyphs(p[key], fnt) if isinstance(p.get(key), str) else []
        if bad:
            out.append(f"{label}: the card font can't draw {' '.join(bad)} in its {key}; write it "
                       "in Latin letters.")
    for key in ("avatar", "photo"):
        path = p.get(key)
        if path and not isinstance(path, str):
            out.append(f"{label}: {key} must be a file path, got {path!r}.")
        elif path and not os.path.exists(path):
            out.append(f"{label}: {key} file not found: {path}")
        elif path:
            problem = image_problem(path)
            if problem:
                out.append(f"{label}: {key} {path}: {problem}")
    return out


def social_problems(s, in_hook, section):
    """Why a shot's 'social' (Facebook and Instagram posts) can't be drawn, as
    messages (validate adds the scene)."""
    from reel_render import NAME_TAG_SIZE
    from reel_social import FORMS, missing_glyphs
    soc = s["social"]
    if not isinstance(soc, dict) or soc.get("form") not in FORMS:
        return [f"social must be an object with 'form', one of {', '.join(FORMS)}."]
    form, narr = soc["form"], str(s.get("narration") or "")
    problems = []
    if s.get("material") != "recreated":
        problems.append("posts are recreated from the saved record; set material to \"recreated\".")
    if s.get("disinformation"):
        problems.append("the tag follows the posts' kinds (false or unchecked); take the shot-level "
                        "'disinformation' out.")
    others = [k for k in OTHER_VISUALS + ("quote",) if k != "social" and s.get(k)]
    if others:
        problems.append(f"a shot has one visual: social can't share a shot with {', '.join(others)}.")
    if in_hook:
        problems.append("a social shot never opens the reel; open on something that fills the frame.")
    if section != CHATTER:
        problems.append(f"social shots belong in the chatter section; label the beat "
                        f"\"section\": \"{CHATTER}\" (it is {section!r}).")

    def sub(key, what):
        v = soc.get(key)
        if isinstance(v, (dict, list)) and v:
            return v
        problems.append(f"{form} needs '{key}': {what}.")
        return None

    def post_list(key):
        ps = sub(key, "its posts")
        if ps is None:
            return []
        lo, hi, say = SOCIAL_COUNTS[form]
        if not isinstance(ps, list) or not lo <= len(ps) <= hi:
            problems.append(f"{form} takes {say}, got {len(ps) if isinstance(ps, list) else ps!r}.")
            return []
        return ps

    def check(p, k, label=None, **kw):
        if not label:
            label = f"social post {p.get('name')!r}" if isinstance(p, dict) and p.get("name") \
                else f"social post #{k + 1}"
        problems.extend(_post_problems(p, label, narr, **kw))

    def need_light(light, who):
        """Whether light is a phrase the renderer can light; else the problem is added."""
        if not isinstance(light, str) or not light.strip():
            problems.append(f"{who} needs 'light': the phrase the narrator says as the posts show it.")
            return False
        bad = _phrase_problem(f"{who} light", light, light, "", "")    # only its own words checked
        if bad:
            problems.append(bad)
        return not bad

    def said_cue(need, what):
        """The shot-level cue (comments, voices) when it is one phrase said in the
        narration; else None, with the problem added."""
        cue = soc.get("cue")
        if not cue or (isinstance(cue, str) and not cue.strip()):
            problems.append(f"{form} needs 'cue': {need}")
        elif not isinstance(cue, str):
            problems.append(f"{form} cue {cue!r} must be a string: the words the narrator says as the "
                            f"{what} show, as one phrase.")
        else:
            bad = _phrase_problem(f"{form} cue", cue, narr, "the shot's narration",
                                  f"give the words the narrator says as the {what} show.")
            if not bad:
                return cue
            problems.append(bad)
        return None

    # A shot-level 'light' and 'cue' are the voices' own.
    if form != "voices" and "light" in soc:
        problems.append(f"{form}: a shot-level 'light' is used only by voices (the words every voice "
                        "shares); here each post marks its own. Take it out.")
    if form not in ("voices", "comments") and "cue" in soc:
        problems.append(f"{form}: a shot-level 'cue' is used only by voices and comments; "
                        f"{SOCIAL_CUE_WHERE[form]}. "
                        "Take it out.")
    if form == "post":
        p = sub("post", "the one post")
        if p is not None:
            check(p, 0, light="post", photo="one-post")
    elif form == "rumours":
        for k, p in enumerate(post_list("posts")):
            check(p, k, light="post", photo="none", cue=k > 0)
    elif form == "comments":
        o = sub("outlet_post", "the outlet's post the comments sit under")
        plat = None
        if o is not None:
            plat = o.get("platform") if isinstance(o, dict) else None
            check(o, 0, label="social outlet post", light="none", photo="outlet")
        cue = said_cue("the words the narrator says as the comments show, after naming the outlet's "
                       "post (\"Under CNA's post on the slide, commenters blamed Singapore for it\": "
                       "cue \"commenters blamed\").", "comments")
        if cue is not None:
            # A name with no words to match (all in a script like Chinese or Thai) isn't
            # checked: the narration says it in its own way.
            name = o.get("name") if isinstance(o, dict) else None
            if name and _words(name) and not _named_before(name, cue, narr):
                problems.append(f"comments: the narration must name the outlet's post ({name!r}) "
                                f"before the cue {cue!r}; introduce the post first "
                                f"(\"Under {name}'s post on <what it reported>, ...\"), then say the cue.")
        for k, p in enumerate(post_list("comments")):
            check(p, k, light="post", photo="none", platform=plat)
    elif form == "voices":
        ok = need_light(soc.get("light"), "voices")
        said_cue("the words the narrator says as the first voice shows.", "voices")
        for k, p in enumerate(post_list("posts")):
            check(p, k, light="text", light_in=soc.get("light") if ok else None, photo="none")
    elif form == "camps":
        gs = sub("groups", "the two camps")
        if gs is not None and (not isinstance(gs, list) or len(gs) != 2):
            problems.append(f"camps take 2 groups, got {len(gs) if isinstance(gs, list) else gs!r}.")
        elif gs is not None:
            k = 0
            has_likes = []
            for g_i, g in enumerate(gs):
                if not isinstance(g, dict):
                    problems.append(f"camp group {g_i + 1} must be an object: label, posts, light.")
                    continue
                if not isinstance(g.get("label"), str) or not g["label"].strip():
                    problems.append(f"camp group {g_i + 1} needs 'label': what that side said, e.g. "
                                    "SOME BLAMED SINGAPORE.")
                else:
                    bad = missing_glyphs(g["label"], font(BOLD, NAME_TAG_SIZE))
                    if bad:
                        problems.append(f"camp group {g_i + 1} label {g['label']!r}: the font can't draw "
                                        f"{' '.join(bad)}; write the label without them.")
                # The group's light times its posts; each post lights its own words.
                if need_light(g.get("light"), f"camp group {g_i + 1}"):
                    bad = _phrase_problem(f"camp group {g_i + 1} light", g["light"], narr,
                                          "the shot's narration",
                                          "give the words the narrator says as the group's posts light.")
                    if bad:
                        problems.append(bad)
                if "cue" in g:
                    bad = _phrase_problem(f"camp group {g_i + 1} cue", g["cue"], narr,
                                          "the shot's narration",
                                          "give the words the narrator says as the group shows.")
                    if bad:
                        problems.append(bad)
                ps = g.get("posts")
                if not isinstance(ps, list) or not 1 <= len(ps) <= 2:
                    problems.append(f"camp group {g_i + 1} takes 1 or 2 posts, got "
                                    f"{len(ps) if isinstance(ps, list) else ps!r}.")
                    continue
                for p in ps:
                    check(p, k, light="post", photo="none", likes=True)
                    has_likes.append(isinstance(p, dict) and "likes" in p)
                    k += 1
            if any(has_likes) and not all(has_likes):
                problems.append("camps: give 'likes' to every post or to none, so a post without a "
                                "count doesn't read as unliked.")
    return problems


def chatter_wording(scenes):
    """Warnings for the chatter section's wording: it never measures the
    chatter, so its narration, headlines and camp labels carry no figure,
    "most", "mostly" or "majority" (a figure in a post's own words or a date
    is the exception)."""
    warnings = []
    pat = re.compile(r"\d[\d,.]*\d|\d|\b(?:most|mostly|majority)\b", re.I)
    for i, (scene, section) in enumerate(zip(scenes, beat_sections(scenes))):
        if section != CHATTER:
            continue
        beat = scene.get("id", f"#{i}")
        said = [("narration", scene.get("narration"))]
        for s in expand_shots(scene):
            soc = s.get("social") if isinstance(s.get("social"), dict) else {}
            groups = soc.get("groups") if soc.get("form") == "camps" else None
            labels = [g.get("label") for g in groups if isinstance(g, dict)] \
                if isinstance(groups, list) else []
            for item in [("headline", s.get("headline"))] + [("camp label", lab) for lab in labels]:
                if item[1] and item not in said:
                    said.append(item)
        for what, text in said:
            found = list(dict.fromkeys(m.group(0) for m in pat.finditer(str(text or ""))))
            if found:
                warnings.append(f"beat {beat}: the {what} says {', '.join(repr(w) for w in found)}. "
                                "The chatter section never measures the chatter: no figures, "
                                "\"most\", \"mostly\" or \"majority\", except a figure in a post's own "
                                "words or a date. Say what was posted, not how much.")
    return warnings


def social_light_warnings(s):
    """Warnings for a social shot's lit words that its narration never says:
    they light at a fixed pace, not on the voice. Each post's own light, or a
    voices shot's shared one; a camp group's light is checked in
    social_problems. A light not in its post's text is left to that error."""
    from reel_social import social_posts
    soc = s.get("social")
    if not isinstance(soc, dict) or soc.get("form") not in ("post", "rumours", "comments", "voices"):
        return []
    narr = str(s.get("narration") or "")
    if soc["form"] == "voices":
        light = soc.get("light")
        lights = [("voices", light)] if isinstance(light, str) and light.strip() and \
            all(_run_in(light, p.get("text") or "") for p in social_posts(s)) else []
    else:
        lights = [(f"social post {p.get('name')!r}", p["light"]) for p in social_posts(s)
                  if isinstance(p.get("light"), str) and _run_in(p["light"], p.get("text") or "")]
    return [f"{who}: light {light!r} isn't said in the shot's narration, so its words light at a "
            "fixed pace, not on the voice; light the words the narration quotes."
            for who, light in lights if not _run_in(light, narr)]


RETIRED_POINTER_KEYS = ("image", "captured", "headline", "no_screenshot")
POINTER_REQUIRED = ("outlet", "title", "url", "date")
POINTER_PHOTO_MIN = 200      # px on the short side: smaller is a thumbnail, not the article's photo


def pointer_problems(p):
    """Why an end-card pointer can't be drawn, as messages (validate adds the
    scene). The pointer is a link preview the build draws (references/visual-spec.md, "End
    card"): "outlet", "title" (the article's headline, word for word), "url"
    and "date", and optionally "photo" (the article's own image), "keep" and
    "outlet_color" (the no-photo tile's colour, "#RRGGBB")."""
    if not isinstance(p, dict):
        return ["'pointer' must be an object with 'outlet', 'title', 'url' and 'date'."]
    errors = []
    for k in RETIRED_POINTER_KEYS:
        if k in p:
            errors.append(f"pointer '{k}' is retired: the pointer is now a link preview the "
                          "build draws. Give \"outlet\", \"title\" (the article's headline, word "
                          "for word), \"url\" and \"date\", and optionally \"photo\" (the "
                          "article's own image) and \"keep\". scripts/fetch_preview.py "
                          "<article url> prints the block.")
    for k in POINTER_REQUIRED:
        if not (isinstance(p.get(k), str) and p[k].strip()):
            errors.append(f"pointer needs '{k}'.")
    cjk = [k for k in ("outlet", "title", "date") if has_cjk(p.get(k) if isinstance(p.get(k), str) else "")]
    if cjk and not cjk_font_files():
        errors.append(f"pointer {', '.join(repr(k) for k in cjk)} has Chinese, Japanese or Korean "
                      f"text, and {CJK_FONT_HELP}")
    url = p.get("url")
    if isinstance(url, str) and url.strip() and not re.match(r"^https?://[^/\s]+", url):
        errors.append(f"pointer 'url' must be the article's full http(s) address, got {p['url']!r}.")
    if "keep" in p and keep_error(p["keep"], "pointer 'keep'", of="photo"):
        errors.append(keep_error(p["keep"], "pointer 'keep'", of="photo"))
    if "outlet_color" in p:
        from reel_pointer import outlet_color_problem
        problem = outlet_color_problem(p["outlet_color"])
        if problem:
            errors.append(f"pointer 'outlet_color' {problem}.")
    if p.get("photo"):
        if not os.path.exists(p["photo"]):
            errors.append(f"pointer photo not found: {p['photo']}")
        else:
            problem = image_problem(p["photo"])
            if problem:
                errors.append(f"pointer photo {p['photo']}: {problem}")
            else:
                from PIL import Image
                with Image.open(p["photo"]) as im:
                    short = min(im.size)
                if short < POINTER_PHOTO_MIN:
                    errors.append(f"pointer photo {p['photo']} is too small ({short}px on its short "
                                  f"side, under {POINTER_PHOTO_MIN}px) to be the article's photo; "
                                  "download the article's share image, or leave 'photo' out to "
                                  "use the outlet tile.")
    return errors


MOVES = ("push", "pan", "inset")
QUOTE_MOVES = ("push", "pan")     # a full-bleed quote's photo: an inset would show the blue


def full_bleed_quote(s):
    q = s.get("quote")
    return isinstance(q, dict) and bool(q.get("full_bleed"))
SAVE_PROMPT = re.compile(r"\b(save (this|it|for later)|screenshot|bookmark|share this|"
                         r"keep this|pin this)\b", re.I)
STOP = {"that", "this", "with", "from", "what", "where", "when", "which", "there", "their",
        "about", "into", "have", "were", "will", "your", "they", "them", "then", "than"}


def content_words(text):
    return {w for w in re.findall(r"[a-z0-9$.']+", text.lower().replace("’", "'"))
            if len(w) > 3 and w not in STOP}


def last_sentence(text, question=False):
    sents = [x.strip() for x in re.split(r"(?<=[.!?])\s+", text.strip()) if x.strip()]
    if question:
        qs = [x for x in sents if x.endswith("?")]
        return qs[-1] if qs else None
    return sents[-1] if sents else ""


def loop_back_problem(scenes):
    """None, or why the last narration doesn't loop back to the hook: it
    should echo the hook's open question (or promise), in matching or
    shortened wording, in one of its last two sentences, so it can ask the
    question again and then answer it in a short clause."""
    hook = " ".join(scenes[i].get("narration", "") for i in hook_indices(scenes))
    q = last_sentence(hook, question=True) or last_sentence(hook)
    text = scenes[-1].get("narration", "").strip()
    sents = [x.strip() for x in re.split(r"(?<=[.!?])\s+", text) if x.strip()][-2:]
    a = content_words(q)
    if not a or not any(content_words(x) for x in sents):
        return None
    for x in sents:
        b = content_words(x)
        if b and len(a & b) / min(len(a), len(b)) >= 0.6:
            return None
    end = " ".join(sents)
    return (f"the reel's last lines {end!r} don't loop back to the hook's "
            f"{'question' if q.endswith('?') else 'promise'} {q!r}. Echo it in one of the last "
            "two sentences (then answer it in a short clause), or set \"loop_back\": false if "
            "the user asked not to.")


# Words that open a line by pointing back or turning the story: a connective
# ("So", "But", "Meanwhile"), a pointer to what was just said ("That", "It"),
# a negation that turns it ("Nobody", "Not everyone"), or a signpost ("Here's").
BRIDGE_OPENERS = {"so", "but", "yet", "still", "then", "now", "meanwhile", "instead", "and",
                  "which", "that", "that's", "this", "these", "those", "it", "it's", "they",
                  "there", "here", "here's", "even", "only", "after", "since", "by", "within",
                  "while", "because", "unlike", "until", "all", "none", "both", "neither",
                  "nor", "behind", "beyond", "except", "also", "plus", "worse", "better",
                  "nobody", "no", "not", "never", "nothing", "follow", "look", "soon",
                  "later", "overnight", "today", "yesterday", "next", "before"}
# A time step at the start of the line: "The next morning", "That night",
# "On Friday", "On 24 October", "Hours after the post", "Two days on".
TIME_STEP = re.compile(
    r"^(the next|that (night|day|morning|evening|week|weekend|month)|this (week|month|morning)"
    r"|on (monday|tuesday|wednesday|thursday|friday|saturday|sunday|\d)"
    r"|(minutes?|hours?|days?|weeks?|months?|years?)\b"
    r"|(a|one|two|three|four|five|six|seven|ten|\d+) (minutes?|hours?|days?|weeks?|months?|years?)\b)")


def sentences(text):
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+", (text or "").strip()) if x.strip()]


def beat_sections(scenes):
    """Each beat's section: its own "section", else the one before it (so
    labelling the first beat of each section is enough). Hook beats default
    to "hook" and the last beat to "ending"."""
    hook, out, cur = set(hook_indices(scenes)), [], None
    for i, s in enumerate(scenes):
        cur = s.get("section") or ("hook" if i in hook else
                                   "ending" if i == len(scenes) - 1 else cur)
        out.append(cur)
    return out


def is_bridge(line, before):
    """Whether a section's first sentence carries the story on from the last
    sentence of the beat before: a question, an opener that points back,
    turns or signposts (BRIDGE_OPENERS), a time step (TIME_STEP, "... later"),
    or a word picked up from that sentence. A loose test: it flags cold
    restarts, it can't prove the story flows."""
    if line.endswith("?"):
        return True
    low = line.lower().replace("’", "'")
    words = re.findall(r"[a-z0-9']+", low)
    if words and words[0] in BRIDGE_OPENERS:
        return True
    if TIME_STEP.match(" ".join(words)) or re.search(r"\blater\b", " ".join(words[:5])):
        return True
    return bool(content_words(line) & content_words(before))


def story_spine(scenes):
    """[(section, beat id, last line before it, first line of it)] at each
    section change after the hook: read in order, the first lines should
    tell the story by themselves."""
    secs, spine = beat_sections(scenes), []
    for i in range(1, len(scenes)):
        if secs[i] != secs[i - 1]:
            before = (sentences(scenes[i - 1].get("narration")) or [""])[-1]
            first = (sentences(scenes[i].get("narration")) or [""])[0]
            spine.append((secs[i], scenes[i].get("id", f"#{i}"), before, first))
    return spine


def bridge_problems(scenes):
    """Warnings for the story spine (SKILL.md, "Bridge every section
    change"): a section that opens cold, and section openers that keep
    starting with the same word ("So… So… So…"). Empty when no beat is
    labelled. Warnings only: the verifier's spine read is the gate."""
    if not any(s.get("section") for s in scenes):
        return []
    out, spine = [], story_spine(scenes)
    for sec, sid, before, first in spine:
        if first and not is_bridge(first, before):
            out.append(f"scene {sid}: section '{sec}' seems to open cold with {first!r} after "
                       f"{before!r}. Open it with a bridge: a question it answers, a turn, a "
                       "time step, or a word picked up from the line before (SKILL.md, "
                       "\"Bridge every section change\").")
    # The loop-back echoes the hook, so the last section's opener isn't counted.
    last = len(scenes) - 1
    ids = {s.get("id", f"#{i}"): i for i, s in enumerate(scenes)}
    firsts = [re.findall(r"[a-z']+", f.lower().replace("’", "'"))[:1]
              for _, sid, _, f in spine if ids.get(sid) != last]
    counts = {}
    for w in firsts:
        if w:
            counts[w[0]] = counts.get(w[0], 0) + 1
    for w, n in counts.items():
        if n > 2:
            out.append(f"{n} section openers start with {w.capitalize()!r}; vary the bridges "
                       "(a question, a turn, a time step, a picked-up word) so the spine doesn't "
                       "read as a formula (SKILL.md, \"Bridge every section change\").")
    return out


def clip_info(path):
    """(duration, width, height) of a clip's video stream, or None."""
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height:format=duration", "-of", "json", path], check=False)
    try:
        j = json.loads(r.stdout)
        st = j["streams"][0]
        return float(j["format"]["duration"]), int(st["width"]), int(st["height"])
    except (ValueError, KeyError, IndexError, TypeError):
        return None


def made_by_composite(path):
    """True when make_composite.py wrote the clip: someone's post shown whole,
    or several accounts' clips side by side (it tags its output)."""
    r = run(["ffprobe", "-v", "error", "-show_entries", "format_tags=comment",
             "-of", "default=nw=1:nk=1", path], check=False)
    return r.stdout.strip() == "make_composite"


def summary_text(sm):
    parts = [sm.get("title", ""), sm.get("sources", "")]
    for p in sm.get("panels", []):
        parts += [p.get("value", ""), p.get("label", ""), p.get("source", "")]
        for half in p.get("pair", []):
            parts += [half.get("title", ""), half.get("text", "")]
    return " ".join(x for x in parts if x)


def summary_row_count(panels):
    """Rows the end card lays the panels out in: figures and donuts two to a
    row, any other panel on a row of its own (as reel_render.summary_rows)."""
    rows, pend = 0, 0
    for p in panels:
        if "value" in p and "bar" not in p and "compare" not in p:
            pend += 1
            if pend == 2:
                rows, pend = rows + 1, 0
        else:
            rows, pend = rows + 1 + (1 if pend else 0), 0
    return rows + (1 if pend else 0)


def _share(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and 0 <= x <= 1


def panel_problems(p):
    """What is wrong with one summary panel, as messages (empty when fine)."""
    if "compare" in p:
        items = p["compare"]
        if not isinstance(items, list) or not 2 <= len(items) <= 3:
            return ["a 'compare' panel needs 2 or 3 bars."]
        bad = [it for it in items if not (isinstance(it, dict) and it.get("label")
               and it.get("value") and isinstance(it.get("amount"), (int, float))
               and it["amount"] >= 0)]
        if bad:
            return [f"each 'compare' bar needs 'label', 'value' (as shown) and a numeric "
                    f"'amount' >= 0 in the same unit as the others, got {bad[0]!r}."]
        return []
    for k in ("bar", "donut"):
        if k in p:
            if not p.get("value"):
                return [f"a '{k}' panel needs a 'value' (the figure as shown), got {p!r}."]
            if not _share(p[k]):
                return [f"'{k}' is the share the chart fills, a number from 0 to 1 (0.02 for "
                        f"2%), got {p[k]!r}."]
            if "bar" in p and "donut" in p:
                return ["a panel is a 'bar' or a 'donut', not both."]
            return []
    if not (p.get("value") or len(p.get("pair", [])) == 2):
        return [f"each summary panel needs a 'value', a 'pair' of two halves or a 'compare' "
                f"list, got {p!r}."]
    return []


def stat_errors(sid, st):
    """A stat is one figure ("value", "label") or 2-3 related figures
    ("figures": [{"value", "label", "at"?}, ...]) sharing one "source"."""
    if not isinstance(st, dict):
        return [f"scene {sid}: 'stat' must be an object."]
    errors = []
    figs = st.get("figures")
    if figs is not None:
        if st.get("value") or st.get("label"):
            errors.append(f"scene {sid}: stat has both 'figures' and 'value'/'label'; "
                          "use one form.")
        if not isinstance(figs, list) or not 2 <= len(figs) <= STAT_MAX_FIGURES:
            return errors + [f"scene {sid}: stat 'figures' takes 2 to {STAT_MAX_FIGURES} related "
                             "figures; use 'value' and 'label' for one, and split unrelated "
                             "figures into their own stat shots."]
    else:
        figs = [st]
    for fg in figs:
        if not (isinstance(fg, dict) and fg.get("value") and fg.get("label")):
            errors.append(f"scene {sid}: each stat figure needs 'value' and 'label'.")
        elif len(str(fg["value"])) > 12:
            errors.append(f"scene {sid}: stat value {fg['value']!r} is over 12 characters; "
                          "put the words in 'label'.")
    if not errors and not st.get("source"):
        shown = ", ".join(repr(fg["value"]) for fg in figs)
        errors.append(f"scene {sid}: stat {shown} needs 'source' (outlet + date): "
                      "a figure always shows where it comes from.")
    if st.get("motion_clip") and not os.path.exists(st["motion_clip"]):
        errors.append(f"scene {sid}: stat motion_clip not found: {st['motion_clip']}")
    return errors


def validate(scenes, args, man=None):
    man = man or {}
    errors, warnings = [], []
    hook = set(hook_indices(scenes))
    rendered = rendered_beats(scenes, args)
    sections = beat_sections(scenes)
    units = [(i, j, scene, s) for i, scene in enumerate(scenes)
             for j, s in enumerate(expand_shots(scene))]
    for i, j, scene, s in units:
        sid = scene.get("id", f"#{i}") + (f" shot {j + 1}" if scene.get("shots") else "")
        pl = s.get("planned")
        if s.get("material") not in MATERIALS:
            errors.append(f"scene {sid}: 'material' must be one of {sorted(MATERIALS)}, "
                          f"got {s.get('material')!r}.")
        for legacy in ("punch", "layout", "clip_crop_bottom", "background"):
            if legacy in s:
                warnings.append(f"scene {sid}: '{legacy}' is no longer used and is ignored "
                                "(stills zoom to their 'keep' box; mask clip captions with "
                                "'clip_mask'; the story background is set once, at the top "
                                "of the manifest).")
        if s.get("body"):
            warnings.append(f"scene {sid}: 'body' dropped (no double text); keep it in narration.")
        has_visual = any(s.get(k) for k in ("image", "clip", "card", "quote", "versus", "social",
                                            "diagram", "summary", "timeline", "stat"))
        if pl is not None:
            if not (isinstance(pl, dict) and pl.get("kind") in PLANNED_KINDS
                    and pl.get("placement") and pl.get("visual")):
                errors.append(f"scene {sid}: 'planned' needs 'kind' (one of "
                              f"{', '.join(PLANNED_KINDS)}), 'placement' and 'visual', copied "
                              "from the approved plan's shot table.")
            elif i in rendered:
                errors.append(f"scene {sid}: still planned ({pl['visual']!r}), and this stage "
                              "renders it. Put in its approved asset, following the planned "
                              "placement, and remove 'planned' (SKILL.md, \"User in the loop\").")
            elif any(s.get(k) for k in ("image", "clip", "quote", "versus", "social", "diagram",
                                        "timeline", "stat")) \
                    or (s.get("end_card") and s.get("pointer")):
                warnings.append(f"scene {sid}: has its visual; remove 'planned'.")
        elif s.get("end_card") and s.get("pointer") is None:
            errors.append(f"scene {sid}: the end card has no 'pointer', so it would show no link "
                          "to the full story. Fill it with python3 scripts/fetch_preview.py "
                          "<article url> (references/visual-spec.md, \"End card\").")
        elif not has_visual and not s.get("end_card") and not args.allow_plain:
            errors.append(f"scene {sid}: no image, clip, quote, versus, social, diagram, stat or timeline. Add one, or "
                          "pass --allow-plain and justify it in the delivery notes.")
        for key in ("image", "clip", "audio"):
            if s.get(key) and not os.path.exists(s[key]):
                errors.append(f"scene {sid}: {key} file not found: {s[key]}")
        for path in (s.get("image"),
                     (s.get("quote") or {}).get("image") if isinstance(s.get("quote"), dict) else None,
                     (versus_claim(s) or {}).get("image")):
            if path and os.path.exists(path):
                problem = image_problem(path)
                if problem:
                    errors.append(f"scene {sid}: {path}: {problem}")
        if "weight" in s and not (isinstance(s["weight"], (int, float)) and s["weight"] > 0):
            errors.append(f"scene {sid}: shot 'weight' must be a number above 0, got {s['weight']!r}.")
        if s.get("timeline") is not None and not s["timeline"].get("events"):
            errors.append(f"scene {sid}: timeline needs at least one event.")
        for ev in (s.get("timeline") or {}).get("events", []):
            if not ev.get("time") or not ev.get("text"):
                errors.append(f"scene {sid}: every timeline event needs 'time' and 'text'.")
        if s.get("headline") and not s.get("end_card") and not s.get("summary"):
            _, hl = headline_lines(s["headline"])
            if len(hl) > HEADLINE_MAX_LINES:
                errors.append(f"scene {sid}: headline {s['headline']!r} needs {len(hl)} lines; the "
                              f"limit is {HEADLINE_MAX_LINES} (about 40 characters). Keep who + what, "
                              "drop the rest to the caption.")
            elif len(s["headline"].split()) < 3 and not s.get("quote"):
                warnings.append(f"scene {sid}: headline {s['headline']!r} has under 3 words; check "
                                "a viewer reading only it knows who did what (references/visual-spec.md, Headlines).")
        if s.get("card"):
            errors.append(RETIRED_CARD.format(sid=sid))
        if s.get("quote") is not None:
            errors += [f"scene {sid}: {e}" for e in quote_problems(s, i in hook)]
        if s.get("versus") is not None:
            errors += [f"scene {sid}: {e}" for e in versus_problems(s, i in hook)]
        if s.get("social") is not None:
            errors += [f"scene {sid}: {e}" for e in social_problems(s, i in hook, sections[i])]
            warnings += [f"scene {sid}: {w}" for w in social_light_warnings(s)]
        if s.get("diagram") and not s["diagram"].get("nodes"):
            errors.append(f"scene {sid}: diagram needs 'nodes'.")
        deny = (s.get("diagram") or {}).get("deny")
        if deny is not None:
            if (s["diagram"].get("stage", len(s["diagram"].get("nodes") or []))) != "X":
                errors.append(f"scene {sid}: diagram deny needs stage \"X\" (the callout lands with the X).")
            for key in ("quote", "who", "source"):
                if not isinstance(deny, dict) or not str(deny.get(key) or "").strip():
                    errors.append(f"scene {sid}: diagram deny needs '{key}'.")
        mc = (s.get("diagram") or {}).get("motion_clip")
        if mc:
            if not os.path.exists(mc):
                errors.append(f"scene {sid}: diagram motion_clip not found: {mc}")
            elif not clip_info(mc):
                errors.append(f"scene {sid}: diagram motion_clip has no readable video: {mc}")
        if s.get("pointer") is not None:
            errors += [f"scene {sid}: {e}" for e in pointer_problems(s["pointer"])]
        bad_keep = keep_error(s["keep"], "'keep'") if "keep" in s else None
        if bad_keep:
            errors.append(f"scene {sid}: {bad_keep}")
        if "highlight" in s:
            errors += [f"scene {sid}: {e}" for e in highlight_problems(s)]
        if s.get("material") == "real" and (s.get("image") or s.get("clip")) \
                and not s.get("image_source"):
            errors.append(f"scene {sid}: real material needs 'image_source' "
                          "(outlet + date, or account + date).")
        for box in s.get("clip_mask", []):
            x, y, w, h = box
            if x <= 0 or y <= 0 or x + w >= W or y + h >= H:
                errors.append(f"scene {sid}: clip_mask {box} must sit strictly inside "
                              f"{W}x{H} (delogo fails at x=0 or on the frame edge).")
        if "label" in s or "label_color" in s:
            errors.append(f"scene {sid}: status tags ('label') are not used; carry the "
                          "claim's status in the wording. Only 'disinformation' adds a tag.")
        if s.get("disinformation") and ((i == 0 and j == 0) or s.get("end_card")):
            errors.append(f"scene {sid}: disinformation material may not open the reel "
                          "or appear on the end card.")
        if "move" in s and s["move"] not in (MOVES if s.get("image") else
                                             QUOTE_MOVES if full_bleed_quote(s) else ()):
            errors.append(f"scene {sid}: 'move' must be one of {', '.join(MOVES)} on a still "
                          f"image shot, or push or pan on a full-bleed quote, got {s['move']!r}.")
        if i in hook and s.get("full_bleed") is False:
            errors.append(f"scene {sid}: the hook fills the frame; \"full_bleed\": false is not "
                          "allowed on a hook shot. Tighten the keep box to the subject, pick a "
                          "photo that fits 9:16, or use a clip.")
        if i in hook and (s.get("image") or full_bleed_quote(s)) and not s.get("clip"):
            warnings.append(f"scene {sid}: the hook is a still image. Footage or a Muse video "
                            "holds the first second far better; log in facts.md why no clip "
                            "works if you keep the still.")
        st = s.get("stat")
        if st is not None:
            errors += stat_errors(sid, st)
        if s.get("wipe") not in (None, False, True, "left", "up"):
            errors.append(f"scene {sid}: 'wipe' must be \"left\" or \"up\", got {s['wipe']!r}.")
        if s.get("wipe") and i == 0 and j == 0:
            errors.append(f"scene {sid}: the first shot has nothing to wipe from.")
        if i in hook and s.get("image") and not s.get("clip") \
                and s.get("move") not in MOVES:
            errors.append(f"scene {sid}: the hook can't be a still image. Use a clip (real "
                          "footage or an AI video), or give the image a 'move' (push, pan "
                          "or inset) so it is processed into motion.")
        if s.get("clip") and os.path.exists(s["clip"]):
            info = clip_info(s["clip"])
            if not info:
                errors.append(f"scene {sid}: clip has no readable video stream: {s['clip']}")
            else:
                cdur, cw, ch = info
                if s.get("material") == "real":
                    post = made_by_composite(s["clip"])
                    if i in hook and post:
                        errors.append(f"scene {sid}: the hook fills the frame, and a post or "
                                      "composite from make_composite.py sits on blurred fill. "
                                      "Show it after the hook; open on footage or an AI video.")
                    elif i not in hook and not post:
                        warnings.append(f"scene {sid}: this real clip fills the frame. If it is "
                                        "someone's post (a reel, TikTok, Short, or a video the "
                                        "narration attributes to an account), show it whole as "
                                        "the post: scripts/make_composite.py with one tile "
                                        "(references/visual-spec.md, \"Real clips\"). Footage that only pictures "
                                        "a place or event may fill the frame.")
                if s.get("material") == "ai" and abs(cw / ch - W / H) > 0.05 and not s.get("keep"):
                    warnings.append(f"scene {sid}: AI clip is {cw}x{ch}, not 9:16; the build "
                                    "crops it to the middle. Generate it at 720x1280, or set "
                                    "'keep' to say which part to keep.")
                left = cdur - float(s.get("clip_start", 0))
                if left < 1.0:
                    errors.append(f"scene {sid}: clip has {left:.2f}s left after clip_start.")
        if s.get("summary") is not None:
            sm = s["summary"]
            if not isinstance(sm, dict) or not sm.get("panels"):
                errors.append(f"scene {sid}: 'summary' needs 'panels' (figures with "
                              "'value' and 'label', or distinctions with 'pair').")
            else:
                for pnl in sm["panels"]:
                    errors += [f"scene {sid}: {e}" for e in panel_problems(pnl)]
                said = SAVE_PROMPT.search(summary_text(sm) + " " + s.get("headline", ""))
                if said and not man.get("allow_save_prompt"):
                    errors.append(f"scene {sid}: the summary panels say {said.group(0)!r}. The "
                                  "end card never tells the viewer what to do with them unless "
                                  "the user asked (set \"allow_save_prompt\": true).")
                rows = summary_row_count(sm["panels"])
                if rows > 2:
                    errors.append(f"scene {sid}: the summary panels take {rows} rows on the end "
                                  "card; 2 fit above the pointer (up to 4 figures, or 2 figures "
                                  "and one distinction). Keep the figures the reel landed hardest.")
                for k in ("title", "sources"):
                    if sm.get(k):
                        warnings.append(f"scene {sid}: summary '{k}' is ignored: the end card's "
                                        "closing line is its title and its disclosure line "
                                        "names the sources.")
            if not s.get("end_card"):
                errors.append(f"scene {sid}: summary panels go on the end card: put \"summary\" "
                              "on the shot with \"end_card\": true (references/visual-spec.md, \"End card\").")
        if s.get("map"):
            errors.append(f"scene {sid}: the build no longer draws maps. Generate the map with "
                          "Muse (references/visual-spec.md, \"Map\") and pass it as \"clip\" or \"image\" with "
                          "\"material\": \"ai\" and \"schematic\": true.")
        if s.get("schematic") and s.get("material") != "ai":
            errors.append(f"scene {sid}: 'schematic' marks an AI-generated map; set "
                          "\"material\": \"ai\".")
        nudge = s.get("caption_nudge")
        if nudge is not None and (not isinstance(nudge, dict) or
                                  not all(isinstance(v, (int, float)) and abs(v) <= 1
                                          for v in nudge.values())):
            errors.append(f"scene {sid}: 'caption_nudge' must map a narration word to a shift "
                          "of at most 1s, e.g. {\"$6.3\": -0.2}.")
        if s.get("end_card") and i != len(scenes) - 1:
            warnings.append(f"scene {sid}: end card is not the last scene.")
        if s.get("end_card") and not s.get("disclosure"):
            warnings.append(f"scene {sid}: end card has no disclosure line.")
    # The end card never shows false material (SKILL.md, "False or unverified
    # material"): a pointer photo that is a disinformation shot's own file is
    # refused. One saved under another name is left to the verifier (D10).
    def same_file(path):
        return os.path.normcase(os.path.realpath(path))
    false_files = {same_file(s[k]) for _, _, _, s in units if s.get("disinformation")
                   for k in ("image", "clip") if s.get(k)}
    from reel_social import social_posts
    for _, _, _, s in units:
        if isinstance(s.get("social"), dict):
            outlet = s["social"].get("outlet_post")
            for p in social_posts(s) + ([outlet] if isinstance(outlet, dict) else []):
                if p.get("kind") in ("false", "unchecked") and isinstance(p.get("photo"), str):
                    false_files.add(same_file(p["photo"]))
    # A claim shown as disinformation in one shot is the same false material in
    # a claim vs denial: it carries its tag there too.
    for i, j, scene, s in units:
        claim = versus_claim(s)
        if claim and claim.get("image") and not claim.get("flagged") \
                and same_file(claim["image"]) in false_files:
            errors.append(f"scene {scene.get('id', f'#{i}')}: the claim image {claim['image']} is shown "
                          "as disinformation elsewhere in this reel; flag it: versus.claim.flagged.")
    false_files |= {same_file(c["image"]) for c in (versus_claim(s) for _, _, _, s in units)
                    if c and c.get("flagged") and c.get("image")}
    seen = []
    for i, j, scene, s in units:
        if isinstance(s.get("versus"), dict):
            if s["versus"] in seen:
                errors.append(f"scene {scene.get('id', f'#{i}')}: this versus is used once; it "
                              "doesn't continue across a cut.")
            else:
                seen.append(s["versus"])
    for i, j, scene, s in units:
        photo = (s.get("pointer") or {}).get("photo") if isinstance(s.get("pointer"), dict) else None
        if photo and same_file(photo) in false_files:
            errors.append(f"scene {scene.get('id', f'#{i}')}: pointer photo {photo} is shown as "
                          "disinformation in this reel; the end card never shows false material. "
                          "Leave 'photo' out to use the outlet tile.")
    for i, j, scene, s in units:
        qi = (s.get("quote") or {}).get("image") if isinstance(s.get("quote"), dict) else None
        if qi and same_file(qi) in false_files:
            errors.append(f"scene {scene.get('id', f'#{i}')}: quote image {qi} is shown as "
                          "disinformation in this reel; a quote never shows false material. "
                          "Use another photo.")
    quotes = {(s["quote"].get("headline"), s["quote"].get("key_sentence")) for _, _, _, s in units
              if isinstance(s.get("quote"), dict)}
    if len(quotes) > QUOTE_MAX:
        warnings.append(f"{len(quotes)} quotes in the reel; the limit is {QUOTE_MAX}. Keep the "
                        "strongest statements and show the rest in the narration.")
    if man.get("loop_back", True) and len(scenes) > 1:
        problem = loop_back_problem(scenes)
        if problem:
            errors.append(problem)
    if len(scenes) > 2:
        if any(s.get("section") for s in scenes):
            warnings += bridge_problems(scenes)
        else:
            warnings.append("no beat has a \"section\"; label the first beat of each section "
                            "(chain, motive, details, confirmed, timeline...) so the build can "
                            "check that every section change has a spoken bridge.")
    warnings += chatter_wording(scenes)
    maps =[s for sc in scenes for s in expand_shots(sc) if s.get("schematic")]
    if len(maps) > 1:
        warnings.append("more than one map shot; the spec shows the map once.")
    wipes = sum(1 for _, _, _, sh in units if sh.get("wipe"))
    if wipes > 3:
        warnings.append(f"{wipes} graphic wipes; use 1-3 per reel, at section turns.")
    from reel_background import uses_background, spec_problems, PRESETS
    if "background" in man:
        errors += spec_problems(man["background"])
    else:
        blue = [f"{scene.get('id', f'#{i}')}" + (f" shot {j + 1}" if scene.get("shots") else "")
                for i, j, scene, sh in units if uses_background(sh)]
        if blue:
            warnings.append(f"{len(blue)} shot(s) would sit on plain blue and read as slides "
                            f"({', '.join(blue[:4])}{'...' if len(blue) > 4 else ''}). Set a story "
                            f"background: \"background\": {{\"preset\": ...}}, one of "
                            f"{sorted(PRESETS)} or \"custom\" (references/visual-spec.md, \"Background\").")
    return errors, warnings


def check_tools(scenes, tts):
    missing = []
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            missing.append(f"{tool} not found on PATH.")
    if any(not s.get("audio") for s in scenes) and not (os.path.exists(tts) or shutil.which(tts)):
        missing.append(f"TTS command not found: {tts}. Pass --tts, set REEL_TTS, "
                       "or give every scene a pre-made 'audio' file.")
    import importlib.util
    if not any(importlib.util.find_spec(m) for m in ("faster_whisper", "whisper")):
        missing.append("No Whisper package: captions are timed from a Whisper pass on the "
                       "narration, never spaced evenly. pip install faster-whisper")
    for f in (BOLD, REG, MONO_BOLD, MONO):
        if not os.path.exists(f):
            missing.append(f"Font not found: {f}. Set REEL_FONT_DIR to a folder with DejaVu fonts.")
    return missing


def load_manifest(path):
    """The manifest dict, with asset paths resolved relative to it."""
    with open(path, encoding="utf-8") as f:
        man = json.load(f)
    scenes = man.get("scenes") or []
    if not scenes:
        sys.exit("Manifest has no scenes (beats).")
    base_dir = os.path.dirname(os.path.abspath(path))
    from reel_social import social_posts

    def resolve(d, key):
        if isinstance(d, dict) and isinstance(d.get(key), str) and d[key] \
                and not os.path.isabs(d[key]):
            d[key] = os.path.join(base_dir, d[key])

    for s in [x for sc in scenes for x in [sc] + sc.get("shots", [])]:
        if s.get("fit_image") and not s.get("image"):
            s["image"] = s["fit_image"]   # legacy key; fit is now the default
        for key in ("image", "clip", "audio"):
            resolve(s, key)
        resolve(s.get("quote"), "image")
        resolve(versus_claim(s), "image")
        resolve(s.get("pointer"), "photo")
        outlet = s["social"].get("outlet_post") if isinstance(s.get("social"), dict) else None
        for p in social_posts(s) + ([outlet] if isinstance(outlet, dict) else []):
            resolve(p, "avatar")
            resolve(p, "photo")
        resolve(s.get("diagram"), "motion_clip")
    return man


def hook_indices(scenes):
    """The hook's beats: the leading beats whose id starts with "hook", or
    else just the first beat."""
    n = 0
    while n < len(scenes) and str(scenes[n].get("id", "")).lower().startswith("hook"):
        n += 1
    return list(range(max(n, 1)))
