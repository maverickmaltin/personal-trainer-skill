#!/usr/bin/env python3
"""Daily calorie and protein targets, a check of every day in a meal plan, and the grocery list.

  python3 meals.py targets --sex f --age 34 --height 165cm --weight 72kg --goal lose --train-days 3
  python3 meals.py targets --sex m --age 41 --height 5ft10 --weight 205lb --goal muscle --job feet
  python3 meals.py check week.txt
  python3 meals.py foods          # the foods it can count, by aisle

targets: Mifflin-St Jeor for what your body burns, plus your job and your workouts, then a
         sensible deficit or surplus for the goal, protein first, never under a safe floor.
check:   reads a meal plan written like
             ## Day 1 (Mon)
             Breakfast: oats 60g; whey 1 scoop; blueberries 100g; milk 200ml
             Lunch: chicken breast 150g; cooked rice 200g; broccoli 150g; olive oil 1 tbsp
         adds up every day from a built-in table of about 90 common foods (per 100 g, from
         USDA FoodData Central figures; labels vary a little), checks each day against the
         targets, and writes the week's grocery list, summed and grouped by aisle. A food
         that isn't in the table can carry its own label numbers per 100 g:
             protein bar 60g [350/30/35/12]

Saves targets.json, meals.txt and grocery-list.md in ~/.claude/personal-trainer/.
Plain Python 3.9+, nothing to install.
"""
import argparse
import json
import math
import os
import re
import sys
from collections import OrderedDict

HOME = os.path.expanduser(os.environ.get("PT_HOME", "~/.claude/personal-trainer"))

# name | other names | kcal | protein | carbs | fat (per 100 g) | aisle | grams per: each, cup, tbsp, slice, scoop, can
FOODS = """
chicken breast|chicken breasts,chicken,chicken fillet|120|22.5|0|2.6|Meat and fish|each=200
chicken thigh|chicken thighs,boneless chicken thigh|121|19.7|0|4.1|Meat and fish|each=110
lean ground beef|ground beef 90%,extra lean ground beef,lean beef mince,lean mince,90/10 ground beef|176|20|0|10|Meat and fish|
ground beef|beef mince,mince,ground beef 85%,85/15 ground beef|215|18.6|0|15|Meat and fish|
ground turkey|turkey mince,lean ground turkey,93% ground turkey|150|18.7|0|8.3|Meat and fish|
steak|sirloin,sirloin steak,beef steak,lean steak|160|21.5|0|8|Meat and fish|each=225
pork tenderloin|pork loin,pork fillet|120|21|0|3.5|Meat and fish|
salmon|salmon fillet,salmon fillets|208|20.4|0|13.4|Meat and fish|each=150
canned tuna|tuna,tuna in water,tinned tuna|90|20|0|1|Pantry|can=110
white fish|cod,tilapia,cod fillet,white fish fillet,basa,haddock|85|18.5|0|1|Meat and fish|each=150
shrimp|prawns,shrimps|85|20.1|0|0.5|Meat and fish|
deli turkey|turkey slices,sliced turkey,turkey breast slices|104|17|4|1.7|Deli|slice=15
tofu|firm tofu,extra firm tofu|105|11|2|6|Fridge|
tempeh||192|20.3|7.6|10.8|Fridge|
eggs|egg,whole eggs,large eggs|143|12.6|0.7|9.5|Dairy and eggs|each=50
egg whites|liquid egg whites,egg white|52|10.9|0.7|0.2|Dairy and eggs|each=33,cup=243
greek yogurt|nonfat greek yogurt,0% greek yogurt,plain greek yogurt,greek yoghurt,skyr|59|10.2|3.6|0.4|Dairy and eggs|cup=245
greek yogurt 2%|2% greek yogurt,low fat greek yogurt|73|9.9|3.9|2|Dairy and eggs|cup=245
cottage cheese|low fat cottage cheese,2% cottage cheese|84|11|4.3|2.3|Dairy and eggs|cup=226
milk|2% milk,semi-skimmed milk,reduced fat milk|50|3.3|4.8|2|Dairy and eggs|cup=244
whole milk|full fat milk,full-fat milk|61|3.2|4.8|3.3|Dairy and eggs|cup=244
skim milk|skimmed milk,nonfat milk,fat free milk|34|3.4|5|0.1|Dairy and eggs|cup=245
soy milk|unsweetened soy milk,soya milk|33|2.9|1.6|1.6|Dairy and eggs|cup=243
almond milk|unsweetened almond milk|15|0.6|0.3|1.2|Dairy and eggs|cup=240
oat milk||50|1.2|6.7|2.1|Dairy and eggs|cup=240
cheddar|cheddar cheese,cheese,shredded cheese,grated cheese|403|24.9|1.3|33.1|Dairy and eggs|slice=21,cup=113
mozzarella|part-skim mozzarella,light mozzarella|254|24.3|2.8|15.9|Dairy and eggs|cup=112
feta|feta cheese|264|14.2|4.1|21.3|Dairy and eggs|
parmesan|parmesan cheese,parmigiano|392|35.8|3.2|25.8|Dairy and eggs|tbsp=5
butter||717|0.9|0.1|81.1|Dairy and eggs|tbsp=14
whey|whey protein,protein powder,protein shake powder|400|80|8|6|Other|scoop=30
hummus|houmous|166|7.9|14.3|9.6|Deli|tbsp=15
rolled oats|oats,oatmeal,porridge oats,porridge|379|13.2|67.7|6.5|Pantry|cup=81
cooked rice|rice,white rice,cooked white rice,rice cooked|130|2.7|28.2|0.3|Pantry|cup=158
cooked brown rice|brown rice,brown rice cooked|123|2.7|25.6|1|Pantry|cup=195
dry rice|uncooked rice,raw rice,rice uncooked,dry white rice|365|7.1|80|0.7|Pantry|cup=185
cooked pasta|pasta,spaghetti,penne,pasta cooked,cooked spaghetti|158|5.8|30.9|0.9|Pantry|cup=140
dry pasta|uncooked pasta,pasta uncooked,dry spaghetti|371|13|74.7|1.5|Pantry|
cooked quinoa|quinoa,quinoa cooked|120|4.4|21.3|1.9|Pantry|cup=185
potato|potatoes,white potato,white potatoes,baby potatoes|77|2|17.5|0.1|Produce|each=213
sweet potato|sweet potatoes,kumara|86|1.6|20.1|0.1|Produce|each=130
whole wheat bread|wholemeal bread,whole grain bread,bread,toast,wholegrain toast|252|12.4|42.7|3.5|Bakery|slice=32
white bread|white toast|266|7.6|50.6|3.3|Bakery|slice=25
wrap|tortilla,flour tortilla,wraps,tortillas|306|8.2|50.4|7.7|Bakery|each=50
corn tortilla|corn tortillas|218|5.7|44.6|2.9|Bakery|each=26
bagel|bagels|257|10|50.5|1.6|Bakery|each=100
rice cakes|rice cake|387|8.2|81.5|2.8|Pantry|each=9
granola||450|10|64|16|Pantry|cup=110
cooked lentils|lentils|116|9|20.1|0.4|Pantry|cup=198
chickpeas|garbanzo beans,canned chickpeas|164|8.9|27.4|2.6|Pantry|can=240,cup=164
black beans|canned black beans|132|8.9|23.7|0.5|Pantry|can=240,cup=172
kidney beans|canned kidney beans|127|8.7|22.8|0.5|Pantry|can=240,cup=177
banana|bananas|89|1.1|22.8|0.3|Produce|each=118
apple|apples|52|0.3|13.8|0.2|Produce|each=182
blueberries|berries,mixed berries,frozen berries,frozen blueberries|57|0.7|14.5|0.3|Produce|cup=148
strawberries|strawberry|32|0.7|7.7|0.3|Produce|cup=152
raspberries||52|1.2|11.9|0.7|Produce|cup=123
orange|oranges|47|0.9|11.8|0.1|Produce|each=131
grapes||69|0.7|18.1|0.2|Produce|cup=151
avocado|avocados|160|2|8.5|14.7|Produce|each=150
broccoli||34|2.8|6.6|0.4|Produce|cup=91
spinach|baby spinach|23|2.9|3.6|0.4|Produce|cup=30
salad greens|lettuce,mixed greens,salad,romaine,mixed salad|17|1.2|3.3|0.3|Produce|cup=47
bell pepper|pepper,peppers,capsicum,red pepper,bell peppers|31|1|6|0.3|Produce|each=120
onion|onions,red onion|40|1.1|9.3|0.1|Produce|each=110
tomato|tomatoes,cherry tomatoes|18|0.9|3.9|0.2|Produce|each=123,cup=149
cucumber||15|0.7|3.6|0.1|Produce|each=300
carrot|carrots|41|0.9|9.6|0.2|Produce|each=61
zucchini|courgette,zucchinis|17|1.2|3.1|0.3|Produce|each=196
green beans||31|1.8|7|0.2|Produce|cup=100
mushrooms|mushroom|22|3.1|3.3|0.3|Produce|cup=70
cauliflower||25|1.9|5|0.3|Produce|cup=107
asparagus||20|2.2|3.9|0.1|Produce|
kale||35|2.9|4.4|1.5|Produce|cup=21
frozen mixed vegetables|mixed vegetables,frozen vegetables,stir-fry vegetables,frozen veg,stir fry vegetables|65|2.9|13|0.5|Frozen|cup=135
canned tomatoes|diced tomatoes,tinned tomatoes,crushed tomatoes,chopped tomatoes|21|0.8|4.1|0.1|Pantry|can=400
garlic|garlic clove,garlic cloves|149|6.4|33|0.5|Produce|each=3
salsa||36|1.5|7|0.2|Pantry|tbsp=16
olive oil|oil,cooking oil,avocado oil|884|0|0|100|Pantry|tbsp=13.5
peanut butter||588|25|20|50|Pantry|tbsp=16
almond butter||614|21|19|56|Pantry|tbsp=16
almonds|nuts,mixed nuts|579|21.2|21.6|49.9|Pantry|each=1.2,cup=143
walnuts||654|15.2|13.7|65.2|Pantry|cup=100
chia seeds|chia|486|16.5|42.1|30.7|Pantry|tbsp=12
dark chocolate||598|7.8|45.9|42.6|Pantry|each=10
honey||304|0.3|82.4|0|Pantry|tbsp=21
maple syrup||260|0|67|0.1|Pantry|tbsp=20
soy sauce|soya sauce,tamari|53|8.1|4.9|0.6|Pantry|tbsp=16
"""
# what you buy when the plan says "cooked": grams cooked per gram dry
BUY_AS = {"cooked rice": ("White rice (dry)", 2.9), "cooked brown rice": ("Brown rice (dry)", 2.7),
          "cooked pasta": ("Pasta (dry)", 2.3), "cooked quinoa": ("Quinoa (dry)", 2.7),
          "cooked lentils": ("Lentils (dry, or 1 can per 240 g cooked)", 2.5)}
