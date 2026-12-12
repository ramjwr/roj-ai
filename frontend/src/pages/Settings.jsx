
import { UI_LANGUAGES } from "../utils/i18n";

export default function Settings({
    uiLang,
    setUiLang,
    theme,
    setTheme,
    onBack,
}) {
    return (
        <div className={`flex-1 min-w-0 overflow-y-auto p-5 md:p-10 ${
            theme === "dark" ? "bg-[#17161C]" : "bg-[#F8F8FA]"
        }`}>
            <div className="max-w-3xl mx-auto">
                <button
                    onClick={onBack}
                    className="mb-8 text-sm text-[#7662D9] hover:text-[#5F4BC0]"
                >
                    ← العودة إلى المحادثة
                </button>

                <div className="mb-8">
                    <p className="text-sm text-[#96919F] mb-2">
                        Preferences / Settings
                    </p>
                    <h1 className={`text-3xl font-bold ${
                        theme === "dark" ? "text-white" : "text-[#292638]"
                    }`}>
                        الإعدادات
                    </h1>
                    <p className="mt-2 text-sm text-[#96919F]">
                        خصّص تجربة استخدام RojAI.
                    </p>
                </div>

                <div className="space-y-5">
                    <section className={`rounded-2xl border p-6 ${
                        theme === "dark"
                            ? "bg-[#222129] border-[#37343F]"
                            : "bg-white border-[#EAE8EF]"
                    }`}>
                        <h2 className={`font-bold ${
                            theme === "dark" ? "text-white" : "text-[#292638]"
                        }`}>
                            اللغة
                        </h2>
                        <p className="text-sm text-[#96919F] mt-1 mb-5">
                            اختر لغة واجهة التطبيق.
                        </p>

                        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                            {UI_LANGUAGES.map((language) => (
                                <button
                                    key={language.code}
                                    onClick={() => setUiLang(language.code)}
                                    className={`rounded-xl border px-3 py-3 text-sm font-medium transition ${
                                        uiLang === language.code
                                            ? "border-[#7662D9] bg-[#F1EEFC] text-[#7662D9]"
                                            : theme === "dark"
                                                ? "border-[#45414D] text-gray-300 hover:bg-[#302D38]"
                                                : "border-[#EAE8EF] text-[#656171] hover:bg-[#F8F7FA]"
                                    }`}
                                >
                                    {language.label}
                                </button>
                            ))}
                        </div>
                    </section>

                    <section className={`rounded-2xl border p-6 ${
                        theme === "dark"
                            ? "bg-[#222129] border-[#37343F]"
                            : "bg-white border-[#EAE8EF]"
                    }`}>
                        <h2 className={`font-bold ${
                            theme === "dark" ? "text-white" : "text-[#292638]"
                        }`}>
                            المظهر
                        </h2>
                        <p className="text-sm text-[#96919F] mt-1 mb-5">
                            اختر المظهر المناسب لك.
                        </p>

                        <div className="grid grid-cols-2 gap-3">
                            <button
                                onClick={() => setTheme("light")}
                                className={`rounded-xl border p-4 text-sm font-semibold ${
                                    theme === "light"
                                        ? "border-[#7662D9] bg-[#F1EEFC] text-[#7662D9]"
                                        : "border-[#EAE8EF] text-[#656171]"
                                }`}
                            >
                                ☀️ فاتح
                            </button>

                            <button
                                onClick={() => setTheme("dark")}
                                className={`rounded-xl border p-4 text-sm font-semibold ${
                                    theme === "dark"
                                        ? "border-[#7662D9] bg-[#373044] text-white"
                                        : "border-[#EAE8EF] text-[#656171]"
                                }`}
                            >
                                🌙 داكن
                            </button>
                        </div>
                    </section>

                    <p className="text-xs text-[#96919F] px-1">
                        يتم حفظ إعدادات اللغة والمظهر على هذا الجهاز.
                    </p>
                </div>
            </div>
        </div>
    );
}
