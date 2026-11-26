---
name: building-explainer-reels
description: Builds and reviews short investigative explainer reels in a thesis-first, voiceover-only reel format, with burned-in word-by-word captions, real article receipts as on-screen evidence, and clearly labelled AI or real-clip material, with every build passed through an independent verification gate. Use whenever the user asks for an explainer reel, an investigative reel in this format, a hybrid AI-voice reel, an investigative video about a claim, a money/power chain, a disinformation story, a reel mixing real news screenshots with AI visuals, or a review/critique of such a reel, even if they do not name this skill.
---

# Investigative Explainer Reel

Build (or review) a short, checkable investigative explainer reel. The model is the reel format in `references/reel-format.md`: an argument-led explainer, rebuilt so every key claim can be checked on screen. Nothing is delivered until it passes the verification gate (see Workflow, step 7).

## Glossary (use these terms consistently)

**Structure, from largest to smallest.**
- **Section**: one part of the reporting structure below (hook, chain, motive, details, confirmed vs not, what people are saying (the **chatter section**), timeline, ending). A section spans one or more beats.
- **Beat**: one narration line (one or more whole sentences) and its visuals, like one row of a two-column explainer script (voiceover left, visuals right). In the manifest a beat is one entry in `scenes`; the key keeps its old name so existing manifests still build. "Scene" in film means a unit of story in one place and time, which is why these docs don't use it. Caption phrases never cross a beat boundary.
- **Shot**: one visual between two cuts (the film meaning). A beat has one or more shots (`shots` in the manifest). Shot lengths, motion and "one image per shot" are all counted per shot.
- **Cut**: the instant one shot changes to the next; a hard cut on a narrated word, or a graphic wipe. A new beat always starts with a cut.
- **Super change**: a new headline over the same visual. Editors wouldn't call it a cut, but the build renders it as a new shot (a separate `shots` entry), so it counts as a shot for shot length (mostly 2–5s) and "one image per shot" allows the repeat. The visual carries on across the cut (the same clip frame, zoom, highlight, events and ✗), because the build treats shots that continue one visual as a run (see Build pitfalls); a different visual is a hard cut that starts its own motion.
- **Frame**: one video frame (1/30 s). "The frame" also means the whole 720×1280 picture: an image that "fills the frame" covers all of it. "On screen" just means visible to the viewer; "screen" is not a unit.
- **Hook**: the opening beat or beats, 0–7s: the leading beats whose `id` starts with `hook`, or else the first beat. **End card**: the last shot (closing line, pointer, disclosure line).

**What a shot shows.**
- **Visual**: what a shot shows behind its text: an image, a clip, a quote shot, claim vs denial, a social shot, the diagram, the map, the timeline or the end card.
- **Image**: a still picture file: a photo, screenshot, chart, logo or AI illustration. **Photo**: a photographic image. **Clip**: a video file, real or AI.
- **Screenshot**: a capture of a source page or post (an X post, a statement, an article page).
- **Receipt**: real material from a cited source, shown as evidence: a screenshot, or an article's own photo or chart. A highlighted screenshot is still a receipt; a quote shot is not, it is recreated.
- **Statement shot**: a shot for a line that rests on what someone said, showing who said it and the exact words, timed to the voice. Four kinds (see `references/visual-spec.md`, "Statement shots"):
  - **highlighted screenshot** (`highlight`): the statement's own screenshot, with the quoted words marked on it;
  - **quote shot** (`quote`): an outlet's article headline and the key sentence, drawn with a real photo of who said it;
  - **claim vs denial** (`versus`): the claim's real post above the denial, crossed out as the denial is spoken;
  - **denial on the chain** (`diagram.deny`): the denial's words and source beside the diagram's ✗.
- **Stat**: a graphic shot of one sourced figure, or two or three related ones (figures about the same thing, such as how many posts there were and the views they drew), each set big with a short label, that counts up or pops in on the word that says it (`stat` in the manifest).
- **Social shot**: real Facebook or Instagram posts in the "What people are saying" section, drawn by the build as cards from each post's saved files (`social` in the manifest; see `references/visual-spec.md`, "Social shots").
- **Graphic**: a visual the build draws itself: quote shots, claim vs denial, stats, social shots, the diagram, the timeline and the end card (with its summary panels). (The map is AI-generated, not drawn by the build.)
- **Shot kind** (what the pace report counts): **video** (a real or AI clip), **built** (a graphic animated on the narrated words: quote, claim vs denial, stat, social shot, diagram, timeline), **still** (a still image, with only creep, a move or a highlight), **end** (the end card).
- **Inset**: an image or clip shown smaller than the frame, over the story background.
- **Story background**: faint flat shapes in two fixed tints of the reel's blue, themed on what the story is about, drawn by the build behind every shot that would otherwise be plain blue (`background` in the manifest; see `references/visual-spec.md`, "Background").
- **Material type**: real | ai | recreated | diagram. Every shot has exactly one. Quote shots, social shots and the end card are `recreated`; a highlighted screenshot and claim vs denial are `real`; the diagram and timeline are `diagram`; the map is `ai`.

**Text on screen.**
- **Headline**: the reel's own line at the top of a shot (manifest `headline`; one or two lines, about 3–8 words; see `references/visual-spec.md`, "Headlines"), white with single-word yellow highlights. It is what editors call a **super** (superimposed title); "headline" is this skill's name for it. Not the same as an **article headline**: the outlet's headline on its page, which appears in screenshots and in quote shots.
- **Caption**: the burned-in narration, one short phrase (2–5 words, at most two lines) at a time at the upper middle of the frame, revealed word by word as it is spoken (see `references/visual-spec.md`, "Captions"). It replaces the old black-box subtitle; it does not replace labels, tags or headlines.
- **Label**: a small line of information: the source label (outlet + date, account + date, or an image credit), "AI-GENERATED ILLUSTRATION", "AS OF [date, time]", or "SCHEMATIC — NOT TO SCALE".
- **Tag**: the red DISINFORMATION POST pill on false or unverified material. It is the only tag; there are no status tags (see "Tags" below).
- **Pointer**: the end card's link preview of the referenced article, drawn by the build: outlet, title, domain, date, and the article's photo when it has one. **Closing line**: the end card's story-specific last line. **Disclosure line**: one small line naming the AI voice, AI illustrations and sources.

**Layout and layers.**
- **Keep box**: the part of an image that makes it relevant (a logo, a face, a headline, a chart).
- How an image is placed: **full-bleed** (it fills the whole frame), **zoomed** (enlarged as far as its keep box allows, with blurred fill around it), or **shown whole** (the entire image visible, with blurred fill around it). **Blurred fill**: a blurred copy of the image, tinted with the reel's blue, filling space the image itself leaves.
- **Base layer**: the visual, which may creep. **Text layer**: the tag, source label and headline, which never move. Captions are burned on top of both.
- **Header stack**: the tag, source label and headline at the top of a shot (from y=140). **Caption band**: the two caption lines under it (top line at y=300). **Content band**: everything a shot shows below the caption band, down to the bottom safe area (y=1030). The **composited frame** is all of them together; it is never zoomed or panned.

**Files.** **facts.md** (the facts sheet: claims, statuses, sources, and the **chatter table**, one row per Facebook or Instagram post the chatter sweep read), the **manifest** (the JSON the build reads), and the **shot list** (each shot's time, visual, material type and labels, given at delivery).

## When to use

Use it for a reel explaining a contested or developing story (a claim, an incident, a money or power chain, a disinformation campaign), and for reviewing such a reel against a reference. Do not use it for a neutral news bulletin, a presenter-led explainer, or a slides-only explainer unless the user asks. If the user wants a presenter or character, say so; do not silently switch formats.

## Reporting structure

Under 60 seconds by default (about 130–140 words for 55s). If the user asks for ~90s, keep the structure and say which length you are using. A reel with the "What people are saying" section (step 6) may run up to 2 minutes (about 290 words; set `max_duration` to 120); without it, the under-60s default stays.

**Fit the length by cutting whole things, never by squeezing lines.** A viewer hears each line once, at speaking pace, with no way to go back. A line cut down until it loses who did what, a name's identifier, or the step that links it to the line before saves a second and costs the viewer the story: "Did it happen?" means nothing unless the line before made clear what "it" is. When the reel runs long:
1. Cut a whole fact, detail or beat the story can lose (see "Fewer facts, each landed"). A supporting detail or a second example goes before anything in the chain.
2. Then shorten wording only where the meaning survives intact: filler words, a repeated name, a figure said twice.
3. Never drop a gloss, an identifier, a section bridge, a hedge or attribution, or the denial and distinction beats.
4. If it still runs over, tell the user the length and what you would cut, and let them choose between the cut and a longer reel.

1. **Thesis-first hook (0–7s, about 15–22 words, one or two sentences).** A viewer who has never heard of the story must understand it from the hook alone. It says:
   - **who**: named, with a short identifier from facts.md when the name isn't household ("crypto exchange Binance");
   - **what happened**, with a plain verb ("was hacked", "is accused of", "denied");
   - **the scale or stakes**: the key figure or consequence;
   - **the open question** the reel answers, when it fits ("So where did the money go?").

   No background before it. In a neutral reel, the hook states what is known and what is not, never a conclusion the sources don't support. Take the extra words from later beats, never from the denial or distinction beats.

   **The hook moves and fills the frame, edge to edge.** It is the viewer's first second, and a picture sitting on blurred fill reads as a slideshow and loses them. Give each hook shot a clip, in this order: real footage of the story's own event, people or place (the fire itself, the minister speaking, the queue outside the bank) whenever a clean slice exists; otherwise an AI video generated with Muse that acts out the hook's line (see `references/visual-spec.md`, "AI material"). Generic B-roll, footage that only pictures something near the story (a building's exterior, a logo on a wall, a stock trading floor), loses to that AI video. A still image is the fallback, allowed only when no clip works (log why in the asset log) and only with a `move` (`push`, `pan` or `inset`); the build rejects a hook still without one. A full-bleed quote shot counts as a still: its photo needs a `push` or `pan` too, while its text stays put. Hook stills are always cover-cropped to fill 9:16 around their keep box, and the build rejects `"full_bleed": false` on the hook. So set the keep box on the one subject the hook needs (a wide photo keeps a 9:16 slice of it), or pick a taller photo or a clip; never a keep box covering a whole wide image. Keep the subject's face or key detail out of the caption band (about y 290–420), where the caption would cover it.

   Too short: "Binance puts the hack's impact at about $6.3 billion." (no plain "what happened", no stakes for the viewer)
   Descriptive: "Crypto exchange Binance was hacked, and it puts the impact at about $6.3 billion. So where did that money go?"
2. **One chain.** Step by step on screen: who, what moves, to whom, why it matters. One chain only; a second belongs in the long form.
3. **Motive or cause.** Name the motive or cause the chain implies, labelled as the argument or the sources' assessment, not as proven fact, unless a source proves it.
4. **Two or three supporting details.** Concrete examples or context that illustrate the pattern; they do not prove it. Say so if the reel would imply otherwise.
5. **What's confirmed vs what isn't.** Put each claim's counterpart on screen in the same beat: a denial next to its claim, a confirmed figure next to an estimate, the company's statement next to the outside account. Never merge a confirmed fact and an unconfirmed claim into one statement. The one exception is in step 6: a rumour nobody has checked may stand alone there. A debunked rumour keeps its counterpart: the narration says it is false in its beat, and its card names who debunked it.
6. **What people are saying (optional).** How people on Facebook and Instagram took the story, and the rumours going round about it, from the chatter sweep (Workflow step 2). Include it when the sweep found a clear reaction to the main topic, or rumours worth naming. Label its first beat `"section": "chatter"`, open it with a bridge like any section ("So how did people take it?"), and show the posts as social shots (see `references/visual-spec.md`, "Social shots").
7. **Timeline (optional, for developing stories).** Just before the end card, a timeline of the key events with times and sources, so the viewer leaves with the sequence straight. Every event must come from facts.md. Two shots of three events each, about 4–5s per shot, so each line can be read.
8. **Funnel ending.** One end card over the story background: a closing line that fits the story (for example "Check before you share" for disinformation, or "This story is still developing" for breaking news), up to four summary panels restating the figures and distinctions the reel landed, a link preview of the full article as the pointer, and one disclosure line (see `references/visual-spec.md`, "End card"). It reads as a recap, then a next step: the panels pay off what the viewer just watched, and the pointer tells them where to read the rest.

   **Loop-back: ask, then answer.** The final narration echoes the hook's open question or promise, worded to match the hook, and pays it off with a short answer at the sources' strength: "So where did the money go? Most of it, analysts say, is still moving." A shortened echo is fine. Repeating the question with no answer ends on a to-do list instead of the story ("Patch, then check back… So what got hacked?"). The echo and answer still lead back into the hook when the reel replays. The end card runs for that whole narration, even past the 6s shot limit, as long as its text stays readable. Adding it lengthens the reel: check the total against the limit afterwards (the build prints it), fit it as in "Fit the length" (the loop-back may use its short echo), and say at delivery if the total still exceeds the limit. The build rejects a reel whose last two sentences don't echo most of the hook's question or promise; set `"loop_back": false` only if the user asks for a different ending.

### Story shape: a story, not a list of facts

The sections above say what must be in the reel. This says how it plays. Viewers scroll away the moment nothing new is at stake, and a reel where every beat is one more fact (a rating, a date, a count, another count…) plays as a list even when each fact is right. Every rule here keeps every hedge, attribution and source label; if a storytelling change would drop one, don't make it.
- **One concrete example the viewer can picture, given the longest beat.** One named device, site, account or transfer, and what happened to it, in plain words. It is the shot the viewer remembers; give it the strongest visual.
- **Escalate, then turn.** Order the beats so the stakes rise toward that example. Context that lowers the stakes (a patch, a reassurance, "most weren't affected") comes after the strongest example, not before it. A claim's own denial or counterpart still stays in its beat (step 5).
- **Re-hook every 8–10s.** Open a new small question or turn ("But who actually got hit?", "So who was behind the posts?", "Then the company changed its story.") and don't deflate it in the very next line.
- **Bridge every section change.** The eight sections above are a reporter's checklist, not the order a viewer feels. Spoken back to back they play as separate segments (claim, denial, context, numbers), and every restart is a moment the viewer can leave. So the first line of every section after the hook is a bridge: it picks up what the viewer just learned and turns it into the reason to keep watching. In a few words, a bridge does one of these:
  - asks the question the section answers ("So did that meeting happen?", "So who's behind the posts?");
  - turns on what was just said ("But one part is true.", "Yet the fix didn't stop it.");
  - steps forward in time or consequence ("The next morning, …", "Within a week, the regulator stepped in.");
  - picks up a word or idea from the line before ("…full control of 25 firewalls. / Firewalls guard whole company networks.").

  All the bridges hang off one thread, the hook's open question: each section moves the viewer a step closer to its answer, and the loop-back pays it off. Read the hook's question and then only the section openers, in order (the dry run prints them as the "story spine"). They should tell the story by themselves, each following from the one before. A section that doesn't move toward the hook's question is probably detail for the long form.

  Keep bridges short (3–8 words). They add time; make room for them by cutting a whole fact the story can lose, never by squeezing the lines around them (see "Fit the length"). A bridge claims no more than the sources do: "So" and "That's why" assert a cause, so use them only where facts.md supports one; otherwise ask a question or step in time. A wipe can mark the turn on screen, but the narration carries it. Vary the bridges. A spine of "So… So… So…" is the stock-transition habit "Write like a person talking" warns against, and it reads as a formula even when each line works alone. Mix the four kinds, and don't open more than two sections with the same word (the loop-back echo doesn't count). Label the first beat of each section with `"section"` in the manifest (later beats inherit it). The dry run prints the spine and warns at a section that seems to open cold or at a repeated opener. Its test is loose (a question, a turn or signpost word, a time step, or a picked-up word): a warning is a prompt to reread that line, not a verdict, and no warning doesn't prove the reel flows. Never add a "So" or "But" just to quiet it. The spine read is the real check, and the verifier makes it.

  Two spines from different kinds of story; they show the shape, not wording to reuse:
  > Money: "So where did the money go?" / "It left in one night." / "So why move it that fast?" / "But only part of that is proven." / "So where did the money go? Most of it, analysts say, is still moving."
  > Disinformation: "So what really happened?" / "It started with one claim." / "So did that meeting happen?" / "But the posts kept spreading." / "And it all moved fast." / "So, what really happened? A real gas cut, and a chain every side denies."
- **Bridge every contrast: say why both are true.** Real stories often hold two true facts that point opposite ways: a flaw that is widely exploited but failed in tests, a company fined that saw its shares rise, a claim shared by thousands of accounts that traces back to a handful, an official denial next to documents that seem to confirm it. Put two such beats side by side with no explanation and the viewer hears a contradiction. They can't tell which fact to believe, so they trust neither, and the reel loses them right at its most interesting point. A tension handled well is a turn, which is what "Re-hook" asks for. So the line where the story turns gives the reason both are true, before or together with the second fact, in plain words, and signals the turn ("But", "Unlike", "Yet"). That shot's headline names the difference, so the two headlines don't contradict each other with the sound off. Where a visual can carry the contrast (a split, a before/after, a wipe into the turn), use it. The reason must come from facts.md at the source's strength. If no source says why, say so plainly ("the company hasn't explained") rather than supply a mechanism. A plausible explanation that nobody published is invention, however good it sounds. (Worked example: `references/php2shell-case-study.md`.)
- **Plain words for terms of art.** Gloss each technical term on first use, or replace it with what it means at the source's strength: "rated 9.2" becomes "rated 9.2 out of 10 for severity"; "index provider MSCI" becomes "MSCI, the company whose indexes steer where big funds invest"; "rooted" becomes "gained full control of the device". A viewer who needs a glossary has already left.
- **Fewer facts, each landed.** About five or six distinct figures or claims in 55s. Each figure that stays gets its own visual moment (a stat landing on its word, a document crop on the line); a figure that no shot shows is a candidate to cut. Related figures said together (posts and the views they drew, accounts hit and the money taken from them) can land one after another in one stat shot rather than as two short cuts.
- **Say who it affects.** One clause of plain stakes for the viewer ("the boxes guarding company networks", "the market that holds local pension savings"), never a perpetrator the sources haven't named.

  Two before/after pairs from different kinds of story. Each keeps the same facts and attributions; only the order, the turns and the glosses change. They show the technique, not wording to reuse.

  A security flaw. Before, each beat one more fact:
  > PHP2Shell rated 9.2. / Fixes landed on 21 October for PHP 8.2 to 8.5. / Still, the clearest break-in came at firewalls. / Dream says 25 Palo Alto firewalls were rooted, then chained to full control.

  After, escalating to the concrete example, with the reassurance after it:
  > It's rated 9.2 out of 10 for severity. / But who actually got hit? The clearest break-in wasn't a website. It was firewalls, the boxes guarding company networks. / Security firm Dream says attackers gained full control of 25 Palo Alto firewalls. / PHP had shipped fixes on 21 October.

  A disinformation story. Before, claim and counter-claims in a row:
  > Lutfi alleged Singapore pressured MSCI. / GIC and Temasek denied it. / CNA Verify found about 400 posts. / They had nearly 12 million views.

  After, with the stakes stated, the unknown names glossed and the scale set up as a question:
  > Indonesia's market fell, and Singapore got the blame online. / Muhammad Lutfi claimed, without evidence, that Singapore's state investors GIC and Temasek leaned on MSCI, the company whose indexes steer where big funds invest. Both deny it. / So who was spreading it? CNA Verify found close to 400 posts and nearly 12 million views, but couldn't tie them to a single operator.