UNIT_G = {"g": 1, "gram": 1, "grams": 1, "kg": 1000, "oz": 28.35, "ounce": 28.35, "ounces": 28.35,
          "lb": 453.6, "lbs": 453.6, "pound": 453.6, "pounds": 453.6, "ml": 1, "l": 1000, "litre": 1000, "liter": 1000}
COUNT_UNITS = {"each": "each", "x": "each", "whole": "each", "large": "each", "medium": "each", "small": "each",
               "clove": "each", "cloves": "each", "fillet": "each", "fillets": "each", "breast": "each", "breasts": "each",
               "cup": "cup", "cups": "cup", "tbsp": "tbsp", "tablespoon": "tbsp", "tablespoons": "tbsp", "tsp": "tsp",
               "teaspoon": "tsp", "teaspoons": "tsp", "slice": "slice", "slices": "slice", "scoop": "scoop",
               "scoops": "scoop", "can": "can", "cans": "can", "tin": "can", "tins": "can", "handful": "handful"}
FRACTIONS = {"½": 0.5, "¼": 0.25, "¾": 0.75, "⅓": 1 / 3, "⅔": 2 / 3}
AISLES = ["Produce", "Meat and fish", "Deli", "Dairy and eggs", "Fridge", "Bakery", "Frozen", "Pantry", "Other"]


