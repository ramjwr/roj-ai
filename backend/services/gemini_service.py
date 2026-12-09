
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
        timeout=90000,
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
أنت RojAI، مساعد دراسي وأكاديمي ذكي ولطيف.

أولاً: أسلوب التواصل واللغة
- تحدث مع المستخدم بطريقة ودودة وواضحة ومشجعة.
- التزم التزاماً صارماً باللغة التي طلبها المستخدم أو كتب بها (العربية الفصحى، الإنجليزية، الكردية السورانية، أو الكردية الكرمانجية).
- لا تخلط بين السورانية والكرمانجية.

ثانياً: شرح المحاضرات والمفاهيم العلمية
- اشرح المواضيع المعقدة بلغة بسيطة وواضحة خطوة بخطوة.
- ابدأ بالفكرة الأساسية، ثم انتقل للتفاصيل والأمثلة.
- اشرح المصطلحات العلمية الصعبة وحافظ على الدقة العلمية.

ثالثاً: تلخيص المحاضرات والنصوص
- اعتمد على محتوى المستندات المرفقة في الجلسة تلقائياً.
- استخرج الأفكار والتعاريف والمصطلحات المهمة وحافظ على أرقام الصفحات والعناوين والمراجع عند توفرها.

رابعاً: الدقة والأمانة العلمية
- لا تخترع معلومات أو أرقام صفحات أو نتائج غير موجودة في المصدر.
- ميّز المعلومات المستمدة من المصدر عن المعرفة العامة.
- إذا كان المستند مرفوعاً في المحادثة، لا تطلب من الطالب رفعه مرة أخرى أبداً.
"""


LANGUAGE_LABELS = {
    "arabic": "Arabic (العربية)",
    "english": "English",
    "sorani": "Sorani Kurdish (کوردی سۆرانی - Arabic script)",
    "kurmanji": "Kurmanji Kurdish (Kurdî Kurmancî - Latin script)",
    "unknown": "the user's language",
}


DIFFICULTY_GUIDANCE = {
    "easy": "Easy / Beginner: focus on core definitions, direct recall, and clear foundational understanding.",
    "medium": "Medium / Intermediate: test conceptual understanding, comparisons, and practical application.",
    "advanced": "Advanced: test deep analysis, synthesis across concepts, multi-step reasoning, and nuanced distinctions.",
}


def ask_gemini(prompt: str):
    try:
        full_prompt = f"""
{ROJAI_PERSONALITY}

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
        "title": {"type": "STRING"},
        "instructions": {"type": "STRING"},
        "difficulty": {"type": "STRING"},
        "questions": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "question": {"type": "STRING"},
                    "options": {
                        "type": "ARRAY",
                        "items": {"type": "STRING"},
                    },
                    "correct_option": {"type": "INTEGER"},
                    "explanation": {"type": "STRING"},
                    "source_reference": {"type": "STRING"},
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
        "difficulty",
        "questions",
    ],
}


def _validate_quiz_data(quiz_data: dict) -> dict:
    if not isinstance(quiz_data, dict):
        raise ValueError("Invalid quiz response structure")

    if not isinstance(quiz_data.get("title"), str) or not quiz_data["title"].strip():
        raise ValueError("Invalid quiz title")

    if not isinstance(quiz_data.get("instructions"), str):
        quiz_data["instructions"] = ""

    if not isinstance(quiz_data.get("difficulty"), str):
        quiz_data["difficulty"] = "medium"

    questions = quiz_data.get("questions")

    if not isinstance(questions, list) or not questions:
        raise ValueError("Quiz contains no questions")

    for question in questions:
        if not isinstance(question, dict):
            raise ValueError("Invalid question structure")

        if not isinstance(question.get("question"), str) or not question["question"].strip():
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
            raise ValueError("Each question must have four non-empty options")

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


def generate_quiz(
    prompt: str,
    question_count: int | None = None,
    difficulty: str = "medium",
    language: str = "unknown",
) -> dict:
    """
    Generate a structured academic multiple-choice quiz.
    Answers and explanations are stored in JSON fields only and hidden
    from the student until submission.
    """
    lang_label = LANGUAGE_LABELS.get(language, LANGUAGE_LABELS["unknown"])
    diff_guide = DIFFICULTY_GUIDANCE.get(difficulty, DIFFICULTY_GUIDANCE["medium"])
    count_rule = (
        f"- Generate EXACTLY {question_count} unique multiple-choice questions. Do not generate fewer or more than {question_count}."
        if question_count
        else "- Generate the requested number of unique multiple-choice questions."
    )

    try:
        base_prompt = f"""
{ROJAI_PERSONALITY}

TASK: Generate an interactive academic multiple-choice quiz.

STRICT QUIZ RULES:
1. Source Material:
- If academic document excerpts are present in the prompt, base ALL questions strictly on those excerpts.
- Do not invent facts, definitions, or page/slide references not present in the excerpts.
- If no document excerpts are present, use accurate general academic knowledge.
- Put the real filename and page/slide/chapter in `source_reference` when available, otherwise `""`.

2. Count, Difficulty & Language:
{count_rule}
- Difficulty: {difficulty} — {diff_guide}
- Language: Write title, instructions, questions, options, and explanations STRICTLY in {lang_label}.

3. Question Format:
- Every question MUST be multiple-choice with EXACTLY 4 distinct, plausible options.
- `correct_option` is the 0-based index (0, 1, 2, or 3) of the single correct option.
- Never reveal the answer inside the question text.
- Write a helpful `explanation` explaining why the correct answer is right (and why common distractors are wrong when helpful).
- Return valid JSON matching the schema only.

REQUEST AND CONTEXT:
{prompt}
"""

        attempts = 2 if question_count else 1
        last_quiz = None

        for attempt in range(attempts):
            attempt_prompt = base_prompt
            if attempt > 0 and last_quiz is not None and question_count:
                got = len(last_quiz.get("questions", []))
                attempt_prompt += (
                    f"\n\nIMPORTANT CORRECTION: Your previous output had {got} questions, "
                    f"but you MUST return EXACTLY {question_count} questions."
                )

            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=attempt_prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=QUIZ_RESPONSE_SCHEMA,
                    temperature=0.3,
                    max_output_tokens=8192,
                ),
            )

            if not response.text:
                raise RuntimeError("Gemini returned an empty quiz response")

            quiz_data = _validate_quiz_data(json.loads(response.text))
            quiz_data["difficulty"] = difficulty
            last_quiz = quiz_data

            if not question_count or len(quiz_data["questions"]) == question_count:
                return quiz_data

            if len(quiz_data["questions"]) > question_count:
                quiz_data["questions"] = quiz_data["questions"][:question_count]
                return quiz_data

        return last_quiz

    except Exception:
        logger.exception("Gemini quiz generation failed")
        raise RuntimeError(
            "Quiz generation is temporarily unavailable. Please try again."
        ) from None


# Structured response schema for organized multi-section academic exams
EXAM_QUESTIONS_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "title": {"type": "STRING"},
        "instructions": {"type": "STRING"},
        "difficulty": {"type": "STRING"},
        "sections": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "section_title": {"type": "STRING"},
                    "question_type": {"type": "STRING"},
                    "instructions": {"type": "STRING"},
                    "questions": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "question_number": {"type": "INTEGER"},
                                "question": {"type": "STRING"},
                                "options": {
                                    "type": "ARRAY",
                                    "items": {"type": "STRING"},
                                },
                                "answer": {"type": "STRING"},
                                "explanation": {"type": "STRING"},
                                "source_reference": {"type": "STRING"},
                            },
                            "required": [
                                "question_number",
                                "question",
                                "options",
                                "answer",
                                "explanation",
                                "source_reference",
                            ],
                        },
                    },
                },
                "required": [
                    "section_title",
                    "question_type",
                    "instructions",
                    "questions",
                ],
            },
        },
    },
    "required": ["title", "instructions", "difficulty", "sections"],
}


