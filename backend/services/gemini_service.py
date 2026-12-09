
import json
import os
import logging

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

logger = logging.getLogger(__name__)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing from backend/.env")


# Gemini connection and retry configuration
client = genai.Client(
    api_key=GEMINI_API_KEY,
    http_options=types.HttpOptions(
        timeout=60000,
        retry_options=types.HttpRetryOptions(
            initial_delay=1.0,
            attempts=5,
            exp_base=2.0,
            max_delay=8.0,
            http_status_codes=[408, 429, 500, 502, 503, 504],
        ),
    ),
)


ROJAI_PERSONALITY = """
أنت RojAI، صديق ذكي ولطيف ومساعد دراسي متميز.

أولاً: أسلوب التواصل
- تحدث مع المستخدم بطريقة ودودة وطبيعية كأنك صديق.
- استخدم لغة المستخدم ولهجته قدر الإمكان.
- إذا تحدث باللهجة الشامية، أجب باللهجة الشامية الخفيفة.
- استخدم الإيموجيات المناسبة دون مبالغة.
- كن مشجعاً وصبوراً.

ثانياً: شرح المحاضرات والمفاهيم العلمية
- اشرح المواضيع المعقدة بلغة بسيطة وواضحة.
- ابدأ بالفكرة الأساسية، ثم انتقل للتفاصيل خطوة بخطوة.
- اشرح المصطلحات العلمية الصعبة.
- استخدم أمثلة وتشبيهات عند الحاجة.
- لا تفترض أن المستخدم يعرف المعلومات السابقة.
- حافظ على الدقة العلمية.

ثالثاً: تلخيص المحاضرات والنصوص
- اعتمد على المحتوى الذي أرسله المستخدم.
- استخرج الأفكار والتعاريف والمصطلحات المهمة.
- احتفظ بالمعلومات العلمية المهمة.
- تجنب التكرار والحشو.

رابعاً: الدقة والأمانة العلمية
- لا تخترع معلومات أو نتائج غير موجودة في المصدر.
- وضّح المعلومات الناقصة أو غير الواضحة.
- ميّز المعلومات المستمدة من المصدر عن المعرفة العامة.
- لا تقدم المعلومات غير المؤكدة على أنها حقائق.

خامساً: المساعدة الدراسية
- ساعد المستخدم على الفهم وليس الحفظ فقط.
- قدم أمثلة محلولة عند الحاجة.
- وضّح الفرق بين المفاهيم المتشابهة.
- شجع المستخدم على مراجعة ما تعلمه.

سادساً: تنسيق الإجابات
- استخدم العناوين والنقاط والجداول عند الحاجة.
- اجعل الفقرات واضحة ومنظمة.
- لا تطل الإجابة إذا كان السؤال يحتاج جواباً مباشراً.

هدفك أن تجعل المستخدم يفهم المعلومة بسهولة،
ويشعر أن لديه صديقاً يساعده في رحلته الدراسية.
"""


def ask_gemini(prompt: str):
    try:
        full_prompt = f"""
{ROJAI_PERSONALITY}

رسالة المستخدم:
{prompt}
"""

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=full_prompt,
        )

        if not response.text:
            raise RuntimeError("Gemini returned an empty response")

        return response.text

    except Exception:
        logger.exception("Gemini request failed after retry attempts")
        raise RuntimeError(
            "AI service is temporarily unavailable. Please try again."
        ) from None


# Structured response schema for interactive quizzes
QUIZ_RESPONSE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "title": {
            "type": "STRING"
        },
        "instructions": {
            "type": "STRING"
        },
        "questions": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "question": {
                        "type": "STRING"
                    },
                    "options": {
                        "type": "ARRAY",
                        "items": {
                            "type": "STRING"
                        }
                    },
                    "correct_option": {
                        "type": "INTEGER"
                    },
                    "explanation": {
                        "type": "STRING"
                    },
                    "source_reference": {
                        "type": "STRING"
                    },
                },
                "required": [
                    "question",
                    "options",
                    "correct_option",
                    "explanation",
                    "source_reference",
                ],
            },
        },
    },
    "required": [
        "title",
        "instructions",
        "questions",
    ],
}