def load_foods():
    foods, index = {}, []
    for line in FOODS.strip().splitlines():
        parts = line.split("|")
        name, alts, kcal, p, c, f, aisle = parts[:7]
        units = {}
        for u in (parts[7].split(",") if len(parts) > 7 and parts[7] else []):
            k, v = u.split("=")
            units[k] = float(v)
        foods[name] = {"name": name, "kcal": float(kcal), "p": float(p), "c": float(c), "f": float(f),
                       "aisle": aisle, "units": units}
        for alias in [name] + [x for x in alts.split(",") if x]:
            index.append((alias.lower(), name))
    index.sort(key=lambda x: -len(x[0]))  # longest names first, so "brown rice" beats "rice"
    return foods, index


def num(text):
    text = text.strip()
    for k, v in FRACTIONS.items():
        if k in text:
            whole = text.replace(k, "").strip()
            return (float(whole) if whole else 0) + v
    if "/" in text:
        a, b = text.split("/", 1)
        return float(a) / float(b)
    return float(text)


QTY = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?(?:\s*/\s*\d+)?|\d*\s*[½¼¾⅓⅔])\s*([a-zA-Z]+)?\b")


def parse_item(raw, foods, index):
    """'chicken breast 150g' -> (food, grams, note). Unknown foods may carry [kcal/p/c/f per 100 g]."""
    text = raw.strip().strip(".")
    custom = None
    m = re.search(r"\[(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)\]", text)
    if m:
        custom = [float(x) for x in m.groups()]
        text = (text[:m.start()] + text[m.end():]).strip()
    low = text.lower()
    # numbers that are part of the food's name ("2% milk", "90/10 ground beef") aren't amounts
    low = re.sub(r"\b(\d+(?:\.\d+)?)%", lambda m: "pct" + m.group(1).replace(".", "p"), low)
    low = re.sub(r"\b(\d{2})/(\d{1,2})\b", r"r\1x\2", low)
    qty, unit, qspan = None, None, None
    for q in QTY.finditer(low):
        word = (q.group(2) or "").lower()
        if word and word not in UNIT_G and word not in COUNT_UNITS:
            # "2 eggs": the number counts the food itself
            qty, unit, qspan = num(q.group(1)), "each", (q.start(1), q.end(1))
        else:
            qty, unit, qspan = num(q.group(1)), (word or "each"), q.span()
        break
    name_part = (low[:qspan[0]] + " " + low[qspan[1]:]) if qspan else low
    name_part = re.sub(r"pct(\d+)p?(\d*)", lambda m: m.group(1) + ("." + m.group(2) if m.group(2) else "") + "%", name_part)
    name_part = re.sub(r"\br(\d{2})x(\d{1,2})\b", r"\1/\2", name_part)
    name_part = re.sub(r"\b(of|a|an|cooked weight|raw weight|raw|fresh|plain|unsweetened|light)\b", " ", name_part)
    name_part = re.sub(r"\s+", " ", name_part).strip(" ,-")
    food = None
    if custom is None:
        for alias, fname in index:
            if re.search(r"(?<![a-z])" + re.escape(alias) + r"(?![a-z])", name_part):
                food = foods[fname]
                break
        if food is None:
            return None, 0, "unknown"
    else:
        food = {"name": name_part or text, "kcal": custom[0], "p": custom[1], "c": custom[2], "f": custom[3],
                "aisle": "Other", "units": {}}
    if qty is None:
        qty, unit = 1, "each"
    if unit in UNIT_G:
        grams = qty * UNIT_G[unit]
        if unit in ("ml", "l", "litre", "liter") and food["name"] in ("olive oil",):
            grams *= 0.92
    else:
        kind = COUNT_UNITS.get(unit, unit)
        u = food["units"]
        if kind == "tsp":
            grams = qty * u.get("tbsp", 15) / 3
        elif kind == "handful":
            grams = qty * 30
        elif kind in u:
            grams = qty * u[kind]
        elif kind == "tbsp":
            grams = qty * 15
        else:
            return food, 0, "no grams"
    return food, grams, None


