# Framing

First read what the conversation and `company.md` already give. Ask only for what is
missing. Use the multiple-choice question tool if available (4 questions per call at
most, free text always allowed); ask for topic, name and figures as free text. Ask in
the user's language.

## Round 1 (required, both modes)

| Question | Suggested choices |
| --- | --- |
| What decision? | free text, rephrased as a closed question ("Do we invest X in Y?", "Make or buy for Z?", "Do we roll out this AI use case?") |
| Which company? | name (or "anonymous"), sector and business lines |
| What type? | multi-country group; mid-size company or subsidiary; SMB or startup; public sector or mission-driven body |
| What size? | under 250 people; 250 to 5,000; 5,000 to 50,000; over 50,000 (revenue as free text) |
| Which countries are concerned? | one country; European Union; Europe and beyond; worldwide |
| What stance? | offensive, entrepreneurial; balanced; defensive, cautious |
| Budget? | approved; partly approved; not approved; I don't know (amount and budget line as free text) |

Smart: ask these in a single message, then move on. Anything left unanswered becomes
an assumption written in `company.md`.

## Round 2 (deep, or if the topic requires it)

- Ownership and expectations: listed, fund, family, cooperative, state, founders?
  Horizon and metric watched (EBITDA, growth, cash, exit value)?
- Baseline EBITDA and revenue; announced target; discount or hurdle rate.
- Market: growth, position (leader, challenger, new entrant), competitors.
- Current state: data platform, cloud, AI tools, teams and vendors, running contracts
  and their end dates.
- Constraints: regulators, ongoing audits or orders, sovereignty, employee
  representatives, decisions already made.
- For a group: what is decided centrally and what in countries; strictest countries.
- Target launch date, and the cost of a one-quarter delay?

## Real company

In deep mode the benchmark checks sector, size, countries, ownership and Data/AI news
from public sources. Any gap with the user's answers is flagged, and the user's data
[D] prevails unless they correct it.

## `company.md` sheet

```markdown
# <Company>: profile
Updated:
- Sector and business lines (BUs):
- Type, size (headcount, revenue, EBITDA):
- Countries; for a group, central and country split:
- Ownership and shareholder expectations:
- Market: growth, competitive intensity, position
- Stance: offensive / balanced / defensive
- Current data, AI, IT and security setup:
- Regulators and rules to examine:
- Market profile and effect on decisions (see market.md):
- Assumptions made for lack of an answer:
```

Each value carries its tag [D], [B] or [A].
