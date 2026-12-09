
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
        <main className="flex flex-col flex-1 min-w-0 h-screen min-h-0 bg-[#FDFCF9] text-[#292638]">

            <div className="flex-1 min-h-0 overflow-y-auto p-4 sm:p-8">

                {historyLoading ? (
                    <div className="flex h-full items-center justify-center">
                        <div className="text-center">
                            <div className="w-10 h-10 border-4 border-[#E8E2FC] border-t-[#7662D9] rounded-full animate-spin mx-auto mb-4" />
                            <p className="text-[#9993A6]">
                                جاري تحميل المحادثة...
                            </p>
                        </div>
                    </div>
                ) : historyError ? (
                    <div className="flex h-full items-center justify-center">
                        <div className="bg-red-50 text-red-500 rounded-2xl p-6 text-center">
                            <span className="text-3xl">⚠️</span>
                            <p className="mt-3">{historyError}</p>
                        </div>
                    </div>
                ) : messages.length === 0 ? (
                    <div className="flex min-h-full flex-col items-center justify-center text-center py-10">

                        <div className="w-20 h-20 rounded-[28px] bg-gradient-to-br from-[#A997F5] to-[#7662D9] flex items-center justify-center text-white text-4xl shadow-xl shadow-violet-200 mb-7">
                            ✦
                        </div>

                        <p className="text-sm font-semibold tracking-widest uppercase text-[#9989D8] mb-3">
                            Your AI Companion
                        </p>

                        <h1 className="text-4xl sm:text-5xl font-bold tracking-tight text-[#302B40] mb-4">
                            مرحبًا بك في RojAI
                        </h1>

                        <p className="text-[#96909F] text-base sm:text-lg max-w-lg leading-relaxed mb-10">
                            أنا هنا لمساعدتك في التفكير والتعلّم والإبداع.
                            <br />
                            بماذا نبدأ اليوم؟
                        </p>

                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 max-w-2xl w-full">
                            {suggestions.map((item) => (
                                <button
                                    key={item.title}
                                    onClick={() => handleSuggestion(item.prompt)}
                                    className="group text-left bg-white hover:bg-[#F8F5FF] border border-[#EEEAF4] hover:border-[#D9D0F5] rounded-2xl p-5 transition-all duration-200 hover:-translate-y-1 hover:shadow-lg hover:shadow-violet-100"
                                >
                                    <div className="text-2xl mb-3">
                                        {item.icon}
                                    </div>

                                    <h3 className="font-semibold text-[#393347] mb-1">
                                        {item.title}
                                    </h3>

                                    <p className="text-sm text-[#A09AAA]">
                                        {item.description}
                                    </p>
                                </button>
                            ))}
                        </div>
                    </div>
                ) : (
                    <div className="max-w-4xl mx-auto py-4">
                        {messages.map((msg, index) => (
                            <div key={index}>
                                {msg.messageType === "exam_questions" && msg.exam ? (
                                   <div className="flex justify-start mb-5">
                                       <div className="w-full max-w-[90%]">
                                          <ExamQuestionsCard exam={msg.exam} />
                                      </div>
                                    </div>
                                ) : msg.messageType === "quiz" && msg.quiz ? (

                                    <div className="flex justify-start mb-5">
                                        <div className="w-full max-w-[90%]">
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
                            <div className="flex justify-start mb-5">
                                <div className="bg-white border border-[#EEEAF4] rounded-2xl px-5 py-4 shadow-sm">
                                    <div className="flex items-center gap-3">
                                        <span className="text-[#7662D9]">✦</span>

                                        <span className="text-sm text-[#9993A6]">
                                            RojAI يفكر
                                        </span>

                                        <div className="flex gap-1">
                                            <span className="w-1.5 h-1.5 bg-[#A997F5] rounded-full animate-bounce" />
                                            <span className="w-1.5 h-1.5 bg-[#A997F5] rounded-full animate-bounce [animation-delay:150ms]" />
                                            <span className="w-1.5 h-1.5 bg-[#A997F5] rounded-full animate-bounce [animation-delay:300ms]" />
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
                    <div className="max-w-4xl mx-auto mt-5 rounded-xl border border-[#E8E2F3] bg-white p-4 shadow-sm">
                        <h3 className="mb-3 font-semibold text-[#393347]">
                            📚 مستندات هذه المحادثة
                        </h3>

                        <div className="space-y-2">
                            {documents.map((document) => {
                                const documentId =
                                    document.id ?? document.document_id;

                                return (
                                    <div
                                        key={documentId}
                                        className="flex items-center justify-between gap-3 rounded-lg bg-[#FAF9FC] p-3"
                                    >
                                        <div className="min-w-0">
                                            <p className="truncate text-sm font-medium text-[#393347]">
                                                📄 {document.filename}
                                            </p>

                                            {document.status && (
                                                <p className="mt-1 text-xs text-[#9993A6]">
                                                    الحالة: {document.status}
                                                </p>
                                            )}
                                        </div>

                                        <button
                                            type="button"
                                            onClick={() => handleDownload(document)}
                                            disabled={
                                            
                                                !documentId
                                            }
                                            className="shrink-0 rounded-lg bg-[#7662D9] px-4 py-2 text-sm font-semibold text-white transition hover:bg-[#6652C9] disabled:cursor-not-allowed disabled:opacity-50"
                                        >
                                            {downloadingId === documentId
                                                ? "جارٍ التنزيل..."
                                                : "⬇ تنزيل"}
                                        </button>
                                    </div>
                                );
                            })}
                        </div>

                        {documentsError && (
                            <p className="mt-3 text-sm text-red-600">
                                {documentsError}
                            </p>
                        )}
                    </div>
                )}

                {documentsError && documents.length === 0 && (
                    <p className="max-w-4xl mx-auto mt-3 text-sm text-red-600">
                        {documentsError}
                    </p>
                )}
            </div>

            <div className="shrink-0 bg-[#FDFCF9] px-4 sm:px-8 pt-3 pb-5">
                <form
                    onSubmit={(e) => {
                        e.preventDefault();
                        sendMessage();
                    }}
                    className="max-w-4xl mx-auto w-full"
                >
                    <div className="flex items-center gap-3 bg-white border border-[#EAE5F2] focus-within:border-[#A997F5] rounded-2xl px-3 py-3 shadow-sm transition-all duration-200 focus-within:shadow-md focus-within:shadow-violet-100">

                        <input
                            ref={fileInputRef}
                            type="file"
                            accept=".pdf,.docx,.doc,.txt,.rtf,.odt,.pptx,.ppt,.odp,.xlsx,.xls,.csv,.ods,.epub,.ipynb,.tex,.bib,.ris,.nbib,.jats,.nxml,.eml,.mbox,.png,.jpg,.jpeg,.tif,.tiff,.bmp,.webp,.mp3,.wav,.m4a,.mp4,.mov,.avi,.html,.htm,.md,.markdown,.json,.xml,.yaml,.yml,.toml"
                            onChange={handleFileUpload}
                            className="hidden"
                        />

                        <button
                            type="button"
                            onClick={() => fileInputRef.current?.click()}
                            disabled={
                                uploading ||
                                loading ||
                                historyLoading
                            }
                            title="رفع ملف"
                            className="shrink-0 flex items-center justify-center w-11 h-11 rounded-xl border border-[#EAE5F2] text-[#7662D9] hover:bg-[#F8F5FF] transition disabled:opacity-40 disabled:cursor-not-allowed"
                        >
                            {uploading ? "⏳" : "📎"}
                        </button>

                        <input
                            type="text"
                            value={message}
                            onChange={(e) => setMessage(e.target.value)}
                            placeholder="اكتب رسالتك إلى RojAI..."
                            disabled={loading || historyLoading}
                            className="flex-1 min-w-0 bg-transparent text-[#393347] placeholder:text-[#B1ABB9] px-3 py-2 outline-none disabled:opacity-60"
                        />

                        <button
                            type="submit"
                            disabled={!message.trim() || loading || historyLoading}
                            className="bg-[#7662D9] hover:bg-[#6652C9] text-white font-semibold px-6 py-3 rounded-xl transition-all duration-200 shadow-md shadow-violet-200 hover:-translate-y-0.5 disabled:opacity-40 disabled:cursor-not-allowed disabled:hover:translate-y-0"
                        >
                            إرسال ↑
                        </button>
                    </div>

                    {uploadMessage && (
                        <p className="mt-2 text-sm text-green-700">
                            ✓ {uploadMessage}
                        </p>
                    )}

                    {uploadError && (
                        <p className="mt-2 text-sm text-red-600">
                            {uploadError}
                        </p>
                    )}
                </form>

                <p className="text-center text-xs text-[#B1ABB9] mt-4">
                    قد يخطئ RojAI أحيانًا، فتحقّق من المعلومات المهمة.
                </p>
            </div>
        </main>
    );
}
