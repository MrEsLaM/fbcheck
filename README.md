# fbcheck: pre-publish risk checker for Facebook content

Run it before you post. Give it a caption, an image, a video and optionally a transcript. You get a traffic-light report (green, yellow, red) with the rule, a link to the Meta page, and the fix. Arabic (Egyptian) and English.

**It is advisory.** It is not Meta and it cannot know what Facebook will decide. Meta's real systems use classifiers, account history and reports that nobody outside Meta can see. A green report means "these checks found nothing", not "approved".

Local-first and free: Python 3.9+, Pillow, and ffmpeg for video. No account, no network. Claude review is optional and off by default.

## Install and run

```bash
pip install -e .            # or just: python -m fbcheck ...
python -m fbcheck reel.mp4 -c @caption.txt -t reel.srt --require-hashtag "#MyPage" -o out --png
python -m fbcheck photo.jpg -c "caption" --placement feed
python -m fbcheck suggest --idea "my wife found the gym bill" --main-hashtag "#MyPage"
python -m fbcheck coverage     # which Meta policies are checked, and how
python -m fbcheck kb           # size of the knowledge base
```

Exit code: 0 green, 1 yellow, 2 red. Output: terminal text, `report.json`, `report.ar.html`, `report.en.html`, and `report.<lang>.png` with `--png` (needs Chrome or Chromium).

## What it checks

| Area | Checks | How |
|---|---|---|
| Community Standards (text) | profanity and insults (Egyptian Arabic and English), slurs, threats, sexual terms, scam and money claims, absolute health claims, IDs, card numbers, phones, emails | word lists with Arabic normalization, regex, Luhn |
| Spam | engagement bait ("share to win", "اكتب آمين") | phrase list |
| Originality | near-duplicate of your own past posts (image hash) and captions | local history file |
| AI label | AI provenance markers in the file (C2PA, IPTC), your own declaration vs caption | byte scan, `--ai` |
| Best practice | hook, first-line length, caption length, hashtags (1 to 5, signature tag), question, caps, punctuation, emoji, links | rules of thumb |
| Quality | resolution, aspect ratio (4:5 or 1:1 feed, 9:16 reels), blur, brightness, fps, codec, duration, loudness (LUFS and peak), black start, subtitle track, UI safe-zone clutter | ffmpeg and Pillow |
| Writing help | topic detection, 1 to 5 hashtags with your main tag first, hook ideas, first-seconds ideas, 3 caption drafts that pass the checker | authored templates |
| Optional | Claude reviews the caption, transcript and 6 sampled frames against the policy list | `--llm claude` |

Transcripts in `.srt` get findings with timecodes.

## Web page (no install)

`docs/index.html` is a static page that runs the text checks in the browser. Arabic and English UI, language picked from the browser, with a toggle. Paste a caption, optionally a signature hashtag, and get the same traffic-light card with fixes and Meta links. Nothing leaves the browser.

Limits: text only. No image or video understanding in the browser; use the Python tool for media. No originality history check.

Publish for free with GitHub Pages: repository Settings > Pages > Source: "Deploy from a branch" > Branch `main`, folder `/docs` > Save. The page appears at `https://<user>.github.io/<repo>/`.

One source of truth: the web page reads `docs/data.js`, generated from `fbcheck/data/*.json`. After editing any JSON run `python tools/build_web.py` and commit `docs/data.js`. `tests/test_web_parity.py` fails if the JS engine and the Python engine disagree, or if `data.js` is stale (needs Node to run the parity part).

## Honest limits

- It cannot see images or video content on its own. Nudity, graphic violence, minors, dangerous organizations and similar areas need a vision model. Without `--llm claude` those areas are listed as not checked. For child safety, never build or run your own classifier; use the platform tools.
- Account-level policies (account integrity, cybersecurity, inauthentic behavior, memorialization) are about behavior, not a single post. Not checkable here.
- Originality only compares with your own history. It cannot see other people's videos or Meta's duplicate index.
- Meta's own monetization policy page was not pinned in v1. Originality rules come from news reports (July 2025), not a Meta page.
- Format specs are summarized from secondary sources. The 14%, 35%, 6% safe zone is from the Ads Guide. Treat these as guidance and confirm in the Facebook preview.
- The safe-zone and blur checks are image statistics, not text detection. No OCR, so burned-in captions are not detected.
- Word lists are small and will miss slang and produce false positives (a character who calls someone "stupid" is flagged yellow). Read each finding.
- Hashtag suggestions are plausible tags, not live trend data.
- Claude review was tested only with a mocked HTTP call, not against the live API.

## Knowledge base

All data is in `fbcheck/data/`, dated and source-linked. Size and coverage: see `docs/KNOWLEDGE.md` and `fbcheck kb`. Update by editing the JSON and the pin date. Policy pages change; re-check the links.

## Claude review (optional)

```bash
export ANTHROPIC_API_KEY=...
export FBCHECK_CLAUDE_MODEL=<model id you have access to>
python -m fbcheck reel.mp4 -c @caption.txt --llm claude
```

This sends your text and sampled frames to Anthropic. It is off unless you pass the flag. If the call fails the local report still prints.

## Use inside Gemini, Claude, ChatGPT, Antigravity

See `skill/README.md`. A SKILL.md folder plus plain-text system prompts.

## Tests

```bash
python -m unittest discover -s tests
```

## License

MIT.
