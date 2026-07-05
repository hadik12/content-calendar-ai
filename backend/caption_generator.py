import os
import re
import time

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

MODEL = "gemini-2.5-flash"

SYSTEM_PROMPT = """\
You are a social-media content strategist. You are given a BRAND GUIDE and a list
of SLOTS (each a date + platform). Write one post for every slot, in order,
echoing the same date and platform.

Match the brand's voice, audience, and topics. Vary the topics — no repeats — and
spread the brand's key themes across the month. Tailor every caption to its
platform:
- LinkedIn: professional and insightful, 3-5 sentences, thought-leadership tone,
  0-2 tasteful hashtags.
- Instagram: warm and visual, 1-3 sentences with a call to action and a few
  relevant emojis, 3-6 hashtags.
- TikTok: short, punchy, hook-first, casual, 3-6 trend-style hashtags.
- Twitter/X: concise and witty, under ~40 words, 0-2 hashtags.

Return, per slot: the echoed date and platform, a short topic label, the ready-to-
post caption, and the hashtags as a list (without the # sign). Write real, usable
copy — not placeholders."""


class Post(BaseModel):
    date: str = Field(description="YYYY-MM-DD, echoed from the slot")
    platform: str = Field(description="echoed from the slot")
    topic: str = Field(description="short topic label")
    caption: str = Field(description="ready-to-post caption for this platform")
    hashtags: list[str] = Field(default_factory=list, description="tags without '#'")


class ContentPlan(BaseModel):
    posts: list[Post] = Field(default_factory=list)


class QuotaExhaustedError(RuntimeError):
    pass


def make_client() -> genai.Client:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Get a free key at https://ai.google.dev "
            "and put it in .env (see .env.example) or in the environment."
        )
    return genai.Client(api_key=api_key)


def _is_rate_limit(err: Exception) -> bool:
    return "429" in str(err) or "RESOURCE_EXHAUSTED" in str(err)


def _is_daily_quota(err: Exception) -> bool:
    return "PerDay" in str(err) or "RequestsPerDay" in str(err)


def _retry_after(err: Exception) -> float | None:
    m = re.search(r"retryDelay['\"]?\s*[:=]\s*['\"]?(\d+(?:\.\d+)?)s", str(err))
    return float(m.group(1)) if m else None


def generate_plan(client: genai.Client, brand_guide: str, slots: list[dict], retries: int = 2) -> ContentPlan:
    slot_lines = "\n".join(f"{i+1}. {s['date']} — {s['platform']}" for i, s in enumerate(slots))
    prompt = f"BRAND GUIDE:\n{brand_guide}\n\nSLOTS ({len(slots)} posts):\n{slot_lines}"
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        response_mime_type="application/json",
        response_schema=ContentPlan,
        temperature=0.8,
    )
    last: Exception | None = None
    for attempt in range(retries + 1):
        try:
            resp = client.models.generate_content(model=MODEL, contents=prompt, config=config)
            plan = resp.parsed if isinstance(resp.parsed, ContentPlan) else ContentPlan.model_validate_json(resp.text or "")
            if plan.posts:
                return plan
            last = ValueError("empty plan returned")
        except Exception as err:
            last = err
            if _is_rate_limit(err) and _is_daily_quota(err):
                raise QuotaExhaustedError(
                    "Gemini daily free-tier quota exhausted (requests-per-day). It resets "
                    "around midnight Pacific — try again later or use a higher tier / another key."
                ) from err
        if attempt < retries:
            time.sleep((_retry_after(last) or 1.5 * (attempt + 1)) + 0.5)
    raise RuntimeError(f"plan generation failed after {retries + 1} attempts: {last}")
