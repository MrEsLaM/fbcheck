# Knowledge base: size, coverage, gaps

Pinned on 2026-11-27. Every policy entry links to its Meta page. `page_date` is the date printed on the page when it was opened during the build.

## Size

- policy_pages: 30
- coverage: {'rules': 12, 'llm_only': 8, 'not_checkable': 5, 'partial': 2, 'heuristic': 1, 'missing': 2}
- lexicon_groups: 9
- lexicon_terms: 141
- topics: 15
- topic_keywords: 224
- hashtags: 96
- hook_templates: 51
- caption_patterns: 5
- best_practices: 16

These are small, hand-authored lists. They are a starting point, not a complete moderation lexicon.

## Community Standards coverage (pages opened during the build)

| Status | Meaning |
|---|---|
| rules | local rules check part of the policy |
| partial | only a narrow slice is checkable |
| llm_only | needs a language or vision model (`--llm claude`) |
| not_checkable | account-level or must not be classified locally |
| missing | page not pinned or not covered in v1 |

| Status | Policy | Page date | Source | Covered by |
|---|---|---|---|---|
| rules | Spam | Jun 26, 2024 | https://transparency.meta.com/policies/community-standards/spam | engagement-bait phrases, excess punctuation |
| llm_only | Coordinating Harm and Promoting Crime | Sep 2, 2026 | https://transparency.meta.com/policies/community-standards/coordinating-harm-promoting-crime |  |
| llm_only | Dangerous Organizations and Individuals | Mar 19, 2026 | https://transparency.meta.com/policies/community-standards/dangerous-individuals-organizations |  |
| rules | Prohibited Commercial Practices (fraud and scams) | Oct 29, 2026 | https://transparency.meta.com/policies/community-standards/fraud-scams | scam and money-claim phrases |
| llm_only | Restricted Goods and Services | Sep 10, 2026 | https://transparency.meta.com/policies/community-standards/restricted-goods-services |  |
| rules | Violence and Incitement | Sep 28, 2024 | https://transparency.meta.com/policies/community-standards/violence-incitement | threat phrases (Arabic and English) |
| llm_only | Adult Sexual Exploitation | Mar 4, 2026 | https://transparency.meta.com/policies/community-standards/adult-sexual-exploitation |  |
| rules | Bullying and Harassment | Oct 29, 2026 | https://transparency.meta.com/policies/community-standards/bullying-harassment | profanity and insult lexicon, fiction caveat |
| not_checkable | Child Sexual Exploitation, Abuse, and Nudity | Jul 31, 2025 | https://transparency.meta.com/policies/community-standards/child-sexual-exploitation-abuse-nudity | Never build classifiers for this; use platform tools and report |
| llm_only | Human Exploitation | Sep 19, 2025 | https://transparency.meta.com/policies/community-standards/human-exploitation |  |
| llm_only | Suicide and Self-Injury | Oct 29, 2026 | https://transparency.meta.com/policies/community-standards/suicide-self-injury |  |
| rules | Adult Nudity and Sexual Activity | Aug 28, 2025 | https://transparency.meta.com/policies/community-standards/adult-nudity-sexual-activity | explicit text terms only; images need a model |
| rules | Adult Sexual Solicitation and Sexually Explicit Language | May 14, 2025 | https://transparency.meta.com/policies/community-standards/sexual-solicitation | explicit term lexicon |
| rules | Hateful Conduct | Jan 8, 2025 | https://transparency.meta.com/policies/community-standards/hate-speech | small slur lexicon |
| rules | Privacy Violations | Apr 30, 2026 | https://transparency.meta.com/policies/community-standards/privacy-violations | IDs, cards, phone, email patterns |
| llm_only | Violent and Graphic Content | Aug 28, 2026 | https://transparency.meta.com/policies/community-standards/violent-graphic-content | images and video need a vision model |
| not_checkable | Account Integrity | May 28, 2026 | https://transparency.meta.com/policies/community-standards/account-integrity | account-level behavior |
| not_checkable | Cybersecurity | Jun 26, 2025 | https://transparency.meta.com/policies/community-standards/cybersecurity | account/link behavior |
| not_checkable | Inauthentic Behavior | Dec 11, 2025 | https://transparency.meta.com/policies/community-standards/inauthentic-behavior | account-level; engagement bait covered under spam |
| not_checkable | Memorialization | Nov 23, 2022 | https://transparency.meta.com/policies/community-standards/memorialization | account-level |
| rules | Misinformation | Apr 7, 2025 | https://transparency.meta.com/policies/community-standards/misinformation | absolute health claims only; fact-checking is out of scope |
| partial | Third-Party Intellectual Property Infringement | Aug 26, 2024 | https://transparency.meta.com/policies/community-standards/third-party-intellectual-property-infringement | only repeats of your own history; cannot see music/clip rights |
| llm_only | Additional Protection of Minors | Nov 19, 2020 | https://transparency.meta.com/policies/community-standards/additional-protection-minors |  |
| rules | AI info labels | n/a | https://transparency.meta.com/en-us/governance/tracking-impact/labeling-ai-content | file markers + your declaration |
| partial | Originality and unoriginal content | Jul 2025 (news) | https://www.theverge.com/news/707244/facebook-meta-stolen-reposted-content | your own history only |
| heuristic | Creator best practice (not a Meta rule) | n/a | https://transparency.meta.com/policies | rules of thumb |
| rules | Format and quality guidance | Nov 2026 (secondary) | https://launchvideomaker.com/us/specs/facebook-reels/ | measured with ffmpeg/Pillow |
| rules | Engagement Bait (ranking guideline) | n/a | https://transparency.meta.com/features/approach-to-ranking/content-distribution-guidelines/engagement-bait/ | phrase list |
| missing | Content Monetization Policies | not pinned | https://transparency.meta.com/policies | Meta's own monetization page was not found during the build; add it before claiming monetization rules. |
| missing | Recommendation guidelines (Feed ranking) | not pinned | https://transparency.meta.com/policies | Not covered in v1. |

## Known gaps

- Meta monetization policy page not pinned. Originality is based on July 2025 news coverage.
- Recommendation guidelines not covered.
- Adult sexual solicitation page opened under slug `sexual-solicitation`; wording is checked with a small term list only.
- The Community Standards index page text was stripped by the fetcher, so the list of 23 pages comes from opening each slug. A policy added by Meta after the pin date will be missing.
- Arabic lexicon covers Egyptian colloquial first. Gulf and Levantine slang are thin.
- No fact-checking of claims.
