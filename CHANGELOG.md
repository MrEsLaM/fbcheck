# Changelog

All notable changes to fbcheck are documented here. The project follows
[Semantic Versioning](https://semver.org/): MAJOR for breaking changes,
MINOR for new features, PATCH for fixes and knowledge-base updates.

Policy packs are dated files (policy_pack_YYYY-MM-DD.json); a knowledge-base
update without code changes still gets a PATCH release so users can pin a
version.

## [0.1.0] - 2026-11-27

First public version.

### Added
- Rules engine with a dated, source-linked policy pack covering Meta
  Community Standards text areas (30 policies, see `docs/KNOWLEDGE.md`
  and `fbcheck data`/`coverage` command output).
- Text checks in Egyptian Arabic and English with Arabic normalization:
  profanity and insults, slurs, threats, sexual terms, scam and money
  claims, absolute health claims, national IDs, card numbers (Luhn),
  phones, emails, engagement bait.
- Best-practice checks: hook, first-line length, caption length,
  hashtags (1 to 5, optional signature hashtag), question, caps,
  punctuation, emoji, links.
- Writing help (`fbcheck suggest`): topic detection, 1-5 hashtags with a
  main tag, 5 hook ideas, first-seconds ideas, 3 caption drafts.
- Media quality checks via ffmpeg/Pillow: resolution, aspect ratio
  (4:5/1:1 feed, 9:16 reel), blur, brightness, fps, codec, duration,
  loudness (LUFS) and peak, black start, subtitle track, UI safe-zone
  heuristic.
- Originality checks against your own history file (image/frame hashes,
  caption similarity).
- AI-label check: C2PA/IPTC provenance scan plus `--ai` declaration vs
  caption.
- Traffic-light report in Egyptian Arabic or English: terminal, JSON,
  HTML, PNG (headless Chrome). Exit code 0/1/2.
- Skill packaging: `skill/fb-prepublish-checker` (SKILL.md folder) plus
  plain system-prompt files for platforms without skill support.
- Demo scenarios with real sample outputs under `demo/`.
- 35 unit tests (`python -m unittest discover -s tests`).

### Known limits
- It does not see image/video content by itself; optional Claude review
  is experimental and untested with a real key.
- The lexicon is small; it will miss slang and may false-positive.
- Meta monetization policy page was not found during research; that area
  is not covered by the policy pack.
- The result is an advisory estimate, not a Facebook decision.