## Tone and sourcing

Borrow the thesis-first hook, the one chain, short anecdotes and the funnel. Do not borrow blindly:
- **Loaded framing** ("scheme", "tearing apart", "cozy up to") only if the user explicitly wants that tone; otherwise neutral wording for the same facts.
- **Primary sources.** Trace every claim back to the original report, statement or post. An aggregator page, or a page with no byline, date or links, is a lead, not a receipt; never show it as evidence.
- **Figures** must be independently verified, with the source shown on screen. If unverifiable, cut the figure or label it as reported and name the outlet. Say what a figure measures (for example, "held by flagged addresses" is not "stolen").
- **Conflicting figures.** When sources disagree, show the range or the primary source's figure, and make the disagreement visible. Never pick the most dramatic number.
- **Attribution.** Never name a perpetrator, operator or motive the sources have not established. "Similar to past attacks" or "a coordinated pattern" stays labelled as a comparison or pattern, not an identification.
- **What people say online** (Reporting structure, step 6). Say what was posted, never how much: no counts, percentages or likes, and no "most", "mostly" or "majority" (the dry run warns at figures and those words in that section). Use "online", "many", "some" and "others" as `references/social-chatter.md` says. Attribute every claim ("one post claimed…", "some blamed the regulator"), and never state an unchecked rumour as fact. A figure in a post's own words ("paid $2 billion") or a date is quoted as posted.
- **Developing stories.** Put an "AS OF [date, time]" label on figures that are still changing, and do not narrate the story as settled.
- **Design for checkability, not outrage.** A viewer who disagrees should still see what evidence was shown and where it came from.
- **Write like a person talking, not like a model.** Correct facts still read as AI when every line has the same length and template ("[Source] [verb] [figure]."), the same subject repeats, and stock transitions link them. The verifier's C13 holds the exact pass/fail thresholds.
  - **Vary length and shape.** Mix 2–4 word lines with longer ones; use at least one question or fronted clause ("By 2 a.m., …").
  - **Name each organisation about three times at most**; then use "the exchange", "it", or lead with the fact ("$3 billion is frozen, Binance says").
  - **Every beat change flows.** The first line of a beat follows from the last line of the one before: it answers, contrasts, takes the next step, or picks up a word or idea. A section change needs a full spoken bridge (see "Bridge every section change"). Each beat still opens with a whole sentence (caption rule); to carry one sentence across a cut, use `shots` inside one beat.
  - **Spoken, not written.** Contractions; no semicolons, parentheses or colons; times as said aloud ("just after 8 p.m. UTC"). No stock AI phrasing (listed in C13).
  - **No recap, no generic close.** Don't re-narrate figures already said; the closing line is specific to this story.
  - Style never overrides accuracy: every hedge and attribution from step 3 stays.

  Before (reads as AI, each beat restarts):
  > Binance puts the hack's impact at about $6.3 billion. / Reports call it the biggest crypto theft on record. / Funds left Binance's hot wallets for attacker addresses. / Analysts trace them across 9 or 10 blockchains.

  After (same facts and hedges, beats linked):
  > About $6.3 billion. That's the impact Binance puts on this hack. / Reports call it the biggest crypto theft on record. / So where did it go? Out of Binance's hot wallets, to attacker addresses. / From there, analysts trace it across 9 or 10 blockchains.

## Visual spec

How a reel looks and moves (canvas, story background, layout and headlines, motion, captions, labels, statement and social shots, diagram, map, real clips, AI material, audio, end card) is in `references/visual-spec.md`. Read it at Workflow step 4, before the shot list, and keep to it at step 5 while writing the manifest; the verifier checks the reel against it. The rules below hold at every step.

**Canvas.** 720×1280 at 30 fps, h264 + AAC 48 kHz stereo, voiceover-only, on one saturated blue (11, 74, 168) for the whole reel, with the story background moving over it wherever it would show flat.

**Tags.** The only tag on screen is DISINFORMATION POST, on false or unverified material (see below). No status tags: no CONFIRMED, STATED BY, ESTIMATE, UNCONFIRMED, DISPUTED, ALLEGED or DENIED pills. A claim's status is carried by the narration and headline wording at the source's strength ("alleged", "about", "says", "denied") and by the source label; facts.md still records each claim's status so that wording can be checked.

