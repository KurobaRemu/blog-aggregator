export type Lang = "zh" | "en";
export type SourceTypeFilter = "" | "company" | "individual";

/** `/data/entries.json` version 3 紧凑位置数组结构 */
export type EntriesV3Source = [
  id: string,
  name: string,
  pageName: string,
  sourceType: string,
  hasIcon: 0 | 1,
];

export type EntriesV3Tag = [
  canon: string,
  enLabel: string,
  count: number,
  slug?: string,
];

export interface EntriesV3Domain {
  id: string;
  zh: string;
  en: string;
  short_zh: string;
  short_en: string;
  tags: number[];
}

export type EntriesV3Record = [
  orig: string,
  zh: string,
  en: string,
  safeUrl: string,
  day: string,
  sourceIdx: number,
  tagIdxs: number[],
  flags: number,
];

export interface EntriesV3Payload {
  version: number;
  generated_at: string;
  sources: EntriesV3Source[];
  domains: EntriesV3Domain[];
  tags: EntriesV3Tag[];
  entries: EntriesV3Record[];
}

export interface FeedFilterState {
  q: string;
  type: SourceTypeFilter;
  domain: string;
  tags: number[];
  source: string;
}

export const EMPTY_FEED_STATE: FeedFilterState = {
  q: "",
  type: "",
  domain: "",
  tags: [],
  source: "",
};

const SAFE_HTTP_RE = /^https?:\/\//i;
const MONOGRAM_STRIP_RE = /^[^0-9A-Za-z\u3400-\u9FFF]+/;

export function isSafeHttpUrl(url: string | null | undefined): boolean {
  if (!url) return false;
  const trimmed = url.trim();
  if (!SAFE_HTTP_RE.test(trimmed)) return false;
  try {
    const parsed = new URL(trimmed);
    return (
      (parsed.protocol === "http:" || parsed.protocol === "https:") &&
      Boolean(parsed.hostname)
    );
  } catch {
    return false;
  }
}

const HREF_ENCODE: Record<string, string> = {
  "<": "%3C",
  ">": "%3E",
  '"': "%22",
  "'": "%27",
};

/** http(s) 链接，并把会打断 HTML 属性的字符改成百分号编码。 */
export function safeHttpHref(url: string | null | undefined): string | null {
  if (!isSafeHttpUrl(url)) return null;
  return url!.trim().replace(/[<>"']/g, (ch) => HREF_ENCODE[ch]);
}

export function norm(value: string | null | undefined): string {
  return String(value ?? "")
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .join(" ")
    .toLowerCase();
}

export function monogramInitial(name: string | null | undefined): string {
  const cleaned = String(name ?? "").replace(MONOGRAM_STRIP_RE, "").trim();
  return cleaned ? cleaned.charAt(0).toUpperCase() : "?";
}

export function formatShortDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  return iso.length >= 10 ? iso.slice(5, 10) : iso;
}

export function formatUtcTimestamp(iso: string | null | undefined): string {
  if (!iso) return "—";
  if (iso.length >= 16 && iso[10] === "T") {
    return `${iso.slice(0, 10)} ${iso.slice(11, 16)} UTC`;
  }
  return iso.slice(0, 10);
}

export function resolveSourceType(
  raw: string | null | undefined,
): SourceTypeFilter {
  const key = norm(raw);
  if (key === "company" || key === "team" || key === "teams") {
    return "company";
  }
  if (key === "individual" || key === "indie" || key === "personal") {
    return "individual";
  }
  return "";
}

export function resolveDomainId(
  raw: string | null | undefined,
  domains: readonly EntriesV3Domain[],
): string {
  const key = norm(raw);
  if (!key) return "";
  for (const domain of domains) {
    if (
      norm(domain.id) === key ||
      norm(domain.zh) === key ||
      norm(domain.en) === key ||
      norm(domain.short_zh) === key ||
      norm(domain.short_en) === key
    ) {
      return domain.id;
    }
  }
  return "";
}

export interface FeedIndexMaps {
  sourceById: Record<string, EntriesV3Source>;
  domainById: Record<string, EntriesV3Domain>;
  domainTagSets: Record<string, Record<number, true>>;
  tagDomainId: Record<number, string>;
  tagIndexByCanon: Record<string, number>;
  tagIndexByFold: Record<string, number>;
  searchTexts: string[];
}

export function buildFeedIndexMaps(payload: EntriesV3Payload): FeedIndexMaps {
  const sourceById: Record<string, EntriesV3Source> = {};
  for (const src of payload.sources) {
    sourceById[src[0]] = src;
  }

  const tagIndexByCanon: Record<string, number> = {};
  const tagIndexByFold: Record<string, number> = {};
  payload.tags.forEach((row, idx) => {
    tagIndexByCanon[row[0]] = idx;
    tagIndexByFold[norm(row[0])] = idx;
    if (row[1]) {
      tagIndexByFold[norm(row[1])] = idx;
    }
  });

  const domainById: Record<string, EntriesV3Domain> = {};
  const domainTagSets: Record<string, Record<number, true>> = {};
  const tagDomainId: Record<number, string> = {};
  const tagDomainText: Record<number, string> = {};

  for (const domain of payload.domains) {
    domainById[domain.id] = domain;
    const set: Record<number, true> = {};
    for (const tagIdx of domain.tags ?? []) {
      set[tagIdx] = true;
      tagDomainId[tagIdx] = domain.id;
      tagDomainText[tagIdx] = `${tagDomainText[tagIdx] ?? ""} ${domain.zh} ${domain.en}`;
    }
    domainTagSets[domain.id] = set;
  }

  const searchTexts = payload.entries.map((entry) => {
    const tagStr = entry[6]
      .map((i) => {
        const tagRow = payload.tags[i];
        if (!tagRow) return "";
        return `${tagRow[0]} ${tagRow[1]} ${tagDomainText[i] ?? ""}`;
      })
      .join(" ");
    const srcName = payload.sources[entry[5]]?.[1] ?? "";
    return norm([entry[0], entry[1], entry[2], srcName, tagStr].join(" "));
  });

  return {
    sourceById,
    domainById,
    domainTagSets,
    tagDomainId,
    tagIndexByCanon,
    tagIndexByFold,
    searchTexts,
  };
}

export function resolveTagIndex(
  raw: string | null | undefined,
  tagIndexByFold: Record<string, number>,
): number {
  const key = norm(raw);
  if (!key) return -1;
  return tagIndexByFold[key] === undefined ? -1 : tagIndexByFold[key];
}

export function hasActiveFilters(state: FeedFilterState): boolean {
  return Boolean(
    state.q.trim() ||
      state.type ||
      state.domain ||
      state.tags.length > 0 ||
      state.source,
  );
}

export function parseFeedQuery(
  search: string,
  payload: Pick<EntriesV3Payload, "domains">,
  maps: Pick<FeedIndexMaps, "sourceById" | "tagIndexByFold">,
): FeedFilterState {
  const params = new URLSearchParams(search);
  const q = params.get("q") ?? "";
  const type = resolveSourceType(params.get("type"));
  const domain = resolveDomainId(params.get("domain"), payload.domains);
  const rawSource = params.get("source") ?? "";
  const source = rawSource && maps.sourceById[rawSource] ? rawSource : "";

  const picked: number[] = [];
  for (const chunk of params.getAll("tag")) {
    for (const part of String(chunk ?? "").split(/[;,]/)) {
      const idx = resolveTagIndex(part, maps.tagIndexByFold);
      if (idx >= 0 && !picked.includes(idx)) {
        picked.push(idx);
      }
    }
  }

  return { q, type, domain, tags: picked, source };
}

export function serializeFeedQuery(
  state: FeedFilterState,
  tags: readonly EntriesV3Tag[],
): string {
  const params = new URLSearchParams();
  if (state.q) params.set("q", state.q);
  if (state.type) params.set("type", state.type);
  if (state.domain) params.set("domain", state.domain);
  if (state.tags.length > 0) {
    const names = state.tags
      .map((i) => tags[i]?.[0])
      .filter((v): v is string => Boolean(v));
    if (names.length > 0) {
      params.set("tag", names.join(","));
    }
  }
  if (state.source) params.set("source", state.source);
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

export function filterFeedEntries(
  payload: EntriesV3Payload,
  maps: Pick<FeedIndexMaps, "domainTagSets" | "searchTexts">,
  state: FeedFilterState,
): EntriesV3Record[] {
  const qNorm = norm(state.q);
  const words = qNorm ? qNorm.split(" ") : [];
  const dSet = state.domain ? maps.domainTagSets[state.domain] : null;

  return payload.entries.filter((entry, idx) => {
    const src = payload.sources[entry[5]];
    if (!src) return false;
    if (state.source && src[0] !== state.source) return false;
    if (state.type && (src[3] || "company") !== state.type) return false;

    if (dSet) {
      let hit = false;
      for (const tIdx of entry[6]) {
        if (dSet[tIdx]) {
          hit = true;
          break;
        }
      }
      if (!hit) return false;
    }

    for (const reqTag of state.tags) {
      if (!entry[6].includes(reqTag)) return false;
    }

    if (words.length > 0) {
      const hay = maps.searchTexts[idx] ?? "";
      for (const word of words) {
        if (!hay.includes(word)) return false;
      }
    }

    return true;
  });
}

export function entryDisplay(
  entry: EntriesV3Record,
  lang: Lang,
): { primary: string; subtitle: string } {
  const orig = entry[0] || "";
  const zh = entry[1] || "";
  const en = entry[2] || "";
  if (lang === "en") {
    return { primary: en || orig, subtitle: "" };
  }
  if (zh && zh !== orig) {
    return { primary: zh, subtitle: orig };
  }
  return { primary: orig, subtitle: "" };
}

export function formatTemplate(
  tpl: string,
  vars?: Record<string, string | number>,
): string {
  if (!vars) return tpl;
  return String(tpl).replace(/\{(\w+)\}/g, (_m, k: string) =>
    vars[k] === undefined || vars[k] === null ? "" : String(vars[k]),
  );
}
