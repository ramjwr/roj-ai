
import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { oneDark } from "react-syntax-highlighter/dist/esm/styles/prism";
import { getTextDirection, isRtlLanguage } from "../utils/i18n";

function CodeBlock({ language, value }) {
    const [copiedCode, setCopiedCode] = useState(false);

    async function copyCode() {
        try {
            await navigator.clipboard.writeText(value);
            setCopiedCode(true);
            setTimeout(() => setCopiedCode(false), 1500);
        } catch (err) {
            console.error(err);
        }
    }

    return (
        <div
            dir="ltr"
            className="my-3 rounded-xl overflow-hidden border border-[#2C2B3B] bg-[#282C34] text-left ltr-isolate"
        >
            <div className="flex items-center justify-between px-3 py-1.5 bg-[#21252B] text-xs text-zinc-400">
                <span className="font-mono uppercase">{language || "code"}</span>
                <button
                    type="button"
                    onClick={copyCode}
                    className="hover:text-white transition"
                >
                    {copiedCode ? "✓ Copied" : "Copy"}
                </button>
            </div>
            <SyntaxHighlighter
                style={oneDark}
                language={language || "text"}
                PreTag="div"
                customStyle={{
                    margin: 0,
                    borderRadius: 0,
                    fontSize: "0.85rem",
                    direction: "ltr",
                    textAlign: "left",
                }}
            >
                {value}
            </SyntaxHighlighter>
        </div>
    );
}

export default function Message({
    role,
    text,
    failed = false,
    uiLang = "ar",
}) {
    const isUser = role === "user";
    const [copied, setCopied] = useState(false);

    const fallbackDir = isRtlLanguage(uiLang) ? "rtl" : "ltr";
    const messageDir = getTextDirection(text, fallbackDir);

    async function copyText() {
        try {
            await navigator.clipboard.writeText(text);
            setCopied(true);
            setTimeout(() => setCopied(false), 1500);
        } catch (err) {
            console.error(err);
        }
    }

    return (
        <div
            className={`flex w-full mb-7 ${
                isUser ? "justify-end" : "justify-start"
            }`}
        >
            <div
                dir={messageDir}
                    className={`min-w-0 ${
                        isUser
                            ? "max-w-[88%] sm:max-w-[80%]"
                            : "w-full max-w-[90%] sm:max-w-[85%]"
                    }`}
                >
                    {isUser ? (
                        <div
                            className="rounded-2xl px-5 py-3.5 bg-gradient-to-br from-[#7662D9] to-[#6652C9] text-white shadow-sm"
                        >
                            {failed && (
                                <div className="text-xs text-red-200 mb-2 font-semibold">
                                    ⚠️ فشل الإرسال
                                </div>
                            )}

                            <div className="prose-bidi text-sm sm:text-[15px] leading-relaxed break-words">
                                <ReactMarkdown
                                    remarkPlugins={[remarkGfm]}
                                    components={{
                                        p: ({ children }) => (
                                            <p dir="auto" className="mb-2.5 last:mb-0 leading-relaxed">
                                                {children}
                                            </p>
                                        ),
                                        h1: ({ children }) => (
                                            <h1 dir="auto" className="text-lg font-bold mt-3 mb-2">
                                                {children}
                                            </h1>
                                        ),
                                        h2: ({ children }) => (
                                            <h2 dir="auto" className="text-base font-bold mt-3 mb-1.5">
                                                {children}
                                            </h2>
                                        ),
                                        h3: ({ children }) => (
                                            <h3 dir="auto" className="text-sm font-bold mt-2.5 mb-1">
                                                {children}
                                            </h3>
                                        ),
                                        ul: ({ children }) => (
                                            <ul dir="auto" className="list-disc ps-5 mb-2.5 space-y-1">
                                                {children}
                                            </ul>
                                        ),
                                        ol: ({ children }) => (
                                            <ol dir="auto" className="list-decimal ps-5 mb-2.5 space-y-1">
                                                {children}
                                            </ol>
                                        ),
                                        li: ({ children }) => (
                                            <li dir="auto" className="leading-relaxed">
                                                {children}
                                            </li>
                                        ),
                                        blockquote: ({ children }) => (
                                            <blockquote className="border-s-4 ps-3 my-2 italic border-white/50 text-white/90">
                                                {children}
                                            </blockquote>
                                        ),
                                        code({ className, children, ...props }) {
                                            const match = /language-(\w+)/.exec(className || "");
                                            const codeText = String(children).replace(/\n$/, "");
                                            const isMultiline = codeText.includes("\n") || Boolean(match);

                                            if (isMultiline) {
                                                return (
                                                    <CodeBlock
                                                        language={match ? match[1] : ""}
                                                        value={codeText}
                                                    />
                                                );
                                            }

                                            return (
                                                <code
                                                    dir="ltr"
                                                    className="ltr-isolate inline-block px-1.5 py-0.5 rounded font-mono text-[0.85em] bg-white/20 text-white"
                                                    {...props}
                                                >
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
                    ) : (
                        <div className="overflow-hidden rounded-2xl border border-[#EEEAF4] bg-white shadow-sm">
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

                            <div
                                dir="auto"
                                className="rojai-markdown px-4 py-5 sm:px-6 sm:py-6 text-[15px] leading-8 text-[#393347]"
                            >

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
                                            <p dir="auto" className="mb-4 leading-8 last:mb-0">
                                                {children}
                                            </p>
                                        ),
                                        strong: ({ children }) => (
                                            <strong className="font-bold text-[#514477]">
                                                {children}
                                            </strong>
                                        ),
                                        ul: ({ children }) => (
                                            <ul dir="auto" className="mb-5 mr-5 list-disc space-y-2 marker:text-[#8B78E5]">
                                                {children}
                                            </ul>
                                        ),
                                        ol: ({ children }) => (
                                            <ol dir="auto" className="mb-5 mr-5 list-decimal space-y-2 marker:font-bold marker:text-[#7662D9]">
                                                {children}
                                            </ol>
                                        ),
                                        li: ({ children }) => (
                                            <li dir="auto" className="pr-1 leading-8">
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
                                        code({ className, children, ...props }) {
                                            const match = /language-(\w+)/.exec(className || "");
                                            const code = String(children).replace(/\n$/, "");

                                            if (match || code.includes("\n")) {
                                                return (
                                                    <CodeBlock
                                                        language={match?.[1] || "text"}
                                                        value={code}
                                                    />
                                                );
                                            }

                                            return (
                                                <code
                                                    dir="ltr"
                                                    className="ltr-isolate inline-block rounded-md border border-[#EAE5F2] bg-[#F5F2FA] px-1.5 py-1 font-mono text-[13px] text-[#7654B8]"
                                                    {...props}
                                                >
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
