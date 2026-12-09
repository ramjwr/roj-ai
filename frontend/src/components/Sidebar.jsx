
import { useEffect, useState } from "react";
import { api } from "../services/api";

export default function Sidebar({
    sessions,
    setSessions,
    activeSessionId,
    onSelectSession,
    onNewChat,
    onLogout,
}) {
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    const [editingSessionId, setEditingSessionId] = useState(null);
    const [editingTitle, setEditingTitle] = useState("");
    const [saving, setSaving] = useState(false);
    const [renameError, setRenameError] = useState("");

    const [deletingSessionId, setDeletingSessionId] = useState(null);
    const [deleteError, setDeleteError] = useState("");
    const [confirmDeleteSession, setConfirmDeleteSession] = useState(null);

    useEffect(() => {
        async function loadSessions() {
            try {
                setLoading(true);
                setError("");

                const response = await api.get("/chat/sessions");
                setSessions(response.data.sessions || []);
            } catch (err) {
                console.error("Failed to load sessions:", err);
                setError("تعذر تحميل المحادثات.");
            } finally {
                setLoading(false);
            }
        }

        loadSessions();
    }, [setSessions]);

    function startEditing(session) {
        setEditingSessionId(session.id);
        setEditingTitle(session.title || "");
        setRenameError("");
        setDeleteError("");
    }

    function cancelEditing() {
        setEditingSessionId(null);
        setEditingTitle("");
        setRenameError("");
    }

    async function saveNewTitle(sessionId) {
        const title = editingTitle.trim();

        if (!title) {
            setRenameError("اكتب اسم المحادثة أولاً.");
            return;
        }

        if (title.length > 60) {
            setRenameError("الاسم يجب ألا يتجاوز 60 حرفاً.");
            return;
        }

        try {
            setSaving(true);
            setRenameError("");

            const response = await api.patch(
                `/chat/sessions/${sessionId}/title`,
                { title }
            );

            const savedTitle = response.data.title;

            setSessions((previousSessions) =>
                previousSessions.map((session) =>
                    session.id === sessionId
                        ? { ...session, title: savedTitle }
                        : session
                )
            );

            cancelEditing();
        } catch (err) {
            console.error("Failed to rename session:", err);
            setRenameError(
                err.response?.data?.detail ||
                "تعذر تعديل اسم المحادثة. حاول مرة أخرى."
            );
        } finally {
            setSaving(false);
        }
    }

    async function deleteSession(session) {
        if (!session) return;

        const sessionId = session.id;
        const wasActive = activeSessionId === sessionId;

        try {
            setDeletingSessionId(sessionId);
            setDeleteError("");

            await api.delete(`/chat/sessions/${sessionId}`);

            setSessions((previousSessions) =>
                previousSessions.filter(
                    (item) => item.id !== sessionId
                )
            );

            if (editingSessionId === sessionId) {
                cancelEditing();
            }

            setConfirmDeleteSession(null);

            if (wasActive) {
                onNewChat();
            }
        } catch (err) {
            console.error("Failed to delete session:", err);

            setDeleteError(
                err.response?.data?.detail ||
                "تعذر حذف المحادثة. حاول مرة أخرى."
            );
        } finally {
            setDeletingSessionId(null);
        }
    }

    return (
        <aside
            dir="ltr"
            className="flex h-screen w-72 shrink-0 flex-col border-r border-[#EAE5F2] bg-[#F9F8FC] p-4 text-[#393347]"
        >
            {/* Brand */}
            <div className="mb-8 flex items-center gap-3 px-2 pt-2">
                <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-[#A997F5] to-[#6652C9] text-2xl text-white shadow-lg shadow-violet-200">
                    ✦
                </div>

                <div>
                    <h1 className="text-2xl font-extrabold tracking-tight text-[#302B40]">
                        RojAI
                    </h1>
                    <p className="text-[11px] font-medium tracking-wide text-[#A09AAA]">
                        YOUR AI STUDY COMPANION
                    </p>
                </div>
            </div>

            {/* New Chat */}
            <button
                type="button"
                onClick={onNewChat}
                className="group mb-7 flex w-full items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-[#7662D9] to-[#8B78E5] px-4 py-3.5 text-sm font-bold text-white shadow-md shadow-violet-200 transition-all duration-200 hover:-translate-y-0.5 hover:shadow-lg hover:shadow-violet-200 active:translate-y-0"
            >
                <span className="text-xl transition-transform group-hover:rotate-90">
                    +
                </span>
                محادثة جديدة
            </button>

            {/* Conversation Header */}
            <div className="mb-3 flex items-center justify-between px-2">
                <h2 className="text-xs font-bold tracking-wide text-[#898297]">
                    المحادثات
                </h2>

                <span className="rounded-full bg-[#EEEAFB] px-2 py-1 text-[10px] font-semibold text-[#7662D9]">
                    {sessions.length}
                </span>
            </div>

            {/* Conversations List */}
            <div
                dir="rtl"
                className="min-h-0 flex-1 space-y-1 overflow-y-auto pr-1"
            >
                {loading && (
                    <div className="space-y-3 px-3 py-4">
                        {[1, 2, 3].map((item) => (
                            <div
                                key={item}
                                className="h-10 animate-pulse rounded-xl bg-[#EFECF5]"
                            />
                        ))}

                        <p className="text-center text-xs text-[#A09AAA]">
                            جاري تحميل المحادثات...
                        </p>
                    </div>
                )}

                {!loading && error && (
                    <div className="rounded-xl bg-red-50 p-3 text-center text-xs text-red-500">
                        {error}
                    </div>
                )}

                {!loading && !error && sessions.length === 0 && (
                    <div className="px-3 py-10 text-center">
                        <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#EEEAFB] text-2xl">
                            💬
                        </div>

                        <p className="text-sm font-semibold text-[#777181]">
                            لا توجد محادثات بعد
                        </p>

                        <p className="mt-1 text-xs text-[#AAA4B2]">
                            ابدأ محادثتك الأولى الآن
                        </p>
                    </div>
                )}

                {!loading && !error && sessions.map((session) => {
                    const active = activeSessionId === session.id;
                    const editing = editingSessionId === session.id;
                    const deleting = deletingSessionId === session.id;

                    return (
                        <div
                            key={session.id}
                            className={`group rounded-xl transition-all duration-200 ${
                                active
                                    ? "bg-[#EEEAFB] shadow-sm"
                                    : "hover:bg-[#F0EDF5]"
                            }`}
                        >
                            {editing ? (
                                <div className="p-3">
                                    <input
                                        type="text"
                                        value={editingTitle}
                                        onChange={(e) =>
                                            setEditingTitle(e.target.value)
                                        }
                                        onKeyDown={(e) => {
                                            if (
                                                e.key === "Enter" &&
                                                !saving
                                            ) {
                                                saveNewTitle(session.id);
                                            }

                                            if (
                                                e.key === "Escape" &&
                                                !saving
                                            ) {
                                                cancelEditing();
                                            }
                                        }}
                                        maxLength={60}
                                        autoFocus
                                        disabled={saving}
                                        className="w-full rounded-lg border border-[#CFC4F2] bg-white px-3 py-2 text-sm text-[#393347] outline-none focus:ring-2 focus:ring-violet-200"
                                        placeholder="اسم المحادثة"
                                    />

                                    <div className="mt-2 flex gap-2">
                                        <button
                                            type="button"
                                            onClick={() =>
                                                saveNewTitle(session.id)
                                            }
                                            disabled={saving}
                                            className="flex-1 rounded-lg bg-[#7662D9] py-2 text-xs font-semibold text-white hover:bg-[#6652C9] disabled:opacity-50"
                                        >
                                            {saving
                                                ? "جارٍ الحفظ..."
                                                : "حفظ"}
                                        </button>

                                        <button
                                            type="button"
                                            onClick={cancelEditing}
                                            disabled={saving}
                                            className="flex-1 rounded-lg bg-[#EFEDF3] py-2 text-xs font-semibold text-[#777181] hover:bg-[#E5E1EB] disabled:opacity-50"
                                        >
                                            إلغاء
                                        </button>
                                    </div>

                                    {renameError && (
                                        <p className="mt-2 text-xs text-red-500">
                                            {renameError}
                                        </p>
                                    )}
                                </div>
                            ) : (
                                <div className="flex items-center gap-1 p-1">
                                    <button
                                        type="button"
                                        onClick={() =>
                                            onSelectSession(session.id)
                                        }
                                        disabled={deleting}
                                        className={`flex min-w-0 flex-1 items-center gap-2 rounded-lg px-3 py-3 text-right text-sm transition ${
                                            active
                                                ? "font-bold text-[#6652C9]"
                                                : "font-medium text-[#777181] hover:text-[#393347]"
                                        }`}
                                        title={session.title || "محادثة جديدة"}
                                    >
                                        <span className="shrink-0 text-base">
                                            {active ? "✦" : "◦"}
                                        </span>

                                        <span className="truncate">
                                            {session.title || "محادثة جديدة"}
                                        </span>
                                    </button>

                                    <button
                                        type="button"
                                        onClick={() => startEditing(session)}
                                        disabled={deleting}
                                        title="تعديل اسم المحادثة"
                                        className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-[#AAA4B2] opacity-100 transition hover:bg-white hover:text-[#7662D9] sm:opacity-0 sm:group-hover:opacity-100"
                                    >
                                        ✎
                                    </button>

                                    <button
                                        type="button"
                                        onClick={() => {
                                            setDeleteError("");
                                            setConfirmDeleteSession(session);
                                        }}
                                        disabled={deleting}
                                        title="حذف المحادثة"
                                        className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-[#C2A0A0] opacity-100 transition hover:bg-red-50 hover:text-red-500 sm:opacity-0 sm:group-hover:opacity-100 disabled:cursor-not-allowed"
                                    >
                                        {deleting ? (
                                            <span className="text-xs">...</span>
                                        ) : (
                                            "🗑"
                                        )}
                                    </button>
                                </div>
                            )}
                        </div>
                    );
                })}

                {deleteError && (
                    <div className="mt-3 rounded-xl bg-red-50 p-3 text-center text-xs text-red-500">
                        {deleteError}
                    </div>
                )}
            </div>

            {/* Bottom Section */}
            <div className="mt-4 border-t border-[#EAE5F2] pt-4">
                <div className="mb-3 flex items-center gap-3 rounded-xl bg-white p-3 shadow-sm">
                    <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#EEEAFB] text-lg text-[#7662D9]">
                        🎓
                    </div>

                    <div className="min-w-0">
                        <p className="text-sm font-bold text-[#514477]">
                            RojAI Student
                        </p>

                        <p className="text-[11px] text-[#A09AAA]">
                            Learn something new today
                        </p>
                    </div>
                </div>

                <button
                    type="button"
                    onClick={onLogout}
                    className="flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm font-semibold text-[#898297] transition hover:bg-red-50 hover:text-red-500"
                >
                    <span className="text-lg">↪</span>
                    تسجيل الخروج
                </button>

                <p className="mt-3 text-center text-[10px] text-[#B5AFBC]">
                    RojAI · Your learning space
                </p>
            </div>

            {/* Delete Confirmation Dialog */}
            {confirmDeleteSession && (
                <div
                    dir="rtl"
                    className="fixed inset-0 z-[100] flex items-center justify-center bg-black/40 p-4 backdrop-blur-sm"
                >
                    <div className="w-full max-w-sm rounded-3xl border border-[#EEEAFB] bg-white p-6 shadow-2xl">
                        <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-red-50 text-2xl">
                            🗑
                        </div>

                        <h3 className="text-center text-lg font-extrabold text-[#302B40]">
                            حذف المحادثة؟
                        </h3>

                        <p className="mt-3 text-center text-sm leading-7 text-[#777181]">
                            هل أنت متأكد من حذف محادثة
                            <span className="font-bold text-[#514477]">
                                {" "}
                                "{confirmDeleteSession.title || "محادثة جديدة"}"
                            </span>
                            ؟
                        </p>

                        <p className="mt-2 text-center text-xs text-red-500">
                            سيتم حذف الرسائل والملفات المرتبطة بها نهائياً.
                        </p>

                        <div className="mt-6 flex gap-3">
                            <button
                                type="button"
                                onClick={() => deleteSession(confirmDeleteSession)}
                                disabled={deletingSessionId !== null}
                                className="flex-1 rounded-xl bg-red-500 px-4 py-3 text-sm font-bold text-white transition hover:bg-red-600 disabled:cursor-not-allowed disabled:opacity-50"
                            >
                                {deletingSessionId
                                    ? "جارٍ الحذف..."
                                    : "نعم، احذف"}
                            </button>

                            <button
                                type="button"
                                onClick={() => setConfirmDeleteSession(null)}
                                disabled={deletingSessionId !== null}
                                className="flex-1 rounded-xl bg-[#F0EDF5] px-4 py-3 text-sm font-bold text-[#777181] transition hover:bg-[#E5E1EB] disabled:opacity-50"
                            >
                                إلغاء
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </aside>
    );
}
