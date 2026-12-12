
import { useEffect, useState } from "react";
import { api } from "../services/api";
import { UI_LANGUAGES, getUiStrings } from "../utils/i18n";

export default function Sidebar({
    sessions,
    setSessions,
    activeSessionId,
    onSelectSession,
    onNewChat,
    onLogout,
    user,
    uiLang = "ar",
    setUiLang,
    onNavigate,
    currentPage,
    theme = "light",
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

    const [accountMenuOpen, setAccountMenuOpen] = useState(false);

    const dark = theme === "dark";
    const t = getUiStrings(uiLang);
    const username = user?.username || "User";
    const initial = username.charAt(0).toUpperCase();

    const colors = {
        sidebar: dark
            ? "bg-[#201F27] border-[#373342] text-[#EAE7F2]"
            : "bg-white border-[#ECEAF0] text-[#292638]",
        muted: dark ? "text-[#A49EAF]" : "text-[#9993A6]",
        heading: dark ? "text-[#A49EAF]" : "text-[#AAA5B1]",
        hover: dark ? "hover:bg-[#302D3A]" : "hover:bg-[#F8F7FA]",
        active: dark ? "bg-[#342F49]" : "bg-[#F1EEFC]",
        activeText: dark ? "text-[#C4B7FF]" : "text-[#6955C8]",
        panel: dark
            ? "bg-[#282631] border-[#403B4C]"
            : "bg-white border-[#EAE8EF]",
        input: dark
            ? "bg-[#302D39] border-[#514A60] text-[#F1EFF8] placeholder:text-[#928BA0]"
            : "bg-white border-[#C8BDF0] text-[#292638]",
        divider: dark ? "border-[#373342]" : "border-[#ECEAF0]",
        secondaryButton: dark
            ? "bg-[#373342] text-[#D1CBDD] hover:bg-[#443E52]"
            : "bg-[#F0EEF3] text-[#777181] hover:bg-[#E5E1EB]",
        avatar: dark
            ? "bg-[#39334F] text-[#C5B7FF]"
            : "bg-[#F0ECFC] text-[#7662D9]",
    };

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

            setSessions((previous) =>
                previous.map((session) =>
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

            setSessions((previous) =>
                previous.filter((item) => item.id !== sessionId)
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
            className={`flex h-screen w-full shrink-0 flex-col border-e p-4 transition-colors duration-200 ${colors.sidebar}`}
        >
            {/* Brand */}
            <div className="mb-7 mt-1 flex items-center gap-3 px-2">
                <div className={`flex h-10 w-10 items-center justify-center rounded-xl text-2xl ${colors.avatar}`}>
                    ✦
                </div>

                <div>
                    <h1 className="text-xl font-bold tracking-tight" dir="ltr">
                        RojAI
                    </h1>
                    <p className={`text-[11px] ${colors.muted}`}>
                        Your study companion
                    </p>
                </div>
            </div>

            {/* Language */}
            <div className={`mb-5 grid grid-cols-4 gap-1 rounded-xl p-1 ${dark ? "bg-[#302D39]" : "bg-[#F7F6F9]"}`}>
                {UI_LANGUAGES.map((item) => (
                    <button
                        key={item.code}
                        type="button"
                        onClick={() => setUiLang?.(item.code)}
                        title={item.label}
                        className={`rounded-lg py-2 text-xs font-semibold transition ${
                            uiLang === item.code
                                ? dark
                                    ? "bg-[#48415D] text-[#D0C5FF] shadow-sm"
                                    : "bg-white text-[#7662D9] shadow-sm"
                                : `${colors.muted} ${colors.hover}`
                        }`}
                    >
                        {item.shortLabel}
                    </button>
                ))}
            </div>

            {/* New Chat */}
            <button
                type="button"
                onClick={onNewChat}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#7662D9] py-3 font-semibold text-white transition hover:bg-[#6854CC]"
            >
                <span className="text-lg">＋</span>
                {t.newChat}
            </button>

            {/* Conversations */}
            <div className="mt-7 min-h-0 flex-1 overflow-y-auto">
                <h2 className={`mb-3 px-2 text-[11px] font-bold uppercase tracking-wider ${colors.heading}`}>
                    {t.yourConversations}
                </h2>

                {loading && (
                    <p className={`px-2 text-sm ${colors.muted}`}>
                        {t.loadingConversations}
                    </p>
                )}

                {!loading && error && (
                    <p className="px-2 text-sm text-red-500">{error}</p>
                )}

                {!loading && !error && sessions.length === 0 && (
                    <div className="px-3 py-8 text-center">
                        <div className="mb-3 text-2xl">💬</div>
                        <p className={`text-sm ${colors.muted}`}>
                            {t.noConversations}
                        </p>
                        <p className={`mt-1 text-xs ${dark ? "text-[#777181]" : "text-[#B5AFBC]"}`}>
                            {t.startFirstChat}
                        </p>
                    </div>
                )}

                <div className="space-y-1">
                    {sessions.map((session) => {
                        const deleting = deletingSessionId === session.id;
                        const active = activeSessionId === session.id;

                        return (
                            <div
                                key={session.id}
                                className={`rounded-xl transition ${active ? colors.active : colors.hover}`}
                            >
                                {editingSessionId === session.id ? (
                                    <div className="p-2">
                                        <input
                                            type="text"
                                            value={editingTitle}
                                            onChange={(e) => setEditingTitle(e.target.value)}
                                            onKeyDown={(e) => {
                                                if (e.key === "Enter" && !saving) {
                                                    saveNewTitle(session.id);
                                                }
                                                if (e.key === "Escape" && !saving) {
                                                    cancelEditing();
                                                }
                                            }}
                                            maxLength={60}
                                            autoFocus
                                            disabled={saving}
                                            dir="auto"
                                            className={`w-full rounded-lg border px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-violet-400 ${colors.input}`}
                                            placeholder={t.conversationNamePlaceholder}
                                        />

                                        <div className="mt-2 flex gap-2">
                                            <button
                                                type="button"
                                                onClick={() => saveNewTitle(session.id)}
                                                disabled={saving}
                                                className="flex-1 rounded-lg bg-[#7662D9] py-2 text-xs text-white disabled:opacity-50"
                                            >
                                                {saving ? t.saving : t.save}
                                            </button>

                                            <button
                                                type="button"
                                                onClick={cancelEditing}
                                                disabled={saving}
                                                className={`flex-1 rounded-lg py-2 text-xs ${colors.secondaryButton}`}
                                            >
                                                {t.cancel}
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
                                            onClick={() => onSelectSession(session.id)}
                                            disabled={deleting}
                                            dir="auto"
                                            className={`min-w-0 flex-1 truncate rounded-lg px-2 py-3 text-start text-sm ${
                                                active
                                                    ? `${colors.activeText} font-semibold`
                                                    : dark
                                                        ? "text-[#B7B1C2]"
                                                        : "text-[#777181]"
                                            }`}
                                            title={session.title || t.newChat}
                                        >
                                            <span className="me-2">💬</span>
                                            {session.title || t.newChat}
                                        </button>

                                        <button
                                            type="button"
                                            onClick={() => startEditing(session)}
                                            disabled={deleting}
                                            title={t.renameConversation}
                                            className={`h-8 w-8 shrink-0 rounded-lg text-[#9993A6] transition hover:text-[#A995FF] ${colors.hover}`}
                                        >
                                            ✏️
                                        </button>

                                        <button
                                            type="button"
                                            onClick={() => {
                                                setDeleteError("");
                                                setConfirmDeleteSession(session);
                                            }}
                                            disabled={deleting}
                                            title="حذف المحادثة"
                                            className={`h-8 w-8 shrink-0 rounded-lg text-[#C58F9B] transition hover:bg-red-500/10 hover:text-red-500`}
                                        >
                                            🗑
                                        </button>
                                    </div>
                                )}
                            </div>
                        );
                    })}
                </div>

                {deleteError && (
                    <p className="mt-3 rounded-xl bg-red-500/10 p-3 text-center text-xs text-red-500">
                        {deleteError}
                    </p>
                )}
            </div>

            {/* Account Menu */}
            <div className={`relative mt-3 border-t pt-3 ${colors.divider}`}>
                {accountMenuOpen && (
                    <div className={`absolute bottom-[calc(100%+10px)] left-0 right-0 z-50 rounded-2xl border p-2 shadow-lg ${colors.panel}`}>
                        <div className={`mb-2 flex items-center gap-3 border-b p-3 ${colors.divider}`}>
                            <div className={`flex h-10 w-10 items-center justify-center rounded-full font-bold ${colors.avatar}`}>
                                {initial}
                            </div>

                            <div className="min-w-0">
                                <p className="truncate text-sm font-bold">
                                    {username}
                                </p>
                                <p className={`text-xs ${colors.muted}`}>
                                    RojAI Account
                                </p>
                            </div>
                        </div>

                        <button
                            type="button"
                            onClick={() => {
                                onNavigate("profile");
                                setAccountMenuOpen(false);
                            }}
                            className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-start text-sm transition ${colors.hover} ${
                                currentPage === "profile"
                                    ? `${colors.active} ${colors.activeText}`
                                    : dark ? "text-[#D0CADB]" : "text-[#514B62]"
                            }`}
                        >
                            <span>♙</span>
                            الملف الشخصي
                        </button>

                        <button
                            type="button"
                            onClick={() => {
                                onNavigate("settings");
                                setAccountMenuOpen(false);
                            }}
                            className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-start text-sm transition ${colors.hover} ${
                                currentPage === "settings"
                                    ? `${colors.active} ${colors.activeText}`
                                    : dark ? "text-[#D0CADB]" : "text-[#514B62]"
                            }`}
                        >
                            <span>⚙</span>
                            الإعدادات
                        </button>

                        <div className={`mt-2 border-t pt-2 ${colors.divider}`}>
                            <button
                                type="button"
                                onClick={onLogout}
                                className="flex w-full items-center gap-3 rounded-xl px-3 py-3 text-start text-sm text-red-500 transition hover:bg-red-500/10"
                            >
                                <span>↪</span>
                                تسجيل الخروج
                            </button>
                        </div>
                    </div>
                )}

                <button
                    type="button"
                    onClick={() => setAccountMenuOpen((value) => !value)}
                    className={`flex w-full items-center gap-3 rounded-xl p-3 transition ${
                        accountMenuOpen ? colors.active : colors.hover
                    }`}
                >
                    <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full font-bold ${colors.avatar}`}>
                        {initial}
                    </div>

                    <div className="min-w-0 flex-1 text-start">
                        <p className={`truncate text-sm font-semibold ${dark ? "text-[#EAE7F2]" : "text-[#393347]"}`}>
                            {username}
                        </p>
                        <p className={`text-xs ${colors.muted}`}>
                            Personal account
                        </p>
                    </div>

                    <span className={colors.muted}>
                        {accountMenuOpen ? "⌄" : "⌃"}
                    </span>
                </button>
            </div>

            {/* Delete Confirmation */}
            {confirmDeleteSession && (
                <div
                    dir="rtl"
                    className="fixed inset-0 z-[100] flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm"
                >
                    <div className={`w-full max-w-sm rounded-2xl border p-6 shadow-2xl ${colors.panel}`}>
                        <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-red-500/10 text-2xl">
                            🗑
                        </div>

                        <h3 className="text-center text-lg font-bold">
                            حذف المحادثة؟
                        </h3>

                        <p className={`mt-3 text-center text-sm ${colors.muted}`}>
                            هل أنت متأكد من حذف محادثة
                            <strong className={`mt-1 block ${dark ? "text-[#C7B9F5]" : "text-[#514477]"}`}>
                                {confirmDeleteSession.title || "محادثة جديدة"}
                            </strong>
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
                                className="flex-1 rounded-xl bg-red-500 px-4 py-3 text-sm font-bold text-white transition hover:bg-red-600 disabled:opacity-50"
                            >
                                {deletingSessionId ? "جارٍ الحذف..." : "نعم، احذف"}
                            </button>

                            <button
                                type="button"
                                onClick={() => setConfirmDeleteSession(null)}
                                disabled={deletingSessionId !== null}
                                className={`flex-1 rounded-xl px-4 py-3 text-sm font-bold transition disabled:opacity-50 ${colors.secondaryButton}`}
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
