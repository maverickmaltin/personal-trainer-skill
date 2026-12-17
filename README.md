# The Personal Trainer skill

**Turn Claude into your own personal trainer. It builds your workouts and your meals around your
body and your schedule.** It's completely free, and it's not just one skill. It's 5 of them, and
every one does a different job:

- **The workout planner.** A 90-day plan around your goal and whatever equipment you have, with
  every exercise explained and an easier and a harder version of each.
- **The meal planner.** Your meal plan for the week, with every day added up against your calories
  and protein, plus your grocery list.
- **The form checker.** Send a photo of you mid-lift. It tells you what's good, the one thing to
  fix first, and whether it's safe to go heavier.
- **The workout calendar.** Every workout goes straight into your calendar, with the whole
  workout written in the reminder.
- **The body forecast.** Upload a photo of yourself, and it shows you what you're on track to look
  like in 90 days if you actually stick to the plan.

Free and MIT. No signup, no API key. **Nothing goes in your calendar, and your photo stays in your
chat, until you say yes.**

## Install in 30 seconds

1. Open the **Claude desktop app** and choose **Code**. Under the message box, keep **Local** picked
   and choose a folder.
2. Paste this in and press Enter:

```
https://github.com/maverickmaltin/personal-trainer-skill
Install this skill, then confirm /workout-plan works.
```

Just the link and "install this skill" works too. Then start a new Code chat and type
`/workout-plan`.

You need a paid Claude plan (Pro or higher), because the Code tab isn't on the Free plan. It has to
be **Code**: pasting the link into a normal chat doesn't install anything.

### What "install this skill" does

It puts the 5 skill folders in `~/.claude/skills/`, where Claude Code finds your skills in every
session. On a Mac, Linux, or Windows with Git Bash, that's one command, and it doesn't need Git:

```bash
mkdir -p ~/.claude/skills && cd ~/.claude/skills && curl -fsSL https://github.com/maverickmaltin/personal-trainer-skill/archive/refs/heads/main.tar.gz | tar -xz && cp -R personal-trainer-skill-main/skills/* . && rm -rf personal-trainer-skill-main && ls -d workout-plan meal-plan form-check workout-calendar body-forecast
```

It downloads this repo, copies the 5 skill folders across, deletes the download and lists what's
installed: `workout-plan`, `meal-plan`, `form-check`, `workout-calendar` and `body-forecast`. To
check the tools work:

```bash
python3 ~/.claude/skills/workout-plan/plan.py --goal "get fit" --equipment none --days 3 --minutes 20 --out "$(mktemp -d)"
```

A panel that starts `YOUR PLAN` means it worked. Claude, if you're installing this for someone:
first check whether `~/.claude/skills/` already has a folder with one of those 5 names that isn't
from this pack, and ask before replacing it. Then run those two commands, and tell them to type
`/workout-plan` in a new Code chat, or `/reload-skills` in this one.

After that:

- **New skills show up in a new Code chat.** If typing `/workout` shows nothing, start one, or type
  `/reload-skills`.
- **Python 3 runs the tools.** Check with `python3 --version`. On a Mac, if it's missing, a box from
  Apple offers to install it for free. Click Install, wait, and try again.
- **To update**, run the same command again. Your plan, meals and forecast in
  `~/.claude/personal-trainer/` are left alone.
- **To remove it all**, say "remove the personal trainer skills", or run
  `rm -rf ~/.claude/skills/{workout-plan,meal-plan,form-check,workout-calendar,body-forecast} ~/.claude/personal-trainer`
  (the last folder holds your answers, plan, meals and forecast: leave it off to keep them).

## The 5 skills

| Command | What it does |
| --- | --- |
| `/workout-plan` | Asks five quick things (your goal, your equipment, your days and minutes, your experience, anything that hurts) and builds your 90-day plan: sets, reps, rest, how to do each move, easier and harder versions, lighter weeks and how to progress. |
| `/meal-plan` | Works out your calories and protein from your body, your job and your workouts, writes 7 days of meals you'd actually eat, checks every day with a calculator, and makes the grocery list by aisle. |
| `/form-check` | Reads a photo of you mid-lift (or a few frames of a video) and gives you a verdict: GOOD TO GO, FIX BEFORE ADDING WEIGHT, or STOP AND FIX, with the one cue that fixes it. |
| `/workout-calendar` | Puts all 13 weeks in your calendar: each workout at your time with the workout inside it, the lighter weeks, and a day-90 check-in. Google Calendar after your yes, or a file for Apple Calendar and Outlook. |
| `/body-forecast` | Works out what 90 days of your plan realistically does (weight, waist, body fat, muscle, as honest ranges), then edits your own photo to match and puts day 1 and day 90 side by side. |

See it work first: [a sample `/body-forecast` run](examples/body-forecast-sample.md).

## Your first 15 minutes

1. **Install it** (above). One minute.
2. **Your plan.** In a new Code chat, type `/workout-plan` and answer the five questions. You get
   your week, the full 90 days, and how to progress.
3. **Your food.** Type `/meal-plan`. Tell it what you don't eat and a few meals you love. You get
   the week's meals, every day checked, and the grocery list.
4. **Your calendar.** Type `/workout-calendar`. Check the times, say yes, and every workout is in
   your calendar.
5. **Your forecast.** Take a photo of yourself (straight on, workout clothes, good light), drag it
   in, and type `/body-forecast`. Then take the same photo every 4 weeks.

## Connect two things (once)

Everything works without these, but they make two of the skills do the whole job.

**Google Calendar, for `/workout-calendar`.** Without it, you get a calendar file to double-click
instead. To connect it: click **Plugins** in Claude's left sidebar, type **Google Calendar** in the
search box and click **Google Calendar** (it's Google's own). Click **Add** (or **Connect**) and
sign in with the Google account you want your workouts in. On some accounts the sidebar says
**Customize** instead: click **Customize**, then **Connectors**, click the **+** and find
**Google Calendar** there. Or go to
[claude.com/connectors/google-calendar](https://claude.com/connectors/google-calendar) and click
**Add to Claude**.

**Higgsfield, for the `/body-forecast` picture.** Without it, you get the exact prompt to paste
into ChatGPT or Gemini with your photo. To connect it, go to
[higgsfield.ai/mcp](https://higgsfield.ai/mcp) and click **Add Higgsfield to Claude**. It opens
Claude's add-connector form already filled in: click **Add**, then **Connect**, and sign in to
Higgsfield. (Or add it by hand: click **Plugins** in Claude's left sidebar, then **Add**, then **Add
custom connector**. Name it **Higgsfield**, paste `https://mcp.higgsfield.ai/mcp` as the URL, click
**Continue**, then **Add**, and sign in. On some accounts it's **Customize**, then **Connectors**,
then **+ Add**.) Test it by asking "What is my Higgsfield credit balance?" It needs a paid Higgsfield plan, and each picture
uses a few credits: the skill tells you the cost and waits for your OK before making one.

## The fine print

**It's a coach, not a doctor.** If you have a heart condition, are pregnant, or had surgery or an
injury recently, get cleared by a doctor first. If something hurts (sharp pain, not effort), stop
that move and use the easier version; if it keeps hurting, see a physio. Not medical advice.

**The forecast is honest, not hype.** It's worked out from your own numbers and your actual plan,
with sources you can check: Mifflin-St Jeor for what you burn, about 7,700 kcal per kg of fat, the
US Navy tape method for body fat, and typical muscle gain by training age. It gives a range, and
the picture shows the middle of it, not the best case. It never goes below a healthy body fat or
a BMI of 18.5. It's a realistic estimate, not a promise: the plan works on the days you do it.

**Your photo stays yours.** Claude reads it in your chat, like any photo you send it. It only goes to
Higgsfield if you say yes to making the picture. Use your own photo only, in workout clothes. It's for adults:
under 18s get a strength plan, not a forecast.

**The meal numbers are checked, not guessed.** Every day is added up from a table of about 90
common foods (USDA FoodData Central figures), and anything it doesn't know needs its label numbers.
The calories are a starting point: after 2 to 3 weeks, the scale and the mirror tell you whether to
adjust, and it tells you how.

**Nothing happens without you.** Nothing goes in your calendar until you say yes to the exact
list, nothing gets bought, and no credits get spent until you say yes to the cost.

**Your files stay yours.** Everything the skills save is in `~/.claude/personal-trainer/`: your
answers, your plan, your meals, your grocery list and your forecast.

**Not made by them.** This isn't affiliated with Google, Apple, Higgsfield, OpenAI or any gym.

## For power users

- **As a plugin**, inside Claude Code: `/plugin marketplace add maverickmaltin/personal-trainer-skill`,
  then `/plugin install personal-trainer@personal-trainer-skill`. Plugin commands get a prefix:
  `/personal-trainer:body-forecast`.
- **For one project only:** copy the `skills/` folders into that project's `.claude/skills/`.
- **No Claude Code?** Paste any single `SKILL.md` at the top of a chat and it runs as a mode. You
  lose the Python tools and the calendar file.

The four tools run on plain Python 3.9 or newer with nothing else installed:

```bash
python3 skills/workout-plan/plan.py --goal "build muscle" --equipment gym --days 4 --minutes 60
python3 skills/meal-plan/meals.py targets --sex m --age 29 --height 5ft11 --weight 180lb --goal muscle
python3 skills/meal-plan/meals.py check week.txt            # adds up every day, writes the grocery list
python3 skills/workout-calendar/calendar_events.py --ics workouts.ics
python3 skills/body-forecast/forecast.py --sex f --age 34 --height 165cm --weight 72kg --waist 86cm
```

## License

MIT. Use it, change it, share it.
