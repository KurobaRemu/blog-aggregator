import { readdir, readFile } from "node:fs/promises";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const dist = fileURLToPath(new URL("../dist/", import.meta.url));

const required = [
  "index.html",
  "browse.html",
  "en/index.html",
  "en/browse.html",
  "sources/index.html",
  "en/sources/index.html",
  "subscribe/index.html",
  "en/subscribe/index.html",
  "404.html",
];

function depth(rel) {
  return Math.max(0, rel.split("/").filter(Boolean).length - 1);
}

function prefix(level) {
  return level === 0 ? "./" : "../".repeat(level);
}

async function walk(dir) {
  const found = [];
  for (const entry of await readdir(dir, { withFileTypes: true })) {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) found.push(...(await walk(path)));
    else found.push(path);
  }
  return found;
}

const files = await walk(dist);
const html = files.filter((file) => file.endsWith(".html"));
const rels = new Set(html.map((file) => relative(dist, file).split("\\").join("/")));
let failed = false;

for (const name of required) {
  if (!rels.has(name)) {
    console.error(`missing ${name}`);
    failed = true;
  }
}

for (const file of html) {
  const rel = relative(dist, file).split("\\").join("/");
  const text = await readFile(file, "utf8");
  const expected = prefix(depth(rel));
  if (text.includes('"/_astro/') || text.includes("'/_astro/")) {
    console.error(`${rel} still has a root-absolute /_astro/ URL`);
    failed = true;
  }
  if (text.includes("_astro/") && !text.includes(`${expected}_astro/`)) {
    console.error(`${rel} is missing the relative prefix ${expected}`);
    failed = true;
  }
}

if (failed) process.exit(1);
console.log(`relative asset check ok (${html.length} html files)`);
