import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, test } from "vitest";

const here = dirname(fileURLToPath(import.meta.url));

describe("reader islands stay free of HTML injection", () => {
  test("does not assign innerHTML or use dangerouslySetInnerHTML", () => {
    for (const name of [
      "FeedController.tsx",
      "SourcesController.tsx",
      "SubscribeStudio.tsx",
    ]) {
      const text = readFileSync(resolve(here, "../islands", name), "utf8");
      expect(text).not.toMatch(/innerHTML/);
      expect(text).not.toMatch(/dangerouslySetInnerHTML/);
      expect(text).not.toMatch(/document\.write\s*\(/);
    }
  });

  test("hidden attribute beats author display rules", () => {
    const css = readFileSync(resolve(here, "../styles/global.css"), "utf8");
    expect(css).toMatch(/\[hidden\]\s*\{[^}]*display:\s*none\s*!important/);
  });
});
