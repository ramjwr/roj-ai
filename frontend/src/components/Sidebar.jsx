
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

  return (
    <aside className="w-72 shrink-0 bg-[#FAF9F6] border-r border-[#EAE7E1] p-5 flex flex-col h-screen text-[#292638]">

      {/* Logo */}
      <div className="flex items-center gap-3 mb-9 px-1">
        <div className="w-11 h-11 rounded-2xl bg-gradient-to-br from-violet-500 to-indigo-500 flex items-center justify-center text-white text-xl shadow-md shadow-violet-200">
          ✦
        </div>

        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            RojAI
          </h1>
          <p className="text-xs text-[#9993A6]">
            Your AI companion
          </p>
        </div>
      </div>

      {/* New Chat */}
      <button
        onClick={onNewChat}
        className="w-full bg-[#7662D9] hover:bg-[#6652C9] text-white rounded-2xl py-3.5 transition-all duration-200 font-semibold shadow-md shadow-violet-200 hover:shadow-lg hover:-translate-y-0.5"
      >
        <span className="text-lg mr-2">＋</span>
        New Chat
      </button>

      {/* Conversations */}
      <div className="mt-9 flex-1 min-h-0 overflow-y-auto">

        <h2 className="text-xs font-bold uppercase tracking-widest text-[#A6A0AE] mb-4 px-2">
          Your Conversations
        </h2>

        {loading && (
          <p className="text-sm text-[#9993A6] px-2">
            Loading conversations...
          </p>
        )}

        {!loading && error && (
          <p className="text-sm text-red-500 px-2">
            {error}
          </p>
        )}

        {!loading && !error && sessions.length === 0 && (
          <div className="text-center py-8 px-3">
            <div className="text-3xl mb-3">💬</div>
            <p className="text-sm text-[#9993A6]">
              No conversations yet.
            </p>
            <p className="text-xs text-[#B5AFBC] mt-1">
              Start your first chat!
            </p>
          </div>
        )}

        <div className="space-y-2">
          {sessions.map((session) => (
            <button
              key={session.id}
              onClick={() => onSelectSession(session.id)}
              className={`w-full text-left px-3 py-3 rounded-xl text-sm truncate transition-all duration-200 ${
                activeSessionId === session.id
                  ? "bg-[#EEEAFB] text-[#6955C8] font-semibold"
                  : "text-[#777181] hover:bg-[#F0EEE9] hover:text-[#292638]"
              }`}
              title={session.title || "New Chat"}
            >
              <span className="mr-2">💬</span>
              {session.title || "New Chat"}
            </button>
          ))}
        </div>
      </div>

      {/* Logout */}
      <div className="border-t border-[#EAE7E1] pt-4 mt-4">
        <button
          onClick={onLogout}
          className="w-full text-[#8D8796] hover:bg-red-50 hover:text-red-500 rounded-xl py-3 transition-all duration-200 font-medium"
        >
          ↪ Logout
        </button>
      </div>

    </aside>
  );
}