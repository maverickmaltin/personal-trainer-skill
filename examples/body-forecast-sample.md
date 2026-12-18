# Sample run: /body-forecast

A real run of `/body-forecast` in Claude Code on December 17, 2026, for a made-up person. She
isn't real, and there's no real photo in this sample. Earlier in the same test she ran
`/workout-plan` (lose fat, adjustable dumbbells and a bench, Mon, Wed and Fri at 6:30 am for 30
minutes, new to lifting, a sore left knee) and `/meal-plan` (1,445 kcal and 125 g of protein a
day), so the forecast is built on her actual plan.

## What went in

```text
/body-forecast here's my photo, me.jpg. I'm a woman, 34, 165 cm, 72 kg.
Waist 86 cm, neck 33 cm, hips 104 cm. What will I look like in 90 days?
```

## What came out

```
BODY FORECAST   90 days if you stick to it · Mon Dec 21 to Sat Mar 20
START           72 kg · waist 86 cm · body fat about 37% (from your waist, neck and hips, give or take 3 to 4%)
THE PLAN        3 workouts a week (Lose fat) · 1,445 kcal a day · about 360 under maintenance
IN 90 DAYS      Weight    67 to 70 kg   (2.2 to 5 kg lighter)
                Body fat  about 34 to 35% (from about 37% now)
                Waist     1.6 to 3.8 cm smaller
                Muscle    0.2 to 0.7 kg more (yes, even while losing fat: new lifters do)
                Strength  most people new to lifting add 30 to 60% to their main lifts in 12 weeks
THE PICTURE     shows the middle of the fat and muscle change, not the best case: about 3.1 kg less body fat and about 0.5 kg more muscle, and the waist about 2.7 cm smaller
WHY A RANGE     The low end is real life: some missed workouts and off-plan weekends. The high end is nearly every day on plan.
FIRST 2 WEEKS   The scale often drops 0.5 to 1.5 kg fast. That's water, not fat. Then it slows down: that's normal.
SAVED           ~/.claude/personal-trainer/forecast.md
```

Then her photo gets edited to match the middle of that. With Higgsfield connected, Claude tells
her the credit cost, waits for her yes, makes the picture, checks it against the numbers and opens
day 1 and day 90 side by side. Without Higgsfield, she gets this prompt to paste into ChatGPT or
Gemini with her photo:

```text
Edit this photo to show the same person 90 days from now, after sticking to a training plan. Keep everything else exactly the same: their face and identity, hair, skin and any marks on it (add nothing new to the skin), the same clothes, pose, background, lighting, camera angle and image quality. Change only their body, by a realistic amount: a little leaner: slightly less around the stomach and waist, a touch slimmer face. That's about 3.1 kg less body fat and about 0.5 kg more muscle, and the waist about 2.7 cm smaller. It should look like a natural, believable photo of a real person after 3 months of steady training: not a fitness model, no visible six-pack, no oiled or airbrushed skin, no filter, no beauty retouching.
```

## Why these numbers

Checked the way a sceptical trainer would check a coach's promise:

- **Body fat:** the US Navy tape formula on her waist, neck, hips and height gives 36.6%.
- **Pace:** 360 kcal a day under maintenance is about 4.2 kg of fat in 90 days at most. The top of
  the range is about 0.4 kg a week (half a percent of her body weight), which is safe and
  realistic. The low end allows for missed workouts and off-plan weekends.
- **Muscle:** new lifters build a little even while losing fat; women about half as much as men.
- **The picture:** it shows the fat and muscle change only. The fast water loss of the first two
  weeks doesn't show in a photo, so the picture asks for a little less change than the middle of
  the weight range.
