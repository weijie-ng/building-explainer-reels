# Visual spec

How a reel looks and moves: the canvas, story background, layout and headlines, motion, captions, labels and every kind of shot (SKILL.md, "Visual spec"). Read it at Workflow step 4, before the shot list, and keep to it at step 5 while writing the manifest. The verifier checks the reel against it. One rule per topic; the editorial rules (tags, false or unverified material, asset gathering) are in SKILL.md.

`references/msci-case-study.md` shows these rules applied to a real reel, and lists the defect behind each rule.

## Contents
- Canvas and style
- Background
- Layout (the frame's bands, keep boxes, full-bleed photos, headlines)
- Motion (the allowed moves and their rules)
- Play as a video, not a slideshow
- Captions
- Labels: viewer-relevant vs production notes
- Statement shots
- Social shots
- Diagram
- Map
- Real clips
- AI material (Muse)
- Audio
- End card
- Summary panels on the end card

## Canvas and style

720×1280, h264 + AAC 48 kHz stereo. Voiceover-only; people appear only as subjects in photos or footage. Flat 2D motion-graphics collage on **one background colour for the whole reel**: saturated blue (11, 74, 168) behind every shot (quote shots, claim vs denial, images shown whole or zoomed, diagrams, the AI map's sea and the end card). No shot switches to another background colour; blurred fill is tinted with the same blue, and full-bleed images and AI clips have no background. Where that blue would show flat, the story background moves over it (see "Background"). White ALL-CAPS headlines with single-word yellow highlights (DejaVu Sans Bold); sentence-case captions with a black outline and no box.

## Background

Plain blue behind a graphic reads as a slide. So every reel sets one story background (`"background"` in the manifest): faint flat shapes in two fixed tints of the reel's blue. The build draws it (it is not AI) and moves it slowly on reel time, so it carries on across cuts. It plays behind quote shots that aren't full-bleed, claim vs denial, social shots, stat shots without a motion clip, the timeline, the end card and the space around an inset. Diagrams keep their own motion clip, and photos and clips cover it. Pick the preset by what the story is about, not by what happened in it:
- `posts` (blank post cards drifting in step): social media, disinformation, coordinated campaigns;
- `network` (points and links with pulses): cyber, data, tech;
- `pipeline` (pipes with flow, a tanker outline): energy, shipping, commodities;
- `ticker` (a chart line over a grid): markets, companies, the economy;
- `papers` (documents, a stamp pressing in): policy, law, regulation.

When none fits (an election, a health story), use `custom` with a few simple shapes standing for the subject, such as ballot pages or capsules. Never force a preset that points at the wrong subject. The shapes never form words, numbers, logos, faces, a real platform's interface or a real place, and never suggest a scale the sources don't give. It needs no AI label. The presets, custom shapes and examples are in `references/background.md`.

## Layout

- Frame, top to bottom: the header stack from y=140 (headlines wrapped at 640px: one line at 52px, or two at 44/40px, so the caption keeps its place); the caption band, top line at y=300; the content band below it, down to y=1030. Below 1030 the platform's own caption, name and buttons cover the frame, so nothing the viewer must read goes there; photos may bleed into it. Text the viewer must read in a screenshot is safest above about y=830, the conservative "bottom 35%" platform guide.
- **Images are as large as their keep box allows.** Look at each image and set its keep box (`keep` in the manifest): everything that makes it relevant, including every word of any text that must stay readable. The build zooms the image as far as it can while the whole keep box stays inside the frame and inside the content band (below the caption band, above y=1030), even at the end of the creep. A small keep box (a logo, a face) goes full-bleed; a keep box covering the whole image (a screenshot, an article thumbnail, a chart) shows it whole and edge to edge. Space the image leaves is filled with blurred fill, so no shot shows empty background. Cropping is fine outside the keep box, never through it: a crop that cuts a word in half or turns a claim into a fragment is a defect. AI images are full-bleed, and clips fill the frame, except someone's post, which is shown whole as the post (see "Real clips").
- **Full-bleed real photos.** To make a real photo fill the whole frame (for example, a strong photo as the hook), set `"full_bleed": true`. It is cover-cropped to the frame, centred on its `keep` box (or the image centre with no `keep`). A keep box too large to fit the frame still wins: the image is then shown whole on blurred fill. Use it for photos, never for screenshots or text the crop would cut.
- If an image's text is still unreadable when shown whole, report it as a trade-off; do not hide it.
- Every shot shows a representative visual (a receipt, a real clip, a quote shot, claim vs denial, the diagram, the map or a labelled AI illustration). No shot shows only a headline on plain colour.
- **Headlines.** A viewer who reads only the headline, with the sound off and a glance, should know who did what. So each headline is a self-explaining line: a subject and a verb or figure, about 3–8 words (roughly 40 characters). It takes one line at 52px or two at 44/40px; the build sizes it so the captions stay at y=300, and rejects one that needs a third line. Write it this way:
  - **Name the subject, with who they are the first time.** A name the viewer hasn't heard is just a word ("DREAM", "GIC"). Put the identifier in the headline ("SECURITY FIRM DREAM…", "SINGAPORE STATE FUND GIC…") or, when it won't fit, in the source label ("DREAM, SECURITY RESEARCH FIRM • 26 OCT 2026"), and have the narration introduce it.
  - **No telegraphese.** Dropping words until the line turns ambiguous ("PHP POWERS WEB": powers what, which web? "SAME TEMPLATES": whose, used for what?) is the failure; keep the articles and objects that carry the meaning.
  - **No unexplained jargon.** "ROOTED", "CVSS", "SHORT SELLER", "INDEX REWEIGHT", "BOT NETWORK" mean nothing to many viewers; say what they mean.
  - **A score says what it measures.** "9.2 OUT OF 10" alone reads like a good review, and "DOWN 40%" doesn't say what fell. Name the measure so the direction is obvious ("SEVERITY", "RISK", "DROP"), and use the source's own band word when it gives one ("CRITICAL").
  - **The takeaway, not a caption repeat.** The caption already says the sentence; the headline states its point. It carries the claim's status at the source's strength ("DREAM SAYS…", "ALLEGED…"), because there are no status tags.
  - **Keep it the same line count across a super change**, so the image under it doesn't jump.

  Weak headlines and what fixes them:

  | Weak headline | Problem | Better |
  |---|---|---|
  | RATED 9.2 | what is rated, out of what, and is high good or bad? | FLAW SEVERITY: 9.2 OUT OF 10 |
  | 25 ROOTED | who did it, and what is rooted? | DREAM: 25 FIREWALLS TAKEN OVER (label: "DREAM, SECURITY FIRM • 26 OCT") |
  | MOST DID NOT FALL | most what? After the line before, it reads as a contradiction | TENABLE: SAME ATTACK FAILED ON 5 ORDINARY SITES |
  | SECOND CLAIM | a claim of what, by whom? | POSTS CLAIM A SECRET AMBASSADOR MEETING |
  | SAME TEMPLATES | whose, used for what? | DIFFERENT ACCOUNTS POST THE SAME VIDEO |
  | DOMESTIC SUPPLY | what about it? | INDONESIA CUT GAS EXPORTS FOR DOMESTIC SUPPLY |

  A paragraph never repeats the caption.
  Give headlines over busy photos a black stroke.

## Motion

The reference reel is almost never frozen: only 12% of its frames are fully still. It moves through a fixed set of moves, each tied to a narrated word or a cut (observed timings in `references/reel-format.md`). Use these moves; do not invent others, and never zoom or pan the whole composited frame.

What never moves: caption words (a revealed word changes colour, never place), tags and source labels, and headlines over photos. They hold their position for the whole shot.

Allowed moves:

| Move | Use it for | Parameters |
|---|---|---|
| Slow creep | The base layer of every quote shot, claim vs denial, diagram, map and image (real or AI), so no shot sits frozen | Push in or drift up, at most 102% scale (or about 5px/s) over the whole shot, linear. The keep box stays inside the frame throughout. Shots that continue one visual across a cut (a super change) share one creep, and one `move`, timed over the whole run: it never restarts at the cut. A `"creep": "none"` shot inside a run holds the run's current frame, and the next shot carries on from there. |
| Graphic wipe | Transitions between sections, 1–3 per reel | `"wipe": "left"` (or `"up"`) on the first shot of the new section: a panel in the reel's blue with yellow edges crosses the frame in 0.5s, covering the old shot and uncovering the new one. Captions are burned on top, so it never covers them. Silent (no whoosh). |
| Stat count-up or pop | One sourced figure the narration lands on (a score, a count, a date), or two or three related ones said together | A `stat` shot: each figure counts up to its value over 0.6s (a plain number) or pops in (anything else), on the measured time of the word that says it, and a low generated hit sounds as it lands. The first label is on screen from the first frame. Related figures (`figures`) stack in the order they are said, at one size, each later one arriving with its label in a place kept for it, so nothing moves; the one source line names every figure's source. Figures about different things get a shot each. |
| Slide-in or pop-in | A photo, face cutout, icon or shape arriving on a quote shot, claim vs denial, diagram or map when it is named; a post arriving on a social shot | It slides in from an edge or rises from below, or fades in from 0% over 0.3–0.5s, with an ease-out, then holds and creeps. |
| Highlight sweep | Statement shots: a highlighted screenshot, a quote shot, claim vs denial; the posts' words on a social shot | Yellow highlight moves word by word with the voice, each quoted word lit when it is spoken (the beat's measured word times; a fixed 0.25s a word only if the sentence isn't in the narration). On a real screenshot the rest of the image dims while the words are spoken, and the words are marked as with a highlighter: never covered, removed or altered. In claim vs denial the claim then dims and takes the red ✗. A statement repeated in the next shot starts with its words already lit. |
| Build | Diagrams | Nodes and arrows appear on the narrated word; the red ✗ snaps on at the denial, on its word (`deny.word`), and the denial's callout (`deny`) lands with it; small tokens (dots, coins) may flow along an arrow to show money or influence moving. |
| Map move | The AI-generated map | The map clip's own pan or zoom between the narrated places (ask Muse for it in the prompt). |
| Camera zoom on a graphic | Diagrams only | Zoom into one section to show detail, then back out, over 1–4s, ease in and out. |
| Pan across a wide image | A wide real photo that needs to show more than fits (a crowd, a hall of flags) | One direction, 1–2s, ending on the subject; the keep box is fully visible at the end. `"move": "pan"` on an image. |
| Particle overlay | Rarely, for an emotional moment on an AI or event image (confetti, sparks, falling paper) | Up to 3s, behind the captions, never over a real receipt or its text. |
| Inset grow | A clip or photo that starts as an inset and grows to fill the frame | Once or twice per reel, 0.4s, ease-out. `"move": "inset"` on an image. |
| Push toward the subject | A still image in the hook (or anywhere a photo needs to move) | `"move": "push"`: 100% to at most 110% over 1.5s, ease-out, toward the keep box, which stays whole; then creep. |
| Hard cut | Most shot changes | Cut on a narrated word. |

Rules:
- Real clips get no added zoom. AI clips keep their own motion and are never zoomed or panned further.
- Fast moves (wipes, slide-ins, pops) last 0.6s or less, except a wipe of up to 1.5s and camera zooms on graphics. After any move, the shot settles into creep. Never stack two fast moves at once.
- Shots are mostly 2–5s and never over 6s (statement shots and timeline shots included; the end card runs for the loop-back narration). A quick cut under 2s is fine, as in a clip montage or composite. A still image shot is never over 4s, an AI still never over 3s.
- **Stillness cap:** at most 50% of the reel's frames may be fully still (measured as in the checklist, B8). A static slideshow fails even if every shot is well designed.

## Play as a video, not a slideshow

The stillness cap is not enough: a 2% creep counts as motion, so a reel of still pictures passes it, even with stills on most of its time, the same headline-over-small-picture layout in nearly every shot, one photo in four shots, and nothing on screen acting out a line. What makes a reel feel like video is shots that do something: a clip with its own action, or a graphic that builds on the word. The build's pace report (printed at the dry run and after the build, from `scripts/reel_pace.py`) measures this; treat each warning as a fix to make, or a reason to give at delivery:
- **Stills hold at most half the reel's time** (end card excluded). The rest is video (real footage, Muse AI video) or built graphics (stat, diagram, timeline, quote shot, claim vs denial, social shot).
- **At least one video shot per ~15s** (two or more in any reel), the hook first.
- **No more than ~6s of still images back to back.**
- **A picture is used once.** At most two shots per image (super changes count), never coming back after other shots, and never on screen over 4s across super changes: a new headline over the same picture is not a visual change.
- **A still covers at least 40% of the frame.** Shown whole on blurred fill, a 16:9 photo covers about 30%; it reads as a small picture on a slide. Tighten the keep box to the detail that carries the line (a device's port, the one sentence of an advisory, a face), crop the source to it, or choose a taller visual.
- **Vary the layout.** Alternate full-bleed pictures, tight detail crops, clips, and built graphics, so consecutive shots don't share one template.

## Captions

Burned into the video, in the style of short-form social reels: no black box, no lower third. They carry the narration for viewers watching muted, so they must match the voice word for word and in time.
- **One short phrase at a time**, 2–5 words, at most two lines. Words appear one by one as they are spoken and accumulate in place; then the whole phrase is replaced by the next. Break at phrase boundaries: a phrase never ends with an article, preposition or conjunction, never splits a name or a number, never crosses a beat boundary, and never opens mid-sentence. Write figures in the narration as digits ("$6.3 billion", not "six point three billion"): captions come from the narration text.
- **Look.** Bold sans-serif (DejaVu Sans Bold), 38px, sentence case as written in the narration (headlines stay ALL CAPS; captions do not), white with a thick black outline and a soft drop shadow. The current word is bright yellow; already-spoken words are white. Same size for both: no size change, no box, no pop.
- **Place.** Centred at the upper middle, about a quarter down: the top line at y=300, under the header stack and above the visual, so the eye moves a short way from the words to the evidence. If a beat's header stack runs past y=286, the build drops that beat's captions just under it and warns; shorten the stack as the warning says. Lines wrap by measured width, at most 680px; a third line is allowed only as overflow safety, and the build warns when a phrase needs one.
- **Anchored.** Each line is laid out at its full phrase width first, and every word is drawn at its final position from the moment it appears. Never re-centre on the words spoken so far: that shoves earlier words sideways with each new word.
- **Timed from the voice, never spaced evenly.** Word times come from a Whisper pass on each beat's own narration audio, with split figure tokens merged back first ("$6" + ".3" → "$6.3", "94" + "%" → "94%"). Every captioned beat must match its script word for word after that merge; the build stops if it doesn't (listen to it: a dropped or changed word means re-narrating; a figure written differently from how it's said means rewriting the script line). Two recogniser slips are let through with a warning, because the voice said the word and only Whisper got it wrong: a mid-sentence name within one letter of what was heard (two for names of 8+ letters: "Pati" heard as "Patti", "Nakamoto" as "Nakomoto"), and a beat's first word missed entirely when the rest lines up ("Then fuel..." heard as "fuel..."; Whisper often drops the opening word of a clip that starts right on speech). The caption shows the script's word; list each warning for the listen-through. A changed common word, a word dropped mid-beat, a second missed word or an extra word still stops the build. Don't switch Whisper models beat by beat to get a pass. Even spacing caused the original misalignment, because figures take far longer to say than plain words ("$6.3" took 0.8s). About 0.2s of Whisper drift is still expected. The first word after a pause is the exception: Whisper often starts it where the previous word ended, across the pause ("operator, | so" put "so" half a second early), and a missed first word is only estimated. So both the build and the sync check take that word's start from where the voice resumes in the audio. When a sync result on such a word is disputed ("Whisper noise"), the audio onset settles it, not another Whisper run. To fix a word the sync check (or a listen) reports, nudge only that word with `"caption_nudge": {"$6.3": -0.2}` on its beat (`"the#2"` picks the second "the"), then re-run `--stage subs` and `--stage mux`. Don't re-estimate the whole reel.
- **Alongside, not instead of, the labels.** Tags, source labels and headlines stay on screen with the captions. An end card with summary panels keeps its captions in the usual band above the panels, because the loop-back narration runs over it. An end card without panels is the exception: it carries no captions, so nothing competes with the pointer. A phrase that would still be on screen when that card cuts in is left out whole rather than cut to a fragment (the build warns; to keep it, move the end card's cut to a phrase boundary with shot `weight`s).
- **Sample before a full rebuild** when the caption style or layout is new or has changed: build the hook (`--stage hook`) and look at it. Measured timing can't prove a word wasn't dropped or slurred, so ask the user for a listen-through before posting.

## Labels: viewer-relevant vs production notes

- Always present: source labels (outlet + date, or account + date; on social shots, see `references/social-chatter.md`); "AI-GENERATED ILLUSTRATION" on every AI shot; the DISINFORMATION POST tag on false material.
- Placement: the source label is a small, muted line just above the headline (below the disinformation tag, when there is one), like an outlet name on a card. Never put it in a bar near the captions, where it reads as a second caption. The end card's disclosure line sits just under the pointer.
- Production notes (muted audio, masked captions) are left off the screen. Real-clip labels are account + date only. A composite of several accounts' clips uses one label describing the set, with each account named on its tile (see "Real clips").

## Statement shots

Many lines rest on what someone said: a government's denial, an official finding or hedge ("could not establish"), a court's ruling, a company's statement. Show the statement itself, with who said it and its exact words at the source's strength. Every quoted word comes from facts.md. There is no text-only statement shot. Take the first of these that fits:
1. A real clip of the statement being made (see "Real clips").
2. A screenshot of the statement itself (a ministry's press release, a court's published ruling, a company's post): a highlighted screenshot.
3. A denial of a claim whose real post the viewer sees, just before or in this shot: claim vs denial.
4. A denial that breaks a link of the reel's chain: the denial on the chain.
5. A real photo of who said it (the person, the institution's building or spokesperson) or of the place it is about: a quote shot.
6. None of these: a labelled AI illustration (see "AI material"), with a headline naming who said it.

Each kind's rules:
- **Highlighted screenshot** (`highlight` on a still `image`, material `real`). It stays the receipt, so every still-image rule applies (keep box, `move`, source label, little text), and the build marks it without changing it (Motion, "Highlight sweep"). Mark only words that are in the image: `text` is the sentence exactly as written there, and `boxes` sit inside `keep`, one per line of the sentence or one per word (measuring them: `references/asset-gathering.md`, "Screenshots").
- **Quote shot** (`quote`, material `recreated`). For a statement an outlet reports when the statement itself can't be captured. `outlet` and `date` name that report. Its article headline (`headline`) stands in for the shot's own headline, and the build sets it in quotation marks so it reads as quoted: at most 10 words, word for word; trim a longer one to a verbatim excerpt, marking cut words with "…", never rewording it. `key_sentence` is the statement and `body` the article's words around it. The photo (`image`, credited by `image_source`, cropped on `keep`) is real, shows who said it (named by `speaker`) or the place it is about, and is never the false material. At most 2 per reel. A quote shot that opens the reel is full-bleed (`"full_bleed": true` in `quote`), and the shot's own `move` (`push` or `pan`, beside `quote`) moves its photo, like any hook still.
- **Claim vs denial** (`versus`, material `real`). The contrast is the explanation: the claim's real post (`claim`, with its `source` line, and `flagged` naming who flagged it when it is false or unverified) above the denial (`denial`: outlet, date, key sentence and who said it). Never in the hook, which it can't fill.
- **Denial on the chain** (`diagram.deny`, on the diagram's ✗ shot). The callout goes on the denied link only, with the denial's words verbatim (`quote`), who said it (`who`) and where it was reported (`source`). How to set it, and the spoken word it lands on (`word`): `references/graphics-and-clips.md`.

Each statement is shown once. A highlighted screenshot or quote shot may carry on into the next shot (a super change); claim vs denial doesn't continue across a cut.

A denial is not the last thing said in its shot: the narration carries on past it (who said it, or the next point), so the ✗ and the callout hold on screen.

## Social shots

The chatter section shows real Facebook and Instagram posts as social shots (`social`), in five forms: one post, rumours going round, comments under the news, one story in many voices, and two camps. The build draws each card from the post's saved files, so a card is recreated, not a receipt: it must match the post's chatter row and saved record exactly. Which form fits which job, what fits on screen, and what the build adds to a card: `references/social-chatter.md`. Social shots appear only in the chatter section (the build rejects one anywhere else). A post used as evidence elsewhere in the reel (the claim the chain rests on, an official's denial) keeps its usual shot: a screenshot, a highlighted screenshot, claim vs denial, or its clip shown as the post.

## Diagram

One chain, with nodes revealed on the narrated word: the same measured word time that turns that word yellow in the caption, so the node and the word change on the same frame. When the diagram continues over several shots, nodes already shown stay on screen (a later shot whose node list starts with the earlier nodes continues it), the spacing is the same in every shot, and a ✗ already drawn stays drawn. The node column starts below the caption band, and the build tightens the spacing so up to five nodes end above y=1030. Each link carries the status of the claim it represents. When a link is denied or disproved, a red ✗ appears on it when the denial is narrated. Check every node name against the facts sheet.

  The chain figure a source draws is a receipt, not the reel's diagram. Give every diagram an AI motion clip behind it (unless the nodes fill the frame too tightly for it to show), made from `--stage diagram-brief`, and never ask the AI to draw the diagram or its words. An AI animation of a finished diagram is used only for the span `scripts/check_ai_animation.py` measures as faithful. How to do each is in `references/graphics-and-clips.md`.

## Map

Generate it with Muse (an AI video, or an AI image the build moves), not with the build. Use it once, to show where the story happens or which way something moved. Set `"material": "ai"` and `"schematic": true`: the build labels it "AI-GENERATED MAP • SCHEMATIC — NOT TO SCALE".
  - Ask Muse for a stylised map on the reel's saturated blue (11, 74, 168) with light grey land, 9:16, 720×1280, with its own slow pan or zoom between the places, and **no text, labels, flags or logos**. Place names come from the narration, and so from the captions and the headline.
  - AI draws coastlines and borders loosely. Look at the result: the places the narration names must be recognisable and in the right relative position, with no invented countries, cities or routes. A generic flow arrow or glow is fine; a specific pipeline, shipping lane or transfer route is not, unless a source shows it, and then it must be accurate (otherwise show a real map from that source as a receipt instead).
  - Keep the region of interest in the content band, below the caption band, and inside y=1030.
  - **A simulated spread over a world-map backdrop** (posts popping up across a map; see "AI material") is an AI illustration, not the reel's map, when it claims nothing about where: no place names, and posts scattered without pointing at particular places. If it names or points at places, it counts as the reel's one map: set `"schematic": true`, and use only places the sources name.

## Real clips

Short, muted slices, only if cleanly obtained. Mask the clip's own running captions (burned-in subtitles that change with the speech) where they would collide with the headline or our captions; measure the bands from a rendered frame, never guess (ffmpeg delogo needs x > 0). The clip's static text (a logo, a channel name, a fixed title box) may stay, even behind the header stack, as long as every headline and caption word still reads clearly over it: it is part of the receipt, and a large delogo box leaves a blurred band that looks worse than the text it hides. Mask static text only where it makes our text hard to read. If a clean slice cannot be obtained, omit it and say why; never invent one.

  **Someone's post is shown as the post.** When the clip is something an account posted (a reel, TikTok, Short or other video the narration attributes to them: a minister's video making the claim, a viral clip of a fake ad, an influencer repeating a rumour), show it whole in its own shape, with the account and date drawn above it, built with `scripts/make_composite.py` and one tile. Never fill the frame with it: its own logos, title boxes and on-screen buttons land under the header stack and caption band, masking them leaves blurred bands, and the viewer takes it for the reel's own footage. Inside the post, its graphics are part of the receipt and collide with nothing. The post starts below the caption band and, when it is tall, runs past y=1030 to the frame's bottom edge (a 9:16 reel is shown whole at 468×832, about 42% of the frame). Its bottom part then sits under the platform's caption and buttons, so choose a slice where nothing the line depends on is there, and mask burned-in captions there too. Footage that only pictures a place or event (agency B-roll, a broadcast cutaway) may still fill the frame. In the hook, which fills the frame, open on footage or an AI video and show the post after it.

  To show the same content posted by several accounts, tile their real clips into one side-by-side composite with the same script: unedited tiles, account names copied exactly, logged, one label describing the set. The rules and how to build both are in `references/graphics-and-clips.md`.

## AI material (Muse)

AI images and video are a creative tool, chosen as described in SKILL.md, "Asset gathering":
- for concepts, processes and scale;
- for shots where the real finds are missing or dull.

Subject and style are open: flat illustration or photoreal, still or moving. The one condition is that the result can't be taken for evidence. This follows AP's standard: AI imagery only as clearly labelled illustration, never as a news photo. For examples from past reels, see `references/msci-case-study.md`. The limits are the same for images and video:
- **Never show:**
  - a real named person acting in the scene, or a face Muse invented for one;
  - the alleged event itself;
  - a real place shown as evidence;
  - an organisation's building;
  - anything that could pass as a news photo or footage of a real event.
- **Real thumbnails and logos may appear**, so the viewer sees who the story is about: a feed, a wall of posts or a montage may show the story's own people, accounts and organisations as thumbnails, avatars or logos. Each one is:
  - named in facts.md or the asset log, and taken from a real image (their post, a credited photo, the official logo);
  - recognisably that real image in every frame. Muse redraws what it animates, so a face or logo that warps, morphs or merges gets the real image composited back over it, a clean slice, or a regeneration;
  - a small image among others, never a full-frame face, and never placed so that someone seems to say or do what the sources don't say.
- **Simulated posts and feeds are allowed**, to show a message spreading: a wall of posts multiplying, a feed scrolling, the same message appearing across many phones.
  - **Keep them generic.** Use invented post shapes. Show no real platform's logo or interface, and never recreate a real post. (This is for AI material; the build's social cards show real posts with their platform's icon, see "Social shots".) Accounts are invented, except the story's own accounts, which may appear by their real name, avatar or thumbnail (see "Real thumbnails and logos" above).
  - **Post text may be readable, as texture.** Viewers aren't meant to read the posts; the headline and caption carry the claim. Check every frame:
    - account names are invented and generic (`@user_1234`), or one of the story's own accounts spelled exactly as it posts. A real account's post may show its real thumbnail, but carries a placeholder message, never its real post's wording, which would recreate the post;
    - the message is either a neutral placeholder ("INFO A001", "Excited to share…") or the sourced wording spelled exactly. If the message comes out garbled, regenerate, mask it (`clip_mask`), or pick a clean slice (`clip_start`/`clip_end`);
    - like counts, shares and times are small, generic decoration, never the story's own figures and never beyond the scale the sources give;
    - place names, on the posts or on a map behind them, appear only where the sources place the spread.
  - **Stay within the sources on scale.** How many posts, and how fast, must not go beyond what the sources say.
  - **When the message is false**, the narration says so in the same beat, and the visual never sits under a line that presents the message as true.
  - **A simulated post is never evidence.** When the reel needs to show what was actually posted, use the real post: a screenshot, its clip shown as the post, or a side-by-side composite of real clips (see "Real clips"). Simulated posts carry the AI label, not the DISINFORMATION POST tag, which is for real false material.
- **No readable text in generated frames**, except on simulated posts and feeds and in real thumbnails and logos (rules above). All other words are added by the build.
- **Short, labelled and muted.** Each AI still is ≤3s and each AI video ≤6s, labelled. No AI shot runs longer than the real receipt for the same claim; a still receipt is capped at 4s, so a claim that needs longer on its evidence gets a real clip or a second receipt, not a longer illustration.
- **A scene with one purposeful action, not an icon.** Flat clip-art (a server icon, a shield, a padlock on a plain background) looks like a slide graphic and tells the viewer nothing the headline doesn't. Ask for an illustrative scene with depth and light, and one physical action that acts out the line: a vault door unlatching for "without logging in", one cube after another turning red for "chained to full control", a key failing in a lock for "exploits had to be tuned to each target". Metaphors like these keep it clearly an illustration, never footage of the real event.

- **Making AI video and bringing it in:** the prompt shape and templates, what to ask Muse for (9:16, at least as long as the shot, no text), and what the build does with the clip are in `references/ai-video.md`. Read it before the first Muse generation.
- **Never beyond the narration or sources.** An AI visual must not suggest something the narration does not say or the sources do not support.

## Audio

About −14 LUFS integrated: gentle compression (threshold −28 dB, ratio 12, makeup 12 dB) before loudnorm, because loudnorm alone stops short on true-peak limiting. Use an original low music bed (generated tones, no copyrighted music) with the voice clearly on top. Inter-sentence gaps of 0.15s; no silence over 0.3s except the final 0.5s; no narration words cut. Export 48 kHz stereo AAC at 192k (the default bitrate overshot true peak).

## End card

Over the story background; the closing line; a pointer to the full story, which is a **link preview the build draws** (`pointer`), like the preview a chat app shows under a shared link, so every reel's end card has the same layout whatever the source. The build draws it from:
  - `outlet`: the outlet's usual short name;
  - `title`: the article's headline, word for word (never shortened, reworded or typed from memory);
  - `url`: shown on the card as its domain;
  - `date`: the publish date, or "Accessed 30 Oct 2026" when the page states none;
  - `photo`, when the article has one: its own share image or lead photo, cropped centred on `pointer.keep` if given;
  - `outlet_color`, the outlet's own colour as `"#RRGGBB"` (its page's theme colour), for the tile drawn when there is no photo.

  What it points to can be a news article, a government statement or a research report, as long as it is listed in facts.md. The photo is never the false material the reel debunks (a fake poster used as the article's lead image, say): leave `photo` out and the card shows a tile with the outlet's name in the outlet's colour instead, or in the reel's navy when `outlet_color` is left out (the page has no theme colour, or it isn't the outlet's own). A colour too pale to stand out from the card's white is refused. No logos go on the card. `python3 scripts/fetch_preview.py <article url>` fills the block from the page's own metadata (the theme colour included) and downloads its share image; when a site blocks the fetch (paywall, bot wall), fill the fields by hand from the page text. A Chinese, Japanese or Korean title or outlet name needs a CJK font for the build to draw it (see `references/end-card.md`). On an end card without summary panels it is the full card, with the photo across the top; with panels, the compact card, with the photo on the left (details in `references/end-card.md`). Then one small disclosure line naming the AI voice, any AI illustrations and the sources. No silence after the final narration.

## Summary panels on the end card

The end card usually also restates the figures the reel landed hardest, on the same card as the pointer, never as a separate summary shot before it. Panel types, charts, what fits, the pointer's compact card, and the timing the build enforces are in `references/end-card.md`; read it before writing the end card.
