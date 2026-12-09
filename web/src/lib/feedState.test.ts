import { describe, expect, test } from "vitest";
import {
  buildFeedIndexMaps,
  entryDisplay,
  filterFeedEntries,
  formatShortDate,
  formatUtcTimestamp,
  hasActiveFilters,
  isSafeHttpUrl,
  safeHttpHref,
  monogramInitial,
  parseFeedQuery,
  resolveDomainId,
  resolveSourceType,
  serializeFeedQuery,
  type EntriesV3Payload,
} from "./feedState";

const SAMPLE_PAYLOAD: EntriesV3Payload = {
  version: 3,
  generated_at: "2026-12-08T07:21:26Z",
  sources: [
    ["stripe", "Stripe Engineering", "stripe.html", "company", 1],
    ["danluu", "Dan Luu", "danluu.html", "individual", 0],
    ["weird", "@@@中文博客", "weird.html", "individual", 0],
  ],
  domains: [
    {
      id: "backend",
      zh: "后端与架构",
      en: "Backend & Architecture",
      short_zh: "后端架构",
      short_en: "Backend",
      tags: [0, 1],
    },
    {
      id: "data",
      zh: "数据与存储",
      en: "Data & Storage",
      short_zh: "数据存储",
      short_en: "Data",
      tags: [2],
    },
  ],
  tags: [
    ["分布式系统", "Distributed Systems", 10],
    ["API设计", "API Design", 5],
    ["PostgreSQL", "PostgreSQL", 8],
  ],
  entries: [
    [
      "Designing Resilient APIs",
      "构建高弹性 API 设计实践",
      "",
      "https://stripe.com/blog/resilient-apis",
      "2026-12-08",
      0,
      [0, 1],
      5,
    ],
    [
      "Why Postgres WAL Matters",
      "深入理解 PostgreSQL WAL",
      "",
      "https://danluu.com/postgres-wal/",
      "2026-12-07",
      1,
      [2],
      4,
    ],
    [
      "数据库内核源码解析",
      "",
      "Database Kernel Source Walkthrough",
      "javascript:alert(1)",
      "",
      2,
      [2],
      5,
    ],
  ],
};

describe("isSafeHttpUrl", () => {
  test("allows only http and https absolute URLs", () => {
    expect(isSafeHttpUrl("https://stripe.com/blog")).toBe(true);
    expect(isSafeHttpUrl("http://example.com/a?b=1")).toBe(true);
    expect(isSafeHttpUrl("javascript:alert(1)")).toBe(false);
    expect(isSafeHttpUrl("data:text/html,hi")).toBe(false);
    expect(isSafeHttpUrl("ftp://example.com/file")).toBe(false);
    expect(isSafeHttpUrl("/relative/path")).toBe(false);
    expect(isSafeHttpUrl("")).toBe(false);
    expect(isSafeHttpUrl(null)).toBe(false);
  });

  test("percent-encodes characters that would break an HTML attribute", () => {
    expect(safeHttpHref('https://example.com/post?q=<script>&x="y"')).toBe(
      "https://example.com/post?q=%3Cscript%3E&x=%22y%22",
    );
    expect(safeHttpHref("https://stripe.com/blog")).toBe(
      "https://stripe.com/blog",
    );
    expect(safeHttpHref("javascript:alert(1)")).toBe(null);
  });
});

describe("monogram and date helpers", () => {
  test("extracts first alphanumeric or CJK character", () => {
    expect(monogramInitial("Stripe Engineering")).toBe("S");
    expect(monogramInitial("@@@中文博客")).toBe("中");
    expect(monogramInitial("   ---  ")).toBe("?");
  });

  test("formats short dates and UTC timestamps", () => {
    expect(formatShortDate("2026-12-08")).toBe("12-08");
    expect(formatShortDate("")).toBe("—");
    expect(formatUtcTimestamp("2026-12-08T07:21:26Z")).toBe(
      "2026-12-08 07:21 UTC",
    );
    expect(formatUtcTimestamp(null)).toBe("—");
  });
});

describe("aliases and query parsing / serialization", () => {
  const maps = buildFeedIndexMaps(SAMPLE_PAYLOAD);

  test("resolves source type aliases", () => {
    expect(resolveSourceType("company")).toBe("company");
    expect(resolveSourceType("team")).toBe("company");
    expect(resolveSourceType("TEAMS")).toBe("company");
    expect(resolveSourceType("individual")).toBe("individual");
    expect(resolveSourceType("indie")).toBe("individual");
    expect(resolveSourceType("personal")).toBe("individual");
    expect(resolveSourceType("unknown")).toBe("");
  });

  test("resolves domain id by id, zh, en, and short names", () => {
    expect(resolveDomainId("backend", SAMPLE_PAYLOAD.domains)).toBe("backend");
    expect(resolveDomainId("后端与架构", SAMPLE_PAYLOAD.domains)).toBe("backend");
    expect(resolveDomainId("Data & Storage", SAMPLE_PAYLOAD.domains)).toBe("data");
    expect(resolveDomainId("nope", SAMPLE_PAYLOAD.domains)).toBe("");
  });

  test("parses multi-value tags (comma, semicolon, repeated, bilingual) and ignores unknown sources", () => {
    const parsed = parseFeedQuery(
      "?q=wal&type=indie&domain=数据与存储&tag=Distributed+Systems,API设计&tag=postgresql;Distributed+Systems&source=nonexistent",
      SAMPLE_PAYLOAD,
      maps,
    );
    expect(parsed).toEqual({
      q: "wal",
      type: "individual",
      domain: "data",
      tags: [0, 1, 2],
      source: "",
    });
    expect(hasActiveFilters(parsed)).toBe(true);

    const qs = serializeFeedQuery(parsed, SAMPLE_PAYLOAD.tags);
    const out = new URLSearchParams(qs);
    expect(out.get("q")).toBe("wal");
    expect(out.get("type")).toBe("individual");
    expect(out.get("domain")).toBe("data");
    expect(out.get("tag")).toBe("分布式系统,API设计,PostgreSQL");
    expect(out.has("source")).toBe(false);
  });

  test("keeps valid source id and produces empty string for default state", () => {
    const parsed = parseFeedQuery("?source=stripe", SAMPLE_PAYLOAD, maps);
    expect(parsed.source).toBe("stripe");
    expect(serializeFeedQuery(parsed, SAMPLE_PAYLOAD.tags)).toBe("?source=stripe");

    const empty = parseFeedQuery("", SAMPLE_PAYLOAD, maps);
    expect(hasActiveFilters(empty)).toBe(false);
    expect(serializeFeedQuery(empty, SAMPLE_PAYLOAD.tags)).toBe("");
  });
});

describe("filtering and bilingual entry display", () => {
  const maps = buildFeedIndexMaps(SAMPLE_PAYLOAD);

  test("filters by multi-word AND query, domain, tag, source, and type", () => {
    expect(
      filterFeedEntries(SAMPLE_PAYLOAD, maps, {
        q: "stripe api",
        type: "company",
        domain: "backend",
        tags: [1],
        source: "stripe",
      }),
    ).toHaveLength(1);

    expect(
      filterFeedEntries(SAMPLE_PAYLOAD, maps, {
        q: "postgres",
        type: "individual",
        domain: "data",
        tags: [2],
        source: "",
      }),
    ).toHaveLength(2);

    expect(
      filterFeedEntries(SAMPLE_PAYLOAD, maps, {
        q: "postgres dan",
        type: "individual",
        domain: "data",
        tags: [2],
        source: "",
      }),
    ).toHaveLength(1);

    expect(
      filterFeedEntries(SAMPLE_PAYLOAD, maps, {
        q: "postgres nonexistent",
        type: "",
        domain: "",
        tags: [],
        source: "",
      }),
    ).toHaveLength(0);
  });

  test("matches Python title_display rules for zh and en", () => {
    expect(entryDisplay(SAMPLE_PAYLOAD.entries[0], "zh")).toEqual({
      primary: "构建高弹性 API 设计实践",
      subtitle: "Designing Resilient APIs",
    });
    expect(entryDisplay(SAMPLE_PAYLOAD.entries[0], "en")).toEqual({
      primary: "Designing Resilient APIs",
      subtitle: "",
    });
    expect(entryDisplay(SAMPLE_PAYLOAD.entries[2], "en")).toEqual({
      primary: "Database Kernel Source Walkthrough",
      subtitle: "",
    });
    expect(entryDisplay(SAMPLE_PAYLOAD.entries[2], "zh")).toEqual({
      primary: "数据库内核源码解析",
      subtitle: "",
    });
  });
});
