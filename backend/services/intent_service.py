
import re
import unicodedata


INTENT_KEYWORDS = {
    "programming": {
        "python", "java", "javascript", "typescript", "c++", "c#",
        "html", "css", "sql", "api", "fastapi", "react", "flutter",
        "programming", "coding", "code", "debug", "function",
        "algorithm", "compiler", "software", "developer",
        "برمجة", "البرمجة", "برمج", "كود", "الكود", "شفرة",
        "شيفرة", "برنامج", "برمجيات", "خوارزمية", "دالة",
        "بەرنامەسازی", "کۆد", "کۆدەکە", "بەرنامە",
        "پرۆگرام", "پرۆگرامسازی",
        "bernamekirin", "bername", "kod", "koda",
        "programasyon", "nivîsîna kodê",
    },

    "translation": {
        "translate", "translation", "translator", "translated",
        "ترجم", "ترجمة", "ترجملي", "ترجم لي", "ترجمه",
        "وەرگێڕان", "وەرگێڕە", "وەرگێڕی",
        "wergerandin", "werger", "wergerîne",
    },

    "math": {
        "calculate", "calculation", "solve", "equation",
        "integral", "derivative", "differentiate", "mathematics",
        "math", "algebra", "geometry", "probability",
        "احسب", "حساب", "حسابات", "حل المعادلة", "حل المسألة",
        "معادلة", "معادلات", "تكامل", "اشتقاق", "رياضيات",
        "جبر", "هندسة", "احسبلي",
        "بیرکاری", "ژمێرکاری", "هاوکێشە", "هاوکێشەکان",
        "چارەسەرکردن", "ئەنتیگرال", "ماتماتیک",
        "matematîk", "matematîkê", "hesabkirin",
        "hevok", "hevçare", "hev-kêşe",
    },
}


_ARABIC_TANWEEN_ALIF = re.compile(r"\u0627\u064B|\u064B\u0627")
_ARABIC_DIACRITICS = re.compile(r"[\u064B-\u065F\u0670]")


