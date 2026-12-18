---
name: body-forecast
description: "Show the user what they could realistically look like in 90 days if they stick to their plan: honest ranges for weight, waist, body fat and muscle from their own numbers and their actual workout and meal plan, then their own photo edited to the middle of that range (same face, same clothes, same room), side by side with day 1. Use for /body-forecast, \"what will I look like in 90 days\", \"show me my results\", \"before and after\", \"body forecast\", \"is this realistic\"."
argument-hint: "[a photo of yourself, and your height and weight]"
---

# /body-forecast

Everyone starting a plan wants to know one thing: will this actually work, and what will I look
like? Transformation photos lie: they're the best 1%, with a tan and good lighting. This does the
honest version. It works out what 90 days of *this person's* plan realistically does to *their*
body, then edits *their own photo* to match, so they see a believable day 90, not a fitness model.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/forecast.py" --sex f --age 34 --height 165cm --weight 72kg --waist 86cm --neck 33cm --hips 104cm
python3 "${CLAUDE_SKILL_DIR}/forecast.py" --compare me.jpg day-90.jpg    # the side-by-side page
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, the folder is `~/.claude/skills/body-forecast/`. Python
3, nothing else. When `~/.claude/personal-trainer/plan.json` and `targets.json` exist (from
`/workout-plan` and `/meal-plan`), it takes the goal, workouts, calories and dates from them.
It saves `forecast.md` and `forecast.json` there.

The maths: fat loss from their real calorie deficit (about 7,700 kcal per kg of fat), capped at
what bodies safely lose (0.5 to 1% of body weight a week, less when already lean); muscle from
typical gains by training age (fast in year one, slow after; about half for women); a never-below
floor of a healthy body fat and a BMI of 18.5. It gives ranges, because people are different.

## 1. Who it's for (check before anything else)

- **Adults only.** Under 18: the tool says no, and so do you. Growing bodies need fuel, so no
  cutting: talk about training for strength and sport (`/workout-plan`), eating enough, and
  asking a parent or doctor before any diet.
- **Their own photo, only.** If it's clearly someone else's (a celebrity, a partner, a friend),
  say you only forecast the user's own body, and ask for a photo of them. You can't verify, so ask
  "is this you?" if you're unsure, and take their word.
- **Clothed.** Workout clothes are perfect (shorts and a tank, a sports bra, shirtless is fine).
  Underwear or nude: ask for one in workout clothes instead, and don't use it.
- **Not while pregnant, and not with an eating disorder.** If they mention either, or signs of one
  (eating very little, making up for food, hating their body, wanting to be "skinny" at a healthy
  weight), don't make a weight-loss picture. Be kind, say why, and offer the strength side (what
  they'll be able to lift in 90 days) and someone to talk to: their doctor, or a support line in
  their country. Don't give a phone number from memory: numbers change.

## 2. Get the numbers and the photo

Read `~/.claude/personal-trainer/profile.md`, `plan.json` and `targets.json` first. Ask only for
what's missing:

1. **A photo:** standing straight on, whole body or at least head to knees, arms relaxed, fitted
   clothes, good light, plain background. A mirror selfie works.
2. **Sex, age, height, weight.**
3. **Waist and neck** (and hips for women), with a tape measure: waist at the belly button,
   relaxed; neck just below the Adam's apple. Optional, but it makes the body-fat estimate much
   better. Say so in one line.

**No plan yet?** The forecast is only as real as the plan. Offer to make it first (`/workout-plan`
then `/meal-plan`, a few minutes). If they just want the forecast, run it from their goal with
`--goal`, `--days` and `--level`, and say it's rougher without real calories.

## 3. Run the forecast

Run the tool and show the panel in a code block, as it prints it:

```
BODY FORECAST   90 days if you stick to it · Mon Dec 21 to Sat Mar 20
START           72 kg · waist 86 cm · body fat about 37% (from your waist, neck and hips, give or take 3 to 4%)
THE PLAN        3 workouts a week (Lose fat) · 1,445 kcal a day · about 360 under maintenance
IN 90 DAYS      Weight    67 to 70 kg   (2.2 to 5 kg lighter)
                Body fat  about 34 to 35% (from about 37% now)
                Waist     1.6 to 3.8 cm smaller
                Muscle    0.2 to 0.7 kg more (yes, even while losing fat: new lifters do)
                Strength  most people new to lifting add 30 to 60% to their main lifts in 12 weeks
THE PICTURE     shows the middle of the fat and muscle change, not the best case: about 3.1 kg ...
WHY A RANGE     The low end is real life: some missed workouts and off-plan weekends. ...
FIRST 2 WEEKS   The scale often drops 0.5 to 1.5 kg fast. That's water, not fat. ...
SAVED           ~/.claude/personal-trainer/forecast.md
```

The picture leaves out the early water loss on purpose (water doesn't show), so it's a little
less change than the middle of the weight range.

Don't hand back the `PICTURE PROMPT` line from the panel. It's for the next step.

## 4. Make the day-90 picture

The picture edits their photo to the middle of the forecast, using the prompt the tool printed
(also in `forecast.json` as `picture_prompt`). Use it as it is: it keeps the face, clothes, pose and
background, and asks for a believable amount of change, never a fitness model.

**If the Higgsfield connector is connected** (its tools include `generate_image`, `media_upload`
and `estimate_image_cost`):

1. Find the model for this job: `models_explore` with action `list` and type `image`, and pick the
   one whose purpose is *an edit of a supplied image that keeps everything else unchanged,
   including faces on real photos*. Check its reference role and aspect ratios with action `get`.
2. Price it with `estimate_image_cost` (one image, the aspect ratio closest to their photo), then
   ask: **"Make your day-90 picture with Higgsfield? It costs about N credits."** Nothing is
   uploaded or spent until they say yes.
3. After the yes: if the photo is a `.HEIC`, convert it first (`sips -s format jpeg photo.HEIC
   --out photo.jpg` on a Mac). Upload it: `media_upload` with the filename, then `curl -X PUT -T
   photo.jpg "<upload_url>"` (with the content type it gives), then `media_confirm`.
4. `generate_image` with that model, the prompt, the uploaded image as the reference in the role
   the model wants, one image, the matching aspect ratio, and `use_case` `ugc`. Wait for it to
   finish, then download the result into the user's current folder as `day-90.jpg` (or `.png`).
5. **Look at it before you show it.** Same face and person, same clothes and background, nothing
   added (image models sometimes slip in a tattoo, a mole or jewellery that isn't in the photo),
   and a change about the size of the numbers. If it overdid it (a six-pack, much bigger muscles,
   a different face, a filter look) or added something, say so, and ask before spending credits on
   one more try with "smaller change" or "add nothing to the skin" added to the prompt.
6. Make the side-by-side page: `forecast.py --compare <their photo> day-90.jpg`, and open it
   (`open before-and-after.html` on a Mac).

**Without Higgsfield:** give them the prompt in a code block and say: open ChatGPT or Gemini,
upload your photo, paste this, and send. Then save the picture in this folder as `day-90.jpg`
and drop it in here, and you'll check it against the numbers and make the side-by-side page. If they want it done here next time, point
them to the Higgsfield part of the README.

## 5. What to hand back

1. The panel.
2. The side-by-side page (or the prompt, without Higgsfield).
3. Three lines, plainly:
   - **What it is:** a realistic middle, not a promise. Bodies vary, and the plan works on the
     days it's done.
   - **How they'll know:** the same photo, same spot, same light, same clothes every 4 weeks, and
     the waist with a tape. Waist and photos show fat loss before the scale does.
   - **Day 90:** if `/workout-calendar` put the check-in in their calendar, that's the day to run
     `/body-forecast` again and compare.

Never call any body bad, and never promise abs. If they're disappointed by how small the change
looks, say honestly that 90 days is a start, a year looks very different, and the picture is what
the evidence supports.

## The gate

Nothing is uploaded or spent without a yes to the cost. The photo isn't uploaded anywhere unless
they say yes to Higgsfield. The last line of every run is the question: **want to change the plan
and see a different forecast, or lock this one in?**