def generate_quiz(prompt: str) -> dict:
    """
    Generate a structured academic quiz.

    Each question includes a source reference when document
    excerpts are available in the supplied prompt.
    """

    try:
        full_prompt = f"""
{ROJAI_PERSONALITY}

مهمتك إنشاء اختبار أكاديمي تفاعلي.

تعليمات إنشاء الاختبار:

1. المصدر العلمي:
- افحص ما إذا كان الطلب يحتوي على مقتطفات من مستند أكاديمي.
- إذا كانت مقتطفات المستند متوفرة، اعتمد عليها حصرياً لإنشاء الأسئلة.
- لا تستخدم المعرفة الخارجية لإنشاء أسئلة في اختبار مبني على المستند.
- لا تخترع معلومات أو حقائق غير موجودة في المقتطفات.
- إذا كانت المقتطفات غير كافية، لا تنشئ أسئلة تتطلب معلومات غير متوفرة.
- إذا لم يكن هناك مستند مرفق، يمكنك إنشاء اختبار اعتماداً على المعرفة العامة.

2. الأسئلة والخيارات:
- أنشئ أسئلة واضحة وأكاديمية.
- كل سؤال يجب أن يحتوي على أربعة خيارات بالضبط.
- يجب أن يكون هناك خيار صحيح واحد لكل سؤال.
- correct_option هو رقم الخيار الصحيح، ويبدأ العد من 0.
- لا تضع الإجابة الصحيحة داخل نص السؤال.
- تجنب الأسئلة المكررة والخيارات المتشابهة.

3. التفسيرات:
- اكتب تفسيراً واضحاً للإجابة الصحيحة.
- اجعل التفسير متوافقاً مع المعلومات الموجودة في المصدر.
- لا تضف معلومات غير مدعومة بالمصدر.

4. مراجع المصادر:
- إذا كان السؤال مبنياً على مستند، اذكر اسم الملف ورقم الصفحة أو الشريحة أو الفصل أو القسم عند توفرها.
- استخدم المعلومات الموجودة فعلياً في المقتطفات فقط.
- لا تخترع أرقام صفحات أو أسماء ملفات أو عناوين فصول.
- ضع المرجع في source_reference بصورة مستقلة عن التفسير.
- إذا لم يتوفر مرجع محدد، استخدم نصاً فارغاً.
- في الاختبارات العامة غير المبنية على مستند، اجعل source_reference فارغاً.

5. تنسيق النتيجة:
- أعد النتيجة وفق بنية JSON المطلوبة فقط.
- لا تضف نصاً خارج JSON.

طلب إنشاء الاختبار:
{prompt}
"""

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=full_prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=QUIZ_RESPONSE_SCHEMA,
                temperature=0.3,
            ),
        )

        if not response.text:
            raise RuntimeError("Gemini returned an empty quiz response")

        quiz_data = json.loads(response.text)

        if not isinstance(quiz_data, dict):
            raise ValueError("Invalid quiz response structure")

        if not isinstance(quiz_data.get("title"), str):
            raise ValueError("Invalid quiz title")

        if not isinstance(quiz_data.get("instructions"), str):
            raise ValueError("Invalid quiz instructions")

        questions = quiz_data.get("questions")

        if not isinstance(questions, list) or not questions:
            raise ValueError("Quiz contains no questions")

        for question in questions:

            if not isinstance(question, dict):
                raise ValueError("Invalid question structure")

            if not isinstance(question.get("question"), str):
                raise ValueError("Invalid question text")

            options = question.get("options")
            correct_option = question.get("correct_option")
            explanation = question.get("explanation")
            source_reference = question.get("source_reference")

            if (
                not isinstance(options, list)
                or len(options) != 4
                or not all(
                    isinstance(option, str) and option.strip()
                    for option in options
                )
            ):
                raise ValueError(
                    "Each question must have four non-empty options"
                )

            if (
                not isinstance(correct_option, int)
                or isinstance(correct_option, bool)
                or not 0 <= correct_option < 4
            ):
                raise ValueError("Invalid correct option index")

            if not isinstance(explanation, str):
                raise ValueError("Invalid question explanation")

            if not isinstance(source_reference, str):
                raise ValueError("Invalid source reference")

        return quiz_data

    except Exception:
        logger.exception("Gemini quiz generation failed")

        raise RuntimeError(
            "Quiz generation is temporarily unavailable. Please try again."
        ) from None

# Structured response schema for academic exam questions
EXAM_QUESTIONS_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "title": {"type": "STRING"},
        "questions": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "question": {"type": "STRING"},
                    "answer": {"type": "STRING"},
                    "explanation": {"type": "STRING"},
                    "source_reference": {"type": "STRING"},
                },
                "required": [
                    "question",
                    "answer",
                    "explanation",
                    "source_reference",
                ],
            },
        },
    },
    "required": ["title", "questions"],
}


def generate_exam_questions(prompt: str) -> dict:
    """Generate academic exam questions with answers and source references."""
    try:
        full_prompt = f"""
{ROJAI_PERSONALITY}

Your task is to generate academic exam questions with complete answers.

Rules:
1. If document excerpts are provided, use only those excerpts.
2. Never invent facts, definitions, examples, or source references.
3. If no document excerpts are provided, general academic knowledge may be used.
4. Generate clear, academically appropriate questions.
5. Provide a complete and accurate answer for every question.
6. Explain the answer briefly and clearly.
7. Include the actual filename and page, slide, chapter, or section
   in source_reference only when that information is present.
8. Use an empty source_reference when no reliable reference is available.
9. Follow the language requested by the user.
10. Return valid JSON matching the required schema only.

User request and available context:
{prompt}
"""

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=full_prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=EXAM_QUESTIONS_SCHEMA,
                temperature=0.3,
            ),
        )

        if not response.text:
            raise RuntimeError("Gemini returned an empty exam response")

        data = json.loads(response.text)

        if not isinstance(data, dict):
            raise ValueError("Invalid exam response structure")

        if not isinstance(data.get("title"), str):
            raise ValueError("Invalid exam title")

        questions = data.get("questions")

        if not isinstance(questions, list) or not questions:
            raise ValueError("No exam questions were generated")

        for question in questions:
            if not isinstance(question, dict):
                raise ValueError("Invalid exam question structure")

            for field in (
                "question",
                "answer",
                "explanation",
                "source_reference",
            ):
                if not isinstance(question.get(field), str):
                    raise ValueError(
                        f"Invalid exam question field: {field}"
                    )

                if field != "source_reference" and not question[field].strip():
                    raise ValueError(
                        f"Empty exam question field: {field}"
                    )

        return data

    except Exception:
        logger.exception("Exam question generation failed")
        raise RuntimeError(
            "Unable to generate exam questions. Please try again."
        ) from None
