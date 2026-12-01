#!/usr/bin/env python3
"""Decision gate and decision sheet for the executive committee. Standard library.

    python3 decision.py session.json [--finance finance.results.json] [--out decision.md]

Exit codes: 0 admissible, 3 rejected (reasons listed), 2 malformed file.
Rules: references/formats.md, section "Decision gate".
"""
import argparse
import datetime
import json
import sys

ROLES = ("CFO", "CIO", "CDAO", "CISO")
VOTES = ("FOR", "FOR_IF", "AGAINST")
VERDICTS = ("GO", "GO_WITH_CONDITIONS", "DEFER", "NO_GO")
STATUSES = ("compliant", "plan", "to_verify", "unaddressed", "risk_accepted")
NATURES = ("mandatory", "recommended")
LABELS = {"GO": "GO", "GO_WITH_CONDITIONS": "GO WITH CONDITIONS", "DEFER": "DEFER", "NO_GO": "NO GO"}
COMMITMENT = ("short_term", "long_term", "benefits", "losses_and_risks", "cost_of_inaction", "business_impact")


class InputError(Exception):
    pass


def day(v, where):
    try:
        return datetime.date.fromisoformat(v)
    except (TypeError, ValueError):
        raise InputError("%s: date YYYY-MM-DD expected, got %r" % (where, v))


def blank(v):
    return not (isinstance(v, str) and v.strip())


def validate(s):
    for k in ("company", "topic", "date", "mode"):
        if blank(s.get(k)):
            raise InputError("'%s' is missing" % k)
    day(s["date"], "date")
    if not isinstance(s.get("group"), bool):
        raise InputError("'group': true or false")
    for v in s.get("votes") or []:
        if v.get("role") not in ROLES:
            raise InputError("vote: role must be one of %s" % (ROLES,))
        p = v.get("positions")
        if not isinstance(p, dict) or not p or any(x not in VOTES for x in p.values()):
            raise InputError("vote %s: 'positions' {option id: %s}" % (v["role"], "|".join(VOTES)))
        if not isinstance(v.get("obligation_vetoes"), list):
            raise InputError("vote %s: 'obligation_vetoes' list of option ids (empty if none)" % v["role"])
        if any(p.get(x) != "AGAINST" for x in v["obligation_vetoes"]):
            raise InputError("vote %s: a veto applies to an option voted AGAINST" % v["role"])
    if not isinstance(s.get("obligations"), list):
        raise InputError("'obligations': list (empty if none)")
    for o in s["obligations"]:
        if blank(o.get("id")) or blank(o.get("text")):
            raise InputError("obligation: 'id' and 'text' required")
        if o.get("nature") not in NATURES or o.get("status") not in STATUSES:
            raise InputError("obligation %s: nature one of %s, status one of %s" % (o["id"], NATURES, STATUSES))
        for k in ("legal_deadline", "compliance_date"):
            if o.get(k) is not None:
                day(o[k], "obligation %s, %s" % (o["id"], k))
    d = s.get("decision")
    if not isinstance(d, dict) or d.get("verdict") not in VERDICTS or blank(d.get("headline")):
        raise InputError("'decision': verdict one of %s, plus 'headline'" % (VERDICTS,))
    if d.get("launch_date"):
        day(d["launch_date"], "decision.launch_date")


