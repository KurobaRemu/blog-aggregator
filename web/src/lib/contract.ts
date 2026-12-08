import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join, resolve } from "node:path";

export type Lang = "zh" | "en";

export interface TitlePair {
  primary: string;
  subtitle: string;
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
    model: string;
    prompt_version: string;
    input_source: string;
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
  homepage_url: string;
  feed_url: string;
  has_icon: boolean;
  visible_count: number;
  total_count: number;
  latest_day: string;
  latest_title: Record<Lang, string>;
  top_tags: string[];
  freshness: Freshness;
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

export interface SourcePage {
  id: string;
  name: string;
  source_type: string;
  page_name: string;
  page_stem: string;
  host: string;
  homepage_url: string;
  feed_url: string;
  has_icon: boolean;
  visible_count: number;
  total_count: number;
  freshness: Freshness;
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
  window: string | null;
  label_zh: string;
  label_en: string;
  path: string;
  url: string;
  media_type: string;
}

export interface SubscribeManifest {
  version: number;
  origin: string;
  archives: Array<{
    id: string;
    path_json: string;
    path_md: string;
    retain: number;
    label_zh: string;
    label_en: string;
  }>;
  links: SubscribeLink[];
}

interface I18nFile {
  strings: Record<Lang, Record<string, string>>;
}

let cachedRoot: string | null = null;
let cachedManifest: Manifest | null = null;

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

export function loadManifest(): Manifest {
  const root = contractRoot();
  if (cachedManifest && cachedRoot === root) return cachedManifest;
  const manifest = readJson<Manifest>("manifest.json");
  if (manifest.contract !== 1) {
    throw new Error(`unsupported site contract ${manifest.contract}`);
  }
  cachedRoot = root;
  cachedManifest = manifest;
  return manifest;
}

export function loadI18n(): I18nFile {
  return readJson<I18nFile>("i18n.json");
}

export function t(lang: Lang, key: string): string {
  const strings = loadI18n().strings;
  return strings[lang]?.[key] ?? strings.zh[key] ?? key;
}

export function loadHomeInitial(): HomeInitial {
  loadManifest();
  return readJson<HomeInitial>("home-initial.json");
}

export function loadSources(): SourceRow[] {
  loadManifest();
  return readJson<{ sources: SourceRow[] }>("sources.json").sources;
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