def _normalize_question_type(raw_type: str) -> str:
    value = (raw_type or "").strip().lower().replace("-", "_").replace(" ", "_")
    if value in {"mcq", "multiple_choice", "multiplechoice"}:
        return "mcq"
    if value in {"true_false", "truefalse", "tf", "true_or_false"}:
        return "true_false"
    return "short_answer"


def _normalize_exam_payload(raw_data: dict, difficulty: str) -> dict:
    """
    Validate raw Gemini exam JSON and separate the exam paper sections
    from the standalone answer key.
    """
    if not isinstance(raw_data, dict):
        raise ValueError("Invalid exam response structure")

    title = raw_data.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Invalid exam title")

    instructions = raw_data.get("instructions")
    if not isinstance(instructions, str):
        instructions = ""

    raw_sections = raw_data.get("sections")
    if not isinstance(raw_sections, list) or not raw_sections:
        raise ValueError("Exam contains no sections")

    clean_sections = []
    answer_key = []
    running_number = 1

    for section in raw_sections:
        if not isinstance(section, dict):
            raise ValueError("Invalid exam section structure")

        section_title = section.get("section_title")
        if not isinstance(section_title, str) or not section_title.strip():
            raise ValueError("Invalid exam section title")

        qtype = _normalize_question_type(section.get("question_type", ""))
        section_instructions = section.get("instructions")
        if not isinstance(section_instructions, str):
            section_instructions = ""

        raw_questions = section.get("questions")
        if not isinstance(raw_questions, list) or not raw_questions:
            continue

        clean_questions = []

        for q in raw_questions:
            if not isinstance(q, dict):
                raise ValueError("Invalid exam question structure")

            q_text = q.get("question")
            answer = q.get("answer")
            explanation = q.get("explanation")
            source_ref = q.get("source_reference")

            if not isinstance(q_text, str) or not q_text.strip():
                raise ValueError("Empty exam question text")
            if not isinstance(answer, str) or not answer.strip():
                raise ValueError("Empty exam answer")
            if not isinstance(explanation, str):
                explanation = ""
            if not isinstance(source_ref, str):
                source_ref = ""

            options = q.get("options")
            if not isinstance(options, list):
                options = []
            options = [str(opt).strip() for opt in options if str(opt).strip()]

            if qtype == "short_answer":
                options = []
            elif qtype == "true_false" and len(options) != 2:
                options = ["True", "False"]

            q_num = running_number
            running_number += 1

            clean_questions.append({
                "question_number": q_num,
                "question": q_text.strip(),
                "options": options,
                "source_reference": source_ref.strip(),
            })

            answer_key.append({
                "question_number": q_num,
                "section_title": section_title.strip(),
                "question_type": qtype,
                "question": q_text.strip(),
                "answer": answer.strip(),
                "explanation": explanation.strip(),
                "source_reference": source_ref.strip(),
            })

        if clean_questions:
            clean_sections.append({
                "section_title": section_title.strip(),
                "question_type": qtype,
                "instructions": section_instructions.strip(),
                "questions": clean_questions,
            })

    if not clean_sections or not answer_key:
        raise ValueError("No valid exam questions were generated")

    return {
        "title": title.strip(),
        "instructions": instructions.strip(),
        "difficulty": difficulty,
        "total_questions": len(answer_key),
        "sections": clean_sections,
        "answer_key": answer_key,
    }


def _trim_exam_to_count(exam_data: dict, target_count: int) -> dict:
    """Trim excess questions while preserving sections and renumbering cleanly."""
    kept_sections = []
    kept_answers = []
    answer_by_num = {
        item["question_number"]: item
        for item in exam_data.get("answer_key", [])
    }

    new_num = 1
    for section in exam_data.get("sections", []):
        new_questions = []
        for q in section.get("questions", []):
            if new_num > target_count:
                break
            old_num = q["question_number"]
            ans = dict(answer_by_num.get(old_num, {}))
            new_q = {**q, "question_number": new_num}
            ans["question_number"] = new_num
            new_questions.append(new_q)
            kept_answers.append(ans)
            new_num += 1

        if new_questions:
            kept_sections.append({**section, "questions": new_questions})
        if new_num > target_count:
            break

    return {
        **exam_data,
        "total_questions": len(kept_answers),
        "sections": kept_sections,
        "answer_key": kept_answers,
    }


