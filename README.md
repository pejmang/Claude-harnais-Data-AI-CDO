# Claude harness: Data & AI executive committee

A harness to prepare and simulate a decision for a Data or AI project, as a pack of
Claude skills. The committee frames the company, reviews the topic from each seat,
computes the EBITDA impact, then the CEO decides: GO, GO with conditions, DEFER or
NO GO. An automated gate rejects inconsistent decisions.

Skills are written in English and reply in your language.

## The seven skills

| Command | Role |
| --- | --- |
| `/exco-data-ai` | the super skill: the full session |
| `/exco-ceo` | business lines, EBITDA and revenue, shareholders, reasonable compliance, casting, decision |
| `/exco-cfo` | approved budget or not, investment, return, EBITDA impact |
| `/exco-cio` | CIO, CTO and tech COO: make/buy, delivery, operations |
| `/exco-cdao` | CDO / CDAO: Data and AI across the company |
| `/exco-ciso` | guardian of security |
| `/exco-bench` | sourced sector benchmark |

Each seat can also be called alone, for a single opinion.

## Install

Pick **one** method, to avoid duplicates.

Copy into `~/.claude/skills` (short commands, `/exco-data-ai`):

```bash
git clone https://github.com/pejmang/Claude-harnais-Data-AI-CDO.git
cd Claude-harnais-Data-AI-CDO
python3 install.py
```

Claude Code plugin (prefixed commands, `/exco-data-ai:exco-cfo`):

```
/plugin marketplace add pejmang/Claude-harnais-Data-AI-CDO
/plugin install exco-data-ai@exco-data-ai
```

Claude app (a single skill to upload, seats included):

```bash
python3 install.py --zip
```

The tools need Python 3.9 or later, with no dependency.

## Use

```
/exco-data-ai smart  Should we roll out the AI assistant to customer service?
/exco-data-ai deep   Make or buy for our group data platform?
/exco-data-ai deep fable <very high stakes topic>
/exco-data-ai replay exco/<company>/<session> defensive
/exco-data-ai review exco/<company>/<session>
```

| | smart (fast) | deep (with benchmark) |
| --- | --- | --- |
| Framing | one round of questions, the rest as written assumptions | two rounds |
| Benchmark | no | 25 searches at most, every fact sourced |
| Deputies | named | consulted, two per C-level |
| Challenge | no | cross-debate and an independent director |
| Sub-agents | 5 at most | 20 at most |
| Deliverable | decision sheet | sheet, minutes, benchmark, 90-day plan |

Run deep mode in a new session: it uses far fewer tokens there.

## Flow

framing, market and casting, benchmark, brief, deputies, memos, financials, debate,
decision, gate.

The CEO picks the C-levels according to the company profile (offensive, balanced,
defensive) and keeps a counterweight. Size and market weigh on horizons, investment
style and make/buy. Each option is read in the short and long term: investment,
benefit, current or future loss. "Do nothing" is always costed.

## Models by seat

| Seat | smart | deep | Why |
| --- | --- | --- | --- |
| CEO | session | Opus (Fable with `fable`) | arbitrates conflicting signals |
| CFO | Sonnet | Opus | numeric reasoning, rigor on assumptions |
| CIO | Sonnet | Sonnet | broad technical knowledge, make/buy options |
| CDAO | Sonnet | Opus | the committee's subject, the densest memo |
| CISO | Sonnet | Opus | adversarial reasoning, obligation versus good practice |
| Deputies | not launched | Haiku | many short notes in parallel |
| Benchmark | not launched | Sonnet | heavy reading, sourced synthesis |
| Debate | not launched | Sonnet | short answers |
| Challenger | not launched | Opus (Fable with `fable`) | attacks the majority option |

API prices per million tokens, input / output, from a Claude API reference cached on
2026-11-03: Haiku 5.5 $0.10 / $0.50 (prompts up to 100,000 tokens), Sonnet 5.5
$2 / $10, Opus 5.5 $4 / $20, Fable 5.2 $8 / $40. Aliases follow the version your tool
offers. To change a model: `skills/exco-data-ai/models.json`. This split is a
reasoned choice, not a measured result.

## Tools

```bash
python3 skills/exco-data-ai/tools/finance.py skills/exco-data-ai/examples/finance.json
python3 skills/exco-data-ai/tools/decision.py skills/exco-data-ai/examples/session.json
python3 -m unittest discover -s tests
```

`finance.py`: EBITDA by year, cash, NPV, payback, downside, funding gap, share of
assumptions. `decision.py` rejects, for example, a launch with an unaddressed
obligation, an obligation "accepted as a risk", an overridden compliance veto, a
missing budget without a condition, or a group decision without a central and
country split. The 14 rules are in `skills/exco-data-ai/references/formats.md`.

The gate checks the consistency of what is declared. It cannot tell whether a rule
really applies, or whether a status is true.

## Status

Beta. Covered by unit tests. One smart-mode dry run on a fictional company was done
with the French version of the pack, before this English translation. Deep mode, the
benchmark, plugin install and the Claude app upload have not been tested.

## Privacy

Session folders (`exco/`) may hold budgets, EBITDA and decisions of a real company.
This repository ignores them, your other projects may not: keep them out of version
control.

## Limits

A simulation to prepare a decision, not legal, financial or regulatory advice.
Regulatory anchors are dated 2026-12-01, partly from secondary sources, and must be
rechecked. For a real company, committee members are fictional roles. Calculations
are pre-tax and exclude working capital.

## Credit and license

Structure inspired by [founder-skill](https://github.com/Jakeschincariol/founder-skill)
by Jake Schincariol (MIT): one skill per role, one sub-agent per seat, a shared
folder, computed figures and verdict. No text or code is reused. Not affiliated with
its author or with Anthropic. Released under the [MIT license](LICENSE).