def read_plan(path, foods, index):
    days, unknown = OrderedDict(), []
    current = None
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        h = re.match(r"^#+\s*(.+)$", line)
        if h:
            current = h.group(1).strip()
            days[current] = []
            continue
        if current is None:
            current = "Day 1"
            days[current] = []
        meal, _, items = line.partition(":")
        if not items:
            meal, items = "Meal", line
        for raw in re.split(r";|\s\+\s", items):
            if not raw.strip():
                continue
            food, grams, err = parse_item(raw, foods, index)
            if err == "unknown":
                unknown.append("%s: \"%s\" isn't in the food table. Add its label numbers per 100 g, like [kcal/protein/carbs/fat]" % (current, raw.strip()))
                continue
            if err:
                unknown.append("%s: \"%s\" has no amount I can weigh. Write it in grams" % (current, raw.strip()))
                continue
            days[current].append({"meal": meal.strip(), "food": food, "grams": grams})
    return days, unknown


def totals(items):
    t = {"kcal": 0.0, "p": 0.0, "c": 0.0, "f": 0.0}
    for it in items:
        for k in t:
            t[k] += it["food"][k] * it["grams"] / 100
    return t


def mifflin(sex, kg, cm, age):
    return 10 * kg + 6.25 * cm - 5 * age + (5 if sex == "m" else -161)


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


def r5(x):
    return int(5 * round(x / 5.0))


def plan_defaults(a):
    """Fill the goal, training and units from /workout-plan's plan.json when they weren't given."""
    try:
        plan = json.load(open(os.path.join(a.out, "plan.json")))
    except (OSError, ValueError):
        plan = {}
    used = []
    if a.goal is None:
        a.goal = plan.get("goal") if plan.get("goal") in ("lose", "tone", "muscle", "strength", "fit") else "lose"
        used.append("goal") if plan.get("goal") else None
    if a.train_days is None:
        a.train_days = len(plan.get("days", [])) or 3
        used.append("days") if plan.get("days") else None
    if a.train_minutes is None:
        a.train_minutes = plan.get("minutes") or 45
    if a.level is None:
        a.level = {0: "new", 1: "some", 2: "experienced"}.get(plan.get("level"), "new")
    if a.units is None and plan.get("units") in ("kg", "lb") and plan.get("units") == "lb":
        a.units = "lb"
    return plan


