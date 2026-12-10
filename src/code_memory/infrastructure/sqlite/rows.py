from datetime import UTC, datetime


def stamp(value):
    return value.astimezone(UTC).isoformat() if value else None


def moment(value):
    if not value:
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed
