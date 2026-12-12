
export default function Profile({ user, uiLang, onBack }) {
    const username = user?.username || "User";
    const initial = username.charAt(0).toUpperCase();

    return (
        <div className="flex-1 min-w-0 overflow-y-auto bg-[#F8F8FA] p-5 md:p-10">
            <div className="max-w-3xl mx-auto">
                <button
                    onClick={onBack}
                    className="mb-8 text-sm text-[#7662D9] hover:text-[#5F4BC0]"
                >
                    ← العودة إلى المحادثة
                </button>

                <div className="mb-8">
                    <p className="text-sm text-[#8D8998] mb-2">
                        Account / Profile
                    </p>
                    <h1 className="text-3xl font-bold text-[#292638]">
                        الملف الشخصي
                    </h1>
                    <p className="mt-2 text-sm text-[#85818E]">
                        معلومات حسابك الشخصي في RojAI.
                    </p>
                </div>

                <section className="rounded-2xl border border-[#EAE8EF] bg-white p-6 md:p-8">
                    <div className="flex items-center gap-5 pb-7 border-b border-[#F0EEF3]">
                        <div className="w-20 h-20 rounded-full bg-[#EEEAFB] text-[#7662D9] flex items-center justify-center text-3xl font-bold">
                            {initial}
                        </div>

                        <div>
                            <h2 className="text-xl font-bold text-[#292638]">
                                {username}
                            </h2>
                            <p className="text-sm text-[#96919F] mt-1">
                                RojAI Account
                            </p>
                        </div>
                    </div>

                    <div className="pt-7 space-y-6">
                        <div>
                            <label className="block text-xs font-semibold text-[#96919F] mb-2">
                                USERNAME
                            </label>
                            <div className="rounded-xl bg-[#F8F8FA] border border-[#EEEAF1] px-4 py-3 text-[#393347]">
                                {username}
                            </div>
                        </div>

                        <div>
                            <label className="block text-xs font-semibold text-[#96919F] mb-2">
                                ACCOUNT ID
                            </label>
                            <div className="rounded-xl bg-[#F8F8FA] border border-[#EEEAF1] px-4 py-3 text-[#393347]">
                                {user?.id ?? "غير متوفر"}
                            </div>
                        </div>

                        <div className="rounded-xl bg-[#F8F6FD] p-4 text-sm text-[#7662D9]">
                            معلومات الحساب الأساسية. تعديل الاسم وكلمة المرور
                            سنضيفه بعد تجهيز واجهة التحديث الآمنة.
                        </div>
                    </div>
                </section>
            </div>
        </div>
    );
}
