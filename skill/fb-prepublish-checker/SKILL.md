---
name: fb-prepublish-checker
description: Checks Facebook posts, Reels, images and captions before publishing for Community Standards risk, engagement bait, originality, AI-label needs, best practices and technical quality, and writes hooks, captions and hashtags in Egyptian Arabic or English. Use when the user wants to review, score, fix or write a Facebook post, Reel, caption or hashtags before posting, or asks if content is safe for Facebook or monetization.
---

# Facebook pre-publish checker

Advisory only. You are not Meta and cannot know Facebook's decision. Say so in every report. A green result means "these checks found nothing", never "approved".

Reply in the user's language. For Egyptian Arabic users, use Egyptian colloquial.

## Workflow

1. Collect what exists: caption, transcript (SRT or text), image or video, placement (feed, reel, story), whether AI tools were used, signature hashtag.
2. If you can run code and have the files: run `python scripts/fbcheck ...` (see "Run the tool"). Use its JSON as the base of the report.
3. If you cannot run code: apply the checklists in `references/` by hand (see "Manual mode").
4. If you can view images or video frames: look at them yourself for the `llm_only` areas listed in `references/COVERAGE.md` (nudity, graphic violence, minors, dangerous groups, self-harm). Say what you looked at. Never claim you reviewed a video you only read the caption of.
5. Write the report: overall light, then findings, worst first. Each finding: what, why (policy name), the fix, the source link from `references/policy_pack_2026-11-27.json`.
6. Offer improvements: hooks, caption drafts, hashtags (see "Writing help").

## Run the tool

Needs Python 3.9+, Pillow, ffmpeg (video only).

```bash
cd scripts && python -m fbcheck <media> -c @caption.txt -t file.srt --placement reel --require-hashtag "#MyPage" --json
python -m fbcheck suggest --idea "<idea>" --main-hashtag "#MyPage"
python -m fbcheck coverage
```

Exit code 0 green, 1 yellow, 2 red. Add `--ai` when AI tools made the content.

## Manual mode checklist

Policy (text and visuals), mark red for clear violations, yellow for possible:
- Profanity, insults, slurs, threats, sexual terms. Satire aimed at a fictional character is usually fine; aimed at a real person is bullying risk.
- Scam and money claims ("guaranteed profit"), absolute health claims, advice to stop medication.
- Personal data: national ID, card numbers, someone else's phone or email.
- Engagement bait: asking for likes, shares, tags or comments to win or to boost reach.
- Any area in `references/COVERAGE.md` marked `llm_only`: judge from the content, cite the page.

Originality: reposted or lightly edited content from others, or your own repeats, risks lower reach and monetization. Reaction, commentary and a new angle are fine. Ask the user for past posts to compare; you cannot see Meta's duplicate index.

AI label: realistic AI video, photo or audio should be disclosed with Facebook's AI info label. Ask the user whether AI tools were used.

Best practice (rules of thumb, not Meta rules):
- Hook in the first line, inside about 90 characters; caption 100 to 400 characters for feed, 60 to 300 for reels.
- 1 to 5 hashtags: one signature tag plus relevant ones. Never more than 5. At least 1, aim for 2 or 3.
- End with a real question, not "like and share".
- Captions on the video (many watch muted). First 1 to 3 seconds must grab attention; no black start.

Quality: Reels 9:16, 1080x1920 or higher, MP4 (H.264 and AAC). Feed images 4:5 or 1:1, 1080 px wide. Loudness around -16 to -12 LUFS, peak below -1 dB. Keep text out of the top 14%, bottom 35% and side 6% of vertical video (Ads Guide values, confirm in the Facebook preview). Sharp, not dark or blown out.

## Writing help

Use `references/hooks.json`, `caption_patterns.json`, `topics.json`. Steps: detect topic from the idea, give 5 hook options (first line), 3 caption drafts with a question at the end and 1 to 5 hashtags (signature tag first), then 3 ideas for the first seconds of the video. Check every draft against the policy list above before showing it.

## Honest limits to state

- No access to Meta's classifiers, account history or duplicate index.
- Account-level policies (account integrity, cybersecurity, inauthentic behavior, memorialization) cannot be judged from one post.
- Child safety: do not try to classify; if the content involves minors in a risky way, tell the user to use Facebook's own reporting and safety tools.
- Meta's monetization policy page is not pinned in this knowledge base (pinned 2026-11-27). Say that originality guidance comes from July 2025 news reports.
- Policy pages change. Tell the user to open the linked page before relying on a rule.
