import type { DomainInfo, Lang, SubscribeLink } from "./contract";

export type PromptFormat = "md" | "json";
export type BuilderFormat =
  | "rss"
  | "atom"
  | "json_feed"
  | "digest_md"
  | "digest_json";

export interface BuilderResolution {
  id: string;
  eff: BuilderFormat;
  usesLang: boolean;
  fallbackKey: string;
}

export function shortMime(mediaType: string): string {
  return mediaType.split(";", 1)[0]?.trim() ?? mediaType;
}

export function formatSupportedForScope(
  scope: string,
  fmt: BuilderFormat,
): boolean {
  if (scope === "all") return true;
  if (scope === "company" || scope === "individual") {
    return fmt === "rss" || fmt === "json_feed";
  }
  return fmt !== "atom";
}

export function resolveBuilder(
  scope: string,
  fmt: BuilderFormat,
  lang: Lang,
): BuilderResolution {
  if (scope === "all") {
    if (fmt === "rss") {
      return { id: `feed-rss-${lang}`, eff: "rss", usesLang: true, fallbackKey: "" };
    }
    if (fmt === "atom") {
      return { id: `feed-atom-${lang}`, eff: "atom", usesLang: true, fallbackKey: "" };
    }
    if (fmt === "json_feed") {
      return {
        id: `feed-json-${lang}`,
        eff: "json_feed",
        usesLang: true,
        fallbackKey: "",
      };
    }
    if (fmt === "digest_md") {
      return {
        id: "digest-window-48h-md",
        eff: "digest_md",
        usesLang: false,
        fallbackKey: "",
      };
    }
    return {
      id: "digest-window-48h-json",
      eff: "digest_json",
      usesLang: false,
      fallbackKey: "",
    };
  }

  if (scope === "company" || scope === "individual") {
    if (fmt === "rss") {
      return {
        id: `feed-rss-${lang}-type-${scope}`,
        eff: "rss",
        usesLang: true,
        fallbackKey: "",
      };
    }
    if (fmt === "json_feed") {
      return {
        id: `feed-json-${lang}-type-${scope}`,
        eff: "json_feed",
        usesLang: true,
        fallbackKey: "",
      };
    }
    if (fmt === "atom") {
      return {
        id: `feed-rss-${lang}-type-${scope}`,
        eff: "rss",
        usesLang: true,
        fallbackKey: "builderFallbackAtom",
      };
    }
    const digestId =
      fmt === "digest_md" ? "digest-window-48h-md" : "digest-window-48h-json";
    return {
      id: digestId,
      eff: fmt,
      usesLang: false,
      fallbackKey: "builderFallbackTypeDigest",
    };
  }

  if (fmt === "rss") {
    return {
      id: `feed-rss-${lang}-domain-${scope}`,
      eff: "rss",
      usesLang: true,
      fallbackKey: "",
    };
  }
  if (fmt === "json_feed") {
    return {
      id: `feed-json-${lang}-domain-${scope}`,
      eff: "json_feed",
      usesLang: true,
      fallbackKey: "",
    };
  }
  if (fmt === "digest_md") {
    return {
      id: `digest-domain-${scope}-7d-md`,
      eff: "digest_md",
      usesLang: false,
      fallbackKey: "",
    };
  }
  if (fmt === "digest_json") {
    return {
      id: `digest-domain-${scope}-7d-json`,
      eff: "digest_json",
      usesLang: false,
      fallbackKey: "",
    };
  }
  return {
    id: `feed-rss-${lang}-domain-${scope}`,
    eff: "rss",
    usesLang: true,
    fallbackKey: "builderFallbackAtom",
  };
}

export const BUILDER_HINT_KEYS: Record<BuilderFormat, string> = {
  rss: "builderHintRss",
  atom: "builderHintAtom",
  json_feed: "builderHintJsonFeed",
  digest_md: "builderHintDigestMd",
  digest_json: "builderHintDigestJson",
};

export function buildDailyPrompt(
  lang: Lang,
  pickedDomainIds: readonly string[],
  fmt: PromptFormat,
  domains: readonly DomainInfo[],
  linksById: Record<string, Pick<SubscribeLink, "url">>,
  entriesNote?: string,
): string {
  const llms = linksById["meta-llms"]?.url ?? "";
  const fresh = linksById["digest-fresh"]?.url ?? "";
  const fmtName = fmt === "json" ? "JSON" : "Markdown";
  const chosen = domains.filter((d) => pickedDomainIds.includes(d.id));
  const bulk =
    entriesNote && entriesNote.trim()
      ? entriesNote.trim()
      : lang === "en"
        ? "size is listed in llms.txt"
        : "体积见 llms.txt";

  if (chosen.length === 0) {
    const winUrl = linksById[`digest-window-48h-${fmt}`]?.url ?? "";
    if (lang === "en") {
      return [
        "Generate a daily Engineering Blogs briefing at 10:30 Asia/Shanghai:",
        `1. Read the agent index first: ${llms}`,
        `2. Check freshness at ${fresh} — if snapshot_id (same as snapshots.48h) matches your last run, reply "No new posts" and stop.`,
        `3. Fetch the last 48 hours digest (${fmtName}): ${winUrl}`,
        "4. Skip any post whose canonical URL (id) you already reported, pick up to 8 high-signal posts, and list: title, source, a short takeaway (note: editor notes in the feed are in Chinese), and link.",
        `5. Never fetch /data/entries.json (${bulk}).`,
      ].join("\n");
    }
    return [
      "请每天北京时间 10:30 为我生成「工程博客聚合」每日技术简报：",
      `1. 先打开说明文件：${llms}`,
      `2. 检查新鲜度：${fresh} ；若 snapshot_id（等于 snapshots.48h）与上次相同，直接回复「今日无新文章」并结束。`,
      `3. 读取最近 48 小时摘要（${fmtName}）：${winUrl}`,
      "4. 仅挑选文章规范链接（id）不在你已推送记录中的新文章，精选不超过 8 篇，逐条输出：中文标题、来源、一句话编辑理由、原文链接。",
      `5. 不要读取 /data/entries.json（${bulk}）。`,
    ].join("\n");
  }

  const names = chosen.map((d) => (lang === "en" ? d.en : d.zh));
  const lines = chosen.map((d) => {
    const url = linksById[`digest-domain-${d.id}-7d-${fmt}`]?.url ?? "";
    return `   - ${lang === "en" ? d.en : d.zh}: ${url}`;
  });
  const gates = chosen
    .map((d) => `snapshots.domains.${d.id}`)
    .join(lang === "en" ? ", " : "、");

  if (lang === "en") {
    return [
      `Generate a daily Engineering Blogs briefing at 10:30 Asia/Shanghai (Topics: ${names.join(", ")}):`,
      `1. Read the agent index first: ${llms}`,
      `2. Check freshness at ${fresh}. Compare ${gates} with your last run for these topics. Do not stop just because the global snapshot_id is unchanged. If every selected domain cursor matches, reply "No new posts" and stop.`,
      `3. Fetch these 7-day domain digests (${fmtName}):`,
      lines.join("\n"),
      "4. Merge and deduplicate by canonical article URL (id), skip previously reported items, pick up to 8 high-signal posts, and list: title, source, a short takeaway (note: editor notes are in Chinese), and link.",
      `5. Never fetch /data/entries.json (${bulk}).`,
    ].join("\n");
  }

  return [
    `请每天北京时间 10:30 为我生成「工程博客聚合」定向技术简报（关注领域：${names.join("、")}）：`,
    `1. 先打开说明文件：${llms}`,
    `2. 检查新鲜度：${fresh} 。对照 ${gates} 与上次记录。不要因为全局 snapshot_id 没变就停止。所选领域游标都相同才回复「今日无新文章」并结束。`,
    `3. 分别读取以下领域 7 天摘要（${fmtName}）：`,
    lines.join("\n"),
    "4. 合并多份结果并按文章规范链接（id）去重，跳过已推送记录，精选不超过 8 篇，逐条输出：中文标题、来源、一句话编辑理由、原文链接。",
    `5. 不要读取 /data/entries.json（${bulk}）。`,
  ].join("\n");
}

export async function copyToClipboard(text: string): Promise<boolean> {
  if (
    typeof navigator !== "undefined" &&
    navigator.clipboard &&
    typeof navigator.clipboard.writeText === "function"
  ) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      // fall through to legacy selection copy
    }
  }
  if (
    typeof document === "undefined" ||
    !document.body ||
    typeof document.execCommand !== "function"
  ) {
    return false;
  }
  const area = document.createElement("textarea");
  area.value = text;
  area.setAttribute("readonly", "");
  area.style.position = "fixed";
  area.style.opacity = "0";
  area.style.pointerEvents = "none";
  document.body.appendChild(area);
  area.focus();
  area.select();
  let ok = false;
  try {
    ok = Boolean(document.execCommand("copy"));
  } catch {
    ok = false;
  }
  document.body.removeChild(area);
  return ok;
}

export function announcePolite(message: string): void {
  if (typeof document === "undefined") return;
  const region = document.getElementById("a11y-announcer");
  if (!region) return;
  region.textContent = "";
  window.setTimeout(() => {
    region.textContent = message;
  }, 20);
}
