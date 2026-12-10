
import { useState, useEffect, useRef } from "react";
import { api } from "../services/api";
import Message from "./Message";
import {
    getDirectionForLanguage,
    getTextDirection,
    getUiStrings,
    isRtlLanguage,
} from "../utils/i18n";

function mapDifficultyLabel(difficulty, t) {
    if (difficulty === "easy") return t.easy;
    if (difficulty === "advanced") return t.advanced;
    return t.medium;
}

function QuizCard({ quiz, quizId, sessionId, initialResult, language, uiLang }) {
    const [answers, setAnswers] = useState({});
    const [localResult, setLocalResult] = useState(null);
    const [submitting, setSubmitting] = useState(false);
    const [error, setError] = useState("");

    const result = localResult || initialResult || null;
    const questions = quiz?.questions || [];
    const submitted = Boolean(result);

    const fallbackDir = isRtlLanguage(uiLang) ? "rtl" : "ltr";
    const sampleText = `${quiz?.title || ""} ${questions[0]?.question || ""}`;
    const cardDir =
        language && language !== "unknown"
            ? getDirectionForLanguage(language, fallbackDir)
            : getTextDirection(sampleText, fallbackDir);

    const t = getUiStrings(
        language === "english"
            ? "en"
            : language === "sorani"
              ? "ckb"
              : language === "kurmanji"
                ? "kmr"
                : language === "arabic"
                  ? "ar"
                  : uiLang
    );

    function selectAnswer(questionIndex, optionIndex) {
        if (submitted || submitting) return;

        setAnswers((previous) => ({
            ...previous,
            [questionIndex]: optionIndex,
        }));
    }

    async function submitQuiz() {
        if (submitting || submitted) return;

        if (Object.keys(answers).length !== questions.length) {
            setError("يرجى الإجابة عن جميع الأسئلة قبل التسليم.");
            return;
        }

        if (!sessionId || !quizId) {
            setError("تعذر تحديد الاختبار أو المحادثة.");
            return;
        }

        try {
            setSubmitting(true);
            setError("");

            const orderedAnswers = questions.map((_, index) => answers[index]);

            const response = await api.post(
                `/chat/sessions/${sessionId}/quizzes/${quizId}/submit`,
                { answers: orderedAnswers }
            );

            setLocalResult(response.data);
        } catch (err) {
            console.error("Quiz submission failed:", err);

            if (err.response?.status === 409) {
                setError(
                    "تم تسليم هذا الاختبار مسبقاً. أعد فتح المحادثة لعرض النتيجة."
                );
            } else {
                setError(
                    err.response?.data?.detail ||
                        "تعذر تسليم الاختبار. حاول مرة أخرى."
                );
            }
        } finally {
            setSubmitting(false);
        }
    }

    return (
        <div
            dir={cardDir}
            className="mb-6 max-w-3xl rounded-2xl border border-[#E8E2F3] bg-white shadow-sm overflow-hidden text-start"
        >
            <div className="bg-gradient-to-r from-[#7662D9] to-[#A18FEF] p-5 text-white">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                    <div className="flex items-center gap-2">
                        <span className="text-xl">📝</span>
                        <span className="text-sm font-semibold opacity-95">
                            {t.quizLabel}
                        </span>
                    </div>

                    <div className="flex items-center gap-2 text-xs">
                        {quiz?.difficulty && (
                            <span className="rounded-full bg-white/20 px-2.5 py-1 font-medium">
                                {mapDifficultyLabel(quiz.difficulty, t)}
                            </span>
                        )}
                        <span className="rounded-full bg-white/20 px-2.5 py-1 font-medium">
                            {questions.length} {t.questionsUnit}
                        </span>
                    </div>
                </div>

                <h2 className="text-xl font-bold">{quiz.title}</h2>

                {quiz.instructions && (
                    <p className="text-sm mt-2 text-white/90">
                        {quiz.instructions}
                    </p>
                )}
            </div>

            <div className="p-5 space-y-6">
                {questions.map((question, questionIndex) => {
                    const questionResult = result?.results?.find(
                        (item) => item.question_number === questionIndex + 1
                    );

                    return (
                        <section
                            key={questionIndex}
                            className="border-b border-[#F0EDF5] pb-5 last:border-0"
                        >
                            <div className="flex gap-3 mb-4">
                                <span className="shrink-0 flex items-center justify-center w-8 h-8 rounded-lg bg-[#F0ECFF] text-[#7662D9] font-bold text-sm">
                                    {questionIndex + 1}
                                </span>

                                <div className="min-w-0 flex-1">
                                    <h3
                                        dir="auto"
                                        className="font-semibold text-[#393347] leading-relaxed pt-1"
                                    >
                                        {question.question}
                                    </h3>

                                    {question.source_reference && (
                                        <p className="mt-2 text-xs text-[#8B78B5] leading-relaxed">
                                            📚 {t.sourceLabel}: {question.source_reference}
                                        </p>
                                    )}
                                </div>
                            </div>

                            <div className="space-y-2 ps-1 sm:ps-11">
                                {(question.options || []).map((option, optionIndex) => {
                                    const selected = submitted
                                        ? questionResult?.selected_option === optionIndex
                                        : answers[questionIndex] === optionIndex;

                                    const correct =
                                        questionResult?.correct_option === optionIndex;

                                    const incorrect =
                                        submitted &&
                                        selected &&
                                        !questionResult?.is_correct;

                                    let optionClass =
                                        "border-[#EAE5F2] hover:border-[#A997F5] hover:bg-[#FAF8FF]";

                                    if (!submitted && selected) {
                                        optionClass =
                                            "border-[#7662D9] bg-[#F3F0FF] text-[#6652C9]";
                                    }

                                    if (submitted && correct) {
                                        optionClass =
                                            "border-green-400 bg-green-50 text-green-800";
                                    } else if (incorrect) {
                                        optionClass =
                                            "border-red-300 bg-red-50 text-red-700";
                                    }

                                    return (
                                        <button
                                            key={optionIndex}
                                            type="button"
                                            disabled={submitted || submitting}
                                            onClick={() =>
                                                selectAnswer(questionIndex, optionIndex)
                                            }
                                            className={`w-full flex items-center gap-3 text-start border rounded-xl p-3 transition ${optionClass} disabled:cursor-default`}
                                        >
                                            <span
                                                dir="ltr"
                                                className="shrink-0 flex items-center justify-center w-7 h-7 rounded-lg border border-current/20 text-xs font-bold"
                                            >
                                                {String.fromCharCode(65 + optionIndex)}
                                            </span>

                                            <span dir="auto" className="flex-1 text-sm leading-relaxed">
                                                {option}
                                            </span>

                                            {submitted && correct && <span>✓</span>}
                                            {submitted && incorrect && <span>✕</span>}
                                        </button>
                                    );
                                })}
                            </div>

                            {submitted && questionResult && (
                                <div
                                    className={`mt-3 ms-0 sm:ms-11 rounded-xl p-3 text-sm ${
                                        questionResult.is_correct
                                            ? "bg-green-50 text-green-800"
                                            : "bg-red-50 text-red-800"
                                    }`}
                                >
                                    <p className="font-semibold mb-1">
                                        {questionResult.is_correct
                                            ? t.correctBadge
                                            : t.incorrectBadge}
                                    </p>

                                    {!questionResult.is_correct && (
                                        <p className="mb-2">
                                            {t.correctAnswerLabel}{" "}
                                            <span className="font-medium">
                                                {questionResult.correct_answer}
                                            </span>
                                        </p>
                                    )}

                                    {questionResult.explanation && (
                                        <p dir="auto" className="leading-relaxed">
                                            {questionResult.explanation}
                                        </p>
                                    )}
                                </div>
                            )}
                        </section>
                    );
                })}

                {error && (
                    <div className="rounded-xl bg-red-50 text-red-600 p-3 text-sm">
                        {error}
                    </div>
                )}

                {submitted ? (
                    <div className="rounded-2xl bg-[#F5F2FF] p-5 text-center">
                        <p className="text-sm text-[#7662D9] font-semibold mb-2">
                            {t.quizCompleted}
                        </p>

                        <div
                            dir="ltr"
                            className="text-4xl font-bold text-[#393347] tabular-nums"
                        >
                            {result.score} / {result.total}
                        </div>

                        <p
                            dir="ltr"
                            className="text-lg font-semibold text-[#7662D9] mt-2 tabular-nums"
                        >
                            {result.percentage}%
                        </p>

                        <p className="text-sm text-[#898297] mt-2">
                            {result.score === result.total
                                ? t.allCorrectMsg
                                : t.reviewMsg}
                        </p>
                    </div>
                ) : (
                    <div>
                        <div className="flex justify-between text-xs text-[#9993A6] mb-3">
                            <span>{t.answeredProgress}</span>
                            <span dir="ltr" className="tabular-nums">
                                {Object.keys(answers).length} / {questions.length}
                            </span>
                        </div>

                        <div className="h-2 rounded-full bg-[#F0EDF5] overflow-hidden mb-4">
                            <div
                                className="h-full bg-[#8B78E5] transition-all"
                                style={{
                                    width: `${
                                        questions.length
                                            ? (Object.keys(answers).length / questions.length) *
                                              100
                                            : 0
                                    }%`,
                                }}
                            />
                        </div>

                        <button
                            type="button"
                            onClick={submitQuiz}
                            disabled={
                                submitting ||
                                questions.length === 0 ||
                                Object.keys(answers).length !== questions.length
                            }
                            className="w-full bg-[#7662D9] hover:bg-[#6652C9] text-white font-semibold rounded-xl py-3 transition disabled:opacity-40 disabled:cursor-not-allowed"
                        >
                            {submitting ? t.gradingQuiz : t.submitQuiz}
                        </button>
                    </div>
                )}
            </div>
        </div>
    );
}

function ExamQuestionsCard({ exam, language, uiLang }) {
    const [showAnswerKey, setShowAnswerKey] = useState(false);

    const hasSections = Array.isArray(exam?.sections) && exam.sections.length > 0;
    const legacyQuestions = exam?.questions || [];
    const totalQuestions =
        exam?.total_questions ||
        (hasSections
            ? exam.sections.reduce((sum, s) => sum + (s.questions?.length || 0), 0)
            : legacyQuestions.length);

    const answerKey = hasSections
        ? exam?.answer_key || []
        : legacyQuestions.map((item, idx) => ({
              question_number: idx + 1,
              question: item.question,
              answer: item.answer,
              explanation: item.explanation,
              source_reference: item.source_reference,
          }));

    const fallbackDir = isRtlLanguage(uiLang) ? "rtl" : "ltr";
    const sampleText = hasSections
        ? `${exam?.title || ""} ${exam.sections[0]?.section_title || ""} ${exam.sections[0]?.questions?.[0]?.question || ""}`
        : `${exam?.title || ""} ${legacyQuestions[0]?.question || ""}`;

    const examLang = language || exam?.language || "unknown";
    const cardDir =
        examLang && examLang !== "unknown"
            ? getDirectionForLanguage(examLang, fallbackDir)
            : getTextDirection(sampleText, fallbackDir);

    const t = getUiStrings(
        examLang === "english"
            ? "en"
            : examLang === "sorani"
              ? "ckb"
              : examLang === "kurmanji"
                ? "kmr"
                : examLang === "arabic"
                  ? "ar"
                  : uiLang
    );

    function typeBadgeLabel(qtype) {
        if (qtype === "mcq") return t.typeMcq;
        if (qtype === "true_false") return t.typeTrueFalse;
        return t.typeShortAnswer;
    }

    return (
        <div
            dir={cardDir}
            className="mb-6 max-w-3xl overflow-hidden rounded-2xl border border-[#E8E2F3] bg-white shadow-sm text-start"
        >
            <div className="bg-gradient-to-r from-[#6652C9] to-[#A18FEF] p-5 text-white">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                    <span className="text-sm font-semibold opacity-95">
                        🎓 {t.examLabel}
                    </span>

                    <div className="flex flex-wrap items-center gap-2 text-xs">
                        {exam?.difficulty && (
                            <span className="rounded-full bg-white/20 px-2.5 py-1 font-medium">
                                {mapDifficultyLabel(exam.difficulty, t)}
                            </span>
                        )}
                        {hasSections && (
                            <span className="rounded-full bg-white/20 px-2.5 py-1 font-medium">
                                {exam.sections.length} {t.sectionsUnit}
                            </span>
                        )}
                        <span className="rounded-full bg-white/20 px-2.5 py-1 font-medium">
                            {totalQuestions} {t.questionsUnit}
                        </span>
                    </div>
                </div>

                <h3 className="text-xl font-bold">{exam?.title || "Exam"}</h3>

                {exam?.instructions && (
                    <p className="mt-2 text-sm text-white/90">{exam.instructions}</p>
                )}
            </div>

            <div className="p-5 space-y-6">
                {hasSections ? (
                    exam.sections.map((section, sIdx) => (
                        <div
                            key={sIdx}
                            className="rounded-xl border border-[#EFEAF8] bg-[#FCFBFD] p-4"
                        >
                            <div className="flex flex-wrap items-center justify-between gap-2 mb-2 pb-2 border-b border-[#EDE8F6]">
                                <h4 className="font-bold text-[#4B3D96]">
                                    {section.section_title}
                                </h4>
                                <span className="text-xs font-semibold rounded-lg bg-[#EFEAFE] text-[#6652C9] px-2.5 py-1">
                                    {typeBadgeLabel(section.question_type)}
                                </span>
                            </div>

                            {section.instructions && (
                                <p className="text-xs text-[#777184] mb-4">
                                    {section.instructions}
                                </p>
                            )}

                            <div className="space-y-4">
                                {(section.questions || []).map((q, qIdx) => (
                                    <div
                                        key={qIdx}
                                        className="border-b border-[#F2EEF9] pb-4 last:border-0 last:pb-0"
                                    >
                                        <p dir="auto" className="font-semibold text-[#393347] leading-relaxed">
                                            <span className="text-[#7662D9] me-1.5">
                                                {q.question_number}.
                                            </span>
                                            {q.question}
                                        </p>

                                        {Array.isArray(q.options) && q.options.length > 0 && (
                                            <ul className="mt-2.5 grid grid-cols-1 sm:grid-cols-2 gap-2 ps-4">
                                                {q.options.map((opt, oIdx) => (
                                                    <li
                                                        key={oIdx}
                                                        className="flex items-center gap-2 rounded-lg border border-[#EAE5F2] bg-white px-3 py-2 text-sm text-[#393347]"
                                                    >
                                                        <span
                                                            dir="ltr"
                                                            className="shrink-0 w-6 h-6 rounded bg-[#F3F0FF] text-[#7662D9] text-xs font-bold flex items-center justify-center"
                                                        >
                                                            {String.fromCharCode(65 + oIdx)}
                                                        </span>
                                                        <span dir="auto" className="leading-snug">
                                                            {opt}
                                                        </span>
                                                    </li>
                                                ))}
                                            </ul>
                                        )}

                                        {section.question_type === "short_answer" && (
                                            <p className="mt-2 text-xs italic text-[#9993A6] ps-4">
                                                ✏️ {t.shortAnswerHint}
                                            </p>
                                        )}

                                        {q.source_reference && (
                                            <p className="mt-2 text-xs text-[#8B78B5] ps-4">
                                                📚 {t.sourceLabel}: {q.source_reference}
                                            </p>
                                        )}
                                    </div>
                                ))}
                            </div>
                        </div>
                    ))
                ) : (
                    legacyQuestions.map((item, index) => (
                        <section
                            key={index}
                            className="border-b border-[#F0EDF5] pb-4 last:border-0"
                        >
                            <h4 dir="auto" className="font-semibold leading-relaxed text-[#393347]">
                                {index + 1}. {item.question}
                            </h4>

                            {item.source_reference && (
                                <p className="mt-2 text-xs text-[#8B78B5]">
                                    📚 {t.sourceLabel}: {item.source_reference}
                                </p>
                            )}
                        </section>
                    ))
                )}

                {/* Separate Answer Key Toggle & Panel */}
                {answerKey.length > 0 && (
                    <div className="pt-2 border-t border-[#EDE8F6]">
                        <button
                            type="button"
                            onClick={() => setShowAnswerKey((prev) => !prev)}
                            className="w-full rounded-xl border border-[#D9D0F5] bg-[#F7F4FF] hover:bg-[#EFEAFE] text-[#5B45C4] font-semibold py-3 px-4 text-sm transition flex items-center justify-center gap-2"
                        >
                            <span>{showAnswerKey ? "🙈" : "🗝️"}</span>
                            <span>
                                {showAnswerKey ? t.hideAnswerKey : t.showAnswerKey}
                            </span>
                        </button>

                        {showAnswerKey && (
                            <div className="mt-4 rounded-2xl border border-[#DFD7F7] bg-[#FAF8FF] p-4 space-y-4">
                                <h4 className="font-bold text-[#5B45C4] text-base border-b border-[#E8E2F7] pb-2">
                                    📋 {t.answerKeyTitle}
                                </h4>

                                {answerKey.map((item, idx) => (
                                    <div
                                        key={idx}
                                        className="rounded-xl bg-white border border-[#EDE8F6] p-3.5 text-sm"
                                    >
                                        <p className="font-semibold text-[#393347]">
                                            <span className="text-[#7662D9] me-1.5">
                                                {item.question_number}.
                                            </span>
                                            <span className="text-green-700 font-bold">
                                                {item.answer}
                                            </span>
                                        </p>

                                        {item.explanation && (
                                            <p dir="auto" className="mt-1.5 text-[#5D576B] leading-relaxed">
                                                {item.explanation}
                                            </p>
                                        )}

                                        {item.source_reference && (
                                            <p className="mt-1.5 text-xs text-[#8B78B5]">
                                                📚 {t.sourceLabel}: {item.source_reference}
                                            </p>
                                        )}
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>
                )}
            </div>
        </div>
    );
}

function AssessmentPromptCard({ msg, onSubmitChoice, disabled, uiLang }) {
    const promptMeta = msg.assessmentPrompt || {};
    const lang = promptMeta.language || "unknown";
    const fallbackDir = isRtlLanguage(uiLang) ? "rtl" : "ltr";
    const cardDir =
        lang !== "unknown"
            ? getDirectionForLanguage(lang, fallbackDir)
            : getTextDirection(msg.text, fallbackDir);

    const t = getUiStrings(
        lang === "english"
            ? "en"
            : lang === "sorani"
              ? "ckb"
              : lang === "kurmanji"
                ? "kmr"
                : lang === "arabic"
                  ? "ar"
                  : uiLang
    );

    const [customNum, setCustomNum] = useState("");
    const [selectedDiff, setSelectedDiff] = useState(
        promptMeta.difficulty || "medium"
    );

    const assessmentType = promptMeta.assessment_type || "quiz";

    return (
        <div className="flex justify-start mb-5">
            <div
                dir={cardDir}
                className="max-w-[85%] sm:max-w-xl rounded-2xl bg-white border border-[#E8E2F3] p-5 shadow-sm text-start"
            >
                <div className="text-xs font-semibold text-[#7662D9] mb-2" dir="ltr">
                    ✦ RojAI
                </div>
                <p className="text-sm sm:text-[15px] text-[#292638] leading-relaxed whitespace-pre-line mb-4">
                    {msg.text}
                </p>

                <div className="mb-3">
                    <p className="text-xs font-semibold text-[#777184] mb-2">
                        {t.difficultyLabel}
                    </p>
                    <div className="flex flex-wrap gap-2">
                        {["easy", "medium", "advanced"].map((lvl) => (
                            <button
                                key={lvl}
                                type="button"
                                disabled={disabled}
                                onClick={() => setSelectedDiff(lvl)}
                                className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
                                    selectedDiff === lvl
                                        ? "border-[#7662D9] bg-[#F3F0FF] text-[#6652C9]"
                                        : "border-[#EAE5F2] text-[#777184] hover:border-[#C8BDF0]"
                                }`}
                            >
                                {mapDifficultyLabel(lvl, t)}
                            </button>
                        ))}
                    </div>
                </div>

                <p className="text-xs font-semibold text-[#777184] mb-2">
                    {t.questionCountLabel}
                </p>
                <div className="flex flex-wrap items-center gap-2">
                    {[5, 10, 20, 30, 50].map((cnt) => (
                        <button
                            key={cnt}
                            type="button"
                            disabled={disabled}
                            onClick={() =>
                                onSubmitChoice(assessmentType, cnt, selectedDiff)
                            }
                            className="px-3.5 py-1.5 rounded-xl bg-[#7662D9] hover:bg-[#6652C9] text-white text-xs font-semibold transition disabled:opacity-40"
                        >
                            {cnt}
                        </button>
                    ))}

                    <div className="flex items-center gap-1.5">
                        <input
                            type="number"
                            min="1"
                            max="100"
                            value={customNum}
                            onChange={(e) => setCustomNum(e.target.value)}
                            placeholder={t.customPlaceholder}
                            disabled={disabled}
                            className="w-24 rounded-xl border border-[#EAE5F2] px-2.5 py-1.5 text-xs outline-none focus:border-[#7662D9]"
                        />
                        <button
                            type="button"
                            disabled={
                                disabled ||
                                !Number.isInteger(Number(customNum)) ||
                                Number(customNum) < 1 ||
                                Number(customNum) > 100
                            }
                            onClick={() =>
                                onSubmitChoice(
                                    assessmentType,
                                    Number(customNum),
                                    selectedDiff
                                )
                            }
                            className="px-3 py-1.5 rounded-xl border border-[#7662D9] text-[#7662D9] hover:bg-[#F3F0FF] text-xs font-semibold transition disabled:opacity-40"
                        >
                            {t.quickGenerate}
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
}

export default function ChatBox({
    sessionId,
    onSessionCreated,
    setSessions,
    uiLang = "ar",
}) {
    const [message, setMessage] = useState("");
    const [messages, setMessages] = useState([]);
    const [questionCount, setQuestionCount] = useState("");
    const [customQuestionCount, setCustomQuestionCount] = useState("");
    const [difficulty, setDifficulty] = useState("");
    const [assessmentType, setAssessmentType] = useState("");
    const [loading, setLoading] = useState(false);
    const [historyLoading, setHistoryLoading] = useState(false);
    const [historyError, setHistoryError] = useState("");

    const [uploading, setUploading] = useState(false);
    const [uploadMessage, setUploadMessage] = useState("");
    const [uploadError, setUploadError] = useState("");

    const [documents, setDocuments] = useState([]);
    const [documentsError, setDocumentsError] = useState("");
    const [downloadingId, setDownloadingId] = useState(null);
    const [previewDoc, setPreviewDoc] = useState(null);
    const [previewLoading, setPreviewLoading] = useState(false);

    const messagesEndRef = useRef(null);
    const activeSessionIdRef = useRef(sessionId);
    const skipNextHistoryLoadRef = useRef(null);
    const fileInputRef = useRef(null);

    const t = getUiStrings(uiLang);

    useEffect(() => {
        activeSessionIdRef.current = sessionId;
    }, [sessionId]);

    // Load chat history when switching sessions.
    useEffect(() => {
        let cancelled = false;

        async function loadHistory() {
            if (!sessionId) {
                setMessages([]);
                setHistoryError("");
                setHistoryLoading(false);
                return;
            }

            if (skipNextHistoryLoadRef.current === sessionId) {
                skipNextHistoryLoadRef.current = null;
                return;
            }

            try {
                setHistoryLoading(true);
                setHistoryError("");

                const response = await api.get(`/chat/sessions/${sessionId}`);

                if (cancelled) return;

                const history = response.data.messages || [];

                setMessages(
                    history.map((item) => ({
                        role: item.role,
                        text: item.content ?? item.text ?? "",
                        messageType: item.message_type || "text",
                        language: item.language || "unknown",
                        quiz: item.quiz || null,
                        quizId: item.quiz_id || null,
                        quizResult: item.quiz_result || null,
                        exam: item.exam || null,
                        assessmentPrompt: item.assessment_prompt || null,
                    }))
                );
            } catch (error) {
                if (cancelled) return;

                console.error("Failed to load chat history:", error);
                setHistoryError("تعذر تحميل رسائل هذه المحادثة.");
                setMessages([]);
            } finally {
                if (!cancelled) {
                    setHistoryLoading(false);
                }
            }
        }

        loadHistory();

        return () => {
            cancelled = true;
        };
    }, [sessionId]);

    // Load documents whenever the active session changes.
    useEffect(() => {
        let cancelled = false;

        async function loadDocuments() {
            if (!sessionId) {
                setDocuments([]);
                setDocumentsError("");
                return;
            }

            try {
                setDocumentsError("");

                const response = await api.get(`/documents/session/${sessionId}`);

                if (!cancelled) {
                    setDocuments(response.data.documents || []);
                }
            } catch (error) {
                if (cancelled) return;

                console.error("Failed to load documents:", error);
                setDocumentsError("تعذر تحميل قائمة المستندات.");
            }
        }

        loadDocuments();

        return () => {
            cancelled = true;
        };
    }, [sessionId]);

    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [messages, loading, historyLoading]);

    async function refreshSessions() {
        try {
            const response = await api.get("/chat/sessions");
            setSessions(response.data.sessions || []);
        } catch (error) {
            console.error("Failed to refresh sessions:", error);
        }
    }

    async function refreshDocuments(currentSessionId) {
        if (!currentSessionId) {
            setDocuments([]);
            return;
        }

        try {
            setDocumentsError("");
            const response = await api.get(
                `/documents/session/${currentSessionId}`
            );
            setDocuments(response.data.documents || []);
        } catch (error) {
            console.error("Failed to refresh documents:", error);
            setDocumentsError("تعذر تحديث قائمة المستندات.");
        }
    }

    async function handleDownload(document) {
        const documentId = document.id ?? document.document_id;
        if (!documentId) {
            setDocumentsError("معرّف المستند غير متوفر.");
            return;
        }

        try {
            setDownloadingId(documentId);
            setDocumentsError("");

            const response = await api.get(`/documents/${documentId}/download`, {
                responseType: "blob",
            });

            const blobUrl = window.URL.createObjectURL(new Blob([response.data]));
            const link = window.document.createElement("a");
            link.href = blobUrl;
            link.download = document.filename || "document";

            window.document.body.appendChild(link);
            link.click();
            link.remove();

            window.URL.revokeObjectURL(blobUrl);
        } catch (error) {
            console.error("Download failed:", error);
            setDocumentsError("تعذر تنزيل المستند.");
        } finally {
            setDownloadingId(null);
        }
    }

    async function handlePreviewDocument(document) {
        const documentId = document.id ?? document.document_id;
        if (!documentId) return;

        try {
            setPreviewLoading(true);
            setDocumentsError("");
            const response = await api.get(`/documents/${documentId}/content`);
            setPreviewDoc(response.data);
        } catch (error) {
            console.error("Failed to preview document:", error);
            setDocumentsError("تعذر عرض محتوى المستند.");
        } finally {
            setPreviewLoading(false);
        }
    }

    async function handleDeleteDocument(document) {
        const documentId = document.id ?? document.document_id;
        if (!documentId) return;

        try {
            setDocumentsError("");
            await api.delete(`/documents/${documentId}`);
            await refreshDocuments(activeSessionIdRef.current);
        } catch (error) {
            console.error("Failed to delete document:", error);
            setDocumentsError("تعذر حذف المستند.");
        }
    }

    async function handleFileUpload(event) {
        const file = event.target.files?.[0];
        if (!file) return;

        const formData = new FormData();
        formData.append("file", file);

        try {
            setUploading(true);
            setUploadError("");
            setUploadMessage(t.uploading);

            let currentSessionId = activeSessionIdRef.current;

            if (!currentSessionId) {
                const sessionResponse = await api.post("/chat/sessions");
                currentSessionId = sessionResponse.data.session_id;

                if (!currentSessionId) {
                    throw new Error("تعذر إنشاء جلسة المحادثة.");
                }

                activeSessionIdRef.current = currentSessionId;
                skipNextHistoryLoadRef.current = currentSessionId;
                onSessionCreated(currentSessionId);
                await refreshSessions();
            }

            formData.append("session_id", currentSessionId);

            const response = await api.post("/documents/upload", formData);

            setUploadMessage(
                response.data.message ||
                    `${t.uploadSuccess} (${response.data.filename || file.name})`
            );

            await refreshDocuments(currentSessionId);
        } catch (error) {
            console.error("File upload failed:", error);

            setUploadError(
                error.response?.data?.detail ||
                    error.message ||
                    "فشل رفع الملف. حاول مرة أخرى."
            );

            setUploadMessage("");
        } finally {
            setUploading(false);

            if (fileInputRef.current) {
                fileInputRef.current.value = "";
            }
        }
    }

    function getAssessmentSettings() {
        const count =
            questionCount === "custom"
                ? Number(customQuestionCount)
                : Number(questionCount);

        if (!Number.isInteger(count) || count < 1 || count > 100) {
            return {
                error: "يرجى اختيار عدد صحيح للأسئلة بين 1 و100.",
            };
        }

        const effectiveDifficulty = ["easy", "medium", "advanced"].includes(
            difficulty
        )
            ? difficulty
            : "medium";

        return {
            settings: {
                question_count: count,
                difficulty: effectiveDifficulty,
            },
        };
    }

    async function sendChatPayload({
        textToSend,
        overrideAssessmentType = null,
        overrideQuestionCount = null,
        overrideDifficulty = null,
    }) {
        const trimmed = textToSend.trim();
        if (!trimmed || loading || historyLoading) return;

        setMessages((prev) => [...prev, { role: "user", text: trimmed }]);

        setMessage("");
        setAssessmentType("");
        setQuestionCount("");
        setCustomQuestionCount("");
        setDifficulty("");
        setUploadError("");
        setLoading(true);

        try {
            const payload = {
                message: trimmed,
            };

            if (activeSessionIdRef.current) {
                payload.session_id = activeSessionIdRef.current;
            }
            if (overrideAssessmentType) {
                payload.assessment_type = overrideAssessmentType;
            }
            if (overrideQuestionCount) {
                payload.question_count = overrideQuestionCount;
            }
            if (overrideDifficulty) {
                payload.difficulty = overrideDifficulty;
            }

            const response = await api.post("/chat", payload);
            const data = response.data;

            const answer = data.answer || "ما وصلني رد واضح من الخادم.";

            if (data.session_id) {
                const isNew = !activeSessionIdRef.current;
                activeSessionIdRef.current = data.session_id;

                if (isNew || !sessionId) {
                    skipNextHistoryLoadRef.current = data.session_id;
                    onSessionCreated(data.session_id);
                }

                await refreshSessions();
            }

            setMessages((prev) => [
                ...prev,
                {
                    role: "assistant",
                    text: answer,
                    messageType: data.message_type || "text",
                    language: data.language || "unknown",
                    quiz: data.quiz || null,
                    quizId: data.quiz_id || null,
                    exam: data.exam || null,
                    assessmentPrompt: data.assessment_prompt || null,
                },
            ]);
        } catch (error) {
            console.error("Chat error:", error);

            setMessages((prev) => [
                ...prev.slice(0, -1),
                {
                    role: "user",
                    text: trimmed,
                    failed: true,
                },
                {
                    role: "assistant",
                    text: "تعذر إرسال الرسالة. يمكنك المحاولة مرة أخرى.",
                },
            ]);
        } finally {
            setLoading(false);
        }
    }

    async function sendMessage() {
        if (loading || historyLoading) return;

        let current = message.trim();

        if (assessmentType) {
            const validation = getAssessmentSettings();
            if (validation.error) {
                setUploadError(validation.error);
                return;
            }

            const { question_count, difficulty: effectiveDiff } =
                validation.settings;

            if (!current) {
                current =
                    assessmentType === "quiz"
                        ? `${t.quizBtn} (${question_count} - ${mapDifficultyLabel(effectiveDiff, t)})`
                        : `${t.examBtn} (${question_count} - ${mapDifficultyLabel(effectiveDiff, t)})`;
            }

            await sendChatPayload({
                textToSend: current,
                overrideAssessmentType: assessmentType,
                overrideQuestionCount: question_count,
                overrideDifficulty: effectiveDiff,
            });
            return;
        }

        if (!current) return;

        await sendChatPayload({ textToSend: current });
    }

    function handleQuickAssessmentChoice(chosenType, count, diff) {
        const label =
            chosenType === "quiz"
                ? `${t.quizBtn}: ${count} (${mapDifficultyLabel(diff, t)})`
                : `${t.examBtn}: ${count} (${mapDifficultyLabel(diff, t)})`;

        sendChatPayload({
            textToSend: label,
            overrideAssessmentType: chosenType,
            overrideQuestionCount: count,
            overrideDifficulty: diff,
        });
    }

    function handleSuggestion(text) {
        setMessage(text);
    }

    return (
        <main className="flex h-full min-h-0 min-w-0 flex-1 flex-col bg-[#FCFBFE] text-[#302B40]">
            {/* Top bar from Rahman's layout */}
            <header className="z-10 flex h-[68px] shrink-0 items-center justify-between border-b border-[#EEEAF4] bg-white/90 pl-16 pr-4 backdrop-blur-md sm:px-7">
                <div className="flex min-w-0 items-center gap-3">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[#A997F5] to-[#7662D9] text-lg text-white shadow-sm shadow-violet-200">
                        ✦
                    </div>
                    <div className="min-w-0">
                        <h2 className="truncate text-sm font-bold text-[#393347] sm:text-base">
                            RojAI
                        </h2>
                        <p className="text-[11px] text-[#A09AAA]">
                            مساعدك الدراسي الذكي
                        </p>
                    </div>
                </div>
                <div className="hidden items-center gap-2 rounded-full border border-[#EAE5F2] bg-[#FAF9FC] px-3 py-1.5 sm:flex">
                    <span className="h-2 w-2 rounded-full bg-emerald-400" />
                    <span className="text-[11px] font-medium text-[#898297]">
                        جاهز للمساعدة
                    </span>
                </div>
            </header>

            {/* Conversation content: translated states and message cards are retained. */}
            <div className="min-h-0 flex-1 overflow-y-auto scroll-smooth px-3 py-5 sm:px-6 sm:py-7">
                <div className="mx-auto w-full max-w-4xl">
                    {historyLoading ? (
                        <div className="flex min-h-[55vh] items-center justify-center">
                            <div className="text-center">
                                <div className="mx-auto mb-4 h-10 w-10 animate-spin rounded-full border-4 border-[#E8E2FC] border-t-[#7662D9]" />
                                <p className="text-sm text-[#9993A6]">{t.loadingChat}</p>
                            </div>
                        </div>
                    ) : historyError ? (
                        <div className="flex min-h-[55vh] items-center justify-center">
                            <div className="max-w-md rounded-2xl border border-red-100 bg-red-50 p-6 text-center text-red-500">
                                <span className="text-3xl">⚠️</span>
                                <p className="mt-3 text-sm">{historyError}</p>
                            </div>
                        </div>
                    ) : messages.length === 0 ? (
                        <div className="flex min-h-[60vh] flex-col items-center justify-center py-8 text-center sm:py-12">
                            <div className="relative mb-7">
                                <div className="flex h-[76px] w-[76px] items-center justify-center rounded-[26px] bg-gradient-to-br from-[#B7A9FA] via-[#8D7AE8] to-[#6652C9] text-4xl text-white shadow-xl shadow-violet-200/70">
                                    ✦
                                </div>
                                <span className="absolute -bottom-1 -right-1 flex h-7 w-7 items-center justify-center rounded-full border-4 border-[#FCFBFE] bg-emerald-400 text-xs text-white">
                                    ✓
                                </span>
                            </div>
                            <p className="mb-3 text-[11px] font-bold uppercase tracking-[0.22em] text-[#9989D8]">
                                {t.welcomeBadge}
                            </p>
                            <h1 className="mb-3 text-3xl font-extrabold tracking-tight text-[#302B40] sm:text-4xl">
                                {t.welcomeTitle}
                            </h1>
                            <p className="mb-9 max-w-lg text-sm leading-7 text-[#96909F] sm:text-base">
                                {t.welcomeSubtitle}
                            </p>
                            <div className="grid w-full max-w-2xl grid-cols-1 gap-3 text-start sm:grid-cols-2 sm:gap-4">
                                {t.suggestions.map((item) => (
                                    <button
                                        key={item.title}
                                        type="button"
                                        onClick={() => handleSuggestion(item.prompt)}
                                        className="group rounded-2xl border border-[#EEEAF4] bg-white p-4 shadow-[0_3px_14px_rgba(70,50,120,0.035)] transition-all duration-200 hover:-translate-y-1 hover:border-[#D9D0F5] hover:bg-[#FBF9FF] hover:shadow-lg hover:shadow-violet-100/70 sm:p-5"
                                    >
                                        <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-[#F1EDFF] text-xl transition-colors group-hover:bg-[#E9E2FF]">
                                            {item.icon}
                                        </div>
                                        <h3 className="mb-1 text-sm font-bold text-[#393347]">
                                            {item.title}
                                        </h3>
                                        <p className="text-xs leading-5 text-[#A09AAA]">
                                            {item.description}
                                        </p>
                                    </button>
                                ))}
                            </div>
                        </div>
                    ) : (
                        <div className="space-y-2 py-2 sm:py-4">
                            {messages.map((msg, index) => (
                                <div key={index}>
                                    {msg.messageType === "exam_questions" && msg.exam ? (
                                        <div className="mb-6 flex justify-start">
                                            <div className="w-full max-w-[95%] sm:max-w-[90%]">
                                                <ExamQuestionsCard
                                                    exam={msg.exam}
                                                    language={msg.language}
                                                    uiLang={uiLang}
                                                />
                                            </div>
                                        </div>
                                    ) : msg.messageType === "quiz" && msg.quiz ? (
                                        <div className="mb-6 flex justify-start">
                                            <div className="w-full max-w-[95%] sm:max-w-[90%]">
                                                <QuizCard
                                                    quiz={msg.quiz}
                                                    quizId={msg.quizId}
                                                    sessionId={sessionId}
                                                    language={msg.language}
                                                    uiLang={uiLang}
                                                    initialResult={
                                                        messages.find(
                                                            (item) =>
                                                                item.messageType === "quiz_result" &&
                                                                item.quizResult?.quiz_id === msg.quizId
                                                        )?.quizResult
                                                    }
                                                />
                                            </div>
                                        </div>
                                    ) : msg.messageType === "quiz_result" ? null : msg.messageType === "assessment_prompt" ? (
                                        <AssessmentPromptCard
                                            msg={msg}
                                            disabled={loading || historyLoading}
                                            onSubmitChoice={handleQuickAssessmentChoice}
                                            uiLang={uiLang}
                                        />
                                    ) : (
                                        <Message
                                            role={msg.role}
                                            text={msg.text}
                                            failed={msg.failed}
                                            uiLang={uiLang}
                                        />
                                    )}
                                </div>
                            ))}

                            {loading && (
                                <div className="mb-5 flex justify-start">
                                    <div className="rounded-2xl border border-[#EEEAF4] bg-white px-5 py-4 shadow-sm shadow-violet-100/40">
                                        <div className="flex items-center gap-3">
                                            <span className="text-lg text-[#7662D9]">✦</span>
                                            <span className="text-sm text-[#898297]">{t.thinking}</span>
                                            <div className="flex gap-1">
                                                <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-[#A997F5]" />
                                                <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-[#A997F5] [animation-delay:150ms]" />
                                                <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-[#A997F5] [animation-delay:300ms]" />
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            )}
                            <div ref={messagesEndRef} />
                        </div>
                    )}
                </div>
            </div>

            {/* Composer footer: quick document actions, document controls, assessment settings and message input. */}
            <footer className="shrink-0 border-t border-[#EEEAF4] bg-white/90 px-3 pb-3 pt-3 backdrop-blur-md sm:px-6 sm:pb-4 sm:pt-4">
                {documents.length > 0 && (
                    <section className="mx-auto mb-3 w-full max-w-4xl overflow-hidden rounded-2xl border border-[#E8E2F3] bg-white shadow-sm">
                        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#F0EDF5] px-4 py-3 sm:px-5">
                            <div>
                                <h3 className="text-sm font-bold text-[#393347]">
                                    📚 {t.sessionDocs} ({documents.length})
                                </h3>
                                <span className="text-[11px] text-[#9993A6]">
                                    مستندات هذه المحادثة
                                </span>
                            </div>
                            <div className="flex flex-wrap gap-1.5">
                                <button
                                    type="button"
                                    disabled={loading}
                                    onClick={() => sendChatPayload({ textToSend: t.quickSummarizePrompt })}
                                    className="rounded-lg bg-[#F5F2FF] px-2.5 py-1 text-xs font-semibold text-[#5B45C4] transition hover:bg-[#EAE3FF] disabled:opacity-40"
                                >
                                    {t.quickSummarize}
                                </button>
                                <button
                                    type="button"
                                    disabled={loading}
                                    onClick={() => sendChatPayload({ textToSend: t.quickExplainPrompt })}
                                    className="rounded-lg bg-[#F5F2FF] px-2.5 py-1 text-xs font-semibold text-[#5B45C4] transition hover:bg-[#EAE3FF] disabled:opacity-40"
                                >
                                    {t.quickExplain}
                                </button>
                                <button
                                    type="button"
                                    disabled={loading}
                                    onClick={() => sendChatPayload({ textToSend: t.quickSimplifyPrompt })}
                                    className="rounded-lg bg-[#F5F2FF] px-2.5 py-1 text-xs font-semibold text-[#5B45C4] transition hover:bg-[#EAE3FF] disabled:opacity-40"
                                >
                                    {t.quickSimplify}
                                </button>
                            </div>
                        </div>
                        <div className="space-y-2 p-3 sm:p-4">
                            {documents.map((document) => {
                                const documentId = document.id ?? document.document_id;
                                return (
                                    <div
                                        key={documentId}
                                        className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#EDE8F6] bg-[#FAF9FC] p-3 transition hover:bg-[#F5F2FB]"
                                    >
                                        <div className="flex min-w-0 items-center gap-3">
                                            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-white text-lg shadow-sm">
                                                📄
                                            </div>
                                            <div className="min-w-0">
                                                <p className="max-w-[220px] truncate text-sm font-semibold text-[#393347]" title={document.filename}>
                                                    {document.filename}
                                                </p>
                                                {document.status && (
                                                    <p className="mt-1 text-[11px] text-[#9993A6]">الحالة: {document.status}</p>
                                                )}
                                            </div>
                                        </div>
                                        <div className="flex shrink-0 items-center gap-3 text-xs">
                                            <button
                                                type="button"
                                                onClick={() => handlePreviewDocument(document)}
                                                disabled={previewLoading}
                                                className="font-medium text-[#7662D9] hover:underline disabled:opacity-40"
                                                title={t.preview}
                                            >
                                                {previewLoading ? "⏳" : t.preview}
                                            </button>
                                            <button
                                                type="button"
                                                onClick={() => handleDownload(document)}
                                                disabled={!documentId || downloadingId === documentId}
                                                className="font-bold text-[#7662D9] hover:underline disabled:opacity-40"
                                                title={t.download}
                                            >
                                                {downloadingId === documentId ? "⏳" : "⬇ " + t.download}
                                            </button>
                                            <button
                                                type="button"
                                                onClick={() => handleDeleteDocument(document)}
                                                className="font-medium text-[#A09AAA] hover:text-red-500"
                                                title={t.deleteDoc}
                                            >
                                                ✕
                                            </button>
                                        </div>
                                    </div>
                                );
                            })}
                        </div>
                    </section>
                )}

                {documentsError && (
                    <p className="mx-auto mb-2 w-full max-w-4xl px-2 text-xs text-red-600">{documentsError}</p>
                )}

                {assessmentType && (
                    <div className="mx-auto mb-3 w-full max-w-4xl rounded-2xl border border-[#EAE5F2] bg-white p-4 shadow-sm">
                        <div className="mb-3 flex items-center justify-between">
                            <h3 className="font-semibold text-[#393347]">
                                {assessmentType === "quiz" ? t.quizSettings : t.examSettings}
                            </h3>
                            <button
                                type="button"
                                onClick={() => setAssessmentType("")}
                                className="text-sm text-red-500"
                            >
                                {t.cancel}
                            </button>
                        </div>
                        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                            <div>
                                <label className="mb-2 block text-sm text-[#777184]">{t.questionCountLabel}</label>
                                <select
                                    value={questionCount}
                                    onChange={(e) => setQuestionCount(e.target.value)}
                                    className="w-full rounded-xl border border-[#EAE5F2] bg-white p-3 text-sm"
                                >
                                    <option value="">{t.chooseCount}</option>
                                    {[5, 10, 20, 30, 50].map((count) => (
                                        <option key={count} value={String(count)}>{count}</option>
                                    ))}
                                    <option value="custom">{t.customCount}</option>
                                </select>
                                {questionCount === "custom" && (
                                    <input
                                        type="number"
                                        min="1"
                                        max="100"
                                        value={customQuestionCount}
                                        onChange={(e) => setCustomQuestionCount(e.target.value)}
                                        placeholder={t.customPlaceholder}
                                        className="mt-2 w-full rounded-xl border border-[#EAE5F2] p-3 text-sm"
                                    />
                                )}
                            </div>
                            <div>
                                <label className="mb-2 block text-sm text-[#777184]">{t.difficultyLabel}</label>
                                <select
                                    value={difficulty}
                                    onChange={(e) => setDifficulty(e.target.value)}
                                    className="w-full rounded-xl border border-[#EAE5F2] bg-white p-3 text-sm"
                                >
                                    <option value="">{t.chooseDifficulty}</option>
                                    <option value="easy">{t.easy}</option>
                                    <option value="medium">{t.medium}</option>
                                    <option value="advanced">{t.advanced}</option>
                                </select>
                            </div>
                        </div>
                    </div>
                )}

                <form
                    onSubmit={(e) => {
                        e.preventDefault();
                        sendMessage();
                    }}
                    className="mx-auto w-full max-w-4xl"
                >
                    <div className="rounded-[22px] border border-[#E8E2F3] bg-white p-2 shadow-[0_5px_24px_rgba(75,55,130,0.07)] transition-all duration-200 focus-within:border-[#B9A9F2] focus-within:shadow-[0_6px_28px_rgba(118,98,217,0.13)]">
                        <input
                            ref={fileInputRef}
                            type="file"
                            accept=".pdf,.docx,.doc,.txt,.rtf,.odt,.pptx,.ppt,.odp,.xlsx,.xls,.csv,.ods,.epub,.ipynb,.tex,.bib,.ris,.nbib,.jats,.nxml,.eml,.mbox,.png,.jpg,.jpeg,.tif,.tiff,.bmp,.webp,.mp3,.wav,.m4a,.mp4,.mov,.avi,.html,.htm,.md,.markdown,.json,.xml,.yaml,.yml,.toml"
                            onChange={handleFileUpload}
                            className="hidden"
                        />
                        <textarea
                            value={message}
                            onChange={(e) => setMessage(e.target.value)}
                            onKeyDown={(e) => {
                                if (e.key === "Enter" && !e.shiftKey) {
                                    e.preventDefault();
                                    sendMessage();
                                }
                            }}
                            placeholder={t.placeholder || "اكتب رسالتك إلى RojAI..."}
                            disabled={loading || historyLoading}
                            rows={2}
                            dir="auto"
                            className="max-h-36 min-h-[48px] w-full resize-none bg-transparent px-3 py-2 text-sm leading-6 text-[#393347] outline-none placeholder:text-[#B1ABB9] disabled:opacity-60 sm:px-4"
                        />
                        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#F2EFF7] px-1 pt-2">
                            <div className="flex flex-wrap items-center gap-2">
                                <button
                                    type="button"
                                    onClick={() => fileInputRef.current?.click()}
                                    disabled={uploading || loading || historyLoading}
                                    title={t.uploadFile}
                                    aria-label={t.uploadFile}
                                    className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-[#EEEAF4] bg-[#FCFBFE] text-lg text-[#7662D9] transition hover:border-[#D9D0F5] hover:bg-[#F3F0FF] disabled:cursor-not-allowed disabled:opacity-40"
                                >
                                    {uploading ? "⏳" : "＋"}
                                </button>
                                <button
                                    type="button"
                                    onClick={() => setAssessmentType((prev) => prev === "quiz" ? "" : "quiz")}
                                    disabled={loading || historyLoading}
                                    className={`shrink-0 rounded-xl border px-3 py-2 text-xs font-medium transition disabled:opacity-40 sm:text-sm ${assessmentType === "quiz" ? "border-[#7662D9] bg-[#F3F0FF] text-[#6652C9]" : "border-[#EAE5F2] text-[#7662D9] hover:bg-[#F8F5FF]"}`}
                                >
                                    {t.quizBtn}
                                </button>
                                <button
                                    type="button"
                                    onClick={() => setAssessmentType((prev) => prev === "exam" ? "" : "exam")}
                                    disabled={loading || historyLoading}
                                    className={`shrink-0 rounded-xl border px-3 py-2 text-xs font-medium transition disabled:opacity-40 sm:text-sm ${assessmentType === "exam" ? "border-[#7662D9] bg-[#F3F0FF] text-[#6652C9]" : "border-[#EAE5F2] text-[#7662D9] hover:bg-[#F8F5FF]"}`}
                                >
                                    {t.examBtn}
                                </button>
                                <span className="hidden text-[11px] text-[#AAA4B2] lg:inline">
                                    ارفع محاضرة أو ملفاً للدراسة معه
                                </span>
                            </div>
                            <button
                                type="submit"
                                disabled={(!message.trim() && !assessmentType) || loading || historyLoading}
                                className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#7662D9] to-[#8B78E5] px-4 py-2.5 text-sm font-bold text-white shadow-md shadow-violet-200/70 transition-all duration-200 hover:-translate-y-0.5 hover:shadow-lg hover:shadow-violet-200 disabled:translate-y-0 disabled:cursor-not-allowed disabled:opacity-40 disabled:shadow-none sm:px-5"
                            >
                                <span>{t.send}</span>
                                <span aria-hidden="true">↑</span>
                            </button>
                        </div>
                    </div>
                    {uploadMessage && (
                        <p className="mt-2 px-2 text-xs text-emerald-700">✓ {uploadMessage}</p>
                    )}
                    {uploadError && (
                        <p className="mt-2 px-2 text-xs text-red-600">{uploadError}</p>
                    )}
                    <p className="mt-3 text-center text-[10px] leading-5 text-[#B1ABB9] sm:text-[11px]">
                        {t.disclaimer}
                        <span className="mx-2">•</span>
                        Enter للإرسال · Shift + Enter لسطر جديد
                        <span className="mx-2">•</span>
                        قد يخطئ RojAI أحيانًا، فتحقّق من المعلومات المهمة.
                    </p>
                </form>
            </footer>

            {/* Extracted document content preview modal from the existing implementation. */}
            {previewDoc && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
                    <div className="flex max-h-[80vh] w-full max-w-3xl flex-col rounded-2xl border border-[#E8E2F3] bg-white shadow-xl">
                        <div className="flex items-center justify-between border-b border-[#F0EDF5] p-4">
                            <div>
                                <h3 className="font-bold text-[#393347]">📄 {previewDoc.filename}</h3>
                                <p className="text-xs text-[#8B78B5]">
                                    {t.extractedContent} ({previewDoc.chunks_count})
                                </p>
                            </div>
                            <button
                                type="button"
                                onClick={() => setPreviewDoc(null)}
                                className="rounded-lg bg-[#F5F2FF] px-3 py-1.5 text-sm font-semibold text-[#7662D9]"
                            >
                                {t.close}
                            </button>
                        </div>
                        <div className="space-y-4 overflow-y-auto p-4">
                            {(previewDoc.chunks || []).map((chunk, idx) => (
                                <div key={idx} className="rounded-xl border border-[#EFEAF8] bg-[#FAF9FC] p-3 text-sm">
                                    <div className="mb-1 text-xs font-semibold text-[#7662D9]">
                                        #{idx + 1}{chunk.page_number ? ` • Page ${chunk.page_number}` : ""}
                                    </div>
                                    <div dir="auto" className="whitespace-pre-wrap leading-relaxed text-[#393347]">
                                        {chunk.content}
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            )}
        </main>
    );
}