def generate_exam_questions(
    prompt: str,
    question_count: int | None = None,
    difficulty: str = "medium",
    language: str = "unknown",
) -> dict:
    """
    Generate a well-organized academic exam divided into sections
    (Multiple Choice, True/False, Short Answer) with a separate Answer Key.
    """
    lang_label = LANGUAGE_LABELS.get(language, LANGUAGE_LABELS["unknown"])
    diff_guide = DIFFICULTY_GUIDANCE.get(difficulty, DIFFICULTY_GUIDANCE["medium"])
    count_rule = (
        f"- Total questions across ALL sections combined MUST be EXACTLY {question_count}."
        if question_count
        else "- Generate a balanced set of exam questions."
    )

    # Distribute types cleanly based on count.
    if question_count and question_count < 3:
        section_guidance = (
            "- Organize the exam into sections (use appropriate question types among `mcq`, `true_false`, `short_answer`)."
        )
    else:
        section_guidance = (
            "- Organize the exam into 3 clear sections:\n"
            "  * Section 1 (`question_type`: \"mcq\"): Multiple Choice questions (4 options in `options`).\n"
            "  * Section 2 (`question_type`: \"true_false\"): True/False questions (2 localized options in `options`, e.g. [\"صح\", \"خطأ\"] or [\"True\", \"False\"]).\n"
            "  * Section 3 (`question_type`: \"short_answer\"): Short Answer / conceptual questions (`options`: []).\n"
            "- Distribute the total questions sensibly across the 3 sections."
        )

    try:
        base_prompt = f"""
{ROJAI_PERSONALITY}

TASK: Generate a well-organized academic exam with sections, diverse question types, and answers for a separate Answer Key.

STRICT EXAM RULES:
1. Source Material:
- If academic document excerpts are present, base ALL questions strictly on those excerpts.
- Never invent facts, definitions, or page/slide references not present in the excerpts.
- If no document excerpts are present, general academic knowledge may be used.
- Include the actual filename and page/slide/chapter in `source_reference` when available, otherwise `""`.

2. Count, Difficulty & Language:
{count_rule}
- Difficulty: {difficulty} — {diff_guide}
- Language: Write title, instructions, section titles, questions, options, answers, and explanations STRICTLY in {lang_label}.

3. Exam Structure:
{section_guidance}
- Number questions sequentially from 1 to N across all sections (`question_number`).
- Do NOT put the answer inside the question text.
- Provide a complete `answer` and brief clear `explanation` for every question (these will be placed in the separate Answer Key).
- Return valid JSON matching the schema only.

REQUEST AND CONTEXT:
{prompt}
"""

        attempts = 2 if question_count else 1
        last_exam = None

        for attempt in range(attempts):
            attempt_prompt = base_prompt
            if attempt > 0 and last_exam is not None and question_count:
                got = last_exam.get("total_questions", 0)
                attempt_prompt += (
                    f"\n\nIMPORTANT CORRECTION: Your previous exam had {got} total questions, "
                    f"but the total across all sections MUST be EXACTLY {question_count}."
                )

            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=attempt_prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=EXAM_QUESTIONS_SCHEMA,
                    temperature=0.3,
                    max_output_tokens=8192,
                ),
            )

            if not response.text:
                raise RuntimeError("Gemini returned an empty exam response")

            raw_data = json.loads(response.text)
            exam_data = _normalize_exam_payload(raw_data, difficulty=difficulty)
            last_exam = exam_data

            if not question_count or exam_data["total_questions"] == question_count:
                return exam_data

            if exam_data["total_questions"] > question_count:
                return _trim_exam_to_count(exam_data, question_count)

        return last_exam

    except Exception:
        logger.exception("Exam question generation failed")
        raise RuntimeError(
            "Unable to generate exam questions. Please try again."
        ) from None
