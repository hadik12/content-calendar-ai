# content calendar ai

turns a short brand guide into a full month of platform-ready social posts, fill in a form (tone, audience, key topics, which platforms, how often) and get a calendar of scheduled posts, each with a caption written for that specific platform, ready to export to csv

## the problem

small businesses and personal brands know they should post consistently but coming up with a month of topics - and writing each one differently for linkedin, instagram, tiktok and x - is a slog, so they post sporadically or not at all

## what it does

- one brand guide in, a month of posts out, describe the brand's voice, audience and key topics once and it plans the whole period
- scheduling is deterministic, content is ai, a small planner spreads the posts across sensible weekdays and assigns platforms round-robin, then one gemini call writes every post for those slots, so a month of content costs one api request not one per post
- captions tailored per platform, linkedin is formal and thought-leadership length, instagram is warm with emojis and a call to action, tiktok is short and hook-first, x is concise, all in the brand's voice
- calendar ui, a month grid shows platform chips on each scheduled day, click a day to read every post's topic, full caption and hashtags
- export, one click exports the whole plan to csv (date, platform, topic, caption, hashtags)

## result

verified live in the browser with a demo brand (a specialty coffee roaster), one brand guide + 4 platforms x 4 posts/week gave 16 posts in a single gemini call

![screenshot](docs/screenshot.png)

same brand, two platforms, two very different voices - linkedin gets five measured sentences and two hashtags, instagram gets a punchy hook, emojis, a cta and six hashtags, both from the one call

## run it

```
cd backend
pip install -r requirements.txt
cp ../.env.example ../.env     # add your GEMINI_API_KEY, free from https://ai.google.dev
uvicorn main:app --reload      # open http://localhost:8000/
```

edit the brand guide in the form (swap in your own, it's just a text field), pick platforms and cadence, click generate plan

## files

```
backend/
  main.py               fastapi, POST /generate, serves the ui
  planner.py            deterministic day/platform scheduling (no ai)
  caption_generator.py  one gemini call -> topics + platform-tailored captions
frontend/
  index.html            brand-guide form + calendar
  calendar.js           renders the month grid, day detail, csv export
  style.css
```
