---
name: meal-plan
description: "Work out the user's daily calories and protein from their body, job and workouts, write a 7-day meal plan with foods they actually like that hits those numbers every day (each day checked by a calculator, not guessed), and make the grocery list for the week, added up and sorted by aisle. Use for /meal-plan, \"meal plan\", \"what should I eat\", \"grocery list\", \"how many calories\", \"how much protein\", \"meal prep\", \"diet for my workouts\"."
argument-hint: "[anything you don't eat, and how much you like to cook]"
---

# /meal-plan

Most meal plans are a nice-looking list of meals that nobody checked. This one is built the
other way round: first the numbers for this person's body, then meals they'd actually eat, then a
calculator adds up every day and anything that misses gets fixed before they see it. Last, the
grocery list, so the plan turns into food in the fridge.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/meals.py" targets --sex f --age 34 --height 165cm --weight 72kg \
  --goal lose --job desk --train-days 3 --train-minutes 30 --level new
python3 "${CLAUDE_SKILL_DIR}/meals.py" foods            # the foods it can count, by aisle
python3 "${CLAUDE_SKILL_DIR}/meals.py" check week.txt   # adds up every day, writes the grocery list
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, the folder is `~/.claude/skills/meal-plan/`. Python 3,
nothing else. It saves `targets.json`, `meals.txt` and `grocery-list.md` in
`~/.claude/personal-trainer/`.

## 1. Get what's missing, in one message

Read `~/.claude/personal-trainer/profile.md` and `plan.json` first (from `/workout-plan`): the
goal, training days and minutes are usually there. Ask only what's missing, all together:

1. **For the maths:** sex, age, height and weight. Say why: it's what sets the calories.
2. **Their day:** a desk job, on their feet a lot, or physical work.
3. **Food:** anything they don't eat (allergies, vegetarian, halal, dairy-free, foods they hate),
   and three or four meals they already love.
4. **Real life:** how many meals and snacks, and how much cooking they'll do ("I cook Sunday and
   eat leftovers", "10 minutes max").

Add the new answers to `profile.md`.

**Don't cut calories, and don't put numbers on their food,** if they're under 18, pregnant or
breastfeeding, or mention an eating disorder (now or before), skipping meals to make up for
eating, or feeling out of control around food. Say why, kindly. If their goal weight is under a
healthy weight for their height, say so plainly and that you won't plan for it. If they still want
help, give them a simple week of regular meals they like (three meals and a snack or two, nothing
skipped) and the grocery list, with no calorie or protein numbers and no weighing food. Run
`targets --goal maintain` and the check quietly, only to make sure it's enough food. Suggest their
doctor or a dietitian and, for an eating disorder, a support line in their country. Don't give a
phone number from memory: numbers change, and a wrong one is worse than none. If they have
diabetes or kidney disease, make the plan but tell them to check the protein and carbs with their
doctor.

## 2. Work out the targets

Run `meals.py targets` with their numbers. It reads the goal, training days, minutes and level
from `plan.json` itself, so pass those only if there's no plan or they've changed. Use `--units
lb` for pounds people. `--pace gentle` is a smaller deficit for anyone who wants it easier. Read the panel: if there's a `NOTE`, it changed
the goal for a reason (already lean, under 18, BMI over 27 building muscle) and you pass the
reason on in plain words.

## 3. Write the week

Run `meals.py foods` once to see the foods it can count. Then write 7 days to a file in the
user's current folder (`week.txt`), exactly in this shape:

```
## Day 1 (Mon)
Breakfast: greek yogurt 200g; rolled oats 40g; blueberries 100g; honey 1 tsp
Lunch: chicken breast 150g; cooked rice 150g; broccoli 150g; olive oil 1 tsp
Snack: apple; peanut butter 1 tbsp
Dinner: salmon 140g; potato 250g; green beans 150g; butter 5g
```

- Name foods the way `foods` lists them, and give every one an amount: grams, ml, or a count it
  knows (2 eggs, 1 scoop, 1 tbsp, 2 slices, 1 can). Cooked grains as cooked weight ("cooked rice
  150g"); the grocery list turns it into dry weight to buy.
- A food it doesn't have needs its label numbers per 100 g in brackets: `protein bar 60g
  [350/30/35/12]` (kcal/protein/carbs/fat). Don't invent numbers for a branded product: use a
  plain food you know, or ask them to read the label.
- **Protein at every meal,** close to the per-meal numbers in the panel. That's the one that
  matters most when you're training.
- **Their food, not yours.** Build around the meals they said they love, and repeat on purpose:
  the same breakfast most days, and lunches that are leftovers of dinner. Real people eat that
  way, and it keeps the grocery list short.
- Training days and rest days can be the same. Don't overthink it.

## 4. Check it, and fix it until every day passes

Run `meals.py check week.txt`. Every day prints `OK` or `FIX` with the reason. For each `FIX`,
change portions (protein short: more of the protein food; over on calories: less oil, rice or
snacks), and fix anything under `NOT COUNTED`. A day can be OK and still say `low protein at
breakfast`: move some protein there (yogurt, eggs, a scoop of whey). Run it again. **Don't show the plan until every day
says OK.** If one day can't get there without being silly, say which and why.

## 5. What to hand back

1. **The targets panel**, as the tool prints it, in a code block.
2. **The week:** short tables (meal, what's in it, roughly how much), easy to read on a phone:
   one per day, or one for the days that repeat. Then the line from the check: `RESULT  7 of 7
   days on target`.
3. **The grocery list**, by aisle, from `grocery-list.md` (it's saved there with tick boxes).
4. Three lines of how-to: weigh the food for the first week or two, until you can eyeball it.
   Drink about the water in the panel (more on training days). If they're hungry all the time,
   more vegetables and protein first, then tell you, and you'll move the targets up.

Never shame a food choice. Chocolate, takeaway and a drink with friends fit in a plan: work them
in when they ask, and count them like everything else.

## Changing it

"Swap Thursday's dinner", "no fish", "cheaper": change `week.txt`, run the check again, and hand
back the changed days and the new grocery list. If their weight or workouts changed, run
`targets` again first.

## The fine print to keep

The calories are a starting estimate (about ±10% for most people). After 2 to 3 weeks, the scale
and the mirror say whether to adjust: losing nothing, take off about 150 kcal a day; losing more
than 1% of body weight a week, add about 150. Not medical advice.

## The gate

Nothing is ordered or bought: the list is for them. The last line of every run is the question:
**want to swap anything, or is this your week?**
