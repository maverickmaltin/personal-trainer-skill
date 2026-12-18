#!/usr/bin/env python3
"""What 90 days of sticking to the plan could realistically do: weight, body fat, waist and muscle,
as honest ranges, plus the picture prompt that edits your own photo to match the middle of them.

  python3 forecast.py --sex f --age 34 --height 165cm --weight 72kg --waist 86cm
  python3 forecast.py --sex m --age 29 --height 5ft11 --weight 180lb --goal muscle --level new --days 4
  python3 forecast.py --sex m --age 45 --height 178cm --weight 98kg --calories 2100 --maintenance 2700
  python3 forecast.py --compare me.jpg day-90.png      # a side-by-side page of the two pictures

When ~/.claude/personal-trainer/plan.json and targets.json exist (from /workout-plan and
/meal-plan), the goal, workouts, calories and dates come from them, and the flags override.

The ranges come from energy balance (about 7,700 kcal per kg of fat), capped at what bodies
actually lose safely (0.5 to 1% of body weight a week, less when already lean), and typical
muscle gain by training age (a lot in year one, much less after; about half for women). Never
forecasts below a healthy body fat or a BMI of 18.5. Plain Python 3.9+, nothing to install.
"""
import argparse
import json
import math
import os
import re
import sys
from datetime import date, datetime, timedelta

HOME = os.path.expanduser(os.environ.get("PT_HOME", "~/.claude/personal-trainer"))
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
WEEKS = 90 / 7.0
# kg of lean mass in 90 days, for men; women about half
LEAN = {"surplus": {0: (1.2, 2.5), 1: (0.5, 1.2), 2: (0.2, 0.6)},
        "even": {0: (0.6, 1.5), 1: (0.25, 0.75), 2: (0.0, 0.3)},
        "deficit": {0: (0.3, 1.0), 1: (0.0, 0.4), 2: (0.0, 0.2)}}
STRENGTH = {0: "most people new to lifting add 30 to 60% to their main lifts in 12 weeks",
            1: "expect about 10 to 20% more on your main lifts",
            2: "expect a few percent more on your main lifts (3 to 8%): that's real progress at your level"}


def parse_height(text):
    t = text.lower().replace(" ", "")
    m = re.match(r"^(\d+(?:\.\d+)?)cm$", t)
    if m:
        return float(m.group(1))
    m = re.match(r"^(\d)(?:ft|'|foot|feet)(\d{1,2}(?:\.\d+)?)?(?:in|\"|'')?$", t)
    if m:
        return (int(m.group(1)) * 12 + float(m.group(2) or 0)) * 2.54
    m = re.match(r"^(\d+(?:\.\d+)?)m$", t)
    if m:
        return float(m.group(1)) * 100
    v = float(re.sub(r"[^\d.]", "", t))
    return v * 100 if v < 3 else v * 2.54 if v < 90 else v


def parse_weight(text):
    t = text.lower().replace(" ", "")
    v = float(re.sub(r"[^\d.]", "", t))
    if "lb" in t or "pound" in t:
        return v * 0.4536, "lb"
    if "st" in t:
        return v * 6.35, "kg"
    return v, "kg"


def parse_length(text):
    """Waist, neck or hips: '86cm', '34in', '34"'. A bare number under 70 is taken as inches."""
    if not text:
        return None
    t = text.lower().replace(" ", "")
    v = float(re.sub(r"[^\d.]", "", t))
    if "cm" in t:
        return v
    if "in" in t or '"' in t or v < 70:
        return v * 2.54
    return v


def kg_s(kg, units, signed=False):
    v = kg / 0.4536 if units == "lb" else kg
    unit = "lb" if units == "lb" else "kg"
    if abs(v) >= 10:
        return "%d %s" % (round(v), unit)
    return ("%.1f %s" % (v, unit)).replace(".0 ", " ")


def cm_s(cm, units):
    if units == "lb":
        return ("%.1f in" % (cm / 2.54)).replace(".0 ", " ")
    return ("%.1f cm" % cm).replace(".0 ", " ")


