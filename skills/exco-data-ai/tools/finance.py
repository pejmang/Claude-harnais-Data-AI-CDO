#!/usr/bin/env python3
"""Financial calculator for the Data & AI executive committee. Standard library, no network.

    python3 finance.py finance.json [--out finance.md] [--json results.json]

Input format: references/formats.md. Pre-tax amounts, no working capital change.
Nothing is guessed: a missing field is an error (exit code 2).
"""
import argparse
import json
import math
import sys

BENEFITS = ("revenue", "saving")
COSTS = ("capex", "project_opex", "run_opex")
NATURES = BENEFITS + COSTS + ("loss", "avoided_risk")
SOURCES = ("D", "B", "A")
DOWNSIDE = {"benefit_factor": 0.6, "cost_factor": 1.25, "delay_years": 1}
ASSUMPTION_THRESHOLD = 0.5


class InputError(Exception):
    pass


def number(v, where):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise InputError("%s: number expected, got %r" % (where, v))
    return float(v)


def sourced(obj, where):
    if not isinstance(obj, dict) or "value" not in obj or obj.get("source") not in SOURCES:
        raise InputError("%s: expected {\"value\": ..., \"source\": D|B|A}" % where)
    return number(obj["value"], where)


def validate(spec):
    if not isinstance(spec, dict):
        raise InputError("the file must hold a JSON object")
    horizon = spec.get("horizon")
    if not isinstance(horizon, int) or isinstance(horizon, bool) or not 1 <= horizon <= 10:
        raise InputError("horizon: integer from 1 to 10")
    rate = sourced(spec.get("discount_rate"), "discount_rate")
    if not 0 <= rate < 1:
        raise InputError("discount_rate: fraction between 0 and 1 (0.10 for 10%)")
    if spec.get("ebitda_baseline") is not None:
        sourced(spec["ebitda_baseline"], "ebitda_baseline")
    budget = spec.get("budget")
    if not isinstance(budget, dict) or budget.get("status") not in ("approved", "partial", "not_approved", "unknown"):
        raise InputError("budget.status: approved, partial, not_approved or unknown")
    if budget["status"] in ("approved", "partial"):
        if number(budget.get("year1_amount"), "budget.year1_amount") < 0:
            raise InputError("budget.year1_amount: must be positive")
    options = spec.get("options")
    if not isinstance(options, list) or len(options) < 2:
        raise InputError("options: at least 'do nothing' and one other option")
    ids = [o.get("id") for o in options]
    if None in ids or len(set(ids)) != len(ids):
        raise InputError("options: each option needs a unique id")
    if sum(o.get("type") == "do_nothing" for o in options) != 1:
        raise InputError("options: exactly one option of type 'do_nothing'")
    for o in options:
        lines = o.get("lines")
        if not isinstance(lines, list):
            raise InputError("option %s: 'lines' must be a list" % o["id"])
        if not lines and o.get("type") != "do_nothing":
            raise InputError("option %s: no line" % o["id"])
        for i, line in enumerate(lines):
            where = "option %s, line %d (%s)" % (o["id"], i + 1, line.get("label", "?"))
            if line.get("nature") not in NATURES:
                raise InputError("%s: nature must be one of %s" % (where, ", ".join(NATURES)))
            if line.get("source") not in SOURCES:
                raise InputError("%s: source D, B or A" % where)
            if line["source"] == "B" and not str(line.get("ref", "")).startswith("http"):
                raise InputError("%s: a B source needs a link in 'ref'" % where)
            amounts = line.get("amounts")
            if not isinstance(amounts, list) or len(amounts) != horizon:
                raise InputError("%s: 'amounts' needs %d values" % (where, horizon))
            if any(number(v, where) < 0 for v in amounts):
                raise InputError("%s: amounts are positive (the nature gives the sign)" % where)
            if line["nature"] == "revenue":
                if not 0 <= number(line.get("margin_rate"), where + ", margin_rate") <= 1:
                    raise InputError("%s: margin_rate between 0 and 1" % where)
    down = dict(DOWNSIDE, **(spec.get("downside") or {}))
    if not 0 <= number(down["benefit_factor"], "downside.benefit_factor") <= 1:
        raise InputError("downside.benefit_factor: between 0 and 1")
    if number(down["cost_factor"], "downside.cost_factor") < 1:
        raise InputError("downside.cost_factor: at least 1")
    d = down["delay_years"]
    if not isinstance(d, int) or d < 0:
        raise InputError("downside.delay_years: integer, zero or more")
    return down