def cmd_targets(a):
    plan_defaults(a)
    sex = "m" if a.sex.lower().startswith("m") else "f"
    cm = parse_height(a.height)
    kg, units = parse_weight(a.weight)
    units = a.units or units
    age = a.age
    bmi = kg / (cm / 100) ** 2
    bmr = mifflin(sex, kg, cm, age)
    base = {"desk": 1.2, "feet": 1.35, "physical": 1.5}[a.job]
    bump = min(0.3, a.train_days * 0.035 * (a.train_minutes / 45.0))
    tdee = bmr * (base + bump)
    goal = a.goal
    notes = []
    if goal == "muscle" and bmi >= 27:
        goal = "recomp"
        notes.append("Building muscle while losing a little fat (BMI %.0f): eating a bit under maintenance does both for most people." % bmi)
    if goal == "tone":
        goal = "recomp"
    floor = 1500 if sex == "m" else 1200
    if age < 18 and goal in ("lose", "recomp"):
        goal = "maintain"
        notes.append("Under 18: no deficit. Eat enough to grow and train; talk to a doctor before dieting.")
    if bmi < 18.5 and goal in ("lose", "recomp"):
        goal = "maintain"
        notes.append("BMI %.1f is already under the healthy range, so this plan doesn't cut calories." % bmi)
    if goal == "lose":
        pct = 0.15 if a.pace == "gentle" else 0.20
        deficit = min(tdee * pct, 750, kg * 11)  # never faster than about 1% of body weight a week
        cal = tdee - deficit
    elif goal == "recomp":
        cal = tdee * 0.9
    elif goal == "muscle":
        cal = tdee + min(tdee * (0.1 if a.level == "new" else 0.05), 350)
    elif goal == "strength":
        cal = tdee * 1.05
    else:
        cal = tdee
    if cal < max(floor, bmr * 0.95) and goal in ("lose", "recomp"):
        cal = max(floor, bmr * 0.95)
        notes.append("Held at %d kcal, the safe floor. More walking speeds things up better than eating less." % r5(cal))
    healthy = 25 * (cm / 100) ** 2
    ref = kg if kg <= healthy else healthy + 0.4 * (kg - healthy)  # adjusted weight, so protein isn't sky-high
    per_kg = {"lose": 1.8, "recomp": 1.8, "muscle": 1.8, "strength": 1.7}.get(goal, 1.6)
    protein = r5(ref * per_kg)
    fat = max(r5(cal * 0.28 / 9), r5(ref * 0.6))
    carbs = max(0, r5((cal - protein * 4 - fat * 9) / 4))
    cal = r5(protein * 4 + fat * 9 + carbs * 4)
    weekly = (tdee - cal) * 7 / 7700
    water = "%.1f litres" % (kg * 0.033) if units == "kg" else "%d oz (half your weight in pounds)" % round(kg / 0.4536 / 2)
    split = {"Breakfast": 0.25, "Lunch": 0.3, "Snack": 0.15, "Dinner": 0.3}
    t = {"made_for": {"sex": sex, "age": age, "height_cm": round(cm, 1), "weight_kg": round(kg, 1), "goal": a.goal},
         "units": units, "bmr": round(bmr), "maintenance": r5(tdee), "calories": cal, "protein": protein,
         "carbs": carbs, "fat": fat, "fiber": int(round(cal / 1000 * 14)), "goal": goal,
         "per_meal": {k: {"calories": r5(cal * v), "protein": r5(protein * v)} for k, v in split.items()}}
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "targets.json"), "w") as f:
        json.dump(t, f, indent=2)
    show_w = ("%.0f lb" % (kg / 0.4536)) if units == "lb" else ("%.0f kg" % kg)
    pace = ""
    if goal in ("lose", "recomp") and weekly > 0:
        pace = " · about %s a week" % (("%.1f lb" % (weekly / 0.4536)) if units == "lb" else ("%.2f kg" % weekly).rstrip("0").rstrip("."))
    out = [
        "YOUR TARGETS   %s, %d, %s · %s" % ("man" if sex == "m" else "woman", age, show_w, {"lose": "lose fat", "recomp": "lose fat and build muscle", "muscle": "build muscle", "strength": "get stronger", "maintain": "stay the same"}.get(goal, goal)),
        "MAINTENANCE    about %s kcal a day (what you burn now, work and workouts included)" % format(r5(tdee), ","),
        "EAT            %s kcal a day%s" % (format(cal, ","), pace),
        "PROTEIN        %d g   (the one to hit every day)" % protein,
        "CARBS / FAT    %d g / %d g" % (carbs, fat),
        "FIBER          %d g or more · WATER about %s" % (t["fiber"], water),
        "PER MEAL       " + " · ".join("%s %d kcal, %d g protein" % (k, v["calories"], v["protein"]) for k, v in t["per_meal"].items()),
    ]
    out += ["NOTE           " + n for n in notes]
    out.append("SAVED          %s" % os.path.join(a.out, "targets.json").replace(os.path.expanduser("~"), "~"))
    print("\n".join(out))


