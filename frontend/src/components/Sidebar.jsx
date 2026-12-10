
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
  uiLang = "ar",
  setUiLang,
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

  const t = getUiStrings(uiLang);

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
        previousSessions.filter((item) => item.id !== sessionId)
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
    <aside className="w-72 shrink-0 bg-[#FAF9F6] border-e border-[#EAE7E1] p-5 flex flex-col h-screen text-[#292638]">
      {/* Logo */}
      <div className="flex items-center gap-3 mb-5 px-1">
        <div className="w-11 h-11 rounded-2xl bg-gradient-to-br from-violet-500 to-indigo-500 flex items-center justify-center text-white text-xl shadow-md shadow-violet-200 shrink-0">
          ✦
        </div>

        <div className="min-w-0">
          <h1 className="text-2xl font-bold tracking-tight" dir="ltr">
            RojAI
          </h1>
          <p className="text-xs text-[#9993A6] truncate">
            {t.welcomeBadge}
          </p>
        </div>
      </div>

      {/* 4-Language + RTL/LTR Switcher */}
      <div className="grid grid-cols-4 gap-1 bg-[#F1EFE9] p-1 rounded-xl mb-5">
        {UI_LANGUAGES.map((item) => {
          const active = uiLang === item.code;

          return (
            <button
              key={item.code}
              type="button"
              onClick={() => setUiLang?.(item.code)}
              title={item.label}
              className={`py-1.5 px-1 rounded-lg text-xs font-semibold transition ${
                active
                  ? "bg-white text-[#7662D9] shadow-sm"
                  : "text-[#777181] hover:text-[#292638]"
              }`}
            >
              {item.shortLabel}
            </button>
          );
        })}
      </div>

      {/* New Chat */}
      <button
        type="button"
        onClick={onNewChat}
        className="w-full bg-[#7662D9] hover:bg-[#6652C9] text-white rounded-2xl py-3.5 transition-all duration-200 font-semibold shadow-md shadow-violet-200 hover:shadow-lg hover:-translate-y-0.5 flex items-center justify-center gap-2"
      >
        <span className="text-lg">＋</span>
        <span>{t.newChat}</span>
      </button>

      {/* Conversations */}
      <div className="mt-7 flex-1 min-h-0 overflow-y-auto">
        <h2 className="text-xs font-bold uppercase tracking-wider text-[#A6A0AE] mb-3 px-2 text-start">
          {t.yourConversations}
        </h2>

        {loading && (
          <p className="text-sm text-[#9993A6] px-2">
            {t.loadingConversations}
          </p>
        )}

        {!loading && error && (
          <p className="text-sm text-red-500 px-2">{error}</p>
        )}

        {!loading && !error && sessions.length === 0 && (
          <div className="text-center py-8 px-3">
            <div className="text-3xl mb-3">💬</div>
            <p className="text-sm text-[#9993A6]">{t.noConversations}</p>
            <p className="text-xs text-[#B5AFBC] mt-1">
              {t.startFirstChat}
            </p>
          </div>
        )}

        <div className="space-y-2">
          {sessions.map((session) => {
            const deleting = deletingSessionId === session.id;

            return (
              <div
                key={session.id}
                className={`rounded-xl transition-all duration-200 ${
                  activeSessionId === session.id
                    ? "bg-[#EEEAFB]"
                    : "hover:bg-[#F0EEE9]"
                }`}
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
                      className="w-full px-3 py-2 text-sm rounded-lg border border-[#C8BDF0] outline-none focus:ring-2 focus:ring-violet-200 bg-white text-[#393347]"
                      placeholder={t.conversationNamePlaceholder}
                    />

                    <div className="flex gap-2 mt-2">
                      <button
                        type="button"
                        onClick={() => saveNewTitle(session.id)}
                        disabled={saving}
                        className="flex-1 bg-[#7662D9] hover:bg-[#6652C9] text-white text-xs py-2 rounded-lg disabled:opacity-50"
                      >
                        {saving ? t.saving : `✓ ${t.save}`}
                      </button>

                      <button
                        type="button"
                        onClick={cancelEditing}
                        disabled={saving}
                        className="flex-1 bg-[#EAE7E1] hover:bg-[#DEDAD2] text-[#777181] text-xs py-2 rounded-lg disabled:opacity-50"
                      >
                        {t.cancel}
                      </button>
                    </div>

                    {renameError && (
                      <p className="text-xs text-red-500 mt-2">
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
                      className={`flex-1 min-w-0 text-start px-2 py-3 rounded-lg text-sm truncate transition-all duration-200 ${
                        activeSessionId === session.id
                          ? "text-[#6955C8] font-semibold"
                          : "text-[#777181] hover:text-[#292638]"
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
                      className="shrink-0 w-9 h-9 rounded-lg text-[#9993A6] hover:bg-white hover:text-[#7662D9] transition-all disabled:opacity-50"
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
                      className="shrink-0 w-9 h-9 rounded-lg text-[#C2A0A0] hover:bg-red-50 hover:text-red-500 transition-all disabled:opacity-50"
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
          <p className="mt-3 rounded-xl bg-red-50 p-3 text-center text-xs text-red-500">
            {deleteError}
          </p>
        )}
      </div>

      {/* Logout */}
      <div className="border-t border-[#EAE7E1] pt-4 mt-4">
        <button
          type="button"
          onClick={onLogout}
          className="w-full text-[#8D8796] hover:bg-red-50 hover:text-red-500 rounded-xl py-3 transition-all duration-200 font-medium"
        >
          ↪ {t.logout}
        </button>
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
