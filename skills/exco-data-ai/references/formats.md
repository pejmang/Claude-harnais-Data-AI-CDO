# Formats

## Session brief (`brief.md`)

```markdown
# Brief: <topic as a closed question>
Session date: | Mode: | Target launch date:
## Company and market (useful excerpt of company.md)
## Casting (profile of each seat)
## The topic and why now
## Options, including "do nothing" and "start smaller", each with an id, a scope (business lines, countries, users, volumes) and what is unknown
## Budget: approved / partial / not approved, amount, line
## Rules and regulators to examine
## Benchmark (deep)
## Assumptions and open questions
```

## Memo (`memos/<role>.md`)

```markdown
# <Role> memo (profile: <casting>)
Preferred option: <id> | Score: <1 to 10, strength of that option from my seat>
Positions: A = FOR | FOR_IF | AGAINST; B = ... (one per option, except "do nothing")
Obligation veto: none, or <option id>: <rule and source>
## My reading in 3 lines
## Short and long term: investment, benefit, loss
## What can make it fail (3 at most, most dangerous first)
## Figures and facts, each tagged [D], [B] or [A]
## Specific to my seat (see "Memo section" in my sheet)
## My deputies
## My conditions for options marked FOR_IF (option: what, who, by when)
## My question to a peer
```

"My deputies": in deep mode, what their notes say. In smart mode there are no notes:
name the 2 I would consult and on what.

Mode word cap: titles included, excluding the "Specific to my seat" table (8 rows at
most).

## `finance.json`

Amounts in a single unit, positive, one per year (as many as `horizon`).

```json
{
  "company": "Name", "unit": "k EUR", "horizon": 3,
  "discount_rate": {"value": 0.10, "source": "A"},
  "ebitda_baseline": {"value": 40000, "source": "D"},
  "budget": {"status": "partial", "year1_amount": 500, "line": "Data transformation"},
  "downside": {"benefit_factor": 0.6, "cost_factor": 1.25, "delay_years": 1},
  "options": [
    {"id": "0", "name": "Do nothing", "type": "do_nothing",
     "lines": [{"label": "Lost margin", "nature": "loss", "amounts": [0, 200, 400], "source": "A"}]},
    {"id": "A", "name": "Option A",
     "lines": [
       {"label": "Integration", "nature": "capex", "amounts": [400, 0, 0], "source": "A"},
       {"label": "Licences", "nature": "run_opex", "amounts": [100, 150, 150], "source": "B", "ref": "https://..."},
       {"label": "Extra sales", "nature": "revenue", "margin_rate": 0.4, "amounts": [0, 1000, 2000], "source": "A"}
     ]}
  ]
}
```

| `nature` | Effect |
| --- | --- |
| `revenue` | EBITDA: amount x `margin_rate` |
| `saving` | EBITDA, plus. Time saved that is not captured (no role removed or redeployed to revenue) is not a saving |
| `project_opex`, `run_opex` | EBITDA, minus |
| `loss` | EBITDA, minus (lost margin, penalties incurred) |
| `capex` | cash only, outside EBITDA |
| `avoided_risk` | expected loss avoided, shown apart, never in EBITDA or NPV |

`year1_amount` covers the first year only; later years are not approved.

Losses from "do nothing" go in that option. Do not count them again as benefits
elsewhere: the tool computes the gap. If an option removes only part of the loss,
enter the remaining part as a `loss` in that option.

`source`: `D`, `B` (with an http `ref`) or `A`.

## `session.json`

```json
{
  "company": "Name", "topic": "Closed question?", "date": "2026-12-01",
  "mode": "smart", "stance": "balanced", "group": false,
  "votes": [
    {"role": "CFO", "preferred_option": "B", "positions": {"A": "AGAINST", "B": "FOR_IF"},
     "obligation_vetoes": [], "score": 6, "argument": "..."}
  ],
  "obligations": [
    {"id": "O1", "text": "GDPR impact assessment", "nature": "mandatory", "status": "plan",
     "legal_deadline": null, "compliance_date": "2027-02-15", "owner": "DPO", "source": "GDPR art. 35"}
  ],
  "decision": {
    "verdict": "GO_WITH_CONDITIONS", "option": "A", "headline": "...", "rationale": ["..."],
    "launch_date": "2027-03-01",
    "commitment": {"short_term": "...", "long_term": "...", "benefits": "...",
                   "losses_and_risks": "...", "cost_of_inaction": "...", "business_impact": "..."},
    "shareholders": "...",
    "conditions": [{"what": "...", "who": "CFO", "due": "2027-01-31", "origin": ["CFO", "budget"]}],
    "overrides": [{"role": "CIO", "reason": "..."}],
    "group_split": {"central": [], "local": []},
    "dissent": ["..."],
    "reversal_triggers": ["What would change the decision"],
    "next_steps": {"d30": ["..."], "d90": ["..."]}
  }
}
```

- `positions`: one per option, except "do nothing". The gate reads the one for the
  chosen option. `obligation_vetoes`: options whose AGAINST rests on an obligation.
- `verdict`: `GO`, `GO_WITH_CONDITIONS`, `DEFER`, `NO_GO`. For DEFER and NO_GO,
  `option` may be empty and `launch_date` absent.
- Obligation `status`: `compliant` (with evidence in `source`), `plan` (date and
  owner), `to_verify` (owner and verification date), `unaddressed`, `risk_accepted`
  (recommended only, with a signatory).
- `legal_deadline`: date of application. `null`: already applicable.
- `compliance_date`: date by which it will be compliant or verified.

## Decision gate (applied by `tools/decision.py`)

1. Four votes: CFO, CIO, CDAO, CISO, each with a position on the chosen option.
2. A mandatory obligation can never be `risk_accepted`. Declaring it `compliant`
   requires evidence (rule 3).
3. GO or GO with conditions: no mandatory obligation `unaddressed`.
4. Mandatory obligation in `plan`: compliant no later than the later of launch date
   and legal deadline. Otherwise move the launch or do not launch.
5. `to_verify` obligation: no unconditional GO; verification precedes the launch or
   the legal deadline.
6. Recommendation `risk_accepted`: signatory. In `plan`: date and owner.

Rules 7, 8 and 10 apply to each seat's position on the chosen option.

7. An AGAINST based on an obligation cannot be overridden: DEFER or NO GO until the
   seat revises its vote on a new fact.
8. Any other AGAINST that is overridden has a written reason.
9. GO with conditions: at least one condition; each has what, who, due date.
10. Every FOR_IF appears in the `origin` of a condition, or is dismissed with a reason
    in `overrides`.
11. Year 1 budget short: no unconditional GO, and a condition with origin `budget`.
12. Group: central and local decisions filled in.
13. `reversal_triggers` filled in, chosen option present in the financials.
14. `rationale` and the six `commitment` fields filled in, whatever the verdict.
