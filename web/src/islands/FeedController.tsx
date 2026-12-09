import { useEffect } from "react";
import { domainColor } from "../lib/domainStyles";
import {
  EMPTY_FEED_STATE,
  buildFeedIndexMaps,
  entryDisplay,
  filterFeedEntries,
  formatShortDate,
  formatTemplate,
  hasActiveFilters,
  isSafeHttpUrl,
  safeHttpHref,
  monogramInitial,
  parseFeedQuery,
  resolveSourceType,
  serializeFeedQuery,
  type EntriesV3Payload,
  type EntriesV3Record,
  type FeedFilterState,
  type FeedIndexMaps,
  type Lang,
} from "../lib/feedState";
import { announcePolite } from "../lib/subscribeLogic";

export interface FeedControllerProps {
  lang: Lang;
  indexUrl: string;
  iconsPrefix: string;
  initialCount: number;
  batchSize: number;
  messages: Record<string, string>;
  tagToDomain: Record<string, string>;
}

function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  className?: string,
  text?: string,
): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function clearNode(node: HTMLElement | null): void {
  while (node && node.firstChild) {
    node.removeChild(node.firstChild);
  }
}

function syncLangSwitch(): void {
  const link = document.getElementById("lang-switch") as HTMLAnchorElement | null;
  if (!link) return;
  const base = link.getAttribute("data-lang-base");
  if (!base) return;
  link.href = `${base}${window.location.search || ""}${window.location.hash || ""}`;
}

export default function FeedController({
  lang,
  indexUrl,
  iconsPrefix,
  initialCount,
  batchSize,
  messages,
  tagToDomain,
}: FeedControllerProps) {
  useEffect(() => {
    const app = document.getElementById("feed-app");
    const feedList = document.getElementById("feed-list");
    if (!app || !feedList) return;

    const activeBar = document.getElementById("active-filters");
    const loadMoreBtn = document.getElementById("feed-load-more");
    const feedEnd = document.getElementById("feed-end");
    const sentinel = document.getElementById("feed-sentinel");
    const searchDesktop = document.getElementById(
      "feed-search",
    ) as HTMLInputElement | null;
    const searchMobile = document.getElementById(
      "feed-search-mobile",
    ) as HTMLInputElement | null;
    const mobileTagsBtn = document.getElementById("mobile-tags-btn");
    const mobileTagsBadge = document.getElementById("mobile-tags-badge");
    const drawer = document.getElementById("tag-drawer");
    const drawerBackdrop = document.getElementById("drawer-backdrop");
    const drawerClose = document.getElementById("drawer-close");
    const drawerClear = document.getElementById("drawer-clear");
    const drawerApply = document.getElementById("drawer-apply");

    const tr = (key: string, vars?: Record<string, string | number>): string =>
      formatTemplate(messages[key] ?? "", vars);

    let payload: EntriesV3Payload | null = null;
    let maps: FeedIndexMaps | null = null;
    let matched: EntriesV3Record[] = [];
    let renderedCount = 0;
    let focusIndex = -1;
    let state: FeedFilterState = { ...EMPTY_FEED_STATE, tags: [] };
    let aborted = false;

    const setSearchInputs = (value: string) => {
      if (searchDesktop && searchDesktop.value !== value) {
        searchDesktop.value = value;
      }
      if (searchMobile && searchMobile.value !== value) {
        searchMobile.value = value;
      }
    };

    const syncUrl = () => {
      if (!payload) return;
      const qs = serializeFeedQuery(state, payload.tags);
      window.history.replaceState(null, "", `${window.location.pathname}${qs}`);
      syncLangSwitch();
    };

    const buildRow = (entry: EntriesV3Record): HTMLLIElement => {
      const li = el("li", "feed-row");
      const shown = entryDisplay(entry, lang);
      const href = safeHttpHref(entry[3] || "");

      const titleWrap = el("div");
      if (href) {
        const a = el("a", "feed-title", shown.primary);
        a.href = href;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        titleWrap.appendChild(a);
      } else {
        const span = el("span", "feed-title feed-title-plain", shown.primary);
        span.title = tr("unsupported");
        titleWrap.appendChild(span);
      }
      if (shown.subtitle) {
        titleWrap.appendChild(el("div", "feed-subtitle", shown.subtitle));
      }
      li.appendChild(titleWrap);

      const meta = el("div", "feed-meta");
      const origin = el("span", "meta-origin");

      const src = payload?.sources[entry[5]];
      if (src) {
        const srcId = src[0];
        const srcName = src[1];
        const pageName = String(src[2] ?? "").replace(/\.html$/, "");
        const srcType = src[3] || "company";
        const hasIcon = Boolean(src[4]);

        const srcLink = el("a", "meta-source");
        srcLink.href = `./sources/${pageName}`;

        const letter = monogramInitial(srcName);
        if (hasIcon) {
          const frame = el("span", "icon-frame icon-frame-sm");
          frame.setAttribute("aria-hidden", "true");
          const img = el("img", "source-icon");
          img.src = `${iconsPrefix}${srcId}.png`;
          img.width = 18;
          img.height = 18;
          img.alt = "";
          img.loading = "lazy";
          img.decoding = "async";
          img.setAttribute("data-monogram", letter);
          img.setAttribute("data-size", "sm");
          frame.appendChild(img);
          srcLink.appendChild(frame);
        } else {
          const mono = el("span", "source-monogram source-monogram-sm", letter);
          mono.setAttribute("aria-hidden", "true");
          srcLink.appendChild(mono);
        }
        srcLink.appendChild(el("span", "", srcName));
        origin.appendChild(srcLink);

        const badgeLabel =
          srcType === "individual"
            ? tr("typeBadgeIndividual")
            : tr("typeBadgeCompany");
        const typeBtn = el(
          "button",
          `type-badge${state.type === srcType ? " is-active" : ""}`,
          badgeLabel,
        );
        typeBtn.type = "button";
        typeBtn.setAttribute("data-type-badge", srcType);
        origin.appendChild(typeBtn);

        const sep = el("span", "meta-sep", "·");
        sep.setAttribute("aria-hidden", "true");
        origin.appendChild(sep);
      }

      if (entry[4]) {
        const timeNode = el("time", "", formatShortDate(entry[4]));
        timeNode.dateTime = entry[4];
        timeNode.title = entry[4];
        origin.appendChild(timeNode);
      } else {
        origin.appendChild(el("span", "", "—"));
      }
      meta.appendChild(origin);

      if (entry[6].length > 0 && payload) {
        const tagWrap = el("div", "feed-tags");
        tagWrap.setAttribute("aria-label", tr("topics"));
        for (const tIdx of entry[6]) {
          const tagRow = payload.tags[tIdx];
          if (!tagRow) continue;
          const canon = tagRow[0];
          const label = lang === "en" ? tagRow[1] : canon;
          const isActive = state.tags.includes(tIdx);
          const btn = el(
            "button",
            `tag-pill${isActive ? " is-active" : ""}`,
          );
          btn.type = "button";
          btn.setAttribute("data-tag", canon);

          const dot = el("span", "domain-dot");
          dot.setAttribute("aria-hidden", "true");
          dot.style.backgroundColor = domainColor(
            maps?.tagDomainId[tIdx] ?? tagToDomain[canon],
          );
          btn.appendChild(dot);
          btn.appendChild(el("span", "", label));
          btn.addEventListener("click", () => toggleTag(tIdx));
          tagWrap.appendChild(btn);
        }
        meta.appendChild(tagWrap);
      }

      li.appendChild(meta);
      return li;
    };

    const updateFooter = () => {
      const total = matched.length;
      const left = Math.max(0, total - renderedCount);
      if (loadMoreBtn) {
        loadMoreBtn.hidden = left === 0;
        loadMoreBtn.textContent =
          left > 0
            ? tr("loadNextLeft", { left: left.toLocaleString("en-US") })
            : tr("loadNext");
      }
      if (feedEnd) {
        feedEnd.hidden = !(total > 0 && left === 0);
        feedEnd.textContent = tr("endOfFeed", {
          total: total.toLocaleString("en-US"),
        });
      }
      if (drawerApply) {
        drawerApply.textContent = tr("showResults", {
          count: total.toLocaleString("en-US"),
        });
      }
    };

    const appendBatch = () => {
      if (!payload || renderedCount >= matched.length) {
        updateFooter();
        return;
      }
      const end = Math.min(renderedCount + batchSize, matched.length);
      const lastChild = feedList.lastElementChild;
      const lastGroup =
        lastChild && lastChild.classList.contains("date-group")
          ? (lastChild as HTMLElement)
          : null;
      let lastDate = lastGroup ? lastGroup.getAttribute("data-date") : null;
      let currentOl = lastGroup
        ? (lastGroup.querySelector(".feed-rows") as HTMLOListElement | null)
        : null;
      const frag = document.createDocumentFragment();

      for (let i = renderedCount; i < end; i += 1) {
        const entry = matched[i];
        const dateKey = entry[4] || "__undated__";
        if (dateKey !== lastDate || !currentOl) {
          const section = el("section", "date-group");
          section.setAttribute("data-date", dateKey);
          const heading = el("h2", "date-heading num", entry[4] || tr("undated"));
          section.appendChild(heading);
          currentOl = el("ol", "feed-rows");
          section.appendChild(currentOl);
          frag.appendChild(section);
          lastDate = dateKey;
        }
        currentOl.appendChild(buildRow(entry));
      }

      feedList.appendChild(frag);
      renderedCount = end;
      updateFooter();
    };

    const renderActiveBar = () => {
      if (!activeBar || !payload || !maps) return;
      if (!hasActiveFilters(state)) {
        activeBar.hidden = true;
        clearNode(activeBar);
        return;
      }
      activeBar.hidden = false;
      clearNode(activeBar);

      const addPill = (text: string, onRemove: () => void) => {
        const btn = el(
          "button",
          "inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-accent/35 bg-accent-soft px-2.5 py-1 text-[12px] font-medium text-accent transition-colors hover:border-accent/60",
        );
        btn.type = "button";
        btn.appendChild(el("span", "", text));
        const x = el("span", "opacity-75", "×");
        x.setAttribute("aria-hidden", "true");
        btn.appendChild(x);
        btn.addEventListener("click", onRemove);
        activeBar.appendChild(btn);
      };

      if (state.q) {
        addPill(tr("filterSearch", { q: state.q }), () => {
          state = { ...state, q: "" };
          setSearchInputs("");
          applyFilters();
        });
      }
      if (state.type) {
        const tName =
          state.type === "individual"
            ? tr("typeIndividual")
            : tr("typeCompany");
        addPill(tr("filterType", { name: tName }), () => {
          state = { ...state, type: "" };
          applyFilters();
        });
      }
      if (state.domain && maps.domainById[state.domain]) {
        const d = maps.domainById[state.domain];
        addPill(lang === "en" ? d.en : d.zh, () => {
          state = { ...state, domain: "" };
          applyFilters();
        });
      }
      for (const tIdx of state.tags) {
        const tagRow = payload.tags[tIdx];
        if (!tagRow) continue;
        const label = lang === "en" ? tagRow[1] : tagRow[0];
        addPill(label, () => toggleTag(tIdx));
      }
      const onlyDomain = Boolean(state.domain) && !state.type;
      const onlyType = Boolean(state.type) && !state.domain;
      if (
        (onlyDomain || onlyType) &&
        !state.q &&
        state.tags.length === 0 &&
        !state.source
      ) {
        const feedPrefix = iconsPrefix.replace(/icons\/$/, "");
        const feedPath = onlyDomain
          ? `feed/rss/${lang}/domain/${state.domain}.xml`
          : `feed/rss/${lang}/type/${state.type}.xml`;
        const sub = el(
          "a",
          "font-medium text-accent no-underline hover:underline",
          lang === "en" ? "Subscribe to this filter" : "订阅此筛选",
        );
        sub.href = `${feedPrefix}${feedPath}`;
        activeBar.appendChild(sub);
      }
      if (
        state.tags.length === 1 &&
        !state.domain &&
        !state.type &&
        !state.q &&
        !state.source
      ) {
        const slug = payload.tags[state.tags[0]]?.[3];
        if (slug) {
          const feedPrefix = iconsPrefix.replace(/icons\/$/, "");
          const wrap = el("span", "inline-flex items-center gap-3");
          for (const [path, label] of [
            [`feed/rss/${lang}/tag/${slug}.xml`, "RSS"],
            [`feed/json/${lang}/tag/${slug}.json`, "JSON"],
          ] as const) {
            const sub = el(
              "a",
              "font-medium text-accent no-underline hover:underline",
              lang === "en" ? `Subscribe ${label}` : `订阅 ${label}`,
            );
            sub.href = `${feedPrefix}${path}`;
            wrap.appendChild(sub);
          }
          activeBar.appendChild(wrap);
        }
      }
      if (state.source && maps.sourceById[state.source]) {
        addPill(
          tr("filterSource", { name: maps.sourceById[state.source][1] }),
          () => {
            state = { ...state, source: "" };
            applyFilters();
          },
        );
      }

      const rightWrap = el(
        "div",
        "ml-auto flex items-center gap-3 text-[12px] text-ink-muted",
      );
      rightWrap.appendChild(
        el(
          "span",
          "num",
          tr("shownCount", {
            shown: Math.min(renderedCount, matched.length),
            total: matched.length,
          }),
        ),
      );
      const clearBtn = el(
        "button",
        "cursor-pointer font-medium text-ink-secondary underline-offset-2 hover:text-ink hover:underline",
        tr("clearFilters"),
      );
      clearBtn.type = "button";
      clearBtn.addEventListener("click", resetFilters);
      rightWrap.appendChild(clearBtn);
      activeBar.appendChild(rightWrap);
    };

    const updateControlsState = () => {
      if (!maps) return;
      const activeCount =
        state.tags.length +
        (state.domain ? 1 : 0) +
        (state.source ? 1 : 0) +
        (state.type ? 1 : 0);

      if (mobileTagsBadge) {
        mobileTagsBadge.hidden = activeCount === 0;
        mobileTagsBadge.textContent = String(activeCount);
      }

      const allBtn = document.getElementById("sidebar-all");
      if (allBtn) {
        const active = !hasActiveFilters(state);
        allBtn.classList.toggle("bg-active-bg", active);
        allBtn.classList.toggle("text-active-fg", active);
        allBtn.classList.toggle("bg-transparent", !active);
        allBtn.classList.toggle("text-ink-secondary", !active);
        allBtn.classList.toggle("hover:bg-surface-hover", !active);
      }

      const typeBtns = document.querySelectorAll<HTMLButtonElement>("[data-type-btn]");
      typeBtns.forEach((btn) => {
        const val = btn.getAttribute("data-type-btn") ?? "";
        const active = val === state.type;
        btn.classList.toggle("is-active", active);
        btn.classList.toggle("bg-surface", active);
        btn.classList.toggle("text-ink", active);
        btn.classList.toggle("shadow-card", active);
        btn.classList.toggle("text-ink-muted", !active);
        btn.setAttribute("aria-pressed", active ? "true" : "false");
      });

      const typeBadges = feedList.querySelectorAll<HTMLElement>("[data-type-badge]");
      typeBadges.forEach((badge) => {
        const val = badge.getAttribute("data-type-badge") ?? "";
        badge.classList.toggle("is-active", Boolean(state.type) && val === state.type);
      });

      const domainBtns = document.querySelectorAll<HTMLButtonElement>("[data-domain-btn]");
      domainBtns.forEach((btn) => {
        const dId = btn.getAttribute("data-domain-btn") ?? "";
        const isRail = btn.classList.contains("rail-pill");
        const active =
          dId === ""
            ? !state.domain && state.tags.length === 0
            : dId === state.domain;
        btn.classList.toggle("is-active", active);
        btn.setAttribute("aria-pressed", active ? "true" : "false");
        if (isRail) {
          btn.classList.toggle("bg-active-bg", active);
          btn.classList.toggle("text-active-fg", active);
          btn.classList.toggle("border-transparent", active);
          btn.classList.toggle("bg-surface", !active);
          btn.classList.toggle("text-ink-secondary", !active);
          btn.classList.toggle("border-line", !active);
        } else {
          btn.classList.toggle("text-accent", active);
          btn.classList.toggle("font-semibold", active);
        }
      });

      const tagBtns = document.querySelectorAll<HTMLButtonElement>("[data-tag-btn]");
      tagBtns.forEach((btn) => {
        const canon = btn.getAttribute("data-tag-btn") ?? "";
        const idx = maps!.tagIndexByCanon[canon];
        const active = idx !== undefined && state.tags.includes(idx);
        btn.classList.toggle("is-active", active);
        btn.classList.toggle("bg-accent-soft", active);
        btn.classList.toggle("text-accent", active);
        btn.classList.toggle("font-medium", active);
        btn.setAttribute("aria-pressed", active ? "true" : "false");
      });

      const feedTagPills = feedList.querySelectorAll<HTMLElement>("[data-tag]");
      feedTagPills.forEach((pill) => {
        const canon = pill.getAttribute("data-tag") ?? "";
        const idx = maps!.tagIndexByCanon[canon];
        const active = idx !== undefined && state.tags.includes(idx);
        pill.classList.toggle("is-active", active);
      });

      if (state.domain) {
        const grp = document.querySelector<HTMLElement>(
          `.domain-group[data-domain="${state.domain}"]`,
        );
        if (grp) {
          grp.classList.add("is-open");
          const toggle = grp.querySelector(".domain-toggle");
          if (toggle) toggle.setAttribute("aria-expanded", "true");
        }
      }

      renderActiveBar();
    };

    const applyFilters = () => {
      if (!payload || !maps) return;
      syncUrl();
      matched = filterFeedEntries(payload, maps, state);
      focusIndex = -1;
      clearNode(feedList);
      renderedCount = 0;

      if (matched.length === 0) {
        const emptyBox = el(
          "div",
          "my-6 rounded-xl border border-dashed border-line-strong bg-surface/60 px-6 py-12 text-center",
        );
        emptyBox.appendChild(
          el("p", "text-[14px] text-ink-secondary", tr("emptyMatch")),
        );
        const resetBtn = el(
          "button",
          "mt-4 inline-flex h-9 cursor-pointer items-center justify-center rounded-md bg-active-bg px-4 text-[13px] font-medium text-active-fg hover:opacity-90",
          tr("clearFilters"),
        );
        resetBtn.type = "button";
        resetBtn.addEventListener("click", resetFilters);
        emptyBox.appendChild(resetBtn);
        feedList.appendChild(emptyBox);
        updateFooter();
      } else {
        appendBatch();
      }

      updateControlsState();
      announcePolite(
        tr("shownCount", {
          shown: Math.min(renderedCount, matched.length),
          total: matched.length,
        }),
      );
    };

    const toggleTag = (tIdx: number) => {
      if (tIdx < 0) return;
      const next = state.tags.includes(tIdx)
        ? state.tags.filter((i) => i !== tIdx)
        : [...state.tags, tIdx];
      state = { ...state, tags: next };
      applyFilters();
    };

    const selectDomain = (dId: string) => {
      state = { ...state, domain: state.domain === dId ? "" : dId };
      applyFilters();
    };

    const toggleType = (nextType: string) => {
      const resolved = resolveSourceType(nextType);
      state = { ...state, type: state.type === resolved ? "" : resolved };
      applyFilters();
    };

    const setTypeExact = (nextType: string) => {
      const resolved = resolveSourceType(nextType);
      if (state.type === resolved) return;
      state = { ...state, type: resolved };
      applyFilters();
    };

    const resetFilters = () => {
      state = { ...EMPTY_FEED_STATE, tags: [] };
      setSearchInputs("");
      applyFilters();
    };

    const openDrawer = () => {
      if (!drawer) return;
      drawer.hidden = false;
      document.body.classList.add("drawer-open");
      drawerClose?.focus();
    };

    const closeDrawer = () => {
      if (!drawer) return;
      drawer.hidden = true;
      document.body.classList.remove("drawer-open");
      mobileTagsBtn?.focus();
    };

    const moveFocus = (delta: number) => {
      const rows = feedList.querySelectorAll<HTMLElement>(".feed-row");
      if (rows.length === 0) return;
      if (focusIndex >= 0 && rows[focusIndex]) {
        rows[focusIndex].classList.remove("is-focused");
      }
      focusIndex =
        focusIndex < 0
          ? delta > 0
            ? 0
            : rows.length - 1
          : Math.max(0, Math.min(rows.length - 1, focusIndex + delta));
      const target = rows[focusIndex];
      target.classList.add("is-focused");
      target.scrollIntoView?.({ block: "nearest" });
    };

    // Event handlers with clean teardown
    const cleanups: Array<() => void> = [];
    const on = <K extends keyof HTMLElementEventMap>(
      node: EventTarget | null,
      type: K,
      handler: (e: HTMLElementEventMap[K]) => void,
    ) => {
      if (!node) return;
      const fn = handler as EventListener;
      node.addEventListener(type, fn);
      cleanups.push(() => node.removeEventListener(type, fn));
    };

    const onSearchInput = (e: Event) => {
      const target = e.target as HTMLInputElement;
      state = { ...state, q: target.value };
      setSearchInputs(state.q);
      if (payload) applyFilters();
    };
    on(searchDesktop, "input", onSearchInput);
    on(searchMobile, "input", onSearchInput);

    on(document.getElementById("sidebar-all"), "click", () => {
      if (payload) resetFilters();
    });

    document.querySelectorAll<HTMLButtonElement>(".domain-toggle").forEach((btn) => {
      on(btn, "click", () => {
        const group = btn.closest(".domain-group");
        if (!group) return;
        const open = group.classList.toggle("is-open");
        btn.setAttribute("aria-expanded", open ? "true" : "false");
      });
    });

    document.querySelectorAll<HTMLButtonElement>("[data-type-btn]").forEach((btn) => {
      on(btn, "click", () => {
        if (!payload) return;
        setTypeExact(btn.getAttribute("data-type-btn") ?? "");
      });
    });

    document.querySelectorAll<HTMLButtonElement>("[data-domain-btn]").forEach((btn) => {
      on(btn, "click", () => {
        if (!payload) return;
        const id = btn.getAttribute("data-domain-btn") ?? "";
        if (!id) {
          resetFilters();
        } else {
          selectDomain(id);
        }
      });
    });

    document.querySelectorAll<HTMLButtonElement>("[data-tag-btn]").forEach((btn) => {
      on(btn, "click", () => {
        if (!payload || !maps) return;
        const canon = btn.getAttribute("data-tag-btn") ?? "";
        const idx = maps.tagIndexByCanon[canon];
        if (idx !== undefined) toggleTag(idx);
      });
    });

    on(feedList, "click", (e) => {
      if (!payload || !maps) return;
      const target = e.target as HTMLElement | null;
      if (!target) return;

      const badge = target.closest<HTMLElement>("[data-type-badge]");
      if (badge) {
        e.preventDefault();
        toggleType(badge.getAttribute("data-type-badge") ?? "");
        return;
      }

      const pill = target.closest<HTMLElement>("a.tag-pill[data-tag]");
      if (pill) {
        e.preventDefault();
        const canon = pill.getAttribute("data-tag") ?? "";
        const idx = maps.tagIndexByCanon[canon];
        if (idx !== undefined) toggleTag(idx);
      }
    });

    on(loadMoreBtn, "click", () => {
      appendBatch();
      if (hasActiveFilters(state)) renderActiveBar();
    });

    on(mobileTagsBtn, "click", openDrawer);
    on(drawerBackdrop, "click", closeDrawer);
    on(drawerClose, "click", closeDrawer);
    on(drawerApply, "click", closeDrawer);
    on(drawerClear, "click", () => {
      if (payload) resetFilters();
    });

    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const tag = target?.tagName?.toUpperCase() ?? "";
      const typing = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";

      if (e.key === "Escape") {
        if (drawer && !drawer.hidden) {
          closeDrawer();
          return;
        }
        if (typing && target && typeof target.blur === "function") {
          target.blur();
          return;
        }
        if (hasActiveFilters(state)) {
          resetFilters();
          return;
        }
        if (focusIndex >= 0) {
          const rows = feedList.querySelectorAll<HTMLElement>(".feed-row");
          rows[focusIndex]?.classList.remove("is-focused");
          focusIndex = -1;
        }
        return;
      }

      if (typing || e.metaKey || e.ctrlKey || e.altKey) return;

      if (e.key === "/") {
        e.preventDefault();
        const input =
          searchDesktop && searchDesktop.offsetParent !== null
            ? searchDesktop
            : searchMobile || searchDesktop;
        if (input) {
          input.focus();
          input.select();
        }
      } else if (e.key === "j") {
        moveFocus(1);
      } else if (e.key === "k") {
        moveFocus(-1);
      } else if ((e.key === "Enter" || e.key === "o") && focusIndex >= 0) {
        const rows = feedList.querySelectorAll<HTMLElement>(".feed-row");
        const focused = rows[focusIndex];
        const link = focused?.querySelector<HTMLAnchorElement>(
          "a.feed-title[href]",
        );
        if (link && isSafeHttpUrl(link.href)) {
          e.preventDefault();
          window.open(link.href, "_blank", "noopener,noreferrer");
        }
      }
    };
    document.addEventListener("keydown", onKeyDown);
    cleanups.push(() => document.removeEventListener("keydown", onKeyDown));

    let observer: IntersectionObserver | null = null;
    if (sentinel && typeof IntersectionObserver === "function") {
      observer = new IntersectionObserver(
        (items) => {
          if (items.some((it) => it.isIntersecting)) {
            if (payload && renderedCount < matched.length) {
              appendBatch();
              if (hasActiveFilters(state)) renderActiveBar();
            }
          }
        },
        { rootMargin: "320px 0px" },
      );
      observer.observe(sentinel);
    }

    fetch(indexUrl)
      .then((resp) => {
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        return resp.json() as Promise<EntriesV3Payload>;
      })
      .then((json) => {
        if (aborted) return;
        payload = json;
        maps = buildFeedIndexMaps(json);
        state = parseFeedQuery(window.location.search, json, maps);
        setSearchInputs(state.q);
        if (hasActiveFilters(state)) {
          applyFilters();
        } else {
          matched = json.entries;
          renderedCount = Math.min(initialCount, matched.length);
          updateControlsState();
          updateFooter();
          syncLangSwitch();
        }
      })
      .catch((err: unknown) => {
        if (aborted || !feedEnd) return;
        const msg = err instanceof Error ? err.message : String(err);
        feedEnd.hidden = false;
        feedEnd.className =
          "rounded-lg border border-status-down/25 bg-status-down-soft px-4 py-2.5 text-center text-[13px] text-status-down";
        feedEnd.textContent = `${tr("loadError")}${msg}`;
      });

    return () => {
      aborted = true;
      observer?.disconnect();
      for (const fn of cleanups) fn();
    };
  }, [lang, indexUrl, iconsPrefix, initialCount, batchSize, messages, tagToDomain]);

  return null;
}
