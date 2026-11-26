# What people are saying: the chatter sweep and social shots

How the reel finds what people say about a story on Facebook and Instagram, records it, and shows it (SKILL.md, "Reporting structure" step 6; `references/visual-spec.md`, "Social shots"). Read it at Workflow step 2, before the sweep. The verifier checks the cards and the wording against this file and the chatter table (C18).

## The sweep

Run it for every reel, alongside the facts sheet. It looks for two things: the rumours and fake news going round about the story, and how ordinary people feel about the main topic. The rumours it finds go in facts.md even when the reel doesn't show them.

**Where it looks**, in the story's languages:
- fact-checkers covering the story's country and language, and searches pairing the story with "hoax", "fake" or "conspiracy", which lead to the posts carrying each rumour;
- the outlets' own Facebook and Instagram posts about the story, and the top comments under them;
- public posts and pages talking about it.

**How far it reads:** about the first 20 comments under each of the three most-engaged outlet posts, plus the ten most-engaged public posts. Every relevant post it reads gets a row in the chatter table, not only the ones the reel will show, so the table records the mix.

**Access.** Facebook and Instagram are read with Muse's internal tooling, which returns each post as data (its words, name, date, link, engagement and media) and can't take screenshots. A post the tooling can't reach isn't used. If the sweep finds no chatter, the reel goes without the section, and the delivery notes say so.

## Saving each post

Posts get edited and taken down, so save everything when the post is found, into `assets/chatter/<row id>/` (`assets/` being the reel's assets folder, which the verifier gets):
- `record.json`: the record the tooling returned, unedited;
- the profile picture, and every image in the post (as JPEG or PNG; `references/asset-gathering.md`, "Downloading and checking images");
- the video, if the post has one.

A video post's photo, on the forms that show one (the one-post card and the outlet's post), is its cover: the tooling's cover image, or else a frame from the saved video that shows what it is about (`ffmpeg -ss <seconds> -i video.mp4 -frames:v 1 cover.png`). A post whose pictures can't be saved isn't used. The record is never shown: the card is built from these files, and the verifier checks it against them.

## The chatter table

In facts.md, one row per post read:

| Row | Platform | Name as shown | Profile picture | Date | Link | Exact words | Kind | Engagement as shown | Narrative | Record folder |
|---|---|---|---|---|---|---|---|---|---|---|

- **Exact words:** the whole post as posted, plus a translation when it isn't in English.
- **Date:** the calendar date, written as the manifest takes it ("22 Oct 2026"). Turn a relative date ("3d", "yesterday") into one on the day the post is read.
- **Kind:** `opinion` (a feeling or a view: "lost half my savings", "the clinic was kind to us"), `false` (repeats a claim facts.md marks false; add who debunked it and when) or `unchecked` (repeats a claim nobody has checked). A post that repeats a false or unchecked claim is that kind even when it is mostly feeling, so its shot carries the tag.
- **Engagement:** as the platform shows it, with the date it was read (counts keep changing), for picking. It is never said; the only count a card shows is a camp post's like count (`likes`), copied from this column.
- **Narrative:** what the post says, in a few words, worded the same across the rows that say it ("foreign funds caused the crash", "the exchange staged the hack", "the vaccine batch was recalled in secret").

Under the table, list the narratives found, one line each, naming the rows that carry it.

## Picking and wording

- **Pick** the posts that drew the most engagement, or that carry the narrative most rows share. The posts shown follow the mix the sweep found: never three angry posts when the rows are mostly calm.
- **"Many"** only for the narrative the most rows carry; the others are "some" or "others". "Online" covers both platforms, "On Facebook" or "On Instagram" one. The tallies stay in facts.md.
- **Two camps.** When the sweep found two sides, show both (the two camps form), or call the one shown "some".
- **Light** the post's own words (`light`) that the narration quotes, so they light as the viewer hears them.

Lines that follow these rules, from three kinds of story: "Online, many blamed foreign funds for the crash." / "Some posts claimed the exchange staged the hack." / "Others said the clinic had warned them weeks before."

## Excerpts and translations

- **A long post is cut, never reworded.** Show runs of the post's own words, in order, joined by "…" where words are cut, without changing what it says (as a quote shot trims a headline). facts.md keeps the whole post.
- **A post not in English** is shown in its own words, or in the chatter table's translation with `translated_from` naming the language. A post in Chinese, Japanese or Korean is always shown in translation. A name in those scripts is drawn when a CJK font is installed (`references/end-card.md`).
- **Emoji.** The card font draws some emoji in black and white: that is the same character, not an altered post. The build names any it can't draw, in the words or the name: cut them as you would words, marking the cut with "…".

## The five forms

Each social shot takes one form. Its fields are in `scripts/build_reel.py`'s docstring (`social`) and `examples/sample-manifest.json`.
- **One post** (`post`): a single post fills the band: a rumour under its tag, or one reaction that sums up a narrative. It shows the post's photo when it has one (an Instagram post always does).
- **Rumours going round** (`rumours`): two or three rumour posts, stacked, each later one rising as the narration reaches it (`cue`).
- **Comments under the news** (`comments`): an outlet's own post about the story, with its picture, and two or three top comments as chips over the picture's lower part: how its readers took the news. The narration names the post and what it reported first ("Under CNA's post on the slide, …", "On the ministry's Instagram post about the ban, …"), then the shot's `cue` ("commenters blamed", "readers said"), on which the comments rise together, and carries on past the cue in the same shot ("… commenters blamed Singapore for it."), so the comments stay on screen. Don't narrate each comment. The outlet's post takes no `kind` when it is the outlet's own report; give it `false` or `unchecked` only when the post itself carries the claim, and the shot is then tagged.
- **One story, many voices** (`voices`): three to five short posts saying the same thing in their own words, with a phrase they all share lit in every one at once (the shot's one `light`; its posts mark none).
- **Two camps** (`camps`): two sides, each under a label saying what it said ("SOME BLAMED THE EXCHANGE", "OTHERS BLAMED HACKERS"), with one or two posts each. Each post may carry its like count (`likes`). Each post marks its own words to light; they light when the narration says that side's words (the group's `light`).

**What fits.** Plan for two comments of up to two lines, or three short ones; two camps at one post a side (two a side only with short excerpts and no like counts); and five short voices only when untagged, since a tag pushes the captions and the posts down. When the cards don't fit, the build stops with a message naming the shot: cut an excerpt or show fewer posts.

**What the build adds to a card.** The DISINFORMATION POST tag, with no "flagged by" note, whenever any post shown (the outlet's included) is `false` or `unchecked`, so each post's `kind` must match its row; a red FALSE line on a false post naming who debunked it (`debunked_by`, as facts.md names them); and, on many voices and two camps, whose cards show no date, a source label with the platforms and date range. The other forms have no source label: each card shows its own name, platform and date.
