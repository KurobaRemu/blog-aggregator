import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join, resolve } from "node:path";

export type Lang = "zh" | "en";

export interface TitlePair {
  primary: string;
  subtitle: string;
}

export interface DomainInfo {
  id: string;
  zh: string;
  en: string;
  short_zh: string;
  short_en: string;
}

export interface TaxonomyTag {
  zh: string;
  en: string;
  slug?: string;
  count: number;
}

export interface TaxonomyGroup extends DomainInfo {
  tags: TaxonomyTag[];
}

export interface TaxonomyFile {
  groups: TaxonomyGroup[];
}

export interface HomeEntry {
  url: string;
  published_day: string;
  source_id: string;
  source_name: string;
  page_name: string;
  page_stem: string;
  source_type: string;
  has_icon: boolean;
  tags: string[];
  reason: string | null;
  title: Record<Lang, TitlePair>;
}

export interface HomeInitial {
  limit: number;
  visible_count: number;
  type_counts: Record<string, number>;
  tag_counts: Record<string, number>;
  domain_counts: Record<string, number>;
  entries: HomeEntry[];
}

export interface SourceEntry {
  url: string;
  published_day: string;
  tags: string[];
  reason: string | null;
  title: Record<Lang, TitlePair>;
}

export interface FilteredEntry extends SourceEntry {
  filter_reason: string | null;
  drop: {
    reason: string;
    model: string | null;
    prompt_version: string | null;
    input_source: string | null;
  } | null;
}

export interface Freshness {
  status: string;
  latest_age_days: number | null;
  entries_90d: number;
  average_interval_days: number | null;
  detail: Record<Lang, string>;
}

export interface SourceRow {
  id: string;
  name: string;
  source_type: string;
  page_name: string;
  page_stem: string;
  host: string;
  kind?: string;
  has_upstream_feed?: boolean;
  homepage_url: string | null;
  feed_url: string | null;
  has_icon: boolean;
  visible_count: number;
  total_count: number;
  latest_day: string;
  latest_title: Record<Lang, string>;
  top_tags: string[];
  freshness: Freshness | null;
  last_ok_at: string | null;
  last_error: string | null;
  last_error_at: string | null;
  search: {
    directory: Record<Lang, string>;
    health: Record<Lang, string>;
  };
  catalog_index: number;
  directory_rank: number;
  has_visible: boolean;
}

export interface SourcesFile {
  generated_at: string;
  active_count: number;
  sources: SourceRow[];
}

export interface SourcePage {
  id: string;
  name: string;
  source_type: string;
  page_name: string;
  page_stem: string;
  host: string;
  kind?: string;
  has_upstream_feed?: boolean;
  homepage_url: string | null;
  feed_url: string | null;
  has_icon: boolean;
  visible_count: number;
  total_count: number;
  visible_shown?: number;
  filtered_count?: number;
  filtered_shown?: number;
  freshness: Freshness | null;
  last_ok_at: string | null;
  last_error: string | null;
  last_error_at: string | null;
  visible: SourceEntry[];
  filtered: FilteredEntry[];
}

export interface Manifest {
  contract: number;
  generated_at: string;
  updated_label: string;
  origin: string;
  visible_count: number;
  source_count: number;
  active_tag_count: number;
  initial_feed_limit: number;
  feed_batch_size: number;
}

export interface SubscribeLink {
  id: string;
  group: string;
  lang: string | null;
  domain: string | null;
  source_type: string | null;
  tag?: string | null;
  window: string | null;
  label_zh: string;
  label_en: string;
  path: string;
  url: string;
  media_type: string;
}

export interface SubscribeArchiveSpec {
  id: string;
  path_json: string;
  path_md: string;
  path_md_en?: string;
  retain: number;
  label_zh: string;
  label_en: string;
}

export interface SubscribeMetrics {
  source_count: number;
  upstream_feed_count: number;
  link_count: number;
  domain_count: number;
  tag_count: number;
  entries_count: number;
  entries_size: string;
  entries_tokens_zh: string;
  entries_tokens_en: string;
  window_48h_count: number;
  window_48h_md_size: string;
  window_48h_md_tokens_zh: string;
  window_48h_md_tokens_en: string;
  window_48h_json_size: string;
  window_48h_json_tokens_zh: string;
  window_48h_json_tokens_en: string;
  fresh_size: string;
}

export interface SubscribeManifest {
  version: number;
  origin: string;
  archives: SubscribeArchiveSpec[];
  links: SubscribeLink[];
  metrics?: SubscribeMetrics;
}

export interface I18nFile {
  strings: Record<Lang, Record<string, string>>;
  domains: DomainInfo[];
  js_messages: Record<Lang, Record<string, string>>;
  freshness_status_keys: Record<string, string>;
  html_lang: Record<Lang, string>;
}

let cachedRoot: string | null = null;
let cachedManifest: Manifest | null = null;
let cachedI18n: I18nFile | null = null;
let cachedTaxonomy: TaxonomyFile | null = null;

function projectRoots(): string[] {
  const cwd = process.cwd();
  return [cwd, join(cwd, "web")];
}

export function contractRoot(): string {
  const override = process.env.SITE_DATA_DIR;
  if (override) return resolve(override);
  for (const root of projectRoots()) {
    const generated = join(root, ".generated");
    if (existsSync(join(generated, "manifest.json"))) return generated;
  }
  for (const root of projectRoots()) {
    const sample = join(root, "fixtures", "sample");
    if (existsSync(join(sample, "manifest.json"))) return sample;
  }
  throw new Error(
    "找不到站点契约。先运行 scripts/export-preview.sh，或设置 SITE_DATA_DIR。",
  );
}

function readJson<T>(name: string): T {
  const path = join(contractRoot(), name);
  return JSON.parse(readFileSync(path, "utf8")) as T;
}

function invalidateCacheIfRootChanged(root: string): void {
  if (cachedRoot !== root) {
    cachedRoot = root;
    cachedManifest = null;
    cachedI18n = null;
    cachedTaxonomy = null;
  }
}

export function loadManifest(): Manifest {
  const root = contractRoot();
  invalidateCacheIfRootChanged(root);
  if (cachedManifest) return cachedManifest;
  const manifest = readJson<Manifest>("manifest.json");
  if (manifest.contract !== 1) {
    throw new Error(`unsupported site contract ${manifest.contract}`);
  }
  cachedManifest = manifest;
  return manifest;
}

export function loadI18n(): I18nFile {
  const root = contractRoot();
  invalidateCacheIfRootChanged(root);
  if (cachedI18n) return cachedI18n;
  cachedI18n = readJson<I18nFile>("i18n.json");
  return cachedI18n;
}

export function loadTaxonomy(): TaxonomyFile {
  const root = contractRoot();
  invalidateCacheIfRootChanged(root);
  if (cachedTaxonomy) return cachedTaxonomy;
  cachedTaxonomy = readJson<TaxonomyFile>("taxonomy.json");
  return cachedTaxonomy;
}

export function t(lang: Lang, key: string): string {
  const strings = loadI18n().strings;
  return strings[lang]?.[key] ?? strings.zh[key] ?? key;
}

/** 格式化带 `{key}` 与 `{key:,}` 占位符的 i18n 文案。 */
export function tf(
  lang: Lang,
  key: string,
  vars: Record<string, string | number>,
): string {
  const tpl = t(lang, key);
  return tpl.replace(/\{(\w+)(:,)?\}/g, (_match, name: string, comma?: string) => {
    const val = vars[name];
    if (val === undefined || val === null) return "";
    if (comma && typeof val === "number") {
      return val.toLocaleString("en-US");
    }
    return String(val);
  });
}

export function loadHomeInitial(): HomeInitial {
  loadManifest();
  return readJson<HomeInitial>("home-initial.json");
}

export function loadSourcesFile(): SourcesFile {
  loadManifest();
  return readJson<SourcesFile>("sources.json");
}

export function loadSources(): SourceRow[] {
  return loadSourcesFile().sources;
}

export function loadSubscribe(): SubscribeManifest {
  loadManifest();
  return readJson<SubscribeManifest>("subscribe.json");
}

export function loadSourceStems(): string[] {
  loadManifest();
  const dir = join(contractRoot(), "source-pages");
  return readdirSync(dir)
    .filter((name) => name.endsWith(".json"))
    .map((name) => name.slice(0, -".json".length))
    .sort();
}

export function loadSourcePage(stem: string): SourcePage {
  loadManifest();
  if (!/^[A-Za-z0-9._-]+$/.test(stem)) {
    throw new Error(`invalid source stem: ${stem}`);
  }
  return readJson<SourcePage>(`source-pages/${stem}.json`);
}

export function buildTagMaps(taxonomy: TaxonomyFile): {
  tagToDomain: Record<string, string>;
  tagLabelEn: Record<string, string>;
} {
  const tagToDomain: Record<string, string> = {};
  const tagLabelEn: Record<string, string> = {};
  for (const group of taxonomy.groups) {
    for (const tag of group.tags) {
      tagToDomain[tag.zh] = group.id;
      tagLabelEn[tag.zh] = tag.en;
    }
  }
  return { tagToDomain, tagLabelEn };
}