def _normalize(text: str) -> str:
    """Normalize user text while preserving multilingual characters."""
    if not isinstance(text, str):
        return ""

    text = unicodedata.normalize("NFC", text).casefold()
    text = text.replace("\u0640", "")
    text = _ARABIC_TANWEEN_ALIF.sub("", text)
    text = _ARABIC_DIACRITICS.sub("", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def _contains_keyword(text: str, keyword: str) -> bool:
    """Match complete words or phrases where possible."""
    keyword = _normalize(keyword)

    if not keyword:
        return False

    if keyword in {"c++", "c#", "html", "css", "sql", "api"}:
        return re.search(
            rf"(?<!\w){re.escape(keyword)}(?!\w)",
            text
        ) is not None

    if " " in keyword:
        return keyword in text

    return re.search(
        rf"(?<!\w){re.escape(keyword)}(?!\w)",
        text
    ) is not None


def detect_intent(message: str) -> str:
    """
    Detect the broad intent of a user message.

    Supported results:
        programming | translation | math | general
    """
    text = _normalize(message)

    if not text:
        return "general"

    priority = (
        "translation",
        "programming",
        "math",
    )

    for intent in priority:
        if any(
            _contains_keyword(text, keyword)
            for keyword in INTENT_KEYWORDS[intent]
        ):
            return intent

    return "general"


ACADEMIC_TASK_KEYWORDS = {
    "exam_questions": {

        "generate exam questions", "exam questions",
        "create exam", "make exam", "make an exam", "create an exam",
        "make exam questions", "full exam", "exam",
        "questions with answers", "exam preparation",
        "أسئلة امتحانية", "اسئلة امتحانية",
        "امتحان", "امتحان شامل", "أنشئ امتحان", "انشئ امتحان",
        "اعمل امتحان", "أنشئ أسئلة", "انشئ اسئلة",
        "ولد أسئلة", "ولّد أسئلة",
        "أسئلة مع الإجابات", "اسئلة مع الاجوبة",
        "أسئلة وأجوبة", "اسئلة واجوبة",
        "پرسیاری تاقیکردنەوە", "پرسیاری تاقیکردنەوەکان",
        "پرسیار و وەڵام", "تاقیکردنەوەی گشتی",
        "pirsên îmtîhanê", "pirsên ezmûnê",
        "îmtîhan", "ezmûn", "ezmûnê çêke", "îmtîhanê çêke",
        "pirs û bersiv",

    },

    "quiz": {

        "quiz",
        "short quiz",
        "make a quiz",
        "create a quiz",
        "test me",
        "practice test",
        "multiple choice questions",
        "mcq",
        "interactive quiz",
        "اختبار",
        "اختبارات",
        "اختبار تفاعلي",
        "اختبار قصير",
        "كويز",
        "اختبرني",
        "اختبر معلوماتي",
        "اختبر معرفتي",
        "أنشئ اختبار",
        "انشئ اختبار",
        "اعمل اختبار",
        "اعملي اختبار",
        "اعمللي اختبار",
        "اعمل لي اختبار",
        "بدي اختبار",
        "بدي كويز",
        "اريد اختبار",
        "أريد اختبار",
        "جهزلي اختبار",
        "جهز لي اختبار",
        "سوي اختبار",
        "سويلي اختبار",
        "سوّي اختبار",
        "اعطيني اختبار",
        "عطيني اختبار",
        "اسألني أسئلة",
        "اسالني اسئلة",
        "أسئلة اختيار من متعدد",
        "اسئلة اختيار من متعدد",
        "اختيار من متعدد",
        "امتحان تفاعلي",
        "امتحان تجريبي",
        "تاقیکردنەوەی کورت",
        "تاقیکردنەوە دروست بکە",
        "تاقیکردنەوە",
        "کویز",
        "quizê kurt",
        "test bike",
        "quiz çêke",

    },
 "summarize": {
        "summarize", "summarise", "summary", "give me a summary",
        "summarize this", "summarize the lecture", "summarize this pdf",
        "summarize this document", "key points", "main points",
        "لخص", "لخّص", "تلخيص", "ملخص", "خلاصة", "أهم النقاط", "اهم النقاط",
        "اختصر", "اختصار",
        "کورتکردنەوە", "کورتی بکەرەوە", "کورتەی", "پوختە", "پوختەی",
        "kurte", "kurt bike", "kurteya", "kurtî bike",
    },
    "simplify": {
        "simplify", "simply", "in simple terms",
        "in a simple way", "simple explanation",
        "explain simply", "explain like a beginner",
        "explain for beginners", "make it easier",
        "for beginners", "simplify this", "simplify this pdf",
        "شرح مبسط", "اشرح ببساطة", "ببساطة",
        "بشكل مبسط", "بطريقة مبسطة", "بطريقة سهلة",
        "بأسلوب مبسط", "بسط", "بسط الشرح", "بسّط الشرح", "تبسيط",
        "اشرح للمبتدئين", "للمبتدئين",
        "بە سادەیی ڕوونی بکەرەوە", "بە سادەیی", "سادەی بکەرەوە",
        "بە زمانی سادە", "بۆ سەرەتاییەکان",
        "bi awayekî hêsan rave bike", "hêsan bike",
        "bi zimanê hêsan", "ji bo destpêkeran",
    },
    "explain": {
        "explain", "explain this", "explain the lecture", "explain this pdf",
        "walk me through", "teach me", "what does this mean",
        "اشرح", "اشرح لي", "اشرحلي", "وضح", "وضّح", "شرح", "تفسير",
        "ڕوونی بکەرەوە", "ڕوونکردنەوە", "تێم بگەیەنە", "بۆم ڕوون بکەرەوە",
        "rave bike", "şîrove bike", "fêr bike", "zelal bike",
    },
    "extract": {
        "extract", "extract text", "extract content", "read this",
        "read the document", "what is in this file", "transcribe",
        "استخرج", "استخراج", "اقرأ الملف", "اقرأ المستند", "محتوى الملف",
        "دەربهێنە", "دەرهێنان", "ناوەڕۆکی فایلەکە",
        "derxe", "navêroka pelê", "bixwîne",

    },
}


def detect_academic_task(message: str) -> str:
    """
    Detect a specific academic task.

    Supported results:
        exam_questions | quiz | summarize | simplify | explain | extract | chat
    """
    text = _normalize(message)

    if not text:
        return "chat"

    # Check simplify before explain because "explain simply" should be simplify.
    priority = (
        "exam_questions",
        "quiz",
        "summarize",
        "simplify",
        "explain",
        "extract",
    )

    for task in priority:
        if any(
            _contains_keyword(text, keyword)
            for keyword in ACADEMIC_TASK_KEYWORDS[task]
        ):
            return task

    return "chat"


_ARABIC_INDIC_MAP = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "واحد": 1, "اثنين": 2, "اثنان": 2, "ثلاثة": 3, "ثلاث": 3,
    "أربعة": 4, "اربعة": 4, "أربع": 4, "اربع": 4,
    "خمسة": 5, "خمس": 5, "ستة": 6, "ست": 6,
    "سبعة": 7, "سبع": 7, "ثمانية": 8, "تسعة": 9,
    "عشرة": 10, "عشر": 10, "خمسة عشر": 15, "عشرون": 20, "عشرين": 20,
    "ثلاثون": 30, "ثلاثين": 30, "أربعون": 40, "اربعين": 40,
    "خمسون": 50, "خمسين": 50,
    "پێنج": 5, "دە": 10, "بیست": 20, "سی": 30, "پەنجا": 50,
    "pênc": 5, "deh": 10, "bîst": 20, "sî": 30, "pêncî": 50,
}


def extract_question_count(message: str) -> int | None:
    """
    Extract an explicit requested question count (1..100) from a message.
    Returns None if no valid question count is specified.
    """
    if not isinstance(message, str) or not message.strip():
        return None

    normalized = _normalize(message).translate(_ARABIC_INDIC_MAP)

    # First check explicit digits in message (e.g., "10", "20 questions", "30 سؤال").
    digit_matches = re.findall(r"\b(\d{1,3})\b", normalized)
    for raw in digit_matches:
        val = int(raw)
        if 1 <= val <= 100:
            return val

    # Check multi-word / single-word number terms.
    for word, val in sorted(
        NUMBER_WORDS.items(),
        key=lambda item: -len(item[0]),
    ):
        if _contains_keyword(normalized, word):
            return val

    return None


DIFFICULTY_KEYWORDS = {
    "easy": {
        "easy", "beginner", "basic", "simple", "elementary",
        "سهل", "سهلة", "بسيط", "بسيطة", "مبتدئ", "للمبتدئين",
        "ئاسان", "سادە",
        "hêsan", "sade",
    },
    "medium": {
        "medium", "intermediate", "moderate", "normal", "standard",
        "متوسط", "متوسطة", "عادي", "عادية",
        "مامناوەند",
        "navîn", "navincî",
    },
    "advanced": {
        "advanced", "hard", "difficult", "challenging", "expert",
        "متقدم", "متقدمة", "صعب", "صعبة", "معقد",
        "پێشکەوتوو", "قورس", "گران",
        "pêşketî", "dijwar", "zehmet",
    },
}


def extract_difficulty(message: str) -> str | None:
    """Extract requested difficulty level (easy | medium | advanced)."""
    text = _normalize(message)
    if not text:
        return None

    for level in ("advanced", "medium", "easy"):
        if any(
            _contains_keyword(text, kw)
            for kw in DIFFICULTY_KEYWORDS[level]
        ):
            return level

    return None


def extract_student_level(message: str) -> str | None:
    """Extract target student explanation level (beginner | intermediate | advanced)."""
    diff = extract_difficulty(message)
    if diff == "easy":
        return "beginner"
    if diff == "medium":
        return "intermediate"
    if diff == "advanced":
        return "advanced"
    return None


DOCUMENT_REFERENCE_KEYWORDS = {
    "pdf", "document", "doc", "docx", "file", "lecture", "slides",
    "slide", "presentation", "ppt", "pptx", "excel", "xlsx", "csv",
    "sheet", "table", "image", "photo", "picture", "scan", "scanned",
    "book", "ebook", "epub", "chapter", "page", "pages", "attached",
    "uploaded", "this", "above", "notes", "paper", "article", "notebook",
    "ملف", "الملف", "مستند", "المستند", "محاضرة", "المحاضرة", "السلايدات",
    "شرائح", "عرض", "اكسل", "إكسل", "جدول", "صورة", "الصورة", "كتاب",
    "الكتاب", "فصل", "صفحة", "صفحات", "المرفق", "مرفق", "المرفوع", "هذا", "هذه",
    "فایل", "فایلەکە", "بەڵگەنامە", "وانە", "وانەکە", "پەڕە", "وێنە",
    "وێنەکە", "کتێب", "لاپەڕە", "پەڕگە",
    "pel", "pelê", "belge", "belgeyê", "wane", "waneyê", "wêne", "wêneyê",
    "pirtûk", "rûpel",
}


def references_document(message: str) -> bool:
    """Return True if the message appears to refer to an uploaded file or its contents."""
    text = _normalize(message)
    if not text:
        return False

    return any(
        _contains_keyword(text, kw)
        for kw in DOCUMENT_REFERENCE_KEYWORDS
    )
