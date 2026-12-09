
import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { oneDark } from "react-syntax-highlighter/dist/esm/styles/prism";

export default function Message({ role, text, failed = false }) {
    const isUser = role === "user";
    const [copied, setCopied] = useState(false);

    async function copyText() {
        try {
            await navigator.clipboard.writeText(text);
            setCopied(true);
            setTimeout(() => setCopied(false), 1500);
        } catch (error) {
            console.error("Copy failed:", error);
        }
    }

    return (
        <div
            className={`flex w-full mb-7 ${
                isUser ? "justify-end" : "justify-start"
            }`}
        >
            <div
                className={`min-w-0 ${
                    isUser
                        ? "max-w-[88%] sm:max-w-[75%]"
                        : "w-full max-w-[90%] sm:max-w-[85%]"
                }`}
            >
                {isUser ? (
                    <div className="rounded-3xl rounded-br-md bg-gradient-to-br from-[#7662D9] to-[#6652C9] px-5 py-3.5 text-white shadow-sm">
                        {failed && (
                            <div className="mb-2 text-xs font-semibold text-red-100">
                                ⚠️ فشل الإرسال
                            </div>
                        )}

                        <div className="whitespace-pre-wrap break-words text-[15px] leading-8">
                            {text}
                        </div>
                    </div>
                ) : (
                    <div className="overflow-hidden rounded-2xl border border-[#EEEAF4] bg-white shadow-sm">
                        {/* Message Header */}
                        <div className="flex items-center justify-between border-b border-[#F0EDF5] px-4 py-3">
                            <div className="flex items-center gap-2.5">
                                <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-[#A997F5] to-[#7662D9] text-lg text-white shadow-sm">
                                    ✦
                                </div>

                                <div>
                                    <p className="text-sm font-bold text-[#393347]">
                                        RojAI
                                    </p>
                                    <p className="text-[11px] text-[#A09AAA]">
                                        مساعدك الدراسي الذكي
                                    </p>
                                </div>
                            </div>

                            <button
                                type="button"
                                onClick={copyText}
                                title="نسخ الإجابة"
                                className="flex items-center gap-1.5 rounded-lg border border-[#EEEAF4] px-3 py-2 text-xs font-medium text-[#817A91] transition hover:border-[#CFC4F2] hover:bg-[#F8F5FF] hover:text-[#7662D9]"
                            >
                                {copied ? "✓ تم النسخ" : "📋 نسخ"}
                            </button>
                        </div>

                        {/* Message Content */}
                        <div
                            dir="auto"
                            className="rojai-markdown px-4 py-5 sm:px-6 sm:py-6 text-[15px] leading-8 text-[#393347]"
                        >
                            {failed && (
                                <p className="mb-4 rounded-xl bg-red-50 p-3 text-sm text-red-600">
                                    ⚠️ تعذر إرسال الرسالة.
                                </p>
                            )}

                            <ReactMarkdown
                                remarkPlugins={[remarkGfm]}
                                components={{
                                    h1: ({ children }) => (
                                        <h1 className="mb-5 mt-7 text-2xl font-bold leading-tight text-[#302B40] first:mt-0">
                                            {children}
                                        </h1>
                                    ),

                                    h2: ({ children }) => (
                                        <h2 className="mb-4 mt-7 border-b border-[#EEEAF4] pb-2 text-xl font-bold text-[#393347]">
                                            {children}
                                        </h2>
                                    ),

                                    h3: ({ children }) => (
                                        <h3 className="mb-3 mt-6 text-lg font-bold text-[#514477]">
                                            {children}
                                        </h3>
                                    ),

                                    p: ({ children }) => (
                                        <p className="mb-4 leading-8 last:mb-0">
                                            {children}
                                        </p>
                                    ),

                                    strong: ({ children }) => (
                                        <strong className="font-bold text-[#514477]">
                                            {children}
                                        </strong>
                                    ),

                                    ul: ({ children }) => (
                                        <ul className="mb-5 mr-5 list-disc space-y-2 marker:text-[#8B78E5]">
                                            {children}
                                        </ul>
                                    ),

                                    ol: ({ children }) => (
                                        <ol className="mb-5 mr-5 list-decimal space-y-2 marker:font-bold marker:text-[#7662D9]">
                                            {children}
                                        </ol>
                                    ),

                                    li: ({ children }) => (
                                        <li className="pr-1 leading-8">
                                            {children}
                                        </li>
                                    ),

                                    blockquote: ({ children }) => (
                                        <blockquote className="my-5 border-r-4 border-[#8B78E5] rounded-r-lg bg-[#F8F6FF] px-4 py-3 text-[#655A82]">
                                            {children}
                                        </blockquote>
                                    ),

                                    hr: () => (
                                        <hr className="my-6 border-[#EEEAF4]" />
                                    ),

                                    a: ({ href, children }) => (
                                        <a
                                            href={href}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            className="font-semibold text-[#7662D9] underline decoration-[#CFC4F2] underline-offset-4 hover:text-[#5140B0]"
                                        >
                                            {children}
                                        </a>
                                    ),

                                    table: ({ children }) => (
                                        <div className="my-5 overflow-x-auto rounded-xl border border-[#EAE5F2]">
                                            <table className="w-full border-collapse text-sm text-right">
                                                {children}
                                            </table>
                                        </div>
                                    ),

                                    thead: ({ children }) => (
                                        <thead className="bg-[#F4F0FF] text-[#514477]">
                                            {children}
                                        </thead>
                                    ),

                                    th: ({ children }) => (
                                        <th className="border-b border-[#EAE5F2] px-4 py-3 font-bold">
                                            {children}
                                        </th>
                                    ),

                                    td: ({ children }) => (
                                        <td className="border-b border-[#F0EDF5] px-4 py-3">
                                            {children}
                                        </td>
                                    ),

                                    pre: ({ children }) => (
                                        <div className="my-5 overflow-hidden rounded-xl">
                                            {children}
                                        </div>
                                    ),

                                    code: ({ className, children }) => {
                                        const match = /language-(\w+)/.exec(
                                            className || ""
                                        );

                                        const code = String(children).replace(
                                            /\n$/,
                                            ""
                                        );

                                        if (match || code.includes("\n")) {
                                            return (
                                                <SyntaxHighlighter
                                                    language={match?.[1] || "text"}
                                                    style={oneDark}
                                                    PreTag="div"
                                                    customStyle={{
                                                        margin: 0,
                                                        padding: "20px",
                                                        borderRadius: "12px",
                                                        fontSize: "13px",
                                                        lineHeight: "1.8",
                                                        direction: "ltr",
                                                        textAlign: "left",
                                                    }}
                                                    wrapLongLines
                                                >
                                                    {code}
                                                </SyntaxHighlighter>
                                            );
                                        }

                                        return (
                                            <code className="rounded-md border border-[#EAE5F2] bg-[#F5F2FA] px-1.5 py-1 font-mono text-[13px] text-[#7654B8]">
                                                {children}
                                            </code>
                                        );
                                    },
                                }}
                            >
                                {text || ""}
                            </ReactMarkdown>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}
