# Quillgrain 0.1.0

This is the stable engine release after rc5. Existing word counting and legacy
exports stay available. No model or paid service is part of the test suite.

| Issues | Implementation and evidence |
| --- | --- |
| #2–4 | Check selected files at read time. Reject occupied outputs, stale extraction profiles and ambiguous Markdown. Rebuild an old selection explicitly from unchanged originals after reviewing the v2 ranges. [Intake](corpus-intake.md), [boundary tests](../tests/test_safety_regressions.py). |
| #5–6 | Containment conflicts are checked within active language, register and tags. Count the policy prefix and preserve whole elements up to the exact code point budget. [Contract probes](../tests/test_release_contracts.py). |
| #7 | Recheck prompts, raw bytes and context before export. Keep blind groups with immutable review set identities, a private answer key and honest partial comparisons. [Evaluation](evaluation.md). |
| #15 | Stable [consumer contract](consumer-voice.md), explicit host and channel checks, [scoped import test](../tests/test_consumer.py). External application was reported in the issue. No consumer updates in this release. |
| #20–22 | In four-card reports, label exact duplicates, preserve raw ratings and count ambiguous favorites separately. Exclude identical assignments from confusion and same-text comparisons from paired wins. A reviewer can copy scores between identical cards, preserving separate notes. The [pairwise client and scheduler](ink-duel.md) keep 30 different sources, optional guesses and a clearable resemblance vote. No new live campaign is claimed. |
| #33, #43, #45 | Share the same targeted-edit guidance across generic, bound and recipe skills. The [release brief](../examples/synthetic/release-review.md) contrasts attribution, translation and slogan decisions. Applied human rules reach the review list with no automatic style verdict. |
| #44 | [Destination](finished-copy.md) checks an external count against the exact post and required links. |
| #46–55 | [Game UI exercises](../examples/synthetic/game-review.md) supply paired Russian and English cases, counterexamples and reviewer keys. Real fonts, mechanics and final editorial decisions remain with the consumer. |

Some protections and pairwise capabilities were already present before this
release. The table records the audited scope, including follow-up fixes and
regressions. Release verification covers Python, Node and local DOM tests,
installed-wheel smoke and the public source/wheel/sdist audit.
