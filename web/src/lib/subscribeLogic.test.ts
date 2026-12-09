import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { beforeEach, describe, expect, test } from "vitest";
import { loadI18n, loadSubscribe, type SubscribeLink } from "./contract";
import {
  buildDailyPrompt,
  formatSupportedForScope,
  resolveBuilder,
  shortMime,
} from "./subscribeLogic";

beforeEach(() => {
  process.env.SITE_DATA_DIR = resolve(
    dirname(fileURLToPath(import.meta.url)),
    "../../fixtures/sample",
  );
});

describe("subscribeLogic with sample manifest", () => {
  test("shortMime strips charset parameters", () => {
    expect(shortMime("application/rss+xml; charset=utf-8")).toBe(
      "application/rss+xml",
    );
    expect(shortMime("text/plain")).toBe("text/plain");
  });

  test("resolves all scopes and graceful fallbacks strictly to manifest link ids", () => {
    const manifest = loadSubscribe();
    const byId: Record<string, SubscribeLink> = {};
    for (const item of manifest.links) {
      byId[item.id] = item;
    }

    // Global RSS / Atom / Digest
    expect(resolveBuilder("all", "rss", "zh")).toEqual({
      id: "feed-rss-zh",
      eff: "rss",
      usesLang: true,
      fallbackKey: "",
    });
    expect(resolveBuilder("all", "atom", "en")).toEqual({
      id: "feed-atom-en",
      eff: "atom",
      usesLang: true,
      fallbackKey: "",
    });
    expect(resolveBuilder("all", "digest_md", "en")).toEqual({
      id: "digest-window-48h-en-md",
      eff: "digest_md",
      usesLang: true,
      fallbackKey: "",
    });

    // Source-type fallbacks
    expect(formatSupportedForScope("company", "atom")).toBe(false);
    expect(formatSupportedForScope("company", "digest_md")).toBe(false);
    expect(resolveBuilder("company", "atom", "zh")).toEqual({
      id: "feed-rss-zh-type-company",
      eff: "rss",
      usesLang: true,
      fallbackKey: "builderFallbackAtom",
    });
    expect(resolveBuilder("individual", "digest_json", "en")).toEqual({
      id: "digest-window-48h-json",
      eff: "digest_json",
      usesLang: false,
      fallbackKey: "builderFallbackTypeDigest",
    });

    // Domain slice & Atom fallback
    expect(formatSupportedForScope("ai", "digest_md")).toBe(true);
    expect(formatSupportedForScope("ai", "atom")).toBe(false);
    expect(resolveBuilder("ai", "digest_md", "zh")).toEqual({
      id: "digest-domain-ai-7d-md",
      eff: "digest_md",
      usesLang: true,
      fallbackKey: "",
    });
    expect(resolveBuilder("tag:postgresql", "digest_md", "en")).toEqual({
      id: "digest-tag-postgresql-7d-en-md",
      eff: "digest_md",
      usesLang: true,
      fallbackKey: "",
    });
    const atomDomain = resolveBuilder("ai", "atom", "en");
    expect(atomDomain).toEqual({
      id: "feed-rss-en-domain-ai",
      eff: "rss",
      usesLang: true,
      fallbackKey: "builderFallbackAtom",
    });

    // Every resolved id exists in the single-source manifest
    expect(byId[atomDomain.id]?.url).toContain("/feed/rss/en/domain/ai.xml");
  });

  test("buildDailyPrompt uses manifest URLs for all-domains and multi-domain modes", () => {
    const manifest = loadSubscribe();
    const i18n = loadI18n();
    const byId: Record<string, SubscribeLink> = {};
    for (const item of manifest.links) {
      byId[item.id] = item;
    }

    const origin = manifest.origin;
    const allZh = buildDailyPrompt("zh", [], "md", i18n.domains, origin);
    expect(allZh).toContain(`${origin}/llms.txt`);
    expect(allZh).toContain(`${origin}/digest/fresh.json`);
    expect(allZh).toContain(`${origin}/digest/window/48h.md`);
    expect(allZh).toContain("/data/entries.json");

    const allEn = buildDailyPrompt("en", [], "md", i18n.domains, origin);
    expect(allEn).toContain(`${origin}/digest/window/48h.en.md`);
    expect(allEn).not.toContain(`${origin}/digest/window/48h.md`);

    const multiEn = buildDailyPrompt(
      "en",
      ["ai", "backend"],
      "json",
      i18n.domains,
      origin,
    );
    expect(multiEn).toContain(`${origin}/digest/domain/backend/7d.json`);
    expect(multiEn).toContain(`${origin}/digest/domain/ai/7d.json`);
    expect(multiEn).toContain("snapshots.domains.backend");
    expect(multiEn).toContain("snapshots.domains.ai");
    expect(multiEn).not.toContain("if snapshot_id matches your last run");
    expect(multiEn).toContain("Backend & Architecture, AI & Machine Learning");

    const tagged = buildDailyPrompt("en", [], "md", i18n.domains, origin, undefined, [
      { slug: "postgresql", zh: "PostgreSQL", en: "PostgreSQL" },
    ]);
    expect(tagged).toContain(`${origin}/digest/tag/postgresql/7d.en.md`);
    expect(tagged).not.toContain("editor notes are in Chinese");
  });
});