**False or unverified material (highest priority).** Any image that *is* the false or unverified claim (a fake post, a doctored graphic, an unverified screenshot) carries its tag every time it appears: DISINFORMATION POST, flagged by [verifying outlet] (a social shot's tag has no note). It never opens the reel, never appears on the end card, and never sits under a true line; use a real receipt for true lines. The one exception is claim vs denial (see `references/visual-spec.md`, "Statement shots"): there the claim may sit under the true denial line, still tagged, because it dims and takes the ✗ as the denial lands. It still never opens the reel or appears on the end card. An article's lead image (og:image) is often the false material itself, such as the fake posters a fact-check debunks. Look at it before using it; if it is, open the reel with a cropped screenshot of the article's outlet name and article headline instead (or a labelled AI illustration), and show the false material later under its tag.

**Asset gathering.** Every shot gets its visual this way, except the diagram, the map, the timeline, the end card and social shots (whose files come from the chatter sweep). Those are not a way around it: use the diagram only for the one chain of links, the map once, and the timeline once, just before the end card. The full method is in `references/asset-gathering.md`: read it at Workflow step 4, before gathering anything. In short:
1. **Search every place, for every shot:** the cited articles, other coverage and free images, the primary source, and footage (footage first for the hook). A find counts only when it is related to what the shot is about.
2. **Choose** between the best related find and what Muse AI could show. Keep the real find when the line rests on it as evidence: the false material, a statement or denial, or a claim facts.md marks as alleged or disputed; never swap that evidence for AI because it looks dull. A claim facts.md marks as confirmed and undisputed (an event every source agrees happened) is different: when its real find is a still, an AI video of a generic scene may carry the line instead. Use AI (a video by default) for a concept, a process or a scale, or when nothing related, or only dull finds, turned up. A sourced figure is a stat shot, and related figures can share one. A statement or denial gets its shot in the order under "Statement shots" (`references/visual-spec.md`).
3. **Check the reel as a whole:** something on screen changes every 2–6s, shot types take turns, and the dry run's pace report is read before capturing more.
4. **Log it** in the asset log in facts.md; the verifier checks it (D4, C7).

The file also covers repairing an image with too much text (D5), downloading and crediting images, and the screenshot capture rules (the claim visible, times matching the labels, little text, no two text screenshots back to back).

## Build pitfalls (each one has broken a past build)

`scripts/build_reel.py` guards against each of these, and stops with an error rather than build around one. Keep the guards if you change the script, and follow the same rules for any ffmpeg command you run by hand.

- **Never overlay a single-frame PNG with `-shortest`**: it cut a 48s timeline to one frame. Loop the overlay and set an exact frame count. *Guard:* every ffmpeg call goes through one helper that refuses `-shortest`.
- **Never join with `-c copy` across mixed frame rates.** *Guard:* every shot is rendered at 30 fps (a 24 fps AI clip is converted), and the join re-encodes at 30 fps.
- **Use exact per-shot frame counts**, so the video is never shorter than the audio. *Guard:* each shot file is checked for exactly its planned frame count at 30/1 after rendering and again before the join, and so is the joined video.
- **When rebuilding a single shot, it still needs its captions.** *Guard:* captions are never burned into a shot; the mux burns them over the whole joined video every time, so `--stage shots --beat <id>` then `--stage mux` gives the rebuilt shot its captions.
- **Captions spaced evenly drift off the voice, and re-centred captions jump.** *Guard:* the narrate stage times every word with Whisper and stops when the words heard don't match the script (a slightly misspelled name or a missed opening word only warns); each caption word is its own event at a fixed position, and the sync check's S6 fails if any word's position changes.
- **libass and Pillow size fonts differently.** libass sizes a font by its full line height (about 1.16 em for DejaVu Sans), so a plain "38" in an ASS file renders smaller than the layout measured with Pillow, and the gaps between words come out wrong. *Guard:* the caption writer converts the 38px em size to the matching ASS size.
- **Verify the final duration against the shot list, not the builder's own total.** *Guard:* the build writes `shot_list.json` (each shot's frames, start, end, visual, material and label) and checks the reel's video frame count and audio length against it.
- **Scope edits: a label-only or fit-only fix changes only the affected shots; copy the audio unchanged and confirm its checksum.** *Guard:* the audio stage encodes the AAC once (`audio.m4a`); the mux copies it, checks the reel's audio stream has the same checksum, and prints whether it changed since the last mux. Run `--stage shots --beat <id>`, then `--stage mux`: "unchanged since the last mux" confirms the audio was untouched.
- **A visual that continues across a cut must not restart.** Each shot is its own file on its own clock, so the same clip jumped back to its first frame, a still zoomed out and re-pushed, a repeated statement re-swept from no lit words, a timeline split over shots re-revealed its events, and a diagram dropped and redrew its ✗, all at the cut. *Guard:* `Build.plan` compares each shot with the one before it (same or next beat): same `clip` or `diagram.motion_clip` (the follower starts at the previous start plus its length, unless it sets its own `clip_start`), same still with the same layout (creep and `move` run once over the whole run), same statement (it starts lit), a timeline or diagram whose list starts with the earlier items, same summary. The shot carries `_`-prefixed continuity fields, so the shot cache re-renders a follower when its predecessor changes. If the same image sits differently because a taller header moved the content band, it cannot carry on: the follower starts its own creep from 100% without the `move`, and the build warns. Keep the header's line count the same across such shots. A `"creep": "none"` shot inside a run holds the frame it was on instead of snapping back to 100%. A different visual is still a hard cut.

## Workflow

Copy this checklist into your working notes and tick items as you go:

```
Reel progress:
- [ ] 1. Confirm topic, length, tone; ask: in the loop?
- [ ] 1a. In the loop: from here on, work through the checklist in "User in the loop" instead
- [ ] 2. Facts sheet (claims, denials, sources, real-vs-false distinction) and chatter sweep (chatter table)
- [ ] 3. Script
- [ ] 4. Shot list + assets (real receipts, AI illustrations)
- [ ] 5. Manifest + dry run
- [ ] 6. Build: hook first, then the whole reel (sync check PASS)
- [ ] 7. Verification gate (independent verifier) -> PASS
- [ ] 8. Deliver with notes
```

1. **Confirm before building.** Topic, length (default under 60s; say that a "What people are saying" section, if the chatter sweep finds one, may take it up to 2 minutes: see "Reporting structure"), and loaded argument-led tone or neutral tone. Do not reinterpret an ambiguous topic. For every new reel (from links or a topic, not a review or a fix to an existing reel), also ask whether the user wants to be in the loop: see the plan first and approve the reel shot by shot. If yes, switch to "User in the loop" below and work through its checklist instead of this one; if no, carry on through the steps without further stops.
2. **Facts sheet.** Write `facts.md`: each claim with its status, its denial, the source and date for every figure and quote, and the careful distinction. For a developing story, add a timeline table (time with time zone, event, source) for the timeline section. Add a **tensions** table: every pair of facts that seem to pull against each other (a large number next to a small one, a confirmation next to a denial, "dangerous" next to "failed"), with the reason both hold and its source, or "no source gives a reason". The script bridges each pair that sits in adjacent or nearby beats (see "Bridge every contrast"). Cut anything that cannot be sourced. The verifier checks the reel against this file. Then run the chatter sweep and fill facts.md's chatter table: read `references/social-chatter.md` first.
3. **Script.** About 130–140 words for 55s. Keep every line at the source's strength: "impact" stays "impact" (not "lost"), "likely" stays "likely" (not "did it" or "blame"), "may be" stays "may be", estimates keep "about". Credit wording to whoever said it: news outlets are not "analysts". Re-check the whole transcript against facts.md every time a line changes, including trims to fit the length. Keep each claim's status (from facts.md) in its wording, not in a tag, and put each claim's counterpart (denial, confirmed figure, statement) in the same beat. Then read the script aloud against "Write like a person talking" (Tone and sourcing) and "Story shape", and check it with C13 and C16 in `references/verification-checklist.md`: rewrite failing lines and beat changes, recheck accuracy (C12), and repeat until all pass.
4. **Shot list and assets.** Read `references/visual-spec.md` first. Follow "Asset gathering" for every shot and fill the asset log in facts.md.
   How the work is split depends on the platform: helper agents for searching and downloading, a live browser that returns the screenshot file itself (not a description), and asking the user for screenshots when no agent has one. See "Platform: who gathers what" in `references/asset-gathering.md`.

   Set a `keep` box for every image. Fill the end card's pointer with `python3 scripts/fetch_preview.py <article url>`, check its title against the page's headline word for word, look at the photo it downloaded (never the false material or a logo; delete `photo` if it is), check that `outlet_color` is the outlet's own colour as on its site (delete it if not), and paste the block into the manifest (see `references/visual-spec.md`, "End card"). Look at every asset once before writing the manifest.
