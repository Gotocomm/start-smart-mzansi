# Episode file format

One file per episode in `episodes/`, named `sNNeMM.md` (for example `s01e03.md` is Season 1, Episode 3).

```markdown
---
title: S1 E3: Being a sole proprietor
season: 1
episode: 3
date: 2026-12-08
status: draft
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

## Status and review
- `status: draft`: kept back. Every new episode starts here.
- `status: approved`: goes out on its release date. A person sets this after checking the script.
- `auto_publish` in `podcast.json` is `false` for Season 1. If it is set to `true` later, `status: publish` also goes out without review.

## What is read aloud
Everything under `## Script`, except lines that are only a bracketed label such as `**[PULSE]**`, and comments. Lines starting with `THANDI:`, `SIPHO:`, `MME DINEO:` or `VOICE:` are read in that voice; all other lines by the host. Bold marks and links are removed before reading.