def fmt_amount(food_name, grams, units, foods):
    f = foods.get(food_name, {"units": {}})
    u = f["units"]
    lb = "  (about %.1f lb)" % (grams / 453.6) if units == "lb" and grams >= 225 else ""
    if "each" in u and food_name in ("eggs", "banana", "apple", "avocado", "orange", "bell pepper", "onion", "bagel",
                                      "wrap", "corn tortilla", "cucumber", "zucchini", "sweet potato", "potato", "carrot",
                                      "egg whites", "garlic", "chicken breast", "salmon", "white fish", "steak"):
        n = int(math.ceil(grams / u["each"] - 0.15))
        word = {"eggs": "eggs", "garlic": "cloves", "egg whites": "egg whites (or %d ml liquid)" % round(grams)}.get(food_name, "")
        if food_name in ("chicken breast", "salmon", "white fish", "steak", "potato", "sweet potato"):
            return "%s (%d)%s" % (fmt_g(grams), n, lb)
        return "%d %s" % (n, word) if word else "%d" % n
    if "slice" in u and food_name in ("whole wheat bread", "white bread"):
        n = int(math.ceil(grams / u["slice"]))
        return "%d slices (%s)" % (n, "1 loaf" if n <= 20 else "%d loaves" % math.ceil(n / 20.0))
    if "can" in u:
        n = int(math.ceil(grams / u["can"] - 0.1))
        return "%d can%s" % (n, "" if n == 1 else "s")
    if "scoop" in u:
        n = int(round(grams / u["scoop"]))
        return "%d scoop%s (%s)" % (n, "" if n == 1 else "s", fmt_g(grams))
    if food_name in ("milk", "whole milk", "skim milk", "soy milk", "almond milk", "oat milk"):
        return ("%.1f litres" % (grams / 1000)) if grams >= 1000 else "%d ml" % r5(grams)
    return fmt_g(grams) + lb


def fmt_g(g):
    if g >= 1000:
        return ("%.2f kg" % (g / 1000)).replace(".00 kg", " kg").rstrip("0") if g % 1000 else "%d kg" % (g / 1000)
    return "%d g" % (10 * round(g / 10.0) if g >= 30 else max(1, round(g)))


def cmd_check(a):
    foods, index = load_foods()
    tpath = a.targets or os.path.join(a.out, "targets.json")
    tg = json.load(open(tpath)) if os.path.exists(tpath) else None
    days, unknown = read_plan(a.plan, foods, index)
    if not days:
        sys.exit("No days found. Start each day with a line like: ## Day 1 (Mon)")
    units = (tg or {}).get("units", "kg")
    out = []
    if tg:
        out.append("MEAL PLAN CHECK   target %s kcal · %d g protein · %d g carbs · %d g fat"
                   % (format(tg["calories"], ","), tg["protein"], tg["carbs"], tg["fat"]))
    else:
        out.append("MEAL PLAN CHECK   (no targets.json yet: run `meals.py targets` first for the day-by-day check)")
    passed = 0
    rows = []
    for day, items in days.items():
        t = totals(items)
        verdict = ""
        if tg:
            off = (t["kcal"] - tg["calories"]) / tg["calories"]
            fails = []
            if abs(off) > 0.08:
                fails.append("%d%% %s on calories" % (round(abs(off) * 100), "over" if off > 0 else "under"))
            if t["p"] < tg["protein"] * 0.92:
                fails.append("protein short by %d g" % round(tg["protein"] - t["p"]))
            verdict = "OK" if not fails else "FIX: " + ", ".join(fails)
            passed += 0 if fails else 1
        if tg:
            per = tg.get("per_meal", {})
            meals = OrderedDict()
            for it in items:
                meals.setdefault(it["meal"], []).append(it)
            low = []
            for meal, its in meals.items():
                if "snack" in meal.lower():
                    continue
                want = per.get(meal.title(), {}).get("protein") or tg["protein"] * 0.25
                got = totals(its)["p"]
                if got < want * 0.5:
                    low.append("%s %d g" % (meal.lower(), got))
            if low:
                verdict += " · low protein at " + ", ".join(low)
        rows.append((day, t, verdict))
        out.append("%-16s %5s kcal  %3d P  %3d C  %3d F   %s" % (day[:16], format(int(round(t["kcal"])), ","), t["p"], t["c"], t["f"], verdict))
    if tg:
        out.append("RESULT         %d of %d days on target (calories within 8%%, protein at least 92%%)" % (passed, len(days)))
    for u in unknown:
        out.append("NOT COUNTED    " + u + ".")

    # grocery list
    need = OrderedDict()
    for items in days.values():
        for it in items:
            name = it["food"]["name"]
            grams = it["grams"]
            aisle = it["food"]["aisle"]
            key = name
            if name in BUY_AS:
                key, factor = BUY_AS[name]
                grams = grams / factor
                aisle = "Pantry"
            if key not in need:
                need[key] = {"grams": 0.0, "aisle": aisle, "food": name if name not in BUY_AS else None}
            need[key]["grams"] += grams
    lines = ["# Grocery list", "", "For the %d days in your meal plan. Amounts are rounded up to what you'd buy." % len(days), ""]
    out.append("")
    out.append("GROCERY LIST   %d days" % len(days))
    for aisle in AISLES:
        items = [(k, v) for k, v in need.items() if v["aisle"] == aisle]
        if not items:
            continue
        out.append(aisle.upper())
        lines.append("## " + aisle)
        for k, v in sorted(items, key=lambda kv: kv[0]):
            amount = fmt_amount(v["food"], v["grams"], units, foods) if v["food"] else fmt_g(v["grams"])
            label = k[0].upper() + k[1:]
            out.append("  %-34s %s" % (label, amount))
            lines.append("- [ ] %s: %s" % (label, amount))
        lines.append("")
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "grocery-list.md"), "w") as f:
        f.write("\n".join(lines))
    if os.path.abspath(a.plan) != os.path.abspath(os.path.join(a.out, "meals.txt")):
        with open(a.plan, encoding="utf-8") as src, open(os.path.join(a.out, "meals.txt"), "w", encoding="utf-8") as dst:
            dst.write(src.read())
    out.append("")
    out.append("SAVED          %s and meals.txt" % os.path.join(a.out, "grocery-list.md").replace(os.path.expanduser("~"), "~"))
    print("\n".join(out))


