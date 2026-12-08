import { useEffect } from "react";
import { norm, resolveSourceType, type SourceTypeFilter } from "../lib/feedState";

export interface SourcesControllerProps {
  totalSources: number;
}

function syncLangSwitch(): void {
  const link = document.getElementById("lang-switch") as HTMLAnchorElement | null;
  if (!link) return;
  const base = link.getAttribute("data-lang-base");
  if (!base) return;
  link.href = `${base}${window.location.search || ""}${window.location.hash || ""}`;
}

export default function SourcesController({
  totalSources,
}: SourcesControllerProps) {
  useEffect(() => {
    const root = document.getElementById("sources-app");
    if (!root) return;

    const tabBtns = Array.from(
      root.querySelectorAll<HTMLButtonElement>("[data-tab]"),
    );
    const typeBtns = Array.from(
      root.querySelectorAll<HTMLButtonElement>("[data-source-type-btn]"),
    );
    const dirPanel = document.getElementById("panel-directory");
    const healthPanel = document.getElementById("panel-health");
    const searchInput = document.getElementById(
      "source-search",
    ) as HTMLInputElement | null;
    const emptyDir = document.getElementById("sources-empty-dir");
    const emptyHealth = document.getElementById("sources-empty-health");
    const matchBadge = document.getElementById("sources-match-count");

    let currentTab: "directory" | "health" = "directory";
    let activeType: SourceTypeFilter = "";

    const syncUrl = () => {
      const params = new URLSearchParams(window.location.search);
      if (currentTab === "health") {
        params.set("tab", "health");
      } else {
        params.delete("tab");
      }
      if (activeType) {
        params.set("type", activeType);
      } else {
        params.delete("type");
      }
      const qs = params.toString();
      window.history.replaceState(
        null,
        "",
        `${window.location.pathname}${qs ? `?${qs}` : ""}`,
      );
      syncLangSwitch();
    };

    const filterSources = () => {
      const q = norm(searchInput?.value ?? "");
      const words = q ? q.split(" ") : [];

      const applyTo = (
        panel: HTMLElement | null,
        emptyNode: HTMLElement | null,
      ): number => {
        if (!panel) return 0;
        const items = panel.querySelectorAll<HTMLElement>("[data-source-item]");
        let shown = 0;
        items.forEach((item) => {
          const hay = item.getAttribute("data-search") ?? "";
          const itemType = item.getAttribute("data-source-type") ?? "";
          const typeOk = !activeType || itemType === activeType;
          const qOk =
            words.length === 0 || words.every((word) => hay.includes(word));
          const ok = typeOk && qOk;
          item.hidden = !ok;
          if (ok) shown += 1;
        });
        if (emptyNode) {
          emptyNode.hidden = shown > 0;
        }
        return shown;
      };

      const shownDir = applyTo(dirPanel, emptyDir);
      const shownHealth = applyTo(healthPanel, emptyHealth);
      const activeShown = currentTab === "health" ? shownHealth : shownDir;

      if (matchBadge) {
        const filtering = Boolean(q || activeType);
        matchBadge.hidden = !filtering;
        matchBadge.textContent = `${activeShown} / ${totalSources}`;
      }
    };

    const setTab = (next: string | null, pushUrl: boolean) => {
      const isHealth = next === "health";
      currentTab = isHealth ? "health" : "directory";
      tabBtns.forEach((btn) => {
        const active = btn.getAttribute("data-tab") === currentTab;
        btn.classList.toggle("is-active", active);
        btn.classList.toggle("bg-surface", active);
        btn.classList.toggle("text-ink", active);
        btn.classList.toggle("shadow-card", active);
        btn.classList.toggle("text-ink-muted", !active);
        btn.setAttribute("aria-selected", active ? "true" : "false");
      });
      if (dirPanel) dirPanel.hidden = isHealth;
      if (healthPanel) healthPanel.hidden = !isHealth;
      filterSources();
      if (pushUrl) syncUrl();
    };

    const setSourceType = (next: string | null, pushUrl: boolean) => {
      activeType = resolveSourceType(next);
      typeBtns.forEach((btn) => {
        const val = btn.getAttribute("data-source-type-btn") ?? "";
        const active = val === activeType;
        btn.classList.toggle("is-active", active);
        btn.classList.toggle("bg-surface", active);
        btn.classList.toggle("text-ink", active);
        btn.classList.toggle("shadow-card", active);
        btn.classList.toggle("text-ink-muted", !active);
        btn.setAttribute("aria-pressed", active ? "true" : "false");
      });
      filterSources();
      if (pushUrl) syncUrl();
    };

    const cleanups: Array<() => void> = [];
    const bind = (
      node: EventTarget | null,
      event: string,
      fn: EventListener,
    ) => {
      if (!node) return;
      node.addEventListener(event, fn);
      cleanups.push(() => node.removeEventListener(event, fn));
    };

    tabBtns.forEach((btn) => {
      bind(btn, "click", () => setTab(btn.getAttribute("data-tab"), true));
      bind(btn, "keydown", (rawEvent) => {
        const e = rawEvent as KeyboardEvent;
        if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
        e.preventDefault();
        const nextTab = currentTab === "directory" ? "health" : "directory";
        setTab(nextTab, true);
        const nextBtn = tabBtns.find(
          (b) => b.getAttribute("data-tab") === nextTab,
        );
        nextBtn?.focus();
      });
    });

    typeBtns.forEach((btn) => {
      bind(btn, "click", () =>
        setSourceType(btn.getAttribute("data-source-type-btn"), true),
      );
    });

    bind(searchInput, "input", filterSources);

    const initParams = new URLSearchParams(window.location.search);
    if (initParams.get("tab") === "health") {
      setTab("health", false);
    }
    const initType = resolveSourceType(initParams.get("type"));
    if (initType) {
      setSourceType(initType, false);
    }
    syncLangSwitch();

    return () => {
      for (const fn of cleanups) fn();
    };
  }, [totalSources]);

  return null;
}
