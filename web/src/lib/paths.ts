export type Lang = "zh" | "en";
export type Scope = "root" | "sources" | "subscribe";

export function prefixFor(depth: number): string {
  if (!Number.isInteger(depth) || depth < 0) {
    throw new Error(`invalid depth: ${depth}`);
  }
  return depth === 0 ? "./" : "../".repeat(depth);
}

export function depthFor(lang: Lang, scope: Scope): number {
  return (lang === "en" ? 1 : 0) + (scope === "root" ? 0 : 1);
}

export function depthFromHtmlPath(relativePosix: string): number {
  const parts = relativePosix.split("/").filter(Boolean);
  return Math.max(0, parts.length - 1);
}

/** 把 Vite 写出的根路径 `/_astro/` 改成当前页面能用的相对前缀。 */
export function relativizeHtml(html: string, depth: number): string {
  const prefix = prefixFor(depth);
  return html.replace(/(["'])\/_astro\//g, `$1${prefix}_astro/`);
}

export function languageSwitch(
  lang: Lang,
  page: string,
): { href: string; label: string; hreflang: string } {
  const nested = page.includes("/");
  if (lang === "zh") {
    return {
      href: nested ? `../en/${page}` : `./en/${page}`,
      label: "EN",
      hreflang: "en",
    };
  }
  return {
    href: nested ? `../../${page}` : `../${page}`,
    label: "中文",
    hreflang: "zh-CN",
  };
}

export interface SiteLinks {
  depth: number;
  prefix: string;
  entriesJson: string;
  icons: string;
  home: string;
  sources: string;
  subscribe: string;
  feedQuery: string;
  feedRss: string;
  feedAtom: string;
  feedJson: string;
  langSwitchHref: string;
  langSwitchLabel: string;
  langSwitchHreflang: string;
}

export function linksFor(lang: Lang, scope: Scope, page: string): SiteLinks {
  const depth = depthFor(lang, scope);
  const prefix = prefixFor(depth);
  const feedPrefix =
    scope === "root"
      ? lang === "zh"
        ? "./"
        : "../"
      : lang === "zh"
        ? "../"
        : "../../";
  const langSwitch = languageSwitch(lang, page);
  const shared = {
    depth,
    prefix,
    entriesJson: `${prefix}data/entries.json`,
    icons: `${prefix}icons/`,
    feedRss: `${feedPrefix}feed/rss/${lang}.xml`,
    feedAtom: `${feedPrefix}feed/atom/${lang}.xml`,
    feedJson: `${feedPrefix}feed/json/${lang}.json`,
    langSwitchHref: langSwitch.href,
    langSwitchLabel: langSwitch.label,
    langSwitchHreflang: langSwitch.hreflang,
  };
  if (scope === "root") {
    return {
      ...shared,
      home: "./index.html",
      sources: "./sources/index.html",
      subscribe: "./subscribe/index.html",
      feedQuery: "./index.html?",
    };
  }
  if (scope === "subscribe") {
    return {
      ...shared,
      home: "../index.html",
      sources: "../sources/index.html",
      subscribe: "./index.html",
      feedQuery: "../index.html?",
    };
  }
  return {
    ...shared,
    home: "../index.html",
    sources: "./index.html",
    subscribe: "../subscribe/index.html",
    feedQuery: "../index.html?",
  };
}
