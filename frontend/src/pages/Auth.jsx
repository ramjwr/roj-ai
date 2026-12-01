
import { useState } from "react";
import { api } from "../services/api";

export default function Auth({ onLogin }) {
    const [isRegister, setIsRegister] = useState(false);
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    async function handleSubmit(e) {
        e.preventDefault();

        if (loading) return;

        setLoading(true);
        setError("");

        try {
            const endpoint = isRegister ? "/auth/register" : "/auth/login";

            const response = await api.post(endpoint, {
                username: username.trim(),
                password
            });

            const { access_token, user } = response.data;

            if (!access_token || !user) {
                throw new Error("Invalid authentication response");
            }

            localStorage.setItem("access_token", access_token);
            onLogin(user);

        } catch (err) {
            const detail = err.response?.data?.detail;

            setError(
                typeof detail === "string"
                    ? detail
                    : "حدث خطأ أثناء تسجيل الدخول. حاول مرة أخرى."
            );
        } finally {
            setLoading(false);
        }
    }

    return (
        <div className="min-h-screen bg-[#FDFCF9] flex items-center justify-center p-5 text-[#292638]">

            <div className="w-full max-w-md bg-white border border-[#EEEAE4] rounded-3xl p-8 sm:p-10 shadow-[0_12px_45px_rgba(70,55,110,0.07)]">

                {/* Logo */}
                <div className="text-center mb-9">
                    <div className="w-16 h-16 mx-auto mb-5 rounded-2xl bg-[#F0ECFC] flex items-center justify-center">
                        <span className="text-4xl text-[#7662D9]">✦</span>
                    </div>

                    <h1 className="text-3xl font-bold tracking-tight text-[#292638]">
                        RojAI
                    </h1>

                    <p className="text-sm text-[#9993A8] mt-2">
                        Your AI companion
                    </p>

                    <h2 className="text-xl font-semibold mt-8 text-[#292638]">
                        {isRegister ? "إنشاء حساب جديد" : "مرحبًا بعودتك"}
                    </h2>

                    <p className="text-sm text-[#9993A8] mt-2">
                        {isRegister
                            ? "أنشئ حسابك وابدأ رحلتك مع RojAI"
                            : "سجّل الدخول للمتابعة إلى حسابك"}
                    </p>
                </div>

                {/* Form */}
                <form onSubmit={handleSubmit} className="space-y-5">

                    <div>
                        <label className="block text-sm font-medium mb-2 text-[#514B62]">
                            اسم المستخدم
                        </label>

                        <input
                            type="text"
                            value={username}
                            onChange={(e) => setUsername(e.target.value)}
                            minLength={3}
                            maxLength={50}
                            required
                            autoComplete="username"
                            placeholder="أدخل اسم المستخدم"
                            className="w-full bg-[#FAF9F7] border border-[#EAE7E1] rounded-xl px-4 py-3.5 text-[#292638] placeholder:text-[#B5B0BB] outline-none transition focus:border-[#9B89E8] focus:ring-4 focus:ring-[#7662D9]/10"
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium mb-2 text-[#514B62]">
                            كلمة المرور
                        </label>

                        <input
                            type="password"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            minLength={8}
                            maxLength={128}
                            required
                            autoComplete={isRegister ? "new-password" : "current-password"}
                            placeholder="أدخل كلمة المرور"
                            className="w-full bg-[#FAF9F7] border border-[#EAE7E1] rounded-xl px-4 py-3.5 text-[#292638] placeholder:text-[#B5B0BB] outline-none transition focus:border-[#9B89E8] focus:ring-4 focus:ring-[#7662D9]/10"
                        />
                    </div>

                    {error && (
                        <div
                            className="bg-red-50 border border-red-100 text-red-600 text-sm rounded-xl p-3"
                            role="alert"
                        >
                            {error}
                        </div>
                    )}

                    <button
                        type="submit"
                        disabled={loading}
                        className="w-full bg-[#7662D9] hover:bg-[#6853CC] text-white font-semibold rounded-xl py-3.5 transition duration-200 shadow-[0_5px_15px_rgba(118,98,217,0.2)] disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                        {loading
                            ? "يرجى الانتظار..."
                            : isRegister
                                ? "إنشاء الحساب"
                                : "تسجيل الدخول"}
                    </button>

                </form>

                {/* Switch mode */}
                <div className="mt-7 pt-6 border-t border-[#F0EDE8] text-center">
                    <p className="text-sm text-[#9993A8]">
                        {isRegister
                            ? "لديك حساب بالفعل؟"
                            : "ليس لديك حساب؟"}
                    </p>

                    <button
                        type="button"
                        onClick={() => {
                            setIsRegister(!isRegister);
                            setError("");
                        }}
                        className="mt-2 text-sm font-semibold text-[#7662D9] hover:text-[#5F4BC0] transition"
                    >
                        {isRegister
                            ? "تسجيل الدخول"
                            : "إنشاء حساب جديد"}
                    </button>
                </div>

            </div>
        </div>
    );
}