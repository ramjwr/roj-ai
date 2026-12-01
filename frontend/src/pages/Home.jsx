
import { useState } from "react";
import Sidebar from "../components/Sidebar";
import ChatBox from "../components/ChatBox";

export default function Home({ onLogout }) {
    const [activeSessionId, setActiveSessionId] = useState(null);
    const [sessions, setSessions] = useState([]);

    function handleNewChat() {
        setActiveSessionId(null);
    }

    return (
        <div className="flex h-screen bg-zinc-900 text-white">
            <Sidebar
                sessions={sessions}
                setSessions={setSessions}
                activeSessionId={activeSessionId}
                onSelectSession={setActiveSessionId}
                onNewChat={handleNewChat}
                onLogout={onLogout}
            />

            <ChatBox
                sessionId={activeSessionId}
                onSessionCreated={setActiveSessionId}
                setSessions={setSessions}
            />
        </div>
    );
}