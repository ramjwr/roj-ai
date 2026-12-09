
import re
import unicodedata


# Distinctive letters used in Latin-script Kurmanji.
KURMANJI_CHARS = set("çÇêÊîÎşŞûÛ")

# Distinctive letters commonly used in Arabic-script Sorani.
SORANI_CHARS = set("ڕڵێەۆڤگپچژ")

KURMANJI_WORDS = {
    "silav",
    "çawa",
    "spas",
    "baş",
    "başî",
    "ez",
    "tu",
    "em",
    "kurdî",
    "rojbaş",
    "heval",
    "dikim",
    "çima",
    "hûn",
    "ew",
    "ji",
    "bi",
    "û",
    "ne",
    "dixwazim",
    "çend",
    "çû",
    "dibêjim",
    "nav",
    "ziman",
}

SORANI_WORDS = {
    "سڵاو",
    "چۆنی",
    "باشی",
    "کوردی",
    "دەکات",
    "دەتوانم",
    "زانکۆ",
    "بەڵێ",
    "نەخێر",
    "ئەم",
    "ئەو",
    "لە",
    "بۆ",
    "چی",
    "کە",
    "چۆن",
    "زمان",
    "خوێندن",
    "قوتابی",
    "سوپاس",
}

ARABIC_WORDS = {
    "مرحبا",
    "السلام",
    "عليكم",
    "كيف",
    "هذا",
    "هذه",
    "الذي",
    "التي",
    "من",
    "إلى",
    "على",
    "في",
    "هو",
    "هي",
    "نعم",
    "شكرا",
    "شكراً",
    "ماذا",
    "لماذا",
    "أريد",
    "يمكن",
    "اللغة",
    "العربية",
}

ENGLISH_WORDS = {
    "the",
    "is",
    "are",
    "what",
    "how",
    "why",
    "hello",
    "help",
    "please",
    "can",
    "you",
    "explain",
    "write",
    "code",
    "with",
    "for",
    "this",
    "that",
    "and",
    "my",
    "have",
    "has",
    "from",
    "not",
    "your",
    "we",
    "they",
    "which",
    "where",
    "when",
    "because",
    "about",
    "language",
    "student",
    "university",
}


def _normalize_text(text: str) -> str:
    """Normalize Unicode text before language detection."""
    if not isinstance(text, str):
        return ""

    text = unicodedata.normalize("NFC", text)
    return text.strip()


def _get_words(text: str) -> set[str]:
    """Extract Unicode words while preserving Kurdish and Arabic letters."""
    return {
        word.casefold()
        for word in re.findall(r"[^\W_]+", text, flags=re.UNICODE)
    }


def _count_script_chars(text: str) -> tuple[int, int]:
    """Count Arabic-script and Latin-script alphabetic characters."""
    arabic_count = 0
    latin_count = 0

    for char in text:
        if not char.isalpha():
            continue

        name = unicodedata.name(char, "")

        if "ARABIC" in name:
            arabic_count += 1
        elif "LATIN" in name:
            latin_count += 1

    return arabic_count, latin_count


def detect_language(text: str) -> str:
    """
    Detect one of RojAI's supported languages.

    Returns:
        arabic | english | sorani | kurmanji | unknown

    Note:
        Short text and Kurdish text without distinctive characters
        may be ambiguous. Such cases are handled conservatively.
    """
    text = _normalize_text(text)

    if not text:
        return "unknown"

    words = _get_words(text)

    if not words:
        return "unknown"

    arabic_count, latin_count = _count_script_chars(text)

    if arabic_count == 0 and latin_count == 0:
        return "unknown"

    # Detect Sorani when distinctive Sorani letters or vocabulary appear.
    sorani_char_count = sum(
        char in SORANI_CHARS for char in text
    )
    sorani_word_count = len(words & SORANI_WORDS)

    if arabic_count > 0:
        sorani_score = (
            sorani_char_count * 3
            + sorani_word_count * 4
        )

        if sorani_score >= 3:
            return "sorani"

        # Arabic-script text without sufficient Sorani evidence
        # defaults to Arabic. Some short Sorani phrases may remain
        # indistinguishable without additional context.
        return "arabic"

    # Detect Latin-script Kurmanji.
    kurmanji_char_count = sum(
        char in KURMANJI_CHARS for char in text
    )
    kurmanji_word_count = len(words & KURMANJI_WORDS)

    kurmanji_score = (
        kurmanji_char_count * 3
        + kurmanji_word_count * 4
    )

    if kurmanji_score >= 3:
        return "kurmanji"

    # Detect English using common vocabulary.
    english_word_count = len(words & ENGLISH_WORDS)

    if english_word_count > 0:
        return "english"

    return "unknown"