5. **Manifest and dry run.** Write the JSON manifest (see `examples/sample-manifest.json`) with `material` on every beat (entry in `scenes`), and set `background` to the preset that fits the story (see `references/visual-spec.md`, "Background"). Run `python3 scripts/build_reel.py manifest.json --dry-run` to check timings and word count. It also prints the pace report (each shot's kind and how much of the frame a still covers, plus the time share of video, built and still shots). Fix every pace warning before building: swap a still for a clip or a stat, tighten a keep box, add a wipe at a section turn. Give the reason at delivery for any warning you keep. Then read only the headlines, in order, as a viewer with the sound off: each one should say who did what (see `references/visual-spec.md`, "Headlines"). Then read the story spine it prints (the hook's question and each section's opening line): it should tell the story by itself (see "Bridge every section change").
6. **Build, hook first.** The hook decides whether anyone watches the rest, and it is the cheapest part to redo, so build it alone before the whole reel:
   - `python3 scripts/build_reel.py manifest.json --stage hook --workdir <dir>` builds the hook's beats (the leading beats whose `id` starts with `hook`, or the first beat) to `<dir>/hook/hook.mp4`, then reports its length (7s limit), word count and caption sync. Look at it and fix the hook until it passes.
   - Then `python3 scripts/build_reel.py manifest.json --out reel.mp4 --workdir <dir>` builds everything. It reuses the hook's narration and shots, because each beat's narration and each shot is cached and redone only when its manifest entry, timing or asset file changes.
   - To change one part later, run just that stage (`--stage narrate | shots | subs | audio | mux | sync`, or `--stage preview --through <beat id>` for the reel up to one beat; `--beat <id>` limits `shots` to one beat). The stages are listed at the top of `scripts/build_reel.py`.
   - The build needs `faster-whisper` (`pip install faster-whisper`; or `openai-whisper`) for caption timing. `REEL_WHISPER_MODEL` picks the model (default `small.en`).
   - The build ends with `scripts/check_sync.py`, which measures the finished reel: it finds speech in the reel's own audio (filtering out the music bed) and compares it with the burned-in captions (S1–S4), re-runs Whisper on the reel to check each word's reveal time (S5, 0.3s tolerance; the first word after each pause is timed from the audio onset), and checks that every caption word keeps one position (S6). A FAIL names the word and how early or late it is: nudge that word only (`caption_nudge`), then `--stage subs` and `--stage mux`. Words it lists as not matched are possible dropped or slurred words to check by ear.

   The script handles:
   - TTS narration, word-by-word captions timed by Whisper and anchored in place, the music bed and loudness;
   - real images placed by their keep box (full-bleed, zoomed or shown whole) below the caption band, full-bleed hook stills, and full-bleed AI images;
   - slow creep on every shot's base layer, with the disinformation tag, headlines and labels locked, and faint grain on graphics;
   - the statement shots (`highlight` on a screenshot, `quote`, `versus`, `diagram.deny`), each lit word by word on the voice;
   - social shots (`social`; see `references/visual-spec.md`, "Social shots"), each post's words lit on the voice;
   - stat shots (`stat`: a figure counting up or popping in on its word, or two or three related `figures` stacked in one shot, each on its own word; over the story background or an AI motion clip), with a generated low hit as each figure lands (`"sfx": false` turns that off);
   - the story background (`background`: a preset or custom shapes) behind every shot that would be plain blue, moving on reel time so it carries on across cuts, with a dry-run warning when it is missing;
   - graphic wipes (`"wipe": "left"` or `"up"` on a section's first shot);
   - the pace report (`scripts/reel_pace.py`) at the dry run and after the build, and each shot's kind and coverage in `shot_list.json`;
   - the diagram with node reveal and the ✗ snapping on at the denial (`cross_after`);
   - the timeline (`timeline`: events with time, text and source, revealed one at a time);
   - real clips with `clip_mask` delogo boxes, plus AI clips; someone's post and side-by-side composites are made first with `scripts/make_composite.py` and passed in as clips, and the dry run warns when a real clip outside the hook fills the frame instead;
   - the end card with pointer and disclosure line, and its summary panels brought in within the first 40% of the shot, the build stopping if the finished card would show for less than its hold, and `scripts/check_card_hold.py` measuring that hold on the rendered reel;
   - multi-shot beats (`shots`): one narration line cut into several shots, so lines stay whole sentences while shots stay mostly 2–5s;
   - narration silence trimmed and pauses capped, so no gap exceeds 0.3s;
   - diagram nodes timed to the words that name them (the same measured word times as the captions);
   - exact 30 fps frame counts.

   It rejects a manifest that breaks a hard rule: a missing `material`, a beat with no visual, an image it can't read or that is almost blank, a real shot without a source, a status tag (`label`), disinformation material opening the reel or on the end card, a post or composite in the hook, a social shot outside the chatter section or with a field it can't use, or a mask box at the frame edge. It also fails if the total exceeds the length limit; then cut as in "Fit the length" (whole facts or beats, never squeezed lines). It does not generate AI media (the map included) or the slide-ins and particle overlays from the Motion table (`references/visual-spec.md`) (make those with Muse or as clips, and pass them in), and it does not find a clip's caption or logo bands (measure them from a frame, then set `clip_mask`). Its closing self-check (duration, specs, loudness, contact sheets, caption sync) is a start, not the verification gate.
7. **Verification gate.** See the next section. Mandatory for every build, including small fixes.
8. **Deliver.** Give the file; if the loop-back took the total past the length limit, say so; ask the user for a listen-through, since no agent can hear whether TTS dropped or slurred a word; the verifier's report with measured duration, resolution, audio specs and loudness; a per-shot table (time, visual, material type, source/label); contact-sheet paths; and anything omitted or not fixed, and why.

## User in the loop

When the user chose to be in the loop (Workflow, step 1), they approve the plan before any asset is made, and then every shot. Each approval is a stop: show the work, wait for their reply, and never continue on silence or on an assumed yes. A change they ask for goes only into what they asked about; everything they already approved stays as it was.

**The loop changes when the user sees the work, not how the reel is made.** Every rule in this skill still applies, and `scripts/build_reel.py` is still the only thing that lays out a shot. So every view of a shot in its layout (headline, source label, captions, the image placed by its keep box) is a frame the build rendered. Never show a stand-in for one: a frame put together with PIL, ffmpeg text or HTML, or an AI image or video with the words drawn in. The build won't produce that layout, so the user would be approving a different reel.

Work through this checklist instead of the Workflow one:

```
Reel progress (in the loop):
- [ ] 1. Confirm topic, length, tone (Workflow step 1)
- [ ] 2. Facts sheet and script, with all their checks (Workflow steps 2-3)
- [ ] 3. Plan, with its shot table -> approved
- [ ] 4. Manifest with planned shots; --stage narrate; --dry-run warnings fixed
- [ ] 5. Hook: each asset approved; --stage hook passes; render approved
- [ ] 6. Each later beat, in order: each asset approved; --stage preview; render approved
- [ ] 7. Whole-reel build (sync check PASS), verification gate PASS, delivery (Workflow steps 6-8)
```

**3. The plan.** Before writing it, read `references/visual-spec.md` (above all "Layout" and "Play as a video, not a slideshow") and `references/php2shell-case-study.md`: the plan fixes every shot's layout, and a finished shot is costly to change. Then show the plan in one message:
- the angle: the hook's question or claim, length and tone;
- the key facts, each with its status and source (a short list from facts.md, not the whole file);
- the narration script, beat by beat;
- a shot table, one row per shot (super changes included):
  - **Time**: rough, from about 150 words a minute.
  - **Headline**: written to "Headlines" (`references/visual-spec.md`), so the user approves what each shot says with the sound off.
  - **Kind**: what the pace report counts: video (a real or AI clip), built (quote shot, claim vs denial, stat, social shot, diagram, timeline), still, or end (the end card).
  - **Placement**: how it sits in the frame, as the Layout rules allow: full-bleed (every hook shot), zoomed to a keep box (say on what), shown whole, inset, or one of the build's graphics (quote shot, claim vs denial, stat, social shot and its form, diagram, timeline, end card).
  - **Visual**, **real or AI**, and **source**.

  Three rows, each from a different kind of story:

  | Beat | Time | Headline | Kind | Placement | Visual | Real or AI | Source |
  |---|---|---|---|---|---|---|---|
  | hook | 0–4s | BINANCE PUTS HACK'S IMPACT AT $6.3B | video | full-bleed | AI video: a vault door swinging open onto an empty server room | AI | — |
  | chain | 12–15s | POSTS CLAIM A SECRET AMBASSADOR MEETING | still | zoomed to the post's text and date | screenshot of the X post, under the DISINFORMATION POST tag | real | the account, 19 Oct; flagged by CNA Verify |
  | details | 30–33s | ABOUT 400 POSTS, NEARLY 12 MILLION VIEWS | built | stat over the story background | stat: "~400" posts, then "~12M" views below it, each on its word | recreated | CNA Verify, 28 Oct |

Gather or generate nothing before the plan is approved: screenshots and AI generations take time, and a changed line can make them useless. Revise and show the changed parts again until the user approves. A changed line goes back through the script checks (Workflow step 3) first.

**4. Manifest, narration and dry run.** Write the whole manifest from the approved plan, as in Workflow step 5 (shape in `examples/sample-manifest.json`): every beat with its narration, `material`, headline and `section`, and `background` set. Graphics the build draws from text (a stat, the diagram's nodes, the timeline) go in now. A shot whose asset isn't made yet carries its plan row instead of a visual, for example `"planned": {"kind": "video", "placement": "full-bleed", "visual": "AI video: a vault door swinging open"}` or `"planned": {"kind": "still", "placement": "zoomed to the post's text and date", "visual": "screenshot of the X post"}`. Then:
- `python3 scripts/build_reel.py manifest.json --stage narrate --workdir <dir>` speaks the approved script and prints each beat's and each shot's measured time. Each asset must cover its shot's time (an AI video runs at least that long).
- `python3 scripts/build_reel.py manifest.json --dry-run` checks the length, headlines and loop-back, prints the story spine, and runs the pace report on the planned kinds. Fix its warnings now, while every shot is still a plan row, and show the user any change to the approved plan.

The dry run, `--stage narrate` and `--stage diagram-brief` accept planned shots. Every stage that renders a beat refuses one, so no shot is shown before its real asset is in.

**5–6. Shot by shot, in order, hook first.** For each shot:
- **Asset.** Gather or generate it as in Workflow step 4: read `references/asset-gathering.md` before the first one, and `references/ai-video.md` before the first Muse generation. Show the user the asset itself (the image or clip file; for AI, the still and then the clip) and say in words what its keep box holds, its headline and its source label. Wait for an OK or changes. Then put it in the manifest in place of `planned`, set as its approved placement says (`keep`, `full_bleed`, `move`, or a quote shot's `image`).
- **Render.** When every shot of a beat has an approved asset, render it with the build:
  - the hook's beats: `python3 scripts/build_reel.py manifest.json --stage hook --workdir <dir>` builds `<dir>/hook/hook.mp4` and reports its length (7s limit), word count and caption sync. Fix the hook until the report passes (Workflow step 6).
  - each later beat: `python3 scripts/build_reel.py manifest.json --stage preview --through <beat id> --workdir <dir>` builds the reel from the start through that beat, with voice and captions, to `<dir>/preview/preview.mp4`, and prints the new beat's shot times. Later beats may still be planned.

  A beat is rendered as one piece because its narration sets its shots' timing. Fix the build's warnings for these shots, then show the user the new beat's shots: the rendered clip, or frames taken from it if the platform can't show video. Wait for an OK or changes, then go to the next shot.

If a change touches the plan (a fact, a line, or a shot added or dropped), show the changed part of the plan for approval before carrying on, and update the manifest's planned shots to match. A changed line changes its beat's timing: run `--stage narrate` again, then render that beat again and show it.

**7. Finish.** After the last beat, run the whole-reel build (Workflow step 6, second command; it reuses the approved narration and shots), then the verification gate and delivery (Workflow steps 7–8). The user's approvals don't replace the gate: it checks things a viewer can miss, such as caption sync, source wording and the loop-back. If the build's pace report or the gate needs an approved shot changed, show the user the change and why before making it.

## Verification gate (independent verifier agent)

The builder never certifies its own reel. After every build, hand verification to a **fresh verifier agent** (a separate subagent or new agent instance) that did not take part in the build.

**Give the verifier only:**
- the rendered reel path (and the reference reel path, if any);
- the manifest or shot list and `facts.md`;
- the assets folder (every image and clip the manifest uses);
- the build workdir (for the narration files B4 measures and the `subs.ass` caption file B9 measures);
- `references/verification-checklist.md` and `references/visual-spec.md`, the rules its items check;
- a writable folder for its frames and report;
- from round 2 on: the item IDs and shot IDs in this round's scope (checklist section F), and nothing about what was fixed.

Do not give it your own assessment, the known issues, or what you expect it to find; a primed verifier tends to confirm what it is told.

**Run it in parallel.** Split the checklist into the four non-overlapping lanes in checklist section G and start one fresh verifier per lane at the same time. Everything below applies to each lane verifier; the gate rules apply to the merged report.

**The verifier must:**
1. Work from the files it was given; it does not download assets or capture screenshots, and needs no live browser. It may use web search and page-text fetches to check for related images (D4). Run every measurement in the checklist itself on the rendered file (not the planned timeline), extract the contact sheets and per-shot strips, and look at them.
2. Mark each checklist item in its scope (every item in round 1) PASS or FAIL, with evidence: a measured value, a timestamp, or a frame path. "Looks fine" is not evidence.
3. Not edit, re-render or fix anything; it only reports.
4. Return the report in this format:

```
VERDICT: PASS | FAIL
| # | Item | Result | Evidence (value / timestamp / frame) |
|---|------|--------|--------------------------------------|
FAILS TO FIX (ranked): ...
ACCEPTED TRADE-OFFS (if any): ...
```

**Gate rules.**
- Any FAIL blocks delivery. The builder fixes the failures, rebuilds, and starts a **new** fresh verifier. Fix a D5 (too much text) FAIL with the text repair steps in "Asset gathering", not by swapping in a quote shot. Do not reuse the previous one, and do not tell the new one what was fixed.
- Round 1 runs the whole checklist. Rounds 2 and 3 run only the items the fixes could have changed. Work out the scope with checklist section F: diff the manifest and facts.md against the copies saved for the last round, then look up each kind of change in its impact table. Every round still re-measures the whole rendered file and re-runs every item that has failed before. Any change to the build scripts or the global style, or a change touching more than half the beats, needs the full checklist. The verdict comes from the combined report: the new results plus every other item carried from its latest round.
- After 3 failed rounds, stop. Deliver the latest build to the user clearly marked "not passed", with the verifier's open FAIL items. Never present it as passed.
- No "PASS with note" for a rule breach. A note may record something the spec explicitly allows (a trade-off it names); anything that breaks a rule is a FAIL, and the verifier applies rules as written instead of reinterpreting them (for example, counting one photo across four shots as "one visual run").
- The builder may not overrule a FAIL. If the builder believes a FAIL is wrong (for example, an intentional still hold flagged as a freeze), say so to the user with the evidence, and let the user decide.
- If the platform cannot run a separate agent, run the verification as a distinct pass in a clean context: reload only the inputs listed above, and do not rely on build notes. State in the delivery notes that the gate was self-run, not independent.

## Reviewing an existing reel

When asked to review or critique a reel (not build one):
1. Read this skill's visual spec (`references/visual-spec.md`) **before** suggesting changes, so suggestions do not reverse rules the user already set.
2. Run the verification checklist measurements on the reel and on the reference, if given (see `references/reel-format.md` for the reference reel's measured benchmarks).
3. Inspect the contact sheets and per-shot strips, judging motion by what it does for the viewer, not only by freeze metrics.
4. Report what improved, what regressed and what is still open, ranked by severity (editorial and labelling first, then visual, then polish). Where useful, end with a self-contained fix prompt for the next build.

## References

- `references/visual-spec.md`: how a reel looks and moves: canvas, story background, layout and headlines, motion, captions, labels, statement and social shots, diagram, map, real clips, AI material, audio and the end card. Read it at Workflow step 4.
- `references/verification-checklist.md`: the pass/fail items and commands used by the verifier.
- `references/social-chatter.md`: the chatter sweep, saving each post, the chatter table, picking and wording, excerpts and translations, and which social shot form fits which job. Read it at Workflow step 2.
- `references/asset-gathering.md`: how every shot gets its visual: searching, choosing, the asset log, downloading, screenshots, and which agent gathers what. Read it at Workflow step 4.
- `references/background.md`: the story background's presets, how to pick one, custom shapes, and what it never shows.
- `references/graphics-and-clips.md`: diagram details (a source's chain figure, the AI motion clip, gating an AI-animated diagram, naming the denial on the ✗), someone's post shown as the post, and side-by-side composites of real clips.
- `references/ai-video.md`: prompting Muse for AI video and bringing the clip into the build. Read it before the first generation.
- `references/end-card.md`: the end card's summary panels and charts, and the pointer's full and compact link-preview cards: what goes on, what fits, timing.
- `references/reel-format.md`: the reference reel: its sections, visual grammar, how it moves, and measured benchmarks.
- `references/msci-case-study.md`: the MSCI reel as a worked example: facts sheet, shot list, reusable build settings, and the defect behind each rule.
- `references/php2shell-case-study.md`: a reel that passed every check yet played as a slideshow: what went wrong shot by shot, and what each fix looks like. Read it before planning shots.
