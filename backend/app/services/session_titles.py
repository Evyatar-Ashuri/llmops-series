import re

TITLE_PREFIX = "New Chat "
TITLE_PATTERN = re.compile(r"^New Chat (\d+)$")


def parse_chat_number(title: str | None) -> int | None:
    if not title:
        return None

    match = TITLE_PATTERN.match(title.strip())
    if not match:
        return None

    return int(match.group(1))


def format_chat_title(number: int) -> str:
    return f"{TITLE_PREFIX}{number}"


def next_chat_number(existing_titles: list[str | None]) -> int:
    used_numbers = {
        number
        for title in existing_titles
        if (number := parse_chat_number(title)) is not None
    }

    candidate = 1
    while candidate in used_numbers:
        candidate += 1

    return candidate
