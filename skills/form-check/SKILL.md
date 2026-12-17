---
name: form-check
description: "Check the user's lifting form from a photo (or a few frames of a video): which lift it is, what's good, the one thing to fix first, the cue that fixes it, and a clear verdict: GOOD TO GO, FIX BEFORE ADDING WEIGHT, or STOP AND FIX. Use for /form-check, \"check my form\", \"is my squat right\", \"am I doing this right\", a photo of someone mid-lift, \"why does my back hurt when I deadlift\"."
argument-hint: "[a photo of you mid-lift, and which lift it is]"
---

# /form-check

A trainer standing next to you would say three things: what you're doing right, the one thing to
fix first, and whether it's safe to keep going heavier. This does that from a photo. One fix at a
time, because nobody can think about five things under a barbell.

## What you need

A photo of the user mid-lift, dragged into the chat or as a file path. The best photo is the
**hardest moment** of the rep (the bottom of a squat, the bar at the chest on a bench, the weight
just leaving the floor on a deadlift), taken from the **side** at hip height, whole body and feet
in shot. `cues.md`, next to this file, has the best angle and moment for each lift.

- **A video?** If `ffmpeg` is installed (`ffmpeg -version`), pull frames from it and pick the
  hardest moment:
  ```bash
  mkdir -p form-frames && ffmpeg -loglevel error -i squat.mov -vf "fps=3,scale=720:-2" -frames:v 12 form-frames/f%02d.jpg
  ```
  Read the frames, and check the one at the hardest moment (plus one other if it shows something
  new). No ffmpeg: ask them to pause the video at the bottom and take a screenshot.
- **An iPhone photo (.HEIC)** you can't read: convert it first, on a Mac with
  `sips -s format jpeg photo.HEIC --out photo.jpg`.
- The photo isn't uploaded anywhere: you only read it here, in the chat.

## Before you judge

Read `cues.md` for the lift. Then:

1. **Name the lift and the angle** you're looking at. If you're not sure which lift it is, ask.
2. **Ask only what changes the verdict,** if they haven't said: roughly how heavy (a light warm-up
   and a near-max set get different verdicts) and whether anything hurts.
3. **Pain isn't a form question.** If they say it hurts (sharp pain, pain that lasts into the
   next day, numbness or tingling), say to stop that lift and see a physio or doctor, and don't
   give a verdict. Then, if it helps, point out anything you can see, without calling it the
   cause. **Say to get help today** (urgent care or the emergency room) if back pain comes with
   leg weakness, numbness in the groin or inner thighs, or a change in bladder or bowel control,
   or if they had chest pain, fainting or a racing heart while training.

## Judge only what the photo shows

- A still shows positions: depth, the back's shape, where the knees and elbows point, where the
  weight sits over the feet, the grip. It doesn't show speed, bracing, breathing or the path of
  the bar over the rep. Never comment on those from one photo.
- If the angle hides what matters (a front view can't show back rounding; a side view can't show
  knees caving in), say what you can't see and ask for that angle.
- Blurry, cropped, or the key moment missing: say so and ask for another photo. Don't guess.
- Only the movement. Never comment on their body, weight or looks.

## The verdict

- **GOOD TO GO:** nothing that matters. Keep adding weight the way the plan says.
- **FIX BEFORE ADDING WEIGHT:** a fault that will hold them back or wear on a joint over time.
  Stay at this weight (or drop 10 to 20%) until the next photo looks right.
- **STOP AND FIX:** a fault that risks an injury with the load in the photo (the ones marked
  **Stop** in `cues.md`). Drop the weight now, or switch to the easier version, until it's fixed.

## What to hand back

In a code block:

```
FORM CHECK   Goblet squat · side view · the bottom of the rep
VERDICT      FIX BEFORE ADDING WEIGHT
GOOD         Heels down, knees over your toes, the weight sits over the middle of your foot
FIX FIRST    Your lower back rounds at the very bottom (your tailbone tucks under)
THE CUE      "Stop just above where your back starts to round." Squat to a box at that height
             for 2 weeks, then lower the box a little.
CAN'T SEE    Your knees from the front. Send a front-on photo at the bottom to check those.
NEXT PHOTO   Same angle in 2 weeks, same weight
```

Then two or three sentences in plain words: why the fix matters for them, and one drill or easier
version that teaches it (from `cues.md`, or the easier version in their `plan.md` if
`/workout-plan` made one). If there's a second fault worth fixing, mention it last, as "after
that". If the plan has the lift, say whether to keep it as written or use the easier version for
now.

## The gate

This only reads the photo; nothing is sent or saved. The last line of every run is the question:
**want to send a photo from the other side, or check another lift?**
