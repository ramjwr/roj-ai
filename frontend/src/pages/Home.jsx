
import { useState } from "react";
import Sidebar from "../components/Sidebar";
import ChatBox from "../components/ChatBox";
import Profile from "./Profile";
import Settings from "./Settings";

export default function Home({
    user,
    onLogout,
    uiLang,
    setUiLang,
    theme,
    setTheme,
}) {
    const [activeSessionId, setActiveSessionId] = useState(null);
    const [sessions, setSessions] = useState([]);
    const [sidebarOpen, setSidebarOpen] = useState(false);
    const [currentPage, setCurrentPage] = useState("chat");

    function handleNewChat() {
        setActiveSessionId(null);
        setCurrentPage("chat");
        setSidebarOpen(false);
    }

    function handleSelectSession(sessionId) {
        setActiveSessionId(sessionId);
        setCurrentPage("chat");
        setSidebarOpen(false);
    }

    function handleNavigate(page) {
        setCurrentPage(page);
        setSidebarOpen(false);
    }

    return (
        <div
            className={`relative flex h-screen w-full overflow-hidden transition-colors duration-200 ${
                theme === "dark"
                    ? "bg-[#17161C] text-white"
                    : "bg-[#FDFCF9] text-[#292638]"
            }`}
        >
            {sidebarOpen && (
                <button
                    type="button"
                    aria-label="إغلاق القائمة الجانبية"
                    onClick={() => setSidebarOpen(false)}
                    className="fixed inset-0 z-30 bg-black/40 backdrop-blur-[2px] md:hidden"
                />
            )}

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
                    user={user}
                    uiLang={uiLang}
                    setUiLang={setUiLang}
                    onNavigate={handleNavigate}
                    currentPage={currentPage}
                    theme={theme}
                />
            </div>

            <main
                className={`relative flex min-w-0 flex-1 flex-col transition-colors duration-200 ${
                    theme === "dark"
                        ? "bg-[#17161C]"
                        : "bg-[#FDFCF9]"
                }`}
            >
                <button
                    type="button"
                    onClick={() => setSidebarOpen(true)}
                    aria-label="فتح القائمة الجانبية"
                    className={`absolute left-4 top-4 z-20 flex h-10 w-10 items-center justify-center rounded-xl border text-xl shadow-sm transition-colors md:hidden ${
                        theme === "dark"
                            ? "border-[#45404F] bg-[#222129] text-[#B7A8F5]"
                            : "border-[#EAE5F2] bg-white text-[#7662D9]"
                    }`}
                >
                    ☰
                </button>

                {currentPage === "chat" && (
                    <ChatBox
                        sessionId={activeSessionId}
                        onSessionCreated={setActiveSessionId}
                        setSessions={setSessions}
                        uiLang={uiLang}
                        theme={theme}
                    />
                )}

                {currentPage === "profile" && (
                    <Profile
                        user={user}
                        uiLang={uiLang}
                        theme={theme}
                        onBack={() => setCurrentPage("chat")}
                    />
                )}

                {currentPage === "settings" && (
                    <Settings
                        uiLang={uiLang}
                        setUiLang={setUiLang}
                        theme={theme}
                        setTheme={setTheme}
                        onBack={() => setCurrentPage("chat")}
                    />
                )}
            </main>
        </div>
    );
}
