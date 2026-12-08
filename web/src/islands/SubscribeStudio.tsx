import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { DomainInfo, Lang, SubscribeLink } from "../lib/contract";
import { domainColor } from "../lib/domainStyles";
import { formatTemplate, isSafeHttpUrl } from "../lib/feedState";
import {
  BUILDER_HINT_KEYS,
  buildDailyPrompt,
  copyToClipboard,
  formatSupportedForScope,
  resolveBuilder,
  shortMime,
  type BuilderFormat,
  type PromptFormat,
  announcePolite,
} from "../lib/subscribeLogic";

export interface SubscribeStudioProps {
  lang: Lang;
  domains: DomainInfo[];
  links: SubscribeLink[];
  strings: Record<string, string>;
  jsMessages: Record<string, string>;
}

const FORMAT_SPECS: ReadonlyArray<{ id: BuilderFormat; key: string }> = [
  { id: "rss", key: "sub_builder_fmt_rss" },
  { id: "atom", key: "sub_builder_fmt_atom" },
  { id: "json_feed", key: "sub_builder_fmt_json_feed" },
  { id: "digest_md", key: "sub_builder_fmt_digest_md" },
  { id: "digest_json", key: "sub_builder_fmt_digest_json" },
];

export default function SubscribeStudio({
  lang,
  domains,
  links,
  strings,
  jsMessages,
}: SubscribeStudioProps) {
  const linksById = useMemo(() => {
    const map: Record<string, SubscribeLink> = {};
    for (const item of links) {
      map[item.id] = item;
    }
    return map;
  }, [links]);

  const s = (key: string) => strings[key] ?? key;
  const jm = (key: string, vars?: Record<string, string | number>) =>
    formatTemplate(jsMessages[key] ?? "", vars);

  // Prompt Builder state
  const [pickedDomains, setPickedDomains] = useState<string[]>([]);
  const [promptFmt, setPromptFmt] = useState<PromptFormat>("md");
  const [promptCopied, setPromptCopied] = useState<"idle" | "ok" | "fail">("idle");
  const promptTimer = useRef<number | null>(null);
  const promptTextareaRef = useRef<HTMLTextAreaElement | null>(null);

  // Custom Feed Builder state
  const [scope, setScope] = useState<string>("all");
  const [format, setFormat] = useState<BuilderFormat>("rss");
  const [feedLang, setFeedLang] = useState<Lang>(lang);
  const [builderCopied, setBuilderCopied] = useState<"idle" | "ok" | "fail">("idle");
  const builderTimer = useRef<number | null>(null);

  // Quick copy state for the 3-second human feed bar
  const [quickCopiedId, setQuickCopiedId] = useState<string | null>(null);
  const quickTimer = useRef<number | null>(null);

  const promptText = useMemo(
    () => buildDailyPrompt(lang, pickedDomains, promptFmt, domains, linksById),
    [lang, pickedDomains, promptFmt, domains, linksById],
  );

  const fmtLabel = promptFmt === "json" ? "JSON" : "Markdown";
  const promptSummary =
    pickedDomains.length > 0
      ? jm("promptSummaryDomains", { count: pickedDomains.length, fmt: fmtLabel })
      : jm("promptSummaryAll", { fmt: fmtLabel });

  const resolution = useMemo(
    () => resolveBuilder(scope, format, feedLang),
    [scope, format, feedLang],
  );
  const resolvedLink = linksById[resolution.id];
  const resolvedTitle = resolvedLink
    ? lang === "en"
      ? resolvedLink.label_en
      : resolvedLink.label_zh
    : "";
  const resolvedMime = resolvedLink ? shortMime(resolvedLink.media_type) : "";
  const resolvedUrl = resolvedLink?.url ?? "";
  const builderHint = jm(BUILDER_HINT_KEYS[resolution.eff] ?? "builderHintRss");
  const builderFallback = resolution.fallbackKey
    ? jm(resolution.fallbackKey)
    : "";

  const toggleDomain = (id: string) => {
    setPickedDomains((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id],
    );
  };

  const handleCopyPrompt = useCallback(async () => {
    const ok = await copyToClipboard(promptText);
    if (!ok && promptTextareaRef.current) {
      promptTextareaRef.current.focus();
      promptTextareaRef.current.select();
    }
    setPromptCopied(ok ? "ok" : "fail");
    announcePolite(ok ? jm("copiedBtn") : jm("copyFailed"));
    if (promptTimer.current) window.clearTimeout(promptTimer.current);
    promptTimer.current = window.setTimeout(() => setPromptCopied("idle"), 1800);
  }, [promptText, jsMessages]);

  const handleCopyBuilder = useCallback(async () => {
    if (!resolvedUrl) return;
    const ok = await copyToClipboard(resolvedUrl);
    setBuilderCopied(ok ? "ok" : "fail");
    announcePolite(ok ? jm("copiedBtn") : jm("copyFailed"));
    if (builderTimer.current) window.clearTimeout(builderTimer.current);
    builderTimer.current = window.setTimeout(() => setBuilderCopied("idle"), 1800);
  }, [resolvedUrl, jsMessages]);

  const handleQuickCopy = useCallback(
    async (id: string, url: string) => {
      const ok = await copyToClipboard(url);
      if (ok) {
        setQuickCopiedId(id);
        announcePolite(jm("copiedBtn"));
        if (quickTimer.current) window.clearTimeout(quickTimer.current);
        quickTimer.current = window.setTimeout(() => setQuickCopiedId(null), 1800);
      } else {
        announcePolite(jm("copyFailed"));
      }
    },
    [jsMessages],
  );

  // Delegate clicks on all static Astro `[data-copy-text]` buttons inside `#subscribe-app`
  useEffect(() => {
    const root = document.getElementById("subscribe-app");
    if (!root) return;

    const timers = new WeakMap<HTMLElement, number>();

    const onClick = (e: Event) => {
      const target = e.target as HTMLElement | null;
      const btn = target?.closest<HTMLElement>("[data-copy-text]");
      if (!btn) return;
      const text = btn.getAttribute("data-copy-text") ?? "";
      const orig = btn.getAttribute("data-label-orig") ?? btn.textContent ?? "";
      if (!btn.getAttribute("data-label-orig")) {
        btn.setAttribute("data-label-orig", orig);
      }

      void copyToClipboard(text).then((ok) => {
        const prev = timers.get(btn);
        if (prev) window.clearTimeout(prev);
        btn.textContent = ok ? `✓ ${jm("copiedBtn")}` : jm("copyFailed");
        btn.classList.toggle("is-copied", ok);
        announcePolite(ok ? jm("copiedBtn") : jm("copyFailed"));
        const id = window.setTimeout(() => {
          btn.textContent = orig;
          btn.classList.remove("is-copied");
        }, 1800);
        timers.set(btn, id);
      });
    };

    root.addEventListener("click", onClick);
    return () => {
      root.removeEventListener("click", onClick);
      if (promptTimer.current) window.clearTimeout(promptTimer.current);
      if (builderTimer.current) window.clearTimeout(builderTimer.current);
      if (quickTimer.current) window.clearTimeout(quickTimer.current);
    };
  }, [jsMessages]);

  const quickHumanFeeds = useMemo(
    () =>
      [
        {
          id: `feed-rss-${lang}`,
          short: lang === "en" ? "Global RSS 2.0" : "中文全量 RSS",
        },
        {
          id: `feed-atom-${lang}`,
          short: lang === "en" ? "Global Atom 1.0" : "中文全量 Atom",
        },
        {
          id: `feed-json-${lang}`,
          short: lang === "en" ? "JSON Feed 1.1" : "中文 JSON Feed",
        },
      ]
        .map((spec) => ({ ...spec, item: linksById[spec.id] }))
        .filter((spec) => Boolean(spec.item)),
    [lang, linksById],
  );

  return (
    <div className="space-y-10">
      {/* 1B: AI Daily Briefing Prompt Builder */}
      <div className="rounded-xl border border-line bg-surface p-5 shadow-card md:p-6">
        <div className="mb-5">
          <h3 className="text-[16px] font-semibold tracking-tight text-ink">
            {s("sub_prompt_heading")}
          </h3>
          <p className="mt-1 text-[13.5px] text-ink-secondary">
            {s("sub_prompt_sub")}
          </p>
        </div>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          {/* Left 5 cols: Configuration */}
          <div className="flex flex-col gap-5 lg:col-span-5">
            <div>
              <span className="mb-2 block text-[12px] font-semibold text-ink-muted">
                {s("sub_prompt_domains_label")}
              </span>
              <div
                role="group"
                aria-label={s("sub_prompt_domains_label")}
                className="flex flex-wrap gap-1.5"
              >
                <button
                  type="button"
                  data-prompt-domain=""
                  aria-pressed={pickedDomains.length === 0}
                  onClick={() => setPickedDomains([])}
                  className={`cursor-pointer rounded-md border px-2.5 py-1.5 text-[12px] font-medium transition-colors ${
                    pickedDomains.length === 0
                      ? "border-transparent bg-active-bg text-active-fg"
                      : "border-line bg-surface-subtle text-ink-secondary hover:border-line-strong hover:text-ink"
                  }`}
                >
                  {s("sub_prompt_all_domains")}
                </button>
                {domains.map((domain) => {
                  const active = pickedDomains.includes(domain.id);
                  return (
                    <button
                      key={domain.id}
                      type="button"
                      data-prompt-domain={domain.id}
                      aria-pressed={active}
                      onClick={() => toggleDomain(domain.id)}
                      className={`inline-flex cursor-pointer items-center gap-1.5 rounded-md border px-2.5 py-1.5 text-[12px] font-medium transition-colors ${
                        active
                          ? "border-accent/45 bg-accent-soft text-accent"
                          : "border-line bg-surface text-ink-secondary hover:border-line-strong hover:text-ink"
                      }`}
                    >
                      <span
                        className="domain-dot"
                        style={{ backgroundColor: domainColor(domain.id) }}
                        aria-hidden="true"
                      />
                      <span>{lang === "en" ? domain.short_en : domain.zh}</span>
                    </button>
                  );
                })}
              </div>
            </div>

            <div>
              <span className="mb-2 block text-[12px] font-semibold text-ink-muted">
                {s("sub_prompt_format_label")}
              </span>
              <div
                role="group"
                aria-label={s("sub_prompt_format_label")}
                className="inline-flex rounded-lg bg-surface-subtle p-1"
              >
                {(
                  [
                    { id: "md", label: s("sub_prompt_fmt_md") },
                    { id: "json", label: s("sub_prompt_fmt_json") },
                  ] as const
                ).map((opt) => {
                  const active = promptFmt === opt.id;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      data-prompt-format={opt.id}
                      aria-pressed={active}
                      onClick={() => setPromptFmt(opt.id)}
                      className={`cursor-pointer rounded-sm px-3 py-1.5 text-[12.5px] font-medium transition-colors ${
                        active
                          ? "bg-surface text-ink shadow-card"
                          : "text-ink-muted hover:text-ink"
                      }`}
                    >
                      {opt.label}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Right 7 cols: Live Prompt Terminal */}
          <div className="flex flex-col overflow-hidden rounded-lg border border-line bg-surface-subtle lg:col-span-7">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-3.5 py-2.5">
              <span
                id="prompt-summary"
                className="num font-mono text-[12px] font-medium text-ink-secondary"
              >
                {promptSummary}
              </span>
              <button
                type="button"
                id="prompt-copy-btn"
                onClick={handleCopyPrompt}
                className={`inline-flex h-8 cursor-pointer items-center gap-1.5 rounded-md border px-3 text-[12.5px] font-medium transition-colors ${
                  promptCopied === "ok"
                    ? "is-copied border-status-ok/35"
                    : "border-transparent bg-active-bg text-active-fg hover:opacity-90"
                }`}
              >
                {promptCopied === "ok"
                  ? `✓ ${jm("copiedBtn")}`
                  : promptCopied === "fail"
                    ? jm("copyFailed")
                    : s("sub_prompt_copy")}
              </button>
            </div>
            <textarea
              ref={promptTextareaRef}
              id="prompt-output"
              readOnly
              rows={9}
              aria-label={s("sub_prompt_textarea_aria")}
              value={promptText}
              onClick={(e) => e.currentTarget.select()}
              className="w-full resize-none bg-transparent p-3.5 font-mono text-[12px] leading-[1.62] text-ink focus:shadow-none"
            />
          </div>
        </div>
      </div>

      {/* Section 2: Human RSS Quick Bar + Custom Feed Builder */}
      <section id="human-feeds" className="scroll-mt-20">
        <div className="mb-4">
          <h2 className="text-[19px] font-semibold tracking-tight text-ink">
            {s("sub_builder_heading")}
          </h2>
          <p className="mt-1 text-[13.5px] text-ink-secondary">
            {s("sub_builder_sub")}
          </p>
        </div>

        {/* 3-second Quick Copy Bar for standard readers */}
        {quickHumanFeeds.length > 0 && (
          <div className="mb-4 flex flex-wrap items-center gap-2 rounded-lg border border-line bg-surface px-3.5 py-2.5">
            <span className="text-[12px] font-semibold text-ink-muted">
              {lang === "en" ? "Quick subscribe:" : "常用直连："}
            </span>
            {quickHumanFeeds.map(({ id, short, item }) => {
              const copied = quickCopiedId === id;
              return (
                <div
                  key={id}
                  className="inline-flex items-center overflow-hidden rounded-md border border-line bg-surface-subtle text-[12px]"
                >
                  <a
                    href={item.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    title={item.url}
                    className="px-2.5 py-1 font-medium text-ink-secondary no-underline hover:text-accent"
                  >
                    {short}
                  </a>
                  <button
                    type="button"
                    onClick={() => handleQuickCopy(id, item.url)}
                    className={`cursor-pointer border-l border-line px-2 py-1 font-medium transition-colors ${
                      copied
                        ? "is-copied"
                        : "text-ink-muted hover:bg-surface-hover hover:text-ink"
                    }`}
                  >
                    {copied ? `✓ ${jm("copiedBtn")}` : s("copy_btn")}
                  </button>
                </div>
              );
            })}
          </div>
        )}

        {/* 3-Dimension Builder Workbench */}
        <div className="rounded-xl border border-line bg-surface p-5 shadow-card md:p-6">
          <div className="flex flex-col gap-5">
            {/* Scope */}
            <div>
              <span className="mb-2 block text-[12px] font-semibold text-ink-muted">
                {s("sub_builder_scope_label")}
              </span>
              <div
                role="group"
                aria-label={s("sub_builder_scope_label")}
                className="flex flex-wrap gap-1.5"
              >
                {(
                  [
                    { id: "all", label: s("sub_builder_scope_all") },
                    { id: "company", label: s("type_company") },
                    { id: "individual", label: s("type_individual") },
                  ] as const
                ).map((item) => {
                  const active = scope === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      data-builder-scope={item.id}
                      aria-pressed={active}
                      onClick={() => setScope(item.id)}
                      className={`cursor-pointer rounded-md border px-2.5 py-1.5 text-[12px] font-medium transition-colors ${
                        active
                          ? "border-transparent bg-active-bg text-active-fg"
                          : "border-line bg-surface-subtle text-ink-secondary hover:border-line-strong hover:text-ink"
                      }`}
                    >
                      {item.label}
                    </button>
                  );
                })}
                {domains.map((domain) => {
                  const active = scope === domain.id;
                  return (
                    <button
                      key={domain.id}
                      type="button"
                      data-builder-scope={domain.id}
                      aria-pressed={active}
                      onClick={() => setScope(domain.id)}
                      className={`inline-flex cursor-pointer items-center gap-1.5 rounded-md border px-2.5 py-1.5 text-[12px] font-medium transition-colors ${
                        active
                          ? "border-accent/45 bg-accent-soft text-accent"
                          : "border-line bg-surface text-ink-secondary hover:border-line-strong hover:text-ink"
                      }`}
                    >
                      <span
                        className="domain-dot"
                        style={{ backgroundColor: domainColor(domain.id) }}
                        aria-hidden="true"
                      />
                      <span>
                        {lang === "en" ? domain.short_en : domain.short_zh}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Format + Language */}
            <div className="flex flex-col gap-4 md:flex-row md:flex-wrap md:items-start md:gap-6">
              <div>
                <span className="mb-2 block text-[12px] font-semibold text-ink-muted">
                  {s("sub_builder_format_label")}
                </span>
                <div
                  role="group"
                  aria-label={s("sub_builder_format_label")}
                  className="inline-flex flex-wrap gap-0.5 rounded-lg bg-surface-subtle p-1"
                >
                  {FORMAT_SPECS.map((spec) => {
                    const active = format === spec.id;
                    const supported = formatSupportedForScope(scope, spec.id);
                    return (
                      <button
                        key={spec.id}
                        type="button"
                        data-builder-format={spec.id}
                        aria-pressed={active}
                        onClick={() => setFormat(spec.id)}
                        className={`cursor-pointer rounded-sm px-2.5 py-1.5 text-[12px] font-medium transition-colors ${
                          active
                            ? "bg-surface text-ink shadow-card"
                            : "text-ink-muted hover:text-ink"
                        } ${!supported ? "opacity-55" : ""}`}
                      >
                        {s(spec.key)}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div>
                <span className="mb-2 block text-[12px] font-semibold text-ink-muted">
                  {s("sub_builder_lang_label")}
                </span>
                <div className="flex flex-wrap items-center gap-3">
                  <div
                    role="group"
                    aria-label={s("sub_builder_lang_label")}
                    className={`inline-flex rounded-lg bg-surface-subtle p-1 transition-opacity ${
                      resolution.usesLang ? "" : "opacity-50"
                    }`}
                  >
                    {(
                      [
                        { id: "zh", label: s("sub_builder_lang_zh") },
                        { id: "en", label: s("sub_builder_lang_en") },
                      ] as const
                    ).map((opt) => {
                      const active = feedLang === opt.id;
                      return (
                        <button
                          key={opt.id}
                          type="button"
                          data-builder-lang={opt.id}
                          aria-pressed={active}
                          onClick={() => setFeedLang(opt.id)}
                          className={`cursor-pointer rounded-sm px-3 py-1.5 text-[12px] font-medium transition-colors ${
                            active
                              ? "bg-surface text-ink shadow-card"
                              : "text-ink-muted hover:text-ink"
                          }`}
                        >
                          {opt.label}
                        </button>
                      );
                    })}
                  </div>
                  {!resolution.usesLang && (
                    <span
                      id="builder-lang-note"
                      className="text-[12px] text-ink-muted"
                    >
                      {s("sub_builder_lang_note_digest")}
                    </span>
                  )}
                </div>
              </div>
            </div>
          </div>

          {/* Assembled Output Box */}
          <div className="mt-5 rounded-lg border border-line-strong bg-surface-subtle p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <strong id="builder-label" className="text-[14px] font-semibold text-ink">
                {resolvedTitle}
              </strong>
              <span
                id="builder-mime"
                className="rounded-xs border border-line bg-surface px-2 py-0.5 font-mono text-[11px] text-ink-muted"
              >
                {resolvedMime}
              </span>
            </div>

            <div className="mt-3 flex flex-col gap-2.5 sm:flex-row sm:items-center">
              <code
                id="builder-url"
                aria-label={s("sub_builder_result_aria")}
                className="flex-1 overflow-x-auto rounded-md border border-line bg-surface px-3 py-2 font-mono text-[12.5px] text-ink select-all whitespace-nowrap"
              >
                {resolvedUrl}
              </code>
              <div className="flex shrink-0 items-center gap-2">
                <button
                  type="button"
                  id="builder-copy-btn"
                  onClick={handleCopyBuilder}
                  className={`inline-flex h-9 cursor-pointer items-center justify-center rounded-md border px-3.5 text-[12.5px] font-medium transition-colors ${
                    builderCopied === "ok"
                      ? "is-copied border-status-ok/35"
                      : "border-transparent bg-active-bg text-active-fg hover:opacity-90"
                  }`}
                >
                  {builderCopied === "ok"
                    ? `✓ ${jm("copiedBtn")}`
                    : builderCopied === "fail"
                      ? jm("copyFailed")
                      : s("copy_url_btn")}
                </button>
                {isSafeHttpUrl(resolvedUrl) && (
                  <a
                    id="builder-open-link"
                    href={resolvedUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex h-9 items-center justify-center rounded-md border border-line-strong bg-surface px-3 text-[12.5px] font-medium text-ink-secondary no-underline transition-colors hover:bg-surface-hover hover:text-ink"
                  >
                    {s("open_btn")} ↗
                  </a>
                )}
              </div>
            </div>

            {builderFallback && (
              <p
                id="builder-note"
                className="mt-2.5 rounded-md bg-status-stale-soft px-3 py-1.5 text-[12.5px] text-status-stale"
              >
                {builderFallback}
              </p>
            )}
            <p id="builder-hint" className="mt-2.5 text-[12.5px] text-ink-muted">
              {builderHint}
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