def fmt_date(d):
    return "%s %s %d" % (DAYS[d.weekday()], d.strftime("%b"), d.day)


def load(name):
    path = os.path.join(HOME, name)
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return {}


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Your 90-day body forecast</title>
<style>
  body {{ margin: 0; font: 16px/1.45 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
         background: #f4f2ee; color: #1d1d1f; }}
  main {{ max-width: 980px; margin: 0 auto; padding: 32px 20px 48px; }}
  h1 {{ font-size: 28px; margin: 0 0 4px; }}
  .sub {{ color: #6e6e73; margin: 0 0 24px; }}
  .pair {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
  figure {{ margin: 0; background: #fff; border-radius: 14px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,.08); }}
  img {{ display: block; width: 100%; height: auto; }}
  figcaption {{ padding: 12px 16px; font-weight: 600; display: flex; justify-content: space-between; gap: 12px; }}
  figcaption span {{ font-weight: 400; color: #6e6e73; }}
  .nums {{ margin-top: 20px; background: #fff; border-radius: 14px; padding: 18px 20px; display: grid;
          grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 14px; }}
  .nums div b {{ display: block; font-size: 13px; color: #6e6e73; font-weight: 500; }}
  .note {{ color: #6e6e73; font-size: 14px; margin-top: 18px; }}
  @media (max-width: 640px) {{ .pair {{ grid-template-columns: 1fr; }} }}
</style></head>
<body><main>
  <h1>Day 1 and day 90</h1>
  <p class="sub">{plan}</p>
  <div class="pair">
    <figure><img src="{before}" alt="Day 1 photo"><figcaption>Day 1 <span>{start}</span></figcaption></figure>
    <figure><img src="{after}" alt="Day 90 forecast"><figcaption>Day 90, if you stick to it <span>{day90}</span></figcaption></figure>
  </div>
  <div class="nums">{nums}</div>
  <p class="note">The day-90 picture shows the middle of the forecast, not the best case. It's a realistic
  estimate, not a promise: bodies vary, and the plan only works on the days you do it.</p>
</main></body></html>
"""


def compare(before, after, out_dir):
    rec = load("forecast.json") if out_dir == HOME else json.load(open(os.path.join(out_dir, "forecast.json")))
    if not rec:
        sys.exit("Run the forecast first, then --compare.")
    for f in (before, after):
        if not os.path.exists(f):
            sys.exit("Can't find %s" % f)
    folder = os.path.dirname(os.path.abspath(after))
    rel = lambda f: os.path.relpath(os.path.abspath(f), folder).replace(os.sep, "/")
    lb = rec.get("units") == "lb"
    w = lambda kg: ("%d lb" % round(kg / 0.4536)) if lb else ("%.0f kg" % kg if kg >= 10 else "%.1f kg" % kg)
    lo, hi = rec["weight_kg_range"]
    nums = ["<div><b>Weight</b>%s now, %s to %s on day 90</div>" % (w(rec["start_weight_kg"]), w(lo).split(" ")[0], w(hi))]
    if rec.get("waist_smaller_cm_range") and rec["waist_smaller_cm_range"][1] >= 0.5:
        a_, b_ = rec["waist_smaller_cm_range"]
        unit = (lambda c: "%.1f in" % (c / 2.54)) if lb else (lambda c: "%.1f cm" % c)
        nums.append("<div><b>Waist</b>%s to %s smaller</div>" % (unit(a_).split(" ")[0], unit(b_)))
    m_lo, m_hi = rec["muscle_kg_range"]
    if m_hi >= 0.2:
        nums.append("<div><b>Muscle</b>%s to %s more</div>" % (w(m_lo).split(" ")[0] if m_lo >= 0.05 else "0", w(m_hi)))
    nums.append("<div><b>Body fat</b>about %s%% now</div>" % round(rec["start_bodyfat"]))
    page = PAGE.format(plan="%d workouts a week%s" % (rec["workouts_per_week"],
                                                       (" · %s kcal a day" % format(rec["calories"], ",")) if rec.get("calories") else ""),
                       before=rel(before), after=rel(after),
                       start=fmt_date(datetime.strptime(rec["start"], "%Y-%m-%d").date()),
                       day90=fmt_date(datetime.strptime(rec["day90"], "%Y-%m-%d").date()), nums="".join(nums))
    path = os.path.join(folder, "before-and-after.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)
    print("BEFORE/AFTER   %s  (open it in your browser)" % path)


def main():
    ap = argparse.ArgumentParser(description="A 90-day body forecast, as honest ranges.")
    ap.add_argument("--sex")
    ap.add_argument("--age", type=int)
    ap.add_argument("--height", help='"165cm", "5ft10"')
    ap.add_argument("--weight", help='"72kg", "180lb"')
    ap.add_argument("--waist", help="at the belly button, relaxed: '86cm' or '34in'")
    ap.add_argument("--neck", help="just below the Adam's apple")
    ap.add_argument("--hips", help="widest point (women, for the body-fat estimate)")
    ap.add_argument("--bodyfat", type=float, help="if you know it (a DEXA or a smart scale)")
    ap.add_argument("--goal", choices=["lose", "tone", "muscle", "strength", "fit"])
    ap.add_argument("--level", choices=["new", "some", "experienced"])
    ap.add_argument("--days", type=int, help="workouts a week")
    ap.add_argument("--calories", type=int, help="daily calories on the plan")
    ap.add_argument("--maintenance", type=int, help="daily calories that keep weight steady")
    ap.add_argument("--units", choices=["kg", "lb"])
    ap.add_argument("--start", help="day 1 (YYYY-MM-DD)")
    ap.add_argument("--out", default=HOME)
    ap.add_argument("--compare", nargs=2, metavar=("BEFORE", "AFTER"),
                    help="make a side-by-side page from your photo and the day-90 picture")
    a = ap.parse_args()
    if a.compare:
        return compare(a.compare[0], a.compare[1], a.out)

    plan, tg = load("plan.json"), load("targets.json")
    made = tg.get("made_for", {})
    sex = (a.sex or made.get("sex") or "").lower()[:1]
    if sex not in ("m", "f"):
        sys.exit("Need --sex m or --sex f (the body-fat maths differs).")
    age = a.age or made.get("age")
    if not age:
        sys.exit("Need --age.")
    if age < 18:
        print("BODY FORECAST   not for under-18s\n"
              "Bodies are still growing, so a 90-day picture would be a guess, and dieting can hurt growth.\n"
              "Train for strength, sport and fun, eat enough, and talk to a doctor before any weight loss.")
        sys.exit(2)
    cm = parse_height(a.height) if a.height else made.get("height_cm")
    if a.weight:
        kg, wunits = parse_weight(a.weight)
    else:
        kg, wunits = made.get("weight_kg"), None
    if not cm or not kg:
        sys.exit("Need --height and --weight.")
    units = a.units or wunits or tg.get("units") or plan.get("units") or "kg"
    goal = a.goal or plan.get("goal") or {"recomp": "tone", "maintain": "fit"}.get(tg.get("goal"), tg.get("goal")) or "lose"
    level = {"new": 0, "some": 1, "experienced": 2}.get(a.level, plan.get("level", 0))
    days = a.days or len(plan.get("days", [])) or 3
    calories = a.calories or tg.get("calories")
    maint = a.maintenance or tg.get("maintenance")
    start = (datetime.strptime(a.start, "%Y-%m-%d").date() if a.start else
             datetime.strptime(plan["start"], "%Y-%m-%d").date() if plan.get("start") else date.today())
    day90 = start + timedelta(days=89)

    h2 = (cm / 100) ** 2
    bmi = kg / h2
    waist, neck, hips = parse_length(a.waist), parse_length(a.neck), parse_length(a.hips)
    if a.bodyfat:
        bf, how = a.bodyfat, "the number you gave"
    elif waist and neck and (sex == "m" or hips) and waist > neck:
        if sex == "m":
            bf = 495 / (1.0324 - 0.19077 * math.log10(waist - neck) + 0.15456 * math.log10(cm)) - 450
        else:
            bf = 495 / (1.29579 - 0.35004 * math.log10(waist + hips - neck) + 0.22100 * math.log10(cm)) - 450
        how = "from your waist, neck%s, give or take 3 to 4%%" % (" and hips" if sex == "f" else "")
    else:
        bf = 1.2 * bmi + 0.23 * age - 10.8 * (sex == "m") - 5.4
        how = "a rough guess from height, weight and age, give or take 5%; a waist and neck measurement sharpens it"
    bf = max(6.0, min(55.0, bf))
    fat = kg * bf / 100
    lean = kg - fat
    floor = 10.0 if sex == "m" else 18.0
    high_bf = bf >= (25 if sex == "m" else 32)
    lean_bf = bf < (15 if sex == "m" else 23)

    notes = []
    if goal in ("lose", "tone") and bmi < 18.5:
        goal = "fit"
        notes.append("Your BMI is under 18.5, so this forecasts getting fitter and stronger, not losing weight.")
    elif goal == "lose" and bmi < 20:
        goal = "tone"
        notes.append("You're already a healthy weight, so this forecasts toning up (a little more muscle, a little "
                     "less fat) at about the same weight, not weight loss.")
    balance = (calories - maint) if (calories and maint) else None
    if balance is not None:
        state = "surplus" if balance > 100 else "deficit" if balance < -150 else "even"
    else:
        state = {"lose": "deficit", "tone": "deficit", "muscle": "surplus"}.get(goal, "even")
    if goal == "tone" and bmi < 20:
        state = "even"

    # muscle
    lo, hi = LEAN[state][level]
    if state == "deficit" and level == 0 and high_bf:
        lo, hi = 0.5, 1.3  # beginners carrying more fat build muscle while they lose it
    if sex == "f":
        lo, hi = lo * 0.5, hi * 0.5
    dfac = 0.5 if days <= 1 else 0.75 if days == 2 else 1.0
    lean_lo, lean_hi = lo * dfac, hi * dfac

    # fat
    water = (0.0, 0.0)
    if state == "deficit":
        cap_rate = 0.010 if high_bf else 0.005 if lean_bf else 0.008
        if balance is not None:
            pred = -balance * 90 / 7700.0
            fat_lo, fat_hi = 0.55 * pred, 0.9 * pred
        else:
            r = (0.005, 0.009) if high_bf else (0.0025, 0.005) if lean_bf else (0.004, 0.007)
            fat_lo, fat_hi = r[0] * kg * WEEKS, r[1] * kg * WEEKS
        cap = cap_rate * kg * WEEKS
        fat_lo, fat_hi = min(fat_lo, cap), min(fat_hi, cap)
        # never past a healthy floor
        lean_end = lean + lean_hi
        max_loss = max(0.0, fat - floor / 100 * lean_end / (1 - floor / 100))
        max_loss = min(max_loss, max(0.0, kg + lean_lo - 18.5 * h2))
        if fat_hi > max_loss:
            notes.append("Capped so the forecast stays at a healthy body fat (%d%%+) and BMI (18.5+)." % floor)
        fat_lo, fat_hi = min(fat_lo, max_loss), min(fat_hi, max_loss)
        fat_lo, fat_hi = -fat_hi, -fat_lo  # as changes: negative is fat lost
        water = (0.5, 1.5) if fat_hi < -0.5 else (0.0, 0.5)
    elif state == "surplus":
        fat_lo, fat_hi = lean_lo * 0.4, lean_hi * 0.8
    else:
        drop = (0.005, 0.015) if level == 0 else (0.0, 0.01)
        fat_lo, fat_hi = -drop[1] * kg, -drop[0] * kg

    # weight: fat change + muscle change - early water (deficit only); never under a BMI of 18.5
    w_lo = fat_lo + lean_lo - water[1]
    w_hi = fat_hi + lean_hi - water[0]
    lowest = 18.5 * h2 - kg
    if state == "deficit" and w_lo < lowest:
        w_lo = min(lowest, w_hi)
    per_kg = (0.8, 1.1) if sex == "m" else (0.7, 1.0)
    if fat_hi <= 0:
        waist_lo, waist_hi = -fat_lo * per_kg[1], -fat_hi * per_kg[0]  # cm smaller, most and least
        waist_most, waist_least = max(waist_lo, waist_hi), min(waist_lo, waist_hi)
    else:
        waist_most, waist_least = -fat_lo * 0.3, -fat_hi * 0.6
    fat_mid = (fat_lo + fat_hi) / 2
    lean_mid = (lean_lo + lean_hi) / 2
    end_kg_mid = kg + fat_mid + lean_mid - (sum(water) / 2)
    bf_best = 100 * (fat + fat_lo) / (kg + fat_lo + lean_hi - water[1])
    bf_least = 100 * (fat + fat_hi) / (kg + fat_hi + lean_lo - water[0])
    bf_mid = 100 * (fat + fat_mid) / (kg + fat_mid + lean_mid)
    waist_mid = (waist_most + waist_least) / 2

    # what the picture shows (the middle, never the best case)
    loss_pct = -fat_mid / kg * 100
    looks = []
    if fat_mid < 0:
        if loss_pct < 2:
            looks.append("about the same size, just a little tighter around the middle")
        elif loss_pct < 5:
            looks.append("a little leaner: slightly less around the stomach and waist, a touch slimmer face")
        elif loss_pct < 9:
            looks.append("noticeably leaner: a slimmer waist and stomach, a slimmer face and jawline, arms and legs a bit leaner")
        else:
            looks.append("clearly leaner: a much slimmer waist and stomach, a slimmer face and jawline, leaner arms and legs")
    elif fat_mid > 0.5:
        looks.append("a little bigger overall")
    if lean_mid >= 2.0:
        looks.append("visibly more muscle in the shoulders, chest, back and arms")
    elif lean_mid >= 1.2:
        looks.append("a bit more muscle in the shoulders, chest, back and arms")
    elif lean_mid >= 0.6:
        looks.append("slightly firmer shoulders and arms")
    if not looks:
        looks.append("about the same size, a little firmer")
    abs_ok = bf_mid < (13 if sex == "m" else 21)
    abs_txt = "a faint outline of abs is fine" if abs_ok else "no visible six-pack"
    amounts = []
    if fat_mid < -0.3:
        amounts.append("about %s less body fat" % kg_s(-fat_mid, units))
    elif fat_mid > 0.3:
        amounts.append("about %s more weight overall" % kg_s(fat_mid + lean_mid, units))
    if lean_mid >= 0.4:
        amounts.append("about %s more muscle" % kg_s(lean_mid, units))
    waist_bit = (", and the waist about %s smaller" % cm_s(waist_mid, units)) if waist_mid >= 1 else ""
    prompt = ("Edit this photo to show the same person 90 days from now, after sticking to a training plan. "
              "Keep everything else exactly the same: their face and identity, hair, skin and any marks on it "
              "(add nothing new to the skin), the same clothes, pose, background, lighting, camera angle and "
              "image quality. "
              "Change only their body, by a realistic amount: %s. That's %s%s. It should look like a natural, "
              "believable photo of a real person after 3 months of steady training: not a fitness model, %s, "
              "no oiled or airbrushed skin, no filter, no beauty retouching."
              % ("; ".join(looks), " and ".join(amounts) or "a small change", waist_bit, abs_txt))

    goal_name = {"lose": "Lose fat", "tone": "Tone up", "muscle": "Build muscle", "strength": "Get stronger", "fit": "Get fit"}[goal]
    plan_bits = ["%d workout%s a week (%s)" % (days, "" if days == 1 else "s", goal_name)]
    if calories:
        diff = (" · about %s under maintenance" % format(-balance, ",") if balance is not None and balance < -50 else
                " · about %s over maintenance" % format(balance, ",") if balance is not None and balance > 50 else "")
        plan_bits.append("%s kcal a day%s" % (format(calories, ","), diff))
    else:
        plan_bits.append("eating to the goal (run /meal-plan for exact calories and a sharper forecast)")

    def rng(x, y):
        a_, b_ = sorted([x, y])
        return "%s to %s" % (kg_s(a_, units).split(" ")[0], kg_s(b_, units))

    if state == "deficit":
        wline = "%s   (%s lighter)" % (rng(kg + w_lo, kg + w_hi), rng(-w_hi, -w_lo))
    elif w_lo >= 0:
        wline = "%s   (%s heavier)" % (rng(kg + w_lo, kg + w_hi), rng(w_lo, w_hi))
    else:
        wline = "%s   (from %s lighter to %s heavier)" % (rng(kg + w_lo, kg + w_hi), kg_s(-w_lo, units), kg_s(max(0, w_hi), units))
    out = ["BODY FORECAST   90 days if you stick to it · %s to %s" % (fmt_date(start), fmt_date(day90)),
           "START           %s%s · body fat about %d%% (%s)" % (kg_s(kg, units), (" · waist " + cm_s(waist, units)) if waist else "", round(bf), how),
           "THE PLAN        " + " · ".join(plan_bits),
           "IN 90 DAYS      Weight    " + wline,
           "                Body fat  about %s%% (from about %d%% now)" % (("%d" % round(bf_best)) if round(bf_best) == round(bf_least) else
                                                       "%d to %d" % (round(min(bf_best, bf_least)), round(max(bf_best, bf_least))), round(bf))]
    if waist_most >= 0.5:
        out.append("                Waist     %s to %s smaller" % (cm_s(max(0, waist_least), units).split(" ")[0], cm_s(waist_most, units)))
    elif waist_most < 0:
        out.append("                Waist     about the same (up to %s bigger)" % cm_s(-waist_least, units))
    if lean_hi >= 0.2:
        out.append("                Muscle    %s to %s more%s" % (
            kg_s(lean_lo, units).split(" ")[0] if lean_lo >= 0.05 else "0", kg_s(lean_hi, units),
            " (yes, even while losing fat: new lifters do)" if state == "deficit" and level == 0 else ""))
    out.append("                Strength  " + STRENGTH[level])
    out.append("THE PICTURE     shows the middle of the fat and muscle change, not the best case: %s%s" % (" and ".join(amounts) or "a small change", waist_bit))
    out.append("WHY A RANGE     The low end is real life: some missed workouts and off-plan weekends. The high end is nearly every day on plan.")
    if state == "deficit" and water[1] > 0.5:
        out.append("FIRST 2 WEEKS   The scale often drops %s fast. That's water, not fat. Then it slows down: that's normal." % rng(water[0], water[1]))
    for n in notes:
        out.append("NOTE            " + n)

    os.makedirs(a.out, exist_ok=True)
    record = {"made": date.today().isoformat(), "start": start.isoformat(), "day90": day90.isoformat(),
              "start_weight_kg": round(kg, 1), "start_waist_cm": round(waist, 1) if waist else None,
              "start_bodyfat": round(bf, 1), "goal": goal, "workouts_per_week": days, "calories": calories,
              "weight_kg_range": [round(kg + min(w_lo, w_hi), 1), round(kg + max(w_lo, w_hi), 1)],
              "waist_smaller_cm_range": [round(max(0, waist_least), 1), round(waist_most, 1)],
              "muscle_kg_range": [round(lean_lo, 2), round(lean_hi, 2)], "units": units, "picture_prompt": prompt}
    with open(os.path.join(a.out, "forecast.json"), "w") as f:
        json.dump(record, f, indent=2)
    md = ["# Your 90-day body forecast", "", "Made %s. Day 1: %s. Day 90: %s." % (fmt_date(date.today()), fmt_date(start), fmt_date(day90)), "", "```"]
    md += out
    md += ["```", "", "## The picture prompt", "", prompt, ""]
    with open(os.path.join(a.out, "forecast.md"), "w") as f:
        f.write("\n".join(md))
    out.append("SAVED           %s" % os.path.join(a.out, "forecast.md").replace(os.path.expanduser("~"), "~"))
    out.append("")
    out.append("PICTURE PROMPT")
    out.append(prompt)
    print("\n".join(out))


if __name__ == "__main__":
    main()
