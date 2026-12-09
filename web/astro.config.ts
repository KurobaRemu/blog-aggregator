import react from "@astrojs/react";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "astro/config";
import { readdir, readFile, writeFile } from "node:fs/promises";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { depthFromHtmlPath, relativizeHtml } from "./src/lib/paths";

async function htmlFiles(root: string): Promise<string[]> {
  const found: string[] = [];
  const entries = await readdir(root, { withFileTypes: true });
  for (const entry of entries) {
    const path = join(root, entry.name);
    if (entry.isDirectory()) {
      found.push(...(await htmlFiles(path)));
    } else if (entry.name.endsWith(".html")) {
      found.push(path);
    }
  }
  return found;
}

export default defineConfig({
  output: "static",
  build: {
    // index 路由写成目录下的 index.html，动态来源页保持 sources/<stem>.html。
    format: "preserve",
    assets: "_astro",
  },
  prefetch: false,
  integrations: [
    react(),
    {
      name: "relativize-assets",
      hooks: {
        "astro:build:done": async ({ dir }) => {
          const root = fileURLToPath(dir);
          for (const file of await htmlFiles(root)) {
            const rel = relative(root, file).split("\\").join("/");
            const html = await readFile(file, "utf8");
            let next = relativizeHtml(html, depthFromHtmlPath(rel));
            if (rel === "404.html") {
              // 404 会被任意缺失路径复用。相对 /_astro/ 在深层 URL 上会指错，页面样式已内联。
              next = next.replace(
                /<link rel="stylesheet" href="[^"]*_astro\/[^"]*">/g,
                "",
              );
            }
            if (next !== html) await writeFile(file, next);
          }
        },
      },
    },
  ],
  vite: {
    plugins: [tailwindcss()],
    build: {
      cssCodeSplit: false,
    },
  },
});
