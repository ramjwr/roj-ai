
import { useEffect, useState } from "react";
import { api } from "./services/api";
import Auth from "./pages/Auth";
import Home from "./pages/Home";

function App() {
    const [user, setUser] = useState(null);
    const [checkingAuth, setCheckingAuth] = useState(true);
    
    useEffect(() => {
    document.documentElement.dir = "rtl";
    document.documentElement.lang = "ar";
    }, []);

    useEffect(() => {
        async function checkAuth() {
            const token = localStorage.getItem("access_token");

            if (!token) {
                setCheckingAuth(false);
                return;
            }

            try {
                const response = await api.get("/auth/me");
                setUser(response.data.user);
            } catch (error) {
                localStorage.removeItem("access_token");
                setUser(null);
            } finally {
                setCheckingAuth(false);
            }
        }

        checkAuth();
    }, []);

    function handleLogout() {
        localStorage.removeItem("access_token");
        setUser(null);
    }

    if (checkingAuth) {
        return (
            <div className="min-h-screen bg-zinc-950 flex items-center justify-center text-white">
                جاري التحقق من تسجيل الدخول...
            </div>
        );
    }

    if (!user) {
        return <Auth onLogin={setUser} />;
    }

    return <Home onLogout={handleLogout} />;
}

export default App;