
import { useEffect, useState } from "react";
import { api } from "./services/api";
import Auth from "./pages/Auth";
import Home from "./pages/Home";
import { isRtlLanguage } from "./utils/i18n";

function App() {
    const [user, setUser] = useState(null);
    const [checkingAuth, setCheckingAuth] = useState(true);
    const [uiLang, setUiLang] = useState(() => {
        return localStorage.getItem("rojai_ui_lang") || "ar";
    });

    useEffect(() => {
        document.documentElement.dir = isRtlLanguage(uiLang) ? "rtl" : "ltr";
        document.documentElement.lang = uiLang;
        localStorage.setItem("rojai_ui_lang", uiLang);
    }, [uiLang]);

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
            } catch {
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
            <div className="min-h-screen bg-[#FDFCF9] flex items-center justify-center text-[#393347]">
                جاري التحقق من تسجيل الدخول...
            </div>
        );
    }

    if (!user) {
        return <Auth onLogin={setUser} />;
    }

    return (
        <Home
            onLogout={handleLogout}
            uiLang={uiLang}
            setUiLang={setUiLang}
        />
    );
}

export default App;
