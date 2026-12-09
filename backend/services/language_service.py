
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
    "kurmancî",
    "kurmanji",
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
    "rave",
    "bike",
    "bikin",
    "kurte",
    "kurt",
    "pirs",
    "pirsên",
    "bersiv",
    "îmtîhan",
    "ezmûn",
    "ezmûnê",
    "îmtîhanê",
    "waneyê",
    "belge",
    "belgeyê",
    "pel",
    "hêsan",
    "navîn",
    "pêşketî",
    "test",
    "bixwîne",
    "çêke",
}

SORANI_WORDS = {
    "سڵاو",
    "چۆنی",
    "باشی",
    "کوردی",
    "سۆرانی",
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
    "ڕوونکردنەوە",
    "ڕوونی",
    "بکەرەوە",
    "کورتکردنەوە",
    "کورت",
    "پرسیار",
    "وەڵام",
    "تاقیکردنەوە",
    "وانە",
    "وانەکە",
    "فایل",
    "پەڕگە",
    "سادە",
    "ئاسان",
    "مامناوەند",
    "پێشکەوتوو",
    "دروست",
    "بکە",
    "بۆم",
}

ARABIC_WORDS = {
    "مرحبا",
    "مرحباً",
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
    "اشرح",
    "لخص",
    "لخّص",
    "بسط",
    "بسّط",
    "اختبار",
    "امتحان",
    "أسئلة",
    "اسئلة",
    "ملف",
    "مستند",
    "محاضرة",
}

ENGLISH_WORDS = {
    "the",
    "is",
    "are",
    "what",
    "how",
    "why",
    "hello",
    "hi",
    "hey",
    "thanks",
    "help",
    "please",
    "can",
    "you",
    "explain",
    "summarize",
    "summary",
    "simplify",
    "extract",
    "read",
    "write",
    "code",
    "with",
    "for",
    "this",
    "that",
    "and",
    "or",
    "in",
    "on",
    "to",
    "of",
    "a",
    "an",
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
    "quiz",
    "exam",
    "test",
    "question",
    "questions",
    "answer",
    "answers",
    "make",
    "create",
    "generate",
    "lecture",
    "document",
    "file",
    "pdf",
    "slides",
    "notes",
    "easy",
    "medium",
    "hard",
    "advanced",
    "beginner",
    "intermediate",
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


EXPLICIT_LANGUAGE_PATTERNS = {
    "english": (
        r"\bin\s+english\b",
        r"\bto\s+english\b",
        r"\benglish\s+language\b",
        r"باللغة\s*الإنجليزية",
        r"باللغة\s*الانجليزية",
        r"بالإنجليزية",
        r"بالانجليزية",
        r"بالإنجليزي",
        r"بالانجليزي",
        r"للإنجليزية",
        r"للانجليزية",
        r"بە\s*ئینگلیزی",
        r"بە\s*زمانی\s*ئینگلیزی",
        r"\bbi\s+îngilîzî\b",
        r"\bbi\s+ingilizi\b",
        r"\bbi\s+english\b",
    ),
    "arabic": (
        r"\bin\s+arabic\b",
        r"\bto\s+arabic\b",
        r"\barabic\s+language\b",
        r"باللغة\s*العربية",
        r"بالعربية",
        r"بالعربي",
        r"للعربية",
        r"بە\s*عەرەبی",
        r"بە\s*زمانی\s*عەرەبی",
        r"\bbi\s+erebî\b",
        r"\bbi\s+erebi\b",
        r"\bbi\s+arabic\b",
    ),
    "sorani": (
        r"\bin\s+sorani\b",
        r"\bto\s+sorani\b",
        r"\bsorani\s+kurdish\b",
        r"بالسورانية",
        r"بالسوراني",
        r"بالكوردية\s*السورانية",
        r"بە\s*سۆرانی",
        r"بە\s*کوردی\s*سۆرانی",
        r"\bbi\s+soranî\b",
        r"\bbi\s+sorani\b",
    ),
    "kurmanji": (
        r"\bin\s+kurmanji\b",
        r"\bto\s+kurmanji\b",
        r"\bkurmanji\s+kurdish\b",
        r"بالكرمانجية",
        r"بالكرمانجي",
        r"بالكوردية\s*الكرمانجية",
        r"بە\s*کورمانجی",
        r"بە\s*کوردی\s*کورمانجی",
        r"\bbi\s+kurmancî\b",
        r"\bbi\s+kurmanci\b",
        r"\bbi\s+kurmanji\b",
    ),
}


def detect_requested_language(text: str) -> str | None:
    """
    Detect if the user explicitly requested a specific output language
    (e.g. 'Summarize this in English', 'اشرح بالسوراني', 'bi kurmancî').
    """
    normalized = _normalize_text(text).casefold()

    if not normalized:
        return None

    for lang, patterns in EXPLICIT_LANGUAGE_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, normalized, flags=re.UNICODE):
                return lang

    return None


def resolve_response_language(
    text: str,
    fallback: str = "unknown",
) -> str:
    """
    Resolve the response language, prioritizing explicit user language
    requests over message script/word detection.
    """
    explicit = detect_requested_language(text)
    if explicit:
        return explicit

    detected = detect_language(text)
    if detected != "unknown":
        return detected

    return fallback or "unknown"
