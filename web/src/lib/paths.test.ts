import { describe, expect, test } from "vitest";
import {
  depthFor,
  depthFromHtmlPath,
  linksFor,
  relativizeHtml,
} from "./paths";

describe("linksFor", () => {
  test("matches the python depth table", () => {
    expect(depthFor("zh", "root")).toBe(0);
    expect(depthFor("en", "root")).toBe(1);
    expect(depthFor("zh", "sources")).toBe(1);
    expect(depthFor("en", "subscribe")).toBe(2);

    expect(linksFor("zh", "root", "index.html").entriesJson).toBe(
      "./data/entries.json",
    );
    expect(linksFor("en", "root", "index.html").entriesJson).toBe(
      "../data/entries.json",
    );
    expect(linksFor("zh", "sources", "sources/index.html").icons).toBe(
      "../icons/",
    );
    expect(linksFor("en", "sources", "sources/alpha-co.html").feedRss).toBe(
      "../../feed/rss/en.xml",
    );
    expect(linksFor("zh", "subscribe", "subscribe/index.html").home).toBe("../");
    expect(linksFor("en", "subscribe", "subscribe/index.html").sources).toBe(
      "../sources/",
    );
    expect(linksFor("zh", "root", "index.html").sources).toBe("./sources/");
    expect(linksFor("zh", "sources", "sources/alpha-co.html").home).toBe("../");
    expect(linksFor("zh", "sources", "sources/alpha-co.html").subscribe).toBe(
      "../subscribe/",
    );
  });

  test("preserves the query string on the language switch", () => {
    expect(linksFor("zh", "root", "index.html").langSwitchHref).toBe("./en/");
    expect(linksFor("en", "root", "browse.html").langSwitchHref).toBe(
      "../browse",
    );
    expect(
      linksFor("zh", "sources", "sources/alpha-co.html").langSwitchHref,
    ).toBe("../en/sources/alpha-co");
    expect(
      linksFor("en", "sources", "sources/alpha-co.html").langSwitchHref,
    ).toBe("../../sources/alpha-co");
    expect(linksFor("en", "root", "index.html").langSwitchLabel).toBe("中文");
    expect(linksFor("zh", "root", "index.html").langSwitchHreflang).toBe("en");
  });
});

describe("relativizeHtml", () => {
  test("rewrites only root-absolute astro assets", () => {
    const html =
      '<link href="/_astro/app.css"><astro-island component-url="/_astro/island.js"></astro-island><a href="https://example/_astro/nope">x</a>';
    expect(relativizeHtml(html, 0)).toBe(
      '<link href="./_astro/app.css"><astro-island component-url="./_astro/island.js"></astro-island><a href="https://example/_astro/nope">x</a>',
    );
    expect(relativizeHtml(html, 2)).toContain('href="../../_astro/app.css"');
    expect(depthFromHtmlPath("index.html")).toBe(0);
    expect(depthFromHtmlPath("en/index.html")).toBe(1);
    expect(depthFromHtmlPath("en/sources/alpha-co.html")).toBe(2);
  });
});
