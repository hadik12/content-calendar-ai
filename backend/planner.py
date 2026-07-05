from datetime import date, timedelta

WEEKDAY_PATTERNS = {
    1: [1],
    2: [1, 3],
    3: [0, 2, 4],
    4: [0, 1, 3, 4],
    5: [0, 1, 2, 3, 4],
    6: [0, 1, 2, 3, 4, 5],
    7: [0, 1, 2, 3, 4, 5, 6],
}


def next_monday(from_date: date | None = None) -> date:
    d = from_date or date.today()
    return d + timedelta(days=(7 - d.weekday()) % 7 or 7)


def build_schedule(
    start: date, weeks: int, posts_per_week: int, platforms: list[str]
) -> list[dict]:
    if not platforms:
        raise ValueError("at least one platform is required")
    posts_per_week = max(1, min(posts_per_week, 7))
    weekdays = WEEKDAY_PATTERNS[posts_per_week]

    slots: list[dict] = []
    i = 0
    for week in range(weeks):
        for offset in weekdays:
            day = start + timedelta(days=week * 7 + offset)
            slots.append({"date": day.isoformat(), "platform": platforms[i % len(platforms)]})
            i += 1
    slots.sort(key=lambda s: (s["date"], s["platform"]))
    return slots
