# Episode file format

One file per episode in `episodes/`, named `sNNeMM.md` (for example `s01e03.md` is Season 1, Episode 3).

```markdown
---
title: S1 E3: Being a sole proprietor
season: 1
episode: 3
date: 2026-12-01
status: publish
description: Two or three sentences describing the episode for podcast apps.
---
## Script
**[OPEN]**
Dumelang, and welcome to Start Smart Mzansi...

**[STORY]**
It is Monday morning in Mangaung...
THANDI: This line is read in Thandi's voice.

**[PULSE]**
**[LESSON]**
**[AI ASSIST]**
**[DON'T GET CAUGHT]**
**[YOUR MOVE]**
**[CLOSE]**

## Your move
One sentence, shown in the show notes.

## AI prompt of the week
(the prompt in a code block, shown in the show notes)

## Sources
- [Page title](https://www.cipc.co.za/...)

## Fact check
- Each claim and its source. Not published; for the reviewer.
```

## Rules the build checks
- The file name, `season` and `episode` must match.
- `date` is the release date (YYYY-MM-DD). An episode is never published before its date.
- `title`, `description` and a `## Script` section are required.
- The script must contain all six segment labels: STORY, PULSE, LESSON, AI ASSIST, DON'T GET CAUGHT, YOUR MOVE.
- The spoken script must be 900 to 2,700 words (aim for 1,900 to 2,200).

## Trailers and bonus episodes
Most episodes are full episodes and need no `type` line. For a short extra, add a `type` line to the header:

- `type: trailer`: a short preview of the show or a new season, such as `episodes/s01e00.md`.
- `type: bonus`: an extra episode outside the season plan, such as a special update.

```markdown
---
title: Trailer: Start Smart Mzansi starts 29 November
season: 1
episode: 0
type: trailer
date: 2026-11-28
status: approved
description: One or two sentences for podcast apps.
---
## Script
The spoken text...
```

How they differ from full episodes:
- They use episode number 0, so the file is `sNNe00.md` and the header says `episode: 0`.
- The build skips the six-segment check, so no STORY, PULSE or other labels are needed.
- The spoken script must be 60 to 900 words (about 30 seconds to 6 minutes).
- They still need `title`, `description`, `date`, a `## Script` section and `status: approved` before release, like any episode.
- In the feed they are marked as a trailer or bonus and carry no episode number, so podcast apps show them apart from the numbered episodes. On the website they are labelled "Trailer" or "Bonus".
- `type` can only be `full` (the default), `trailer` or `bonus`. Anything else fails the check.

## Status and review
- `status: draft`: kept back. Use it to hold an episode.
- `status: approved`: goes out on its release date. A person sets this after checking the script.
- `auto_publish` in `podcast.json` is `true`, so `status: publish` goes out on the release date without review. Set it to `false` to require `status: approved`.

## What is read aloud
Everything under `## Script`, except lines that are only a bracketed label such as `**[PULSE]**`, and comments. Lines starting with `THANDI:`, `SIPHO:`, `MME DINEO:` or `VOICE:` are read in that voice; all other lines by the host. Bold marks and links are removed before reading.
