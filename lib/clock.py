"""Taiwan Standard Time helpers. Bank boards are published in UTC+8."""

from datetime import datetime, timedelta, timezone

TAIPEI_TZ = timezone(timedelta(hours=8), name="UTC+8")


def now_taipei() -> datetime:
    return datetime.now(TAIPEI_TZ)


def format_taipei(moment: datetime | None = None) -> str:
    current = moment.astimezone(TAIPEI_TZ) if moment else now_taipei()
    return current.strftime("%Y-%m-%d %H:%M:%S UTC+8")


def stamp_taipei(moment: datetime | None = None) -> str:
    current = moment.astimezone(TAIPEI_TZ) if moment else now_taipei()
    return current.strftime("%Y%m%d_%H%M%S")
