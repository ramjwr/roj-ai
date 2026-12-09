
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


def _normalize(text: str) -> str:
    """Normalize user text while preserving multilingual characters."""
    if not isinstance(text, str):
        return ""

    text = unicodedata.normalize("NFC", text).casefold()
    text = text.replace("\u0640", "")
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
        programming
        translation
        math
        general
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
        "generate exam questions",
        "exam questions",
        "create exam",
        "make exam questions",
        "questions with answers",
        "exam preparation",
        "أسئلة امتحانية",
        "اسئلة امتحانية",
        "أنشئ أسئلة",
        "انشئ اسئلة",
        "ولد أسئلة",
        "ولّد أسئلة",
        "أسئلة مع الإجابات",
        "اسئلة مع الاجوبة",
        "أسئلة وأجوبة",
        "اسئلة واجوبة",
        "پرسیاری تاقیکردنەوە",
        "پرسیاری تاقیکردنەوەکان",
        "پرسیار و وەڵام",
        "pirsên îmtîhanê",
        "pirsên ezmûnê",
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
        "interactive quiz",
        "اختبار",
        "اختبارات",
        "اختبار تفاعلي",
        "اختبار قصير",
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
        "كويز",
        "اسألني أسئلة",
        "اسالني اسئلة",
        "أسئلة اختيار من متعدد",
        "اسئلة اختيار من متعدد",
        "اختيار من متعدد",
        "امتحان تفاعلي",
        "امتحان تجريبي",
        "تاقیکردنەوەی کورت",
        "تاقیکردنەوە دروست بکە",
        "quizê kurt",
        "test bike",
    },

    "simplify": {
        "simplify",
        "simply",
        "in simple terms",
        "in a simple way",
        "simple explanation",
        "explain simply",
        "explain like a beginner",
        "explain for beginners",
        "make it easier",
        "for beginners",
        "شرح مبسط",
        "اشرح ببساطة",
        "ببساطة",
        "بشكل مبسط",
        "بطريقة مبسطة",
        "بطريقة سهلة",
        "بأسلوب مبسط",
        "بسط الشرح",
        "بسّط الشرح",
        "اشرح للمبتدئين",
        "للمبتدئين",
        "بە سادەیی ڕوونی بکەرەوە",
        "بە زمانی سادە",
        "bi awayekî hêsan rave bike",
        "bi zimanê hêsan",
    },
}


def detect_academic_task(message: str) -> str:
    """
    Detect a specific academic task.

    Supported results:
        exam_questions
        quiz
        simplify
        chat
    """
    text = _normalize(message)

    if not text:
        return "chat"

    priority = (
        "exam_questions",
        "quiz",
        "simplify",
    )

    for task in priority:
        if any(
            _contains_keyword(text, keyword)
            for keyword in ACADEMIC_TASK_KEYWORDS[task]
        ):
            return task

    return "chat"
