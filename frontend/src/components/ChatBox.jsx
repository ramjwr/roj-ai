
import { useState, useEffect, useRef } from "react";
import { api } from "../services/api";
import Message from "./Message";

function QuizCard({ quiz, quizId, sessionId, initialResult }) {
    const [answers, setAnswers] = useState({});
    const [result, setResult] = useState(initialResult || null);
    const [submitting, setSubmitting] = useState(false);
    const [error, setError] = useState("");

    const questions = quiz?.questions || [];
    const submitted = Boolean(result);

    function selectAnswer(questionIndex, optionIndex) {
        if (submitted || submitting) return;

        setAnswers((previous) => ({
            ...previous,
            [questionIndex]: optionIndex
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

            const orderedAnswers = questions.map(
                (_, index) => answers[index]
            );

            const response = await api.post(
                `/chat/sessions/${sessionId}/quizzes/${quizId}/submit`,
                { answers: orderedAnswers }
            );

            setResult(response.data);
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
        <div className="mb-6 max-w-3xl rounded-2xl border border-[#E8E2F3] bg-white shadow-sm overflow-hidden">
            <div className="bg-gradient-to-r from-[#7662D9] to-[#A18FEF] p-5 text-white">
                <div className="flex items-center gap-2 mb-2">
                    <span className="text-xl">📝</span>
                    <span className="text-sm font-semibold opacity-90">
                        RojAI Interactive Quiz
                    </span>
                </div>

                <h2 className="text-xl font-bold">
                    {quiz.title}
                </h2>

                {quiz.instructions && (
                    <p className="text-sm mt-2 text-white/90">
                        {quiz.instructions}
                    </p>
                )}
            </div>

            <div className="p-5 space-y-6">
                {questions.map((question, questionIndex) => {
                    const questionResult = result?.results?.find(
                        (item) =>
                            item.question_number === questionIndex + 1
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

                                <div className="min-w-0">
                                    <h3 className="font-semibold text-[#393347] leading-relaxed pt-1">
                                        {question.question}
                                    </h3>

                                    {question.source_reference && (
                                        <p className="mt-2 text-xs text-[#8B78B5] leading-relaxed">
                                            📚 المصدر: {question.source_reference}
                                        </p>
                                    )}
                                </div>
                            </div>

                            <div className="space-y-2 pr-1 sm:pr-11">
                                {(question.options || []).map(
                                    (option, optionIndex) => {
                                        const selected =
                                            answers[questionIndex] === optionIndex;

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
                                                    selectAnswer(
                                                        questionIndex,
                                                        optionIndex
                                                    )
                                                }
                                                className={`w-full flex items-center gap-3 text-left border rounded-xl p-3 transition ${optionClass} disabled:cursor-default`}
                                            >
                                                <span className="shrink-0 flex items-center justify-center w-7 h-7 rounded-lg border border-current/20 text-xs font-bold">
                                                    {String.fromCharCode(65 + optionIndex)}
                                                </span>

                                                <span className="flex-1 text-sm leading-relaxed">
                                                    {option}
                                                </span>

                                                {submitted && correct && <span>✓</span>}
                                                {submitted && incorrect && <span>✕</span>}
                                            </button>
                                        );
                                    }
                                )}
                            </div>

                            {submitted && questionResult && (
                                <div
                                    className={`mt-3 mr-0 sm:mr-11 rounded-xl p-3 text-sm ${
                                        questionResult.is_correct
                                            ? "bg-green-50 text-green-800"
                                            : "bg-red-50 text-red-800"
                                    }`}
                                >
                                    <p className="font-semibold mb-1">
                                        {questionResult.is_correct
                                            ? "إجابة صحيحة ✓"
                                            : "إجابة غير صحيحة"}
                                    </p>

                                    {!questionResult.is_correct && (
                                        <p className="mb-2">
                                            الإجابة الصحيحة:{" "}
                                            {questionResult.correct_answer}
                                        </p>
                                    )}

                                    {questionResult.explanation && (
                                        <p className="leading-relaxed">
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
                            اكتمل الاختبار
                        </p>

                        <div className="text-4xl font-bold text-[#393347]">
                            {result.score} / {result.total}
                        </div>

                        <p className="text-lg font-semibold text-[#7662D9] mt-2">
                            {result.percentage}%
                        </p>

                        <p className="text-sm text-[#898297] mt-2">
                            {result.score === result.total
                                ? "أحسنت! جميع إجاباتك صحيحة."
                                : "تم تصحيح إجاباتك. راجع التفسيرات لتحسين فهمك."}
                        </p>
                    </div>
                ) : (
                    <div>
                        <div className="flex justify-between text-xs text-[#9993A6] mb-3">
                            <span>الإجابات المكتملة</span>
                            <span>
                                {Object.keys(answers).length} / {questions.length}
                            </span>
                        </div>

                        <div className="h-2 rounded-full bg-[#F0EDF5] overflow-hidden mb-4">
                            <div
                                className="h-full bg-[#8B78E5] transition-all"
                                style={{
                                    width: `${
                                        questions.length
                                            ? (Object.keys(answers).length / questions.length) * 100
                                            : 0
                                    }%`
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
                            {submitting
                                ? "جارٍ تصحيح الإجابات..."
                                : "تسليم الاختبار"}
                        </button>
                    </div>
                )}
            </div>
        </div>
    );
}

function ExamQuestionsCard({ exam }) {
    const questions = exam?.questions || [];

    return (
        <div className="mb-6 max-w-3xl overflow-hidden rounded-2xl border border-[#E8E2F3] bg-white shadow-sm">
            <div className="bg-gradient-to-r from-[#6652C9] to-[#A18FEF] p-5 text-white">
                <h3 className="text-lg font-bold">
                    {exam?.title || "Exam Questions"}
                </h3>
                <p className="mt-1 text-sm opacity-90">
                    {questions.length} questions with answers
                </p>
            </div>

            <div className="space-y-5 p-5">
                {questions.map((item, index) => (
                    <section
                        key={index}
                        className="border-b border-[#F0EDF5] pb-5 last:border-0"
                    >
                        <h4 className="font-semibold leading-relaxed text-[#393347]">
                            {index + 1}. {item.question}
                        </h4>

                        <div className="mt-3 rounded-xl bg-[#F5F2FF] p-3">
                            <p className="mb-1 text-xs font-bold text-[#7662D9]">
                                Answer
                            </p>
                            <p className="text-sm leading-relaxed text-[#393347]">
                                {item.answer}
                            </p>
                        </div>

                        {item.explanation && (
                            <p className="mt-3 text-sm leading-relaxed text-[#777184]">
                                {item.explanation}
                            </p>
                        )}

                        {item.source_reference && (
                            <p className="mt-2 text-xs text-[#8B78B5]">
                                Source: {item.source_reference}
                            </p>
                        )}
                    </section>
                ))}
            </div>
        </div>
    );
}

export default function ChatBox({
    sessionId,
    onSessionCreated,
    setSessions
}) {
    const [message, setMessage] = useState("");
    const [messages, setMessages] = useState([]);
    const [loading, setLoading] = useState(false);
    const [historyLoading, setHistoryLoading] = useState(false);
    const [historyError, setHistoryError] = useState("");

    const [uploading, setUploading] = useState(false);
    const [uploadMessage, setUploadMessage] = useState("");
    const [uploadError, setUploadError] = useState("");

    const [documents, setDocuments] = useState([]);
    const [documentsError, setDocumentsError] = useState("");
    const [downloadingId, setDownloadingId] = useState(null);

    const messagesEndRef = useRef(null);
    const activeSessionIdRef = useRef(sessionId);
    const fileInputRef = useRef(null);

    useEffect(() => {
        activeSessionIdRef.current = sessionId;
    }, [sessionId]);

    // Load chat history.
    useEffect(() => {
        let cancelled = false;

        async function loadHistory() {
            if (!sessionId) {
                setMessages([]);
                setHistoryError("");
                setHistoryLoading(false);
                return;
            }

            try {
                setHistoryLoading(true);
                setHistoryError("");

                const response = await api.get(
                    `/chat/sessions/${sessionId}`
                );

                if (cancelled) return;

                const history = response.data.messages || [];

                setMessages(
                    history.map((item) => ({
                        role: item.role,
                        text: item.content ?? item.text ?? "",
                        messageType: item.message_type || "text",
                        quiz: item.quiz || null,
                        quizId: item.quiz_id || null,
                        quizResult: item.quiz_result || null,
                        exam: item.exam || null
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

                const response = await api.get(
                    `/documents/session/${sessionId}`
                );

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
        messagesEndRef.current?.scrollIntoView({
            behavior: "smooth"
        });
    }, [messages, loading, historyLoading, documents]);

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

    // Download an uploaded document.
    async function handleDownload(document) {
        const documentId = document.id ?? document.document_id;

        if (!documentId) {
            setDocumentsError("معرّف المستند غير متوفر.");
            return;
        }

        try {
            setDownloadingId(documentId);
            setDocumentsError("");

            const response = await api.get(
                `/documents/${documentId}/download`,
                { responseType: "blob" }
            );

            const blobUrl = window.URL.createObjectURL(
                new Blob([response.data])
            );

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

   async function handleFileUpload(event) {
    const file = event.target.files?.[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    try {
        setUploading(true);
        setUploadError("");
        setUploadMessage("جاري رفع الملف ومعالجته...");

        let currentSessionId = activeSessionIdRef.current;

        // Create a session if this is a new conversation.
        if (!currentSessionId) {
            const sessionResponse = await api.post("/chat/sessions");

            currentSessionId = sessionResponse.data.session_id;

            if (!currentSessionId) {
                throw new Error("تعذر إنشاء جلسة المحادثة.");
            }

            activeSessionIdRef.current = currentSessionId;
            onSessionCreated(currentSessionId);
            await refreshSessions();
        }

        formData.append("session_id", currentSessionId);

        const response = await api.post(
            "/documents/upload",
            formData
        );

        setUploadMessage(
            response.data.message || "تم رفع الملف بنجاح."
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

    async function sendMessage() {
        if (!message.trim() || loading || historyLoading) return;

        const current = message.trim();

        setMessages((prev) => [
            ...prev,
            { role: "user", text: current }
        ]);

        setMessage("");
        setLoading(true);

        try {
            const payload = {
                message: current
            };

            if (activeSessionIdRef.current) {
                payload.session_id = activeSessionIdRef.current;
            }

            const response = await api.post("/chat", payload);
            const data = response.data;

            const answer =
                data.answer ||
                "ما وصلني رد واضح من الخادم.";

            if (data.session_id) {
                activeSessionIdRef.current = data.session_id;

                if (!sessionId) {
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
                    quiz: data.quiz || null,
                    quizId: data.quiz_id || null,
                    exam: data.exam || null
                }
            ]);
        } catch (error) {
            console.error("Chat error:", error);

            setMessages((prev) => [
                ...prev.slice(0, -1),
                {
                    role: "user",
                    text: current,
                    failed: true
                },
                {
                    role: "assistant",
                    text: "تعذر إرسال الرسالة. يمكنك المحاولة مرة أخرى."
                }
            ]);
        } finally {
            setLoading(false);
        }
    }

    function handleSuggestion(text) {
        setMessage(text);
    }

    const suggestions = [
        {
            icon: "💻",
            title: "كتابة الأكواد",
            description: "ساعدني في كتابة برنامج",
            prompt: "اكتب لي برنامجًا بلغة Python"
        },
        {
            icon: "💡",
            title: "تعلّم شيء جديد",
            description: "اشرح لي موضوعًا صعبًا",
            prompt: "اشرح لي كيف يعمل الذكاء الاصطناعي"
        },
        {
            icon: "📝",
            title: "الكتابة والتلخيص",
            description: "لخّص أو حسّن نصًا",
            prompt: "ساعدني في تلخيص نص"
        },
        {
            icon: "🌍",
            title: "اختبر معلوماتي",
            description: "أنشئ اختبارًا قصيرًا",
            prompt: "أنشئ لي اختبارًا قصيرًا من خمسة أسئلة"
        }
    ];

    return (
        <main className="flex h-full min-h-0 min-w-0 flex-1 flex-col bg-[#FCFBFE] text-[#302B40]">

            {/* Top bar */}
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

            {/* Conversation content */}
            <div className="min-h-0 flex-1 overflow-y-auto scroll-smooth px-3 py-5 sm:px-6 sm:py-7">
                <div className="mx-auto w-full max-w-4xl">

                    {historyLoading ? (
                        <div className="flex min-h-[55vh] items-center justify-center">
                            <div className="text-center">
                                <div className="mx-auto mb-4 h-10 w-10 animate-spin rounded-full border-4 border-[#E8E2FC] border-t-[#7662D9]" />
                                <p className="text-sm text-[#9993A6]">
                                    جاري تحميل المحادثة...
                                </p>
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
                                Your AI Study Companion
                            </p>

                            <h1 className="mb-3 text-3xl font-extrabold tracking-tight text-[#302B40] sm:text-4xl">
                                مرحبًا بك في RojAI
                            </h1>

                            <p className="mb-9 max-w-lg text-sm leading-7 text-[#96909F] sm:text-base">
                                مساحة واحدة للتعلّم، والفهم، وتنظيم أفكارك.
                                <br />
                                شو حابب نتعلّم اليوم؟
                            </p>

                            <div className="grid w-full max-w-2xl grid-cols-1 gap-3 text-right sm:grid-cols-2 sm:gap-4">
                                {suggestions.map((item) => (
                                    <button
                                        key={item.title}
                                        type="button"
                                        onClick={() => handleSuggestion(item.prompt)}
                                        className="group rounded-2xl border border-[#EEEAF4] bg-white p-4 text-right shadow-[0_3px_14px_rgba(70,50,120,0.035)] transition-all duration-200 hover:-translate-y-1 hover:border-[#D9D0F5] hover:bg-[#FBF9FF] hover:shadow-lg hover:shadow-violet-100/70 sm:p-5"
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
                                                <ExamQuestionsCard exam={msg.exam} />
                                            </div>
                                        </div>
                                    ) : msg.messageType === "quiz" && msg.quiz ? (
                                        <div className="mb-6 flex justify-start">
                                            <div className="w-full max-w-[95%] sm:max-w-[90%]">
                                                <QuizCard
                                                    quiz={msg.quiz}
                                                    quizId={msg.quizId}
                                                    sessionId={activeSessionIdRef.current}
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
                                    ) : msg.messageType === "quiz_result" ? (
                                        null
                                    ) : (
                                        <Message
                                            role={msg.role}
                                            text={msg.text}
                                            failed={msg.failed}
                                        />
                                    )}
                                </div>
                            ))}

                            {loading && (
                                <div className="mb-5 flex justify-start">
                                    <div className="rounded-2xl border border-[#EEEAF4] bg-white px-5 py-4 shadow-sm shadow-violet-100/40">
                                        <div className="flex items-center gap-3">
                                            <span className="text-lg text-[#7662D9]">✦</span>
                                            <span className="text-sm text-[#898297]">
                                                RojAI عم يجهّز الرد
                                            </span>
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

                    {/* Uploaded documents and download buttons */}
                    {documents.length > 0 && (
                        <section className="mt-6 overflow-hidden rounded-2xl border border-[#E8E2F3] bg-white shadow-sm">
                            <div className="flex items-center justify-between border-b border-[#F0EDF5] px-4 py-3 sm:px-5">
                                <h3 className="text-sm font-bold text-[#393347]">
                                    📚 مستندات هذه المحادثة
                                </h3>
                                <span className="rounded-full bg-[#F1EDFF] px-2.5 py-1 text-[10px] font-semibold text-[#7662D9]">
                                    {documents.length} ملف
                                </span>
                            </div>

                            <div className="space-y-2 p-3 sm:p-4">
                                {documents.map((document) => {
                                    const documentId =
                                        document.id ?? document.document_id;

                                    return (
                                        <div
                                            key={documentId}
                                            className="flex items-center justify-between gap-3 rounded-xl bg-[#FAF9FC] p-3 transition hover:bg-[#F5F2FB]"
                                        >
                                            <div className="flex min-w-0 items-center gap-3">
                                                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-white text-lg shadow-sm">
                                                    📄
                                                </div>
                                                <div className="min-w-0">
                                                    <p className="truncate text-sm font-semibold text-[#393347]">
                                                        {document.filename}
                                                    </p>
                                                    {document.status && (
                                                        <p className="mt-1 text-[11px] text-[#9993A6]">
                                                            الحالة: {document.status}
                                                        </p>
                                                    )}
                                                </div>
                                            </div>

                                            <button
                                                type="button"
                                                onClick={() => handleDownload(document)}
                                                disabled={!documentId || downloadingId === documentId}
                                                className="shrink-0 rounded-lg border border-[#E6DFFC] bg-white px-3 py-2 text-xs font-bold text-[#7662D9] transition hover:bg-[#F1EDFF] disabled:cursor-not-allowed disabled:opacity-50 sm:px-4"
                                            >
                                                {downloadingId === documentId
                                                    ? "جارٍ التنزيل..."
                                                    : "⬇ تنزيل"}
                                            </button>
                                        </div>
                                    );
                                })}
                            </div>
                        </section>
                    )}

                    {documentsError && documents.length === 0 && (
                        <p className="mx-auto mt-3 max-w-4xl text-sm text-red-600">
                            {documentsError}
                        </p>
                    )}

                    {documentsError && documents.length > 0 && (
                        <p className="mt-3 text-sm text-red-600">
                            {documentsError}
                        </p>
                    )}
                </div>
            </div>

            {/* Composer */}
            <footer className="shrink-0 border-t border-[#EEEAF4] bg-white/90 px-3 pb-3 pt-3 backdrop-blur-md sm:px-6 sm:pb-4 sm:pt-4">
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
                            placeholder="اكتب رسالتك إلى RojAI..."
                            disabled={loading || historyLoading}
                            rows={2}
                            className="max-h-36 min-h-[48px] w-full resize-none bg-transparent px-3 py-2 text-sm leading-6 text-[#393347] outline-none placeholder:text-[#B1ABB9] disabled:opacity-60 sm:px-4"
                        />

                        <div className="flex items-center justify-between gap-2 border-t border-[#F2EFF7] px-1 pt-2">
                            <div className="flex items-center gap-2">
                                <button
                                    type="button"
                                    onClick={() => fileInputRef.current?.click()}
                                    disabled={uploading || loading || historyLoading}
                                    title="رفع ملف"
                                    aria-label="رفع ملف"
                                    className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-[#EEEAF4] bg-[#FCFBFE] text-lg text-[#7662D9] transition hover:border-[#D9D0F5] hover:bg-[#F3F0FF] disabled:cursor-not-allowed disabled:opacity-40"
                                >
                                    {uploading ? "⏳" : "＋"}
                                </button>

                                <span className="hidden text-[11px] text-[#AAA4B2] sm:inline">
                                    ارفع محاضرة أو ملفاً للدراسة معه
                                </span>
                            </div>

                            <button
                                type="submit"
                                disabled={!message.trim() || loading || historyLoading}
                                className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#7662D9] to-[#8B78E5] px-4 py-2.5 text-sm font-bold text-white shadow-md shadow-violet-200/70 transition-all duration-200 hover:-translate-y-0.5 hover:shadow-lg hover:shadow-violet-200 disabled:translate-y-0 disabled:cursor-not-allowed disabled:opacity-40 disabled:shadow-none sm:px-5"
                            >
                                <span>إرسال</span>
                                <span aria-hidden="true">↑</span>
                            </button>
                        </div>
                    </div>

                    {uploadMessage && (
                        <p className="mt-2 px-2 text-xs text-emerald-700">
                            ✓ {uploadMessage}
                        </p>
                    )}

                    {uploadError && (
                        <p className="mt-2 px-2 text-xs text-red-600">
                            {uploadError}
                        </p>
                    )}

                    <p className="mt-3 text-center text-[10px] leading-5 text-[#B1ABB9] sm:text-[11px]">
                        Enter للإرسال · Shift + Enter لسطر جديد
                        <span className="mx-2">•</span>
                        قد يخطئ RojAI أحيانًا، فتحقّق من المعلومات المهمة.
                    </p>
                </form>
            </footer>
        </main>
    );
}