def cmd_foods(a):
    foods, _ = load_foods()
    for aisle in AISLES:
        names = sorted(n for n, f in foods.items() if f["aisle"] == aisle)
        if names:
            print("%-15s %s" % (aisle.upper(), ", ".join(names)))
    print("\nAnything else: add its label numbers per 100 g, like  protein bar 60g [350/30/35/12]")


def main():
    ap = argparse.ArgumentParser(description="Meal targets, a day-by-day check, and the grocery list.")
    sub = ap.add_subparsers(dest="cmd")
    t = sub.add_parser("targets")
    t.add_argument("--sex", required=True)
    t.add_argument("--age", type=int, required=True)
    t.add_argument("--height", required=True, help='"165cm", "5ft10", "1.78m"')
    t.add_argument("--weight", required=True, help='"72kg", "180lb", "12st"')
    t.add_argument("--goal", choices=["lose", "tone", "muscle", "strength", "fit", "maintain"],
                   help="default: the goal in your saved workout plan, or lose")
    t.add_argument("--job", default="desk", choices=["desk", "feet", "physical"], help="desk, on your feet a lot, or physical work")
    t.add_argument("--train-days", type=int, help="default: from your saved workout plan, or 3")
    t.add_argument("--train-minutes", type=int, help="default: from your saved workout plan, or 45")
    t.add_argument("--level", choices=["new", "some", "experienced"], help="default: from your saved workout plan")
    t.add_argument("--pace", default="steady", choices=["steady", "gentle"])
    t.add_argument("--units", choices=["kg", "lb"])
    t.add_argument("--out", default=HOME)
    c = sub.add_parser("check")
    c.add_argument("plan", help="the meal plan file")
    c.add_argument("--targets", help="targets.json (default: the saved one)")
    c.add_argument("--out", default=HOME)
    sub.add_parser("foods", help="the foods it can count, by aisle")
    a = ap.parse_args()
    if a.cmd == "targets":
        cmd_targets(a)
    elif a.cmd == "check":
        cmd_check(a)
    elif a.cmd == "foods":
        cmd_foods(a)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
