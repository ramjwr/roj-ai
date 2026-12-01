
import { useState, useEffect, useRef } from "react";
import { api } from "../services/api";
import Message from "./Message";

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

    const messagesEndRef = useRef(null);

    // تحميل سجل المحادثة عند اختيار جلسة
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
                        text: item.content ?? item.text ?? ""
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

    // النزول تلقائيًا إلى آخر رسالة
    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({
            behavior: "smooth"
        });
    }, [messages, loading, historyLoading]);

    // تحديث قائمة المحادثات
    async function refreshSessions() {
        try {
            const response = await api.get("/chat/sessions");
            setSessions(response.data.sessions || []);
        } catch (error) {
            console.error("Failed to refresh sessions:", error);
        }
    }

    // إرسال رسالة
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

            if (sessionId) {
                payload.session_id = sessionId;
            }

            const response = await api.post("/chat", payload);

            const answer =
                response.data.answer ||
                "ما وصلني رد واضح من الخادم.";

            setMessages((prev) => [
                ...prev,
                {
                    role: "assistant",
                    text: answer
                }
            ]);

            if (response.data.session_id) {
                const newSessionId = response.data.session_id;

                if (!sessionId) {
                    onSessionCreated(newSessionId);
                }

                await refreshSessions();
            }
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

    // اقتراحات المحادثة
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
            title: "اسأل RojAI",
            description: "ابدأ محادثة جديدة",
            prompt: "مرحبًا RojAI، ماذا يمكنك أن تفعل؟"
        }
    ];

    return (
        <main className="flex flex-col flex-1 min-w-0 h-screen min-h-0 bg-[#FDFCF9] text-[#292638]">

            {/* منطقة المحادثة */}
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

                    /* شاشة الترحيب */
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

                    /* الرسائل */
                    <div className="max-w-4xl mx-auto py-4">

                        {messages.map((msg, index) => (
                            <Message
                                key={index}
                                role={msg.role}
                                text={msg.text}
                                failed={msg.failed}
                            />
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
            </div>

            {/* مربع الكتابة */}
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
                </form>

                <p className="text-center text-xs text-[#B1ABB9] mt-4">
                    قد يخطئ RojAI أحيانًا، فتحقّق من المعلومات المهمة.
                </p>

            </div>
        </main>
    );
}