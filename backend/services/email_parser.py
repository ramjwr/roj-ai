
from email import policy
from email.parser import BytesParser
from mailbox import mbox
from pathlib import Path

from bs4 import BeautifulSoup


SUPPORTED_EMAIL_EXTENSIONS = {".eml", ".mbox"}

MAX_FILE_SIZE = 100 * 1024 * 1024
MAX_MESSAGES = 10000
MAX_OUTPUT_CHARS = 5_000_000
MAX_MESSAGE_CHARS = 500_000


def parse_email_file(file_path):
    """
    Extract email metadata and readable message bodies.
    Attachments are never executed or extracted.
    """

    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError("Email file not found")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_EMAIL_EXTENSIONS:
        raise ValueError("Unsupported email format")

    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("Email file exceeds the maximum allowed size")

    if extension == ".eml":
        messages = [_parse_eml(path)]
    else:
        messages = _parse_mbox(path)

    content_parts = []
    output_chars = 0

    for index, message in enumerate(messages, start=1):
        if output_chars >= MAX_OUTPUT_CHARS:
            content_parts.append("[Email output limit reached]")
            break

        remaining = MAX_OUTPUT_CHARS - output_chars
        formatted = _format_message(message, index)
        formatted = formatted[:remaining]

        content_parts.append(formatted)
        output_chars += len(formatted)

    content = "\n\n".join(content_parts).strip()

    return {
        "filename": path.name,
        "file_type": extension.lstrip("."),
        "total_pages": 1,
        "pages": [
            {
                "page_number": 1,
                "content": content,
            }
        ],
        "total_messages": len(messages),
    }


def _parse_eml(path):
    with path.open("rb") as file:
        return BytesParser(policy=policy.default).parse(file)


def _parse_mbox(path):
    messages = []
    mailbox = mbox(str(path), factory=None, create=False)

    try:
        for message in mailbox:
            if len(messages) >= MAX_MESSAGES:
                break

            messages.append(message)

    finally:
        mailbox.close()

    return messages


def _get_message_body(message):
    plain_parts = []
    html_parts = []
    total_chars = 0

    if message.is_multipart():
        parts = message.walk()
    else:
        parts = [message]

    for part in parts:
        if part.is_multipart():
            continue

        if (part.get_content_disposition() == "attachment" or part.get_filename()):
            continue

        if part.get_content_type() == "message/rfc822":
            continue

        content_type = part.get_content_type()

        if content_type not in {"text/plain", "text/html"}:
            continue

        try:
            payload = part.get_content()

        except (LookupError, UnicodeError, KeyError, ValueError):
            raw_payload = part.get_payload(decode=True)

            if raw_payload is None:
                continue

            charset = part.get_content_charset() or "utf-8"

            try:
                payload = raw_payload.decode(
                    charset,
                    errors="replace",
                )
            except LookupError:
                payload = raw_payload.decode(
                    "utf-8",
                    errors="replace",
                )

        if not isinstance(payload, str):
            continue

        remaining = MAX_MESSAGE_CHARS - total_chars

        if remaining <= 0:
            break

        payload = payload[:remaining]
        total_chars += len(payload)

        if content_type == "text/plain":
            plain_parts.append(payload)
        else:
            html_parts.append(payload)

    if plain_parts:
        return "\n\n".join(plain_parts).strip()

    if html_parts:
        return "\n\n".join(
            _html_to_text(html)
            for html in html_parts
        ).strip()

    return ""


def _html_to_text(html):
    soup = BeautifulSoup(html, "html.parser")

    for element in soup.find_all(
        [
            "script",
            "style",
            "noscript",
            "iframe",
            "object",
            "embed",
            "svg",
            "template",
        ]
    ):
        element.decompose()

    for element in soup.find_all(
        ["br", "p", "div", "li", "tr", "h1", "h2", "h3"]
    ):
        element.insert_before("\n")
        element.insert_after("\n")

    text = soup.get_text(separator=" ", strip=True)

    return "\n".join(
        line.strip()
        for line in text.splitlines()
        if line.strip()
    )


def _format_message(message, index):
    headers = [
        f"Email {index}",
        f"From: {_get_header(message, 'From')}",
        f"To: {_get_header(message, 'To')}",
        f"Cc: {_get_header(message, 'Cc')}",
        f"Date: {_get_header(message, 'Date')}",
        f"Subject: {_get_header(message, 'Subject')}",
    ]

    body = _get_message_body(message).strip()

    if body:
        headers.extend(["", "Message:", body])

    return "\n".join(headers)


def _get_header(message, name):
    value = message.get(name, "")

    if value is None:
        return ""

    return str(value).strip()

