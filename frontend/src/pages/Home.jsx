
import { useState } from "react";
import Sidebar from "../components/Sidebar";
import ChatBox from "../components/ChatBox";

export default function Home({ onLogout, uiLang, setUiLang }) {
    const [activeSessionId, setActiveSessionId] = useState(null);
    const [sessions, setSessions] = useState([]);

    function handleNewChat() {
        setActiveSessionId(null);
    }

    return (
        <div className="flex h-screen bg-[#FDFCF9] text-[#292638] overflow-hidden">
            <Sidebar
                sessions={sessions}
                setSessions={setSessions}
                activeSessionId={activeSessionId}
                onSelectSession={setActiveSessionId}
                onNewChat={handleNewChat}
                onLogout={onLogout}
                uiLang={uiLang}
                setUiLang={setUiLang}
            />

            <ChatBox
                sessionId={activeSessionId}
                onSessionCreated={setActiveSessionId}
                setSessions={setSessions}
                uiLang={uiLang}
            />
        </div>
    );
}