def series(option, horizon, scenario=None):
    ebitda, cash, spend, risk = ([0.0] * horizon for _ in range(4))
    for line in option["lines"]:
        nature = line["nature"]
        m = [float(v) for v in line["amounts"]]
        if scenario:
            if nature in BENEFITS:
                d = min(scenario["delay_years"], horizon)
                m = ([0.0] * d + m)[:horizon]
                m = [v * scenario["benefit_factor"] for v in m]
            elif nature in COSTS or nature == "loss":
                m = [v * scenario["cost_factor"] for v in m]
        for y, v in enumerate(m):
            if nature == "revenue":
                v *= line["margin_rate"]
            if nature in BENEFITS:
                ebitda[y] += v
                cash[y] += v
            elif nature == "capex":
                cash[y] -= v
                spend[y] += v
            elif nature == "avoided_risk":
                risk[y] += v
            else:
                ebitda[y] -= v
                cash[y] -= v
                if nature != "loss":
                    spend[y] += v
    return ebitda, cash, spend, risk


def npv(flows, rate):
    return sum(f / (1 + rate) ** (y + 1) for y, f in enumerate(flows))


def payback(flows):
    """Years to recover the hole: last time the cumulative gets back to zero or more.
    0 if the cumulative is never negative, None if it ends negative."""
    total, back = 0.0, 0.0
    for y, f in enumerate(flows):
        before, total = total, total + f
        if before < 0 <= total:
            back = y + (-before / f)
    return None if total < 0 else back


def measures(option, horizon, rate, scenario=None):
    ebitda, cash, spend, risk = series(option, horizon, scenario)
    total, low = 0.0, 0.0
    for f in cash:
        total += f
        low = min(low, total)
    return {"ebitda": ebitda, "cash": cash, "spend": spend, "avoided_risk": risk,
            "ebitda_short": sum(ebitda[:1]), "ebitda_long": sum(ebitda[1:]),
            "cash_total": total, "cash_need": -low, "npv": npv(cash, rate),
            "payback": payback(cash)}


def assumption_share(option):
    total = assumed = 0.0
    for line in option["lines"]:
        weight = sum(line["amounts"]) * (line["margin_rate"] if line["nature"] == "revenue" else 1)
        total += weight
        if line["source"] == "A":
            assumed += weight
    return assumed / total if total else 0.0


def analyse(spec):
    down = validate(spec)
    horizon, rate = spec["horizon"], spec["discount_rate"]["value"]
    budget = spec["budget"]
    baseline = (spec.get("ebitda_baseline") or {}).get("value")
    results = []
    for o in spec["options"]:
        c = measures(o, horizon, rate)
        # The downside of "do nothing" worsens its losses by the same factor.
        p = measures(o, horizon, rate, down)
        year1 = c["spend"][0]
        if budget["status"] in ("approved", "partial"):
            gap = max(0.0, year1 - budget["year1_amount"])
        elif year1 > 0:
            gap = year1
        else:
            gap = 0.0
        alerts = []
        share = assumption_share(o)
        if o.get("type") != "do_nothing":
            if gap > 0:
                alerts.append("Year 1 funding gap: %s (budget status: %s)." % (fmt(gap), budget["status"]))
            if p["npv"] < 0:
                alerts.append("Negative downside NPV (%s)." % fmt(p["npv"]))
        if share > ASSUMPTION_THRESHOLD:
            alerts.append("Rests %.0f%% on assumptions." % (share * 100))
        results.append({"id": o["id"], "name": o.get("name", o["id"]), "type": o.get("type", "option"),
                        "central": c, "downside": p, "year1_spend": year1,
                        "year1_gap": gap, "assumption_share": share, "alerts": alerts,
                        "ebitda_y1_pct": (c["ebitda"][0] / baseline) if baseline else None})
    nothing = next(r for r in results if r["type"] == "do_nothing")
    for r in results:
        for s in ("central", "downside"):
            r[s]["npv_vs_nothing"] = r[s]["npv"] - nothing[s]["npv"]
    return {"company": spec.get("company", ""), "unit": spec.get("unit", ""),
            "horizon": horizon, "rate": rate, "budget": budget, "downside": down, "options": results}


def fmt(v):
    s = "{:,.0f}".format(v)
    return "0" if s == "-0" else s


def payback_text(v):
    if v is None:
        return "never within horizon"
    if v == 0:
        return "n/a (cash never negative)"
    return "%.1f years" % v


def report(r):
    n = r["horizon"]
    L = ["# Financials %s" % r["company"], "",
         "Unit: %s. Horizon: %d years. Rate: %.1f%%. Pre-tax, excluding working capital."
         % (r["unit"] or "not specified", n, r["rate"] * 100),
         "Downside: benefits x%s, costs and losses x%s, benefits delayed %d year(s). Budget: %s."
         % (r["downside"]["benefit_factor"], r["downside"]["cost_factor"],
            r["downside"]["delay_years"], r["budget"]["status"]), "",
         "## Comparison", "",
         "| Option | NPV | Downside NPV | vs do nothing | Payback | Cash need | Year 1 funding gap | Assumption share |",
         "| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |"]
    for o in r["options"]:
        c = o["central"]
        L.append("| %s. %s | %s | %s | %s | %s | %s | %s | %.0f%% |" % (
            o["id"], o["name"], fmt(c["npv"]), fmt(o["downside"]["npv"]), fmt(c["npv_vs_nothing"]),
            payback_text(c["payback"]), fmt(c["cash_need"]), fmt(o["year1_gap"]),
            o["assumption_share"] * 100))
    years = " | ".join("Y%d" % (y + 1) for y in range(n))
    L += ["", "## EBITDA impact by year", "", "| Option, scenario | %s |" % years,
          "| --- |" + " ---: |" * n]
    for o in r["options"]:
        for s in ("central", "downside"):
            L.append("| %s, %s | %s |" % (o["id"], s, " | ".join(fmt(v) for v in o[s]["ebitda"])))
    for o in r["options"]:
        c = o["central"]
        L += ["", "## %s. %s" % (o["id"], o["name"]),
              "- Short-term EBITDA (year 1): %s%s. Long term (later years): %s." % (
                  fmt(c["ebitda_short"]),
                  ", i.e. %.1f%% of baseline EBITDA" % (o["ebitda_y1_pct"] * 100)
                  if o["ebitda_y1_pct"] is not None else "", fmt(c["ebitda_long"])),
              "- Cash flows: %s (total %s)." % (" / ".join(fmt(v) for v in c["cash"]), fmt(c["cash_total"]))]
        if sum(c["avoided_risk"]):
            L.append("- Avoided risk, outside EBITDA and NPV: %s over the horizon." % fmt(sum(c["avoided_risk"])))
        L += ["- Alert: %s" % a for a in o["alerts"]]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Financial calculator for the Data & AI executive committee")
    ap.add_argument("input")
    ap.add_argument("--out")
    ap.add_argument("--json", dest="json_out")
    a = ap.parse_args(argv)
    try:
        with open(a.input, encoding="utf-8") as fh:
            r = analyse(json.load(fh))
    except (OSError, ValueError, InputError, TypeError, KeyError, AttributeError) as e:
        print("invalid input: %s" % e, file=sys.stderr)
        return 2
    text = report(r)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8") as fh:
            json.dump(r, fh, ensure_ascii=False, indent=2)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