def check(s, finance=None):
    """Return (rejections, warnings)."""
    validate(s)
    d = s["decision"]
    verdict = d["verdict"]
    launching = verdict in ("GO", "GO_WITH_CONDITIONS")
    rejections, warnings = [], []

    roles = [v["role"] for v in s.get("votes") or []]
    if sorted(roles) != sorted(ROLES):
        rejections.append("R1: exactly one vote is required from each of %s." % ", ".join(ROLES))

    launch = None
    if launching:
        if not d.get("launch_date"):
            rejections.append("R4: a GO needs a 'launch_date'.")
        else:
            launch = day(d["launch_date"], "launch_date")
            if launch < day(s["date"], "date"):
                rejections.append("R4: the launch date is before the session.")

    for o in s["obligations"]:
        name = "%s (%s)" % (o["id"], o["text"])
        mandatory, status = o["nature"] == "mandatory", o["status"]
        if mandatory and status == "risk_accepted":
            rejections.append("R2: %s is mandatory, its risk cannot be accepted." % name)
        if mandatory and status == "compliant" and blank(o.get("source")):
            rejections.append("R3: %s declared compliant without evidence in 'source'." % name)
        if mandatory and status == "unaddressed" and launching:
            rejections.append("R3: %s is not addressed, no launch." % name)
        if mandatory and status in ("plan", "to_verify"):
            if blank(o.get("owner")) or not o.get("compliance_date"):
                rejections.append("R4: %s needs an owner and a 'compliance_date'." % name)
            elif launch:
                limit = launch
                if o.get("legal_deadline"):
                    limit = max(limit, day(o["legal_deadline"], "legal_deadline"))
                if day(o["compliance_date"], "compliance_date") > limit:
                    rejections.append("%s: %s planned on %s, limit %s. Move the launch or do not launch."
                                      % ("R5" if status == "to_verify" else "R4", name, o["compliance_date"], limit))
        if mandatory and status == "to_verify" and verdict == "GO":
            rejections.append("R5: %s still to be verified, no unconditional GO." % name)
        if not mandatory:
            if status == "risk_accepted" and blank(o.get("owner")):
                rejections.append("R6: %s, risk accepted with no signatory." % name)
            if status == "plan" and (blank(o.get("owner")) or not o.get("compliance_date")):
                rejections.append("R6: %s, plan without owner or date." % name)
            if status == "unaddressed" and launching:
                warnings.append("Recommendation neither addressed nor accepted: %s." % name)

    overrides = {p.get("role"): p.get("reason") for p in d.get("overrides") or []}
    conditions = d.get("conditions") or []
    origins = {x for c in conditions for x in (c.get("origin") or [])}
    for v in s.get("votes") or []:
        if not launching:
            break
        position = v["positions"].get(d.get("option"))
        if position is None:
            rejections.append("R1: the %s has no position on the chosen option %r." % (v["role"], d.get("option")))
        elif position == "AGAINST":
            if d.get("option") in v["obligation_vetoes"]:
                rejections.append("R7: the %s AGAINST rests on an obligation, it cannot be overridden." % v["role"])
            elif blank(overrides.get(v["role"])):
                rejections.append("R8: the %s AGAINST is overridden without a reason." % v["role"])
        elif position == "FOR_IF" and v["role"] not in origins and blank(overrides.get(v["role"])):
            rejections.append("R10: the %s conditions are neither adopted nor dismissed with a reason." % v["role"])

    if verdict == "GO_WITH_CONDITIONS" and not conditions:
        rejections.append("R9: GO with conditions but no condition.")
    if verdict == "GO" and conditions:
        rejections.append("R9: a GO with conditions is a GO_WITH_CONDITIONS.")
    for i, c in enumerate(conditions, 1):
        if blank(c.get("what")) or blank(c.get("who")) or not c.get("due"):
            rejections.append("R9: condition %d needs what, who and due." % i)
        else:
            day(c["due"], "condition %d" % i)

    if finance is None:
        if launching:
            warnings.append("No financial results provided: figures not verified.")
    elif launching:
        o = next((x for x in finance["options"] if x["id"] == d.get("option")), None)
        if o is None:
            rejections.append("R13: the chosen option %r is not in the financials." % d.get("option"))
        else:
            if o["year1_gap"] > 0 and (verdict == "GO" or "budget" not in origins):
                rejections.append("R11: year 1 budget is short, a condition with origin 'budget' is required.")
            if o["downside"]["npv"] < 0:
                warnings.append("Negative downside NPV for the chosen option.")
            if o["assumption_share"] > 0.5:
                warnings.append("The decision rests %.0f%% on assumptions." % (o["assumption_share"] * 100))

    commitment = d.get("commitment") or {}
    missing = [k for k in COMMITMENT if blank(commitment.get(k))]
    if missing:
        rejections.append("R14: incomplete 'commitment': %s." % ", ".join(missing))
    if not d.get("rationale"):
        rejections.append("R14: the decision must give its 'rationale'.")

    if s["group"]:
        split = d.get("group_split") or {}
        if not split.get("central") or not split.get("local"):
            rejections.append("R12: for a group, central and local decisions are both required.")
    if not d.get("reversal_triggers"):
        rejections.append("R13: state what would change the decision ('reversal_triggers').")
    return rejections, warnings


def cell(v):
    return str(v if v not in (None, "") else "-").replace("|", "/").replace("\n", " ")


def bullets(items):
    return ["- %s" % x for x in items] if items else ["- None."]


def sheet(s, rejections, warnings, finance=None):
    d = s["decision"]
    L = ["# Data & AI Executive Committee: %s" % s["topic"], "",
         "%s, %s, %s mode" % (s["company"], s["date"], s["mode"]), ""]
    if rejections:
        L += ["> **DRAFT REJECTED BY THE DECISION GATE.** Do not circulate this decision.", ""]
        L += ["> - %s" % r for r in rejections] + [""]
    chosen = None
    if finance:
        chosen = next((o for o in finance["options"] if o["id"] == d.get("option")), None)
    if chosen and chosen["assumption_share"] > 0.5:
        L += ["**Warning: this decision rests %.0f%% on assumptions still to be validated.**"
              % (chosen["assumption_share"] * 100), ""]
    L += ["## Decision: %s" % LABELS[d["verdict"]], d["headline"], ""]
    L += bullets(d.get("rationale"))
    if d.get("launch_date"):
        L += ["", "Launch: %s. Chosen option: %s." % (d["launch_date"], d.get("option", "-"))]
    L += ["", "## Votes", "", "| Seat | Positions by option | Preferred | Score | Deciding argument |",
          "| --- | --- | --- | ---: | --- |"]
    for v in s.get("votes") or []:
        positions = "; ".join("%s: %s%s" % (k, x.replace("_", " "), " (veto)" if k in v["obligation_vetoes"] else "")
                              for k, x in sorted(v["positions"].items()))
        L.append("| %s | %s | %s | %s | %s |" % (v["role"], cell(positions), cell(v.get("preferred_option")),
                                                 cell(v.get("score")), cell(v.get("argument"))))
    commitment = d.get("commitment") or {}
    L += ["", "## What it commits us to", ""]
    for key, title in (("short_term", "Short-term investment and effects"), ("long_term", "Long term"),
                       ("benefits", "Expected benefits"), ("losses_and_risks", "Losses and risks, current and future"),
                       ("cost_of_inaction", "Cost of doing nothing"), ("business_impact", "Impact on the company")):
        L.append("- **%s**: %s" % (title, commitment.get(key) or "not provided"))
    if d.get("shareholders"):
        L.append("- **Shareholders**: %s" % d["shareholders"])
    if finance:
        L += ["", "Computed figures (%s), details in finance.md:" % finance.get("unit", ""), "",
              "| Option | EBITDA by year | NPV | Downside NPV | Year 1 funding gap |",
              "| --- | --- | ---: | ---: | ---: |"]
        for o in finance["options"]:
            L.append("| %s%s. %s | %s | %.0f | %.0f | %.0f |" % (
                "**chosen** " if chosen is o else "", o["id"], cell(o["name"]),
                " / ".join("%.0f" % x for x in o["central"]["ebitda"]),
                o["central"]["npv"], o["downside"]["npv"], o["year1_gap"]))
    L += ["", "## Conditions and milestones", ""]
    if d.get("conditions"):
        L += ["| What | Who | Due | Origin |", "| --- | --- | --- | --- |"]
        for c in d["conditions"]:
            L.append("| %s | %s | %s | %s |" % (cell(c.get("what")), cell(c.get("who")),
                                                cell(c.get("due")), cell(", ".join(c.get("origin") or []))))
    else:
        L.append("None.")
    L += ["", "## Compliance", "",
          "| Requirement | Nature | Status | Legal deadline | Planned compliance | Owner | Source |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for o in s["obligations"]:
        L.append("| %s |" % " | ".join(cell(x) for x in (
            o["text"], o["nature"], o["status"].replace("_", " "), o.get("legal_deadline") or "already applicable",
            o.get("compliance_date"), o.get("owner"), o.get("source"))))
    if d.get("overrides"):
        L += ["", "## Opinions overridden by the CEO", ""]
        L += ["- %s: %s" % (p.get("role"), p.get("reason")) for p in d["overrides"]]
    if s["group"]:
        split = d.get("group_split") or {}
        L += ["", "## Group and local", "", "Central:"] + bullets(split.get("central"))
        L += ["", "Countries:"] + bullets(split.get("local"))
    L += ["", "## Standing disagreements", ""] + bullets(d.get("dissent"))
    L += ["", "## What would change the decision", ""] + bullets(d.get("reversal_triggers"))
    steps = d.get("next_steps") or {}
    L += ["", "## Next steps", "", "Within 30 days:"] + bullets(steps.get("d30"))
    L += ["", "Within 90 days:"] + bullets(steps.get("d90"))
    if warnings:
        L += ["", "## Gate warnings", ""] + bullets(warnings)
    L += ["", "_A simulated committee to prepare a decision. Seats are fictional roles. "
          "Not binding legal, financial or regulatory advice._"]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Decision gate of the executive committee")
    ap.add_argument("session")
    ap.add_argument("--finance")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        with open(a.session, encoding="utf-8") as fh:
            s = json.load(fh)
        finance = None
        if a.finance:
            with open(a.finance, encoding="utf-8") as fh:
                finance = json.load(fh)
        rejections, warnings = check(s, finance)
        text = sheet(s, rejections, warnings, finance)
    except (OSError, ValueError, InputError, TypeError, KeyError, AttributeError) as e:
        print("invalid file: %s" % e, file=sys.stderr)
        return 2
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    if rejections:
        print("DECISION REJECTED")
        for r in rejections:
            print("- " + r)
    else:
        print("Decision admissible: %s" % LABELS[s["decision"]["verdict"]])
    for x in warnings:
        print("Warning: " + x)
    return 3 if rejections else 0


if __name__ == "__main__":
    sys.exit(main())
