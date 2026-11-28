# Start Smart Mzansi

A weekly South African podcast from GoTo Communications on how to start and run a business or an organisation, with a practical AI tool shown in every episode.

It reuses the pipeline that runs The Southern Africa Brief, with three changes: two voices (a host and the characters), a review step before anything is published, and episodes numbered by season.

## How it works

1. **Each week:** a Claude scheduled task follows `show/production-prompt.md`. It researches the official facts and the week's economic news, writes the script in the six-segment format, fact-checks it and saves it here as `episodes/sNNeMM.md` with `status: publish`.
2. **No approval step.** Episodes go out automatically. To check one first, read it on GitHub (the `## Fact check` list shows every claim and its source) or run **Actions → Preview an episode**. To hold one back, change its `status:` to `draft` before its release date.
3. **GitHub publishes it on its release date.** Every morning at 05:30 the build voices any approved episode whose date has arrived, adds it to the feed and updates the website.
4. **Listeners** get it in any podcast app that follows the feed.

## Addresses

- Website: https://gotocomm.github.io/start-smart-mzansi/
- Podcast feed (give this to Spotify, Apple Podcasts and YouTube): https://gotocomm.github.io/start-smart-mzansi/feed.xml

## The show's files

- `show/season-plan.md`: Seasons 1 and 2, episode by episode.
- `show/style-guide.md`: how the AI writes.
- `show/characters.md`: Thandi, Sipho and Mme Dineo, and their story so far.
- `show/production-prompt.md`: the weekly instructions for the scheduled task.
- `episodes/`: the scripts. `EPISODE_FORMAT.md` explains the layout.
- `site/audio/`: the audio files (made automatically).
- `tools/build.py`: makes the audio, the feed and the web page.

## Things you can change (in `podcast.json`)

- `voices`: which voice, speed and pitch each speaker uses. Only two South African voices are available free (`en-ZA-LukeNeural`, male, and `en-ZA-LeahNeural`, female), so characters are told apart by speed and pitch.
- `auto_publish`: `true` means episodes go out on their release date without approval. Set it to `false` to require `status: approved` on every episode.
- `owner_email`: Spotify and Apple send verification codes here.

## If something goes wrong

- **No episode on release day:** check that its status is `approved` and its date is right, then look at the **Actions** tab. GitHub emails you when a run fails.
- **The voices sound different:** the free Microsoft voices are not an official service. If they stop working, the build switches to one free Google voice with a South African accent and says so in the Actions log.
- **Storage:** each episode is roughly 6 to 8 MB. GitHub's limit of about 1 GB allows well over 100 episodes.
