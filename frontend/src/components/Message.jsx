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
            className={`flex mb-5 ${
                isUser ? "justify-end" : "justify-start"
            }`}
        >
            <div
                dir={messageDir}
                className={`max-w-[85%] sm:max-w-[80%] rounded-2xl px-5 py-3.5 shadow-sm ${
                    isUser
                        ? "bg-gradient-to-br from-[#7662D9] to-[#6652C9] text-white"
                        : "bg-white border border-[#EAE5F2] text-[#292638]"
                }`}
            >
                {!isUser && (
                    <div className="flex justify-between items-center gap-4 mb-2.5 pb-2 border-b border-[#F4F0FA]">
                        <span className="text-xs font-semibold text-[#7662D9]" dir="ltr">
                            ✦ RojAI
                        </span>

                        <button
                            type="button"
                            onClick={copyText}
                            className="text-xs text-[#9993A6] hover:text-[#7662D9] transition"
                        >
                            {copied ? "✅ Copied" : "📋 Copy"}
                        </button>
                    </div>
                )}

                {isUser && failed && (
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
                                <blockquote
                                    dir="auto"
                                    className={`border-s-4 ps-3 my-2 italic ${
                                        isUser
                                            ? "border-white/50 text-white/90"
                                            : "border-[#A997F5] text-[#5B546B]"
                                    }`}
                                >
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
                                        className={`ltr-isolate inline-block px-1.5 py-0.5 rounded font-mono text-[0.85em] ${
                                            isUser
                                                ? "bg-white/20 text-white"
                                                : "bg-[#F3F0FF] text-[#5B45C4]"
                                        }`}
                                        {...props}
                                    >
                                        {children}
                                    </code>
                                );
                            },
                        }}
                    >
                        {text}
                    </ReactMarkdown>
                </div>
            </div>
        </div>
    );
}
