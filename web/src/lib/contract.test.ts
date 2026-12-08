import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { beforeEach, expect, test } from "vitest";
import {
  contractRoot,
  loadHomeInitial,
  loadManifest,
  loadSourcePage,
  loadSourceStems,
} from "./contract";

beforeEach(() => {
  process.env.SITE_DATA_DIR = resolve(
    dirname(fileURLToPath(import.meta.url)),
    "../../fixtures/sample",
  );
});

test("sample contract is version 1 and carries reason", () => {
  expect(contractRoot()).toMatch(/fixtures\/sample$/);
  const manifest = loadManifest();
  expect(manifest.contract).toBe(1);
  expect(manifest.initial_feed_limit).toBe(60);
  expect(manifest.feed_batch_size).toBe(40);
  const home = loadHomeInitial();
  expect(home.entries[0]?.reason).toBe("一句推荐");
  expect(home.entries.some((entry) => entry.reason === null)).toBe(true);
  expect(loadSourceStems()).toEqual(["alpha-co", "beta-person"]);
  expect(loadSourcePage("alpha-co").visible[0]?.reason).toBe("一句推荐");
});
