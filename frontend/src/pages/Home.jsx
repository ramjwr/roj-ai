
import { useState } from "react";
import Sidebar from "../components/Sidebar";
import ChatBox from "../components/ChatBox";

export default function Home({ onLogout, uiLang, setUiLang }) {
    const [activeSessionId, setActiveSessionId] = useState(null);
    const [sessions, setSessions] = useState([]);
    const [sidebarOpen, setSidebarOpen] = useState(false);

    function handleNewChat() {
        setActiveSessionId(null);
        setSidebarOpen(false);
    }

    function handleSelectSession(sessionId) {
        setActiveSessionId(sessionId);
        setSidebarOpen(false);
    }

    return (
        <div className="relative flex h-screen w-full overflow-hidden bg-[#FDFCF9] text-[#292638]">

            {/* Mobile Sidebar Backdrop */}
            {sidebarOpen && (
                <button
                    type="button"
                    aria-label="إغلاق القائمة الجانبية"
                    onClick={() => setSidebarOpen(false)}
                    className="fixed inset-0 z-30 bg-black/30 backdrop-blur-[2px] md:hidden"
                />
            )}

            {/* Sidebar */}
            <div
                className={`fixed inset-y-0 left-0 z-40 w-72 transition-transform duration-300 ease-in-out md:relative md:translate-x-0 ${
                    sidebarOpen
                        ? "translate-x-0"
                        : "-translate-x-full md:translate-x-0"
                }`}
            >
                <Sidebar
                    sessions={sessions}
                    setSessions={setSessions}
                    activeSessionId={activeSessionId}
                    onSelectSession={handleSelectSession}
                    onNewChat={handleNewChat}
                    onLogout={onLogout}
                    uiLang={uiLang}
                    setUiLang={setUiLang}
                />
            </div>

            {/* Main Chat Area */}
            <main className="relative flex min-w-0 flex-1 flex-col bg-[#FDFCF9]">

                {/* Mobile Menu Button */}
                <button
                    type="button"
                    onClick={() => setSidebarOpen(true)}
                    aria-label="فتح القائمة الجانبية"
                    className="absolute left-4 top-4 z-20 flex h-10 w-10 items-center justify-center rounded-xl border border-[#EAE5F2] bg-white/90 text-xl text-[#7662D9] shadow-sm backdrop-blur transition hover:bg-[#F3F0FB] md:hidden"
                >
                    ☰
                </button>

                <ChatBox
                    sessionId={activeSessionId}
                    onSessionCreated={setActiveSessionId}
                    setSessions={setSessions}
                    uiLang={uiLang}
                />
            </main>
        </div>
    );
}
