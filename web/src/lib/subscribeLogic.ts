import type { DomainInfo, Lang } from "./contract";

export interface TagRef {
  slug: string;
  zh: string;
  en: string;
}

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

export function subscribePath(id: string): string | null {
  const exact: Record<string, string> = {
    "meta-llms": "/llms.txt",
    "digest-fresh": "/digest/fresh.json",
    "feed-xml": "/feed.xml",
    "digest-window-24h-json": "/digest/window/24h.json",
    "digest-window-24h-md": "/digest/window/24h.md",
    "digest-window-24h-en-md": "/digest/window/24h.en.md",
    "digest-window-48h-json": "/digest/window/48h.json",
    "digest-window-48h-md": "/digest/window/48h.md",
    "digest-window-48h-en-md": "/digest/window/48h.en.md",
    "digest-window-7d-json": "/digest/window/7d.json",
    "digest-window-7d-md": "/digest/window/7d.md",
    "digest-window-7d-en-md": "/digest/window/7d.en.md",
    "daily-latest-json": "/daily/latest.json",
    "daily-latest-md": "/daily/latest.md",
    "daily-latest-en-md": "/daily/latest.en.md",
    "weekly-latest-json": "/weekly/latest.json",
    "weekly-latest-md": "/weekly/latest.md",
    "weekly-latest-en-md": "/weekly/latest.en.md",
  };
  if (exact[id]) return exact[id];
  const globalFeed = /^feed-(rss|atom|json)-(zh|en)$/.exec(id);
  if (globalFeed) {
    const kind = globalFeed[1] === "json" ? "json" : globalFeed[1];
    const ext = globalFeed[1] === "json" ? "json" : "xml";
    return `/feed/${kind}/${globalFeed[2]}.${ext}`;
  }
  const sliced = /^feed-(rss|json)-(zh|en)-(domain|type|tag)-(.+)$/.exec(id);
  if (sliced) {
    const ext = sliced[1] === "json" ? "json" : "xml";
    const folder = sliced[1] === "json" ? "json" : "rss";
    return `/feed/${folder}/${sliced[2]}/${sliced[3]}/${sliced[4]}.${ext}`;
  }
  const domainDigest = /^digest-domain-([a-z0-9]+)-7d-(en-md|md|json)$/.exec(id);
  if (domainDigest) {
    const file =
      domainDigest[2] === "json"
        ? "7d.json"
        : domainDigest[2] === "en-md"
          ? "7d.en.md"
          : "7d.md";
    return `/digest/domain/${domainDigest[1]}/${file}`;
  }
  const tagDigest = /^digest-tag-(.+)-7d-(en-md|md|json)$/.exec(id);
  if (tagDigest) {
    const file =
      tagDigest[2] === "json"
        ? "7d.json"
        : tagDigest[2] === "en-md"
          ? "7d.en.md"
          : "7d.md";
    return `/digest/tag/${tagDigest[1]}/${file}`;
  }
  return null;
}

function digestMdId(kind: "window" | "domain" | "tag", scope: string, lang: Lang): string {
  const suffix = lang === "en" ? "en-md" : "md";
  if (kind === "window") return `digest-window-${scope}-${suffix}`;
  if (kind === "domain") return `digest-domain-${scope}-7d-${suffix}`;
  return `digest-tag-${scope}-7d-${suffix}`;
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
        id: digestMdId("window", "48h", lang),
        eff: "digest_md",
        usesLang: true,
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
    if (fmt === "digest_md") {
      return {
        id: digestMdId("window", "48h", lang),
        eff: "digest_md",
        usesLang: true,
        fallbackKey: "builderFallbackTypeDigest",
      };
    }
    return {
      id: "digest-window-48h-json",
      eff: "digest_json",
      usesLang: false,
      fallbackKey: "builderFallbackTypeDigest",
    };
  }

  if (scope.startsWith("tag:")) {
    const slug = scope.slice(4);
    if (fmt === "rss") {
      return {
        id: `feed-rss-${lang}-tag-${slug}`,
        eff: "rss",
        usesLang: true,
        fallbackKey: "",
      };
    }
    if (fmt === "json_feed") {
      return {
        id: `feed-json-${lang}-tag-${slug}`,
        eff: "json_feed",
        usesLang: true,
        fallbackKey: "",
      };
    }
    if (fmt === "digest_md") {
      return {
        id: digestMdId("tag", slug, lang),
        eff: "digest_md",
        usesLang: true,
        fallbackKey: "",
      };
    }
    if (fmt === "digest_json") {
      return {
        id: `digest-tag-${slug}-7d-json`,
        eff: "digest_json",
        usesLang: false,
        fallbackKey: "",
      };
    }
    return {
      id: `feed-rss-${lang}-tag-${slug}`,
      eff: "rss",
      usesLang: true,
      fallbackKey: "builderFallbackAtom",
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
      id: digestMdId("domain", scope, lang),
      eff: "digest_md",
      usesLang: true,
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
  origin: string,
  entriesNote?: string,
  pickedTags: readonly TagRef[] = [],
): string {
  const root = origin.replace(/\/$/, "");
  const abs = (id: string) => {
    const path = subscribePath(id);
    return path ? root + path : "";
  };
  const llms = abs("meta-llms");
  const fresh = abs("digest-fresh");
  const fmtName = fmt === "json" ? "JSON" : "Markdown";
  const chosen = domains.filter((d) => pickedDomainIds.includes(d.id));
  const tags = pickedTags.filter((tag) => tag.slug);
  const bulk =
    entriesNote && entriesNote.trim()
      ? entriesNote.trim()
      : lang === "en"
        ? "size is listed in llms.txt"
        : "体积见 llms.txt";
  const windowId =
    fmt === "json" ? "digest-window-48h-json" : digestMdId("window", "48h", lang);

  if (chosen.length === 0 && tags.length === 0) {
    const winUrl = abs(windowId);
    if (lang === "en") {
      return [
        "Generate a daily Engineering Blogs briefing at 10:30 Asia/Shanghai:",
        `1. Read the agent index first: ${llms}`,
        `2. Check freshness at ${fresh} — if snapshot_id (same as snapshots.48h) matches your last run, reply "No new posts" and stop.`,
        `3. Fetch the last 48 hours digest (${fmtName}): ${winUrl}`,
        "4. Skip any post whose canonical URL (id) you already reported, pick up to 8 high-signal posts, and list: title, source, a short English takeaway, and link.",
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

  const domainNames = chosen.map((d) => (lang === "en" ? d.en : d.zh));
  const tagNames = tags.map((tag) => (lang === "en" ? tag.en : tag.zh));
  const names = [...domainNames, ...tagNames];
  const domainLines = chosen.map((d) => {
    const id =
      fmt === "json"
        ? `digest-domain-${d.id}-7d-json`
        : digestMdId("domain", d.id, lang);
    return `   - ${lang === "en" ? d.en : d.zh}: ${abs(id)}`;
  });
  const tagLines = tags.map((tag) => {
    const id =
      fmt === "json"
        ? `digest-tag-${tag.slug}-7d-json`
        : digestMdId("tag", tag.slug, lang);
    return `   - ${lang === "en" ? tag.en : tag.zh}: ${abs(id)}`;
  });
  const lines = [...domainLines, ...tagLines].join("\n");
  const gates = chosen
    .map((d) => `snapshots.domains.${d.id}`)
    .join(lang === "en" ? ", " : "、");
  const tagGate =
    tags.length === 0
      ? ""
      : lang === "en"
        ? " Tag digests are not in fresh.json; compare each file's own snapshot_id."
        : "标签摘要不在 fresh.json 里，对照每份文件自己的 snapshot_id。";

  if (lang === "en") {
    const freshness =
      chosen.length > 0
        ? `Compare ${gates} with your last run for these topics. Do not stop just because the global snapshot_id is unchanged. If every selected domain cursor matches${tags.length ? " and every selected tag snapshot_id matches" : ""}, reply "No new posts" and stop.${tagGate}`
        : `Tag digests are not listed in fresh.json. Compare each tag file's snapshot_id with your last run. If every selected tag matches, reply "No new posts" and stop.`;
    return [
      `Generate a daily Engineering Blogs briefing at 10:30 Asia/Shanghai (Topics: ${names.join(", ")}):`,
      `1. Read the agent index first: ${llms}`,
      `2. Check freshness at ${fresh}. ${freshness}`,
      `3. Fetch these 7-day digests (${fmtName}):`,
      lines,
      "4. Merge and deduplicate by canonical article URL (id), skip previously reported items, pick up to 8 high-signal posts, and list: title, source, a short English takeaway, and link.",
      `5. Never fetch /data/entries.json (${bulk}).`,
    ].join("\n");
  }

  const freshness =
    chosen.length > 0
      ? `对照 ${gates} 与上次记录。不要因为全局 snapshot_id 没变就停止。所选领域游标${tags.length ? "和所选标签 snapshot_id " : ""}都相同才回复「今日无新文章」并结束。${tagGate}`
      : "标签摘要不在 fresh.json 里。对照每份标签文件自己的 snapshot_id，都相同才回复「今日无新文章」并结束。";
  return [
    `请每天北京时间 10:30 为我生成「工程博客聚合」定向技术简报（关注：${names.join("、")}）：`,
    `1. 先打开说明文件：${llms}`,
    `2. 检查新鲜度：${fresh} 。${freshness}`,
    `3. 分别读取以下 7 天摘要（${fmtName}）：`,
    lines,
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
