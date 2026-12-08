(function () {
  "use strict";

  var BATCH_SIZE = 40;
  var SAFE_URL = /^https?:\/\//i;
  var TAG_EN = {"分布式系统":"Distributed Systems","微服务":"Microservices","事件驱动":"Event-Driven","API设计":"API Design","系统设计":"System Design","缓存":"Caching","并发编程":"Concurrency","实时通信":"Realtime","数据库":"Databases","PostgreSQL":"PostgreSQL","MySQL":"MySQL","SQL":"SQL","Redis":"Redis","数据工程":"Data Engineering","流处理":"Stream Processing","搜索与索引":"Search & Indexing","Kubernetes":"Kubernetes","Docker":"Docker","AWS":"AWS","Serverless":"Serverless","Linux":"Linux","网络与协议":"Networking","平台工程":"Platform Engineering","SRE":"SRE","性能优化":"Performance","可观测性":"Observability","事故复盘":"Incident Review","调试":"Debugging","容量与高可用":"Capacity & HA","AI工程":"AI Engineering","AI Agent":"AI Agent","LLM":"LLM","机器学习":"Machine Learning","推荐系统":"Recommendations","Go":"Go","Rust":"Rust","Python":"Python","Java":"Java","Ruby":"Ruby","JavaScript":"JavaScript","TypeScript":"TypeScript","C/C++":"C/C++","编译器与运行时":"Compilers & Runtimes","类型系统":"Type Systems","函数式编程":"Functional Programming","前端工程":"Frontend","React":"React","CSS":"CSS","Web性能":"Web Performance","iOS":"iOS","Android":"Android","CI/CD":"CI/CD","测试工程":"Testing","构建与工具链":"Build & Tooling","Git":"Git","软件工程":"Software Engineering","安全":"Security","权限与认证":"Auth & Access"};
  var UI = {"zh":{"themeToDark":"夜间","themeToLight":"日间","allPosts":"全部文章","clearFilters":"清除","showResults":"查看结果 ({count})","filterSearch":"搜索：{q}","filterSource":"来源：{name}","filterType":"类型：{name}","typeCompany":"公司团队","typeIndividual":"个人博客","typeBadgeCompany":"公司","typeBadgeIndividual":"个人","shownCount":"显示 {shown} / {total} 篇","loadNext":"加载下一批","loadNextLeft":"加载下一批（剩余 {left} 篇）","endOfFeed":"已展示全部 {total} 篇文章","emptyMatch":"没有找到匹配的文章，试试放宽筛选条件。","undated":"更早","loadError":"文章索引加载失败：","topics":"主题标签","unsupported":"不支持的链接协议","copiedBtn":"已复制","copyFailed":"请手动复制","promptSummaryAll":"全部领域 · 48h {fmt}","promptSummaryDomains":"已选 {count} 个领域 · 7d {fmt}（按 id 去重）","builderHintRss":"适用于 Follow、Readwise Reader、Inoreader、n8n / Zapier RSS 节点（最近 7 天，40–200 篇）。","builderHintAtom":"适用于支持 Atom 1.0 的阅读器与客户端（全局最近 7 天，40–200 篇）。","builderHintJsonFeed":"JSON Feed 1.1 规范，附 source_type、domains 与 tags_zh 扩展字段，适合脚本消费。","builderHintDigestMd":"轻量纯文本 Markdown 摘要，带 snapshot_id 与北京时间，最省 token，适合直接交给大模型。","builderHintDigestJson":"具名结构化 JSON 摘要，含 id、published_at、date_only、tags 与中文编辑理由。","builderFallbackAtom":"细分切片仅提供 RSS 与 JSON Feed（不含 Atom）；已为你定位同维度 RSS 地址。","builderFallbackTypeDigest":"来源类型切片提供 RSS / JSON Feed；摘要文件已含 source_type 字段，已为你定位 48h 全局摘要便于过滤。"},"en":{"themeToDark":"Dark","themeToLight":"Light","allPosts":"All posts","clearFilters":"Clear","showResults":"Show results ({count})","filterSearch":"Search: {q}","filterSource":"Source: {name}","filterType":"Type: {name}","typeCompany":"Teams","typeIndividual":"Indie","typeBadgeCompany":"Team","typeBadgeIndividual":"Indie","shownCount":"Showing {shown} / {total}","loadNext":"Load next batch","loadNextLeft":"Load next batch ({left} left)","endOfFeed":"End of feed · {total} posts","emptyMatch":"No matching posts. Try clearing some filters.","undated":"Undated","loadError":"Failed to load feed index: ","topics":"Topics","unsupported":"Unsupported link","copiedBtn":"Copied","copyFailed":"Select & copy","promptSummaryAll":"All domains · 48h {fmt}","promptSummaryDomains":"{count} domain(s) · 7d {fmt} (dedupe by id)","builderHintRss":"For Follow, Readwise Reader, Inoreader, and n8n / Zapier RSS nodes (last 7d, 40–200 items).","builderHintAtom":"For Atom 1.0 readers and syndication clients (global last 7d, 40–200 items).","builderHintJsonFeed":"JSON Feed 1.1 with source_type, domains, and tags_zh extensions for scripts.","builderHintDigestMd":"Plain-text Markdown digest with snapshot_id and Asia/Shanghai timestamps; lowest token footprint.","builderHintDigestJson":"Named-field JSON digest with id, published_at, date_only, tags, and editor notes.","builderFallbackAtom":"Slices publish RSS and JSON Feed (no Atom); showing the matching RSS feed instead.","builderFallbackTypeDigest":"Source-type slices publish RSS & JSON Feed; digests already include source_type, so the 48h digest is shown below."}};

  function pageLang() {
    var lang = document.documentElement && document.documentElement.lang
      ? String(document.documentElement.lang) : "";
    return lang.toLowerCase().indexOf("en") === 0 ? "en" : "zh";
  }

  var LANG = pageLang();
  var COPY = UI[LANG] || UI.zh;

  function tr(key, vars) {
    var tpl = (COPY && COPY[key]) || (UI.zh && UI.zh[key]) || "";
    if (!vars) { return tpl; }
    return String(tpl).replace(/\{(\w+)\}/g, function (_m, k) {
      return vars[k] === undefined || vars[k] === null ? "" : String(vars[k]);
    });
  }

  function norm(value) {
    return String(value || "").trim().split(/\s+/).filter(Boolean).join(" ").toLowerCase();
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) { node.className = className; }
    if (text !== undefined) { node.textContent = text; }
    return node;
  }

  function clear(node) {
    while (node && node.firstChild) { node.removeChild(node.firstChild); }
  }

  function monogramInitial(name) {
    var cleaned = String(name || "").replace(/^[^0-9A-Za-z\u3400-\u9FFF]+/, "");
    return cleaned ? cleaned.charAt(0).toUpperCase() : "?";
  }

  function makeMonogram(letter, large) {
    var span = el("span", large ? "source-monogram source-monogram-lg" : "source-monogram", letter || "?");
    span.setAttribute("aria-hidden", "true");
    return span;
  }

  document.addEventListener("error", function (e) {
    var img = e && e.target;
    if (!img || !img.classList || !img.classList.contains("source-icon")) { return; }
    var large = img.classList.contains("source-icon-lg");
    var letter = img.getAttribute("data-monogram") || "?";
    if (img.parentNode) {
      img.parentNode.replaceChild(makeMonogram(letter, large), img);
    }
  }, true);

  function syncLangSwitch() {
    var link = document.getElementById("lang-switch");
    if (!link || !link.getAttribute) { return; }
    var base = link.getAttribute("data-lang-base");
    if (!base) { return; }
    link.href = base + (window.location.search || "") + (window.location.hash || "");
  }

  /* ---- Theme Toggle ---- */
  function effectiveTheme() {
    var explicit = document.documentElement.dataset && document.documentElement.dataset.theme;
    if (explicit === "dark" || explicit === "light") { return explicit; }
    if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
      return "dark";
    }
    return "light";
  }

  function syncThemeButton() {
    var btn = document.getElementById("theme-toggle");
    if (!btn) { return; }
    var dark = effectiveTheme() === "dark";
    btn.setAttribute("aria-pressed", dark ? "true" : "false");
    var label = btn.querySelector(".theme-label");
    if (label) { label.textContent = dark ? tr("themeToLight") : tr("themeToDark"); }
    var sun = btn.querySelector('[data-icon="sun"]');
    var moon = btn.querySelector('[data-icon="moon"]');
    if (sun) { sun.style.display = dark ? "" : "none"; }
    if (moon) { moon.style.display = dark ? "none" : ""; }
  }

  function initTheme() {
    var btn = document.getElementById("theme-toggle");
    if (!btn) { return; }
    syncThemeButton();
    btn.addEventListener("click", function () {
      var next = effectiveTheme() === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      try { localStorage.setItem("ba_theme", next); } catch (e) {}
      syncThemeButton();
    });
  }

  /* ---- Sources Page (Directory / Feed Health + Type + Search) ---- */
  function initSources() {
    var root = document.getElementById("sources-app");
    if (!root) { return; }
    var tabs = root.querySelectorAll("[data-tab]");
    var typeBtns = root.querySelectorAll("[data-source-type-btn]");
    var dirPanel = document.getElementById("panel-directory");
    var healthPanel = document.getElementById("panel-health");
    var search = document.getElementById("source-search");
    var emptyDir = document.getElementById("sources-empty-dir");
    var emptyHealth = document.getElementById("sources-empty-health");
    var activeType = "";

    function normalizeType(val) {
      return val === "company" || val === "individual" ? val : "";
    }

    function syncSourcesUrl(tabName) {
      var params = new URLSearchParams(window.location.search);
      if (tabName === "health") { params.set("tab", "health"); } else { params.delete("tab"); }
      if (activeType) { params.set("type", activeType); } else { params.delete("type"); }
      var q = params.toString();
      window.history.replaceState(null, "", window.location.pathname + (q ? "?" + q : ""));
      syncLangSwitch();
    }

    var currentTab = "directory";
    function setTab(name, pushUrl) {
      var isHealth = name === "health";
      currentTab = isHealth ? "health" : "directory";
      for (var i = 0; i < tabs.length; i += 1) {
        var active = tabs[i].getAttribute("data-tab") === currentTab;
        tabs[i].classList.toggle("is-active", active);
        tabs[i].setAttribute("aria-selected", active ? "true" : "false");
      }
      if (dirPanel) { dirPanel.hidden = isHealth; }
      if (healthPanel) { healthPanel.hidden = !isHealth; }
      if (pushUrl) { syncSourcesUrl(currentTab); }
    }

    function setSourceType(nextType, pushUrl) {
      activeType = normalizeType(nextType);
      for (var i = 0; i < typeBtns.length; i += 1) {
        var active = (typeBtns[i].getAttribute("data-source-type-btn") || "") === activeType;
        typeBtns[i].classList.toggle("is-active", active);
        typeBtns[i].setAttribute("aria-pressed", active ? "true" : "false");
      }
      filterSources();
      if (pushUrl) { syncSourcesUrl(currentTab); }
    }

    function filterSources() {
      var q = norm(search ? search.value : "");
      var words = q ? q.split(" ") : [];
      function applyTo(panel, emptyNode) {
        if (!panel) { return; }
        var items = panel.querySelectorAll("[data-source-item]");
        var shown = 0;
        for (var i = 0; i < items.length; i += 1) {
          var hay = items[i].getAttribute("data-search") || "";
          var itemType = items[i].getAttribute("data-source-type") || "";
          var typeOk = !activeType || itemType === activeType;
          var qOk = !words.length || words.every(function (w) { return hay.indexOf(w) >= 0; });
          var ok = typeOk && qOk;
          items[i].hidden = !ok;
          if (ok) { shown += 1; }
        }
        if (emptyNode) { emptyNode.hidden = shown > 0; }
      }
      applyTo(dirPanel, emptyDir);
      applyTo(healthPanel, emptyHealth);
    }

    for (var i = 0; i < tabs.length; i += 1) {
      tabs[i].addEventListener("click", function () {
        setTab(this.getAttribute("data-tab"), true);
      });
    }
    for (var j = 0; j < typeBtns.length; j += 1) {
      typeBtns[j].addEventListener("click", function () {
        setSourceType(this.getAttribute("data-source-type-btn") || "", true);
      });
    }
    if (search) { search.addEventListener("input", filterSources); }
    var initParams = new URLSearchParams(window.location.search);
    if (initParams.get("tab") === "health") { setTab("health", false); }
    var initType = normalizeType(initParams.get("type") || "");
    if (initType) { setSourceType(initType, false); }
    syncLangSwitch();
  }

  /* ---- Unified Home Feed ---- */
  function initFeed() {
    var app = document.getElementById("feed-app");
    if (!app) { return; }

    var indexUrl = app.getAttribute("data-index-url") || "./data/entries.json";
    var iconsPrefix = app.getAttribute("data-icons-prefix") || "./icons/";
    var initialCount = parseInt(app.getAttribute("data-initial-count") || "0", 10) || 0;
    var feedList = document.getElementById("feed-list");
    var activeBar = document.getElementById("active-filters");
    var loadMoreBtn = document.getElementById("feed-load-more");
    var feedEnd = document.getElementById("feed-end");
    var sentinel = document.getElementById("feed-sentinel");
    var searchDesktop = document.getElementById("feed-search");
    var searchMobile = document.getElementById("feed-search-mobile");
    var mobileTagsBtn = document.getElementById("mobile-tags-btn");
    var mobileTagsBadge = document.getElementById("mobile-tags-badge");
    var drawer = document.getElementById("tag-drawer");
    var drawerBackdrop = document.getElementById("drawer-backdrop");
    var drawerClose = document.getElementById("drawer-close");
    var drawerClear = document.getElementById("drawer-clear");
    var drawerApply = document.getElementById("drawer-apply");

    var data = null;
    var sources = [];
    var domains = [];
    var tags = [];
    var entries = [];
    var searchTexts = [];
    var domainTagSets = {};
    var domainById = {};
    var tagIndexByCanon = {};
    var tagIndexByFold = {};
    var sourceById = {};
    var matched = [];
    var renderedCount = 0;
    var focusIndex = -1;
    var state = { q: "", type: "", domain: "", tags: [], source: "" };

    function hasActiveFilters() {
      return Boolean(state.q || state.type || state.domain || state.tags.length || state.source);
    }

    function setSearchInputs(value) {
      if (searchDesktop && searchDesktop.value !== value) { searchDesktop.value = value; }
      if (searchMobile && searchMobile.value !== value) { searchMobile.value = value; }
    }

    function entryDisplay(entry) {
      var orig = entry[0] || "";
      var zh = entry[1] || "";
      var en = entry[2] || "";
      if (LANG === "en") {
        return { primary: en || orig, subtitle: "" };
      }
      if (zh && zh !== orig) {
        return { primary: zh, subtitle: orig };
      }
      return { primary: orig, subtitle: "" };
    }

    function resolveTagIndex(raw) {
      var key = norm(raw);
      if (!key) { return -1; }
      return tagIndexByFold[key] === undefined ? -1 : tagIndexByFold[key];
    }

    function resolveDomainId(raw) {
      var key = norm(raw);
      if (!key) { return ""; }
      for (var i = 0; i < domains.length; i += 1) {
        var d = domains[i];
        if (norm(d.id) === key || norm(d.zh) === key || norm(d.en) === key) {
          return d.id;
        }
      }
      return "";
    }

    function resolveSourceType(raw) {
      var key = norm(raw);
      if (key === "company" || key === "team" || key === "teams") { return "company"; }
      if (key === "individual" || key === "indie" || key === "personal") { return "individual"; }
      return "";
    }

    function readUrlState() {
      var params = new URLSearchParams(window.location.search);
      var q = params.get("q") || "";
      var sourceType = resolveSourceType(params.get("type") || "");
      var domain = resolveDomainId(params.get("domain") || "");
      var source = params.get("source") || "";
      if (source && !sourceById[source]) { source = ""; }
      var rawTags = params.getAll("tag");
      var picked = [];
      rawTags.forEach(function (chunk) {
        String(chunk || "").split(/[;,]/).forEach(function (part) {
          var idx = resolveTagIndex(part);
          if (idx >= 0 && picked.indexOf(idx) < 0) { picked.push(idx); }
        });
      });
      return { q: q, type: sourceType, domain: domain, tags: picked, source: source };
    }

    function syncUrl() {
      var params = new URLSearchParams();
      if (state.q) { params.set("q", state.q); }
      if (state.type) { params.set("type", state.type); }
      if (state.domain) { params.set("domain", state.domain); }
      if (state.tags.length) {
        params.set("tag", state.tags.map(function (i) { return tags[i][0]; }).join(","));
      }
      if (state.source) { params.set("source", state.source); }
      var qs = params.toString();
      window.history.replaceState(null, "", window.location.pathname + (qs ? "?" + qs : ""));
      syncLangSwitch();
    }

    function computeMatches() {
      var qNorm = norm(state.q);
      var words = qNorm ? qNorm.split(" ") : [];
      var dSet = state.domain ? domainTagSets[state.domain] : null;
      return entries.filter(function (entry, idx) {
        var src = sources[entry[5]];
        if (state.source && src[0] !== state.source) { return false; }
        if (state.type && (src[3] || "company") !== state.type) { return false; }
        if (dSet) {
          var hitDomain = false;
          for (var i = 0; i < entry[6].length; i += 1) {
            if (dSet[entry[6][i]]) { hitDomain = true; break; }
          }
          if (!hitDomain) { return false; }
        }
        for (var j = 0; j < state.tags.length; j += 1) {
          if (entry[6].indexOf(state.tags[j]) < 0) { return false; }
        }
        if (words.length) {
          var hay = searchTexts[idx];
          for (var k = 0; k < words.length; k += 1) {
            if (hay.indexOf(words[k]) < 0) { return false; }
          }
        }
        return true;
      });
    }

    function formatShortDate(iso) {
      if (!iso) { return "—"; }
      return iso.length >= 10 ? iso.slice(5, 10) : iso;
    }

    function buildRow(entry) {
      var li = el("li", "feed-row");
      var shown = entryDisplay(entry);
      var url = entry[3] || "";
      var titleNode;
      if (SAFE_URL.test(url)) {
        titleNode = el("a", "feed-title", shown.primary);
        titleNode.href = url;
        titleNode.target = "_blank";
        titleNode.rel = "noopener noreferrer";
      } else {
        titleNode = el("span", "feed-title feed-title-plain", shown.primary);
        titleNode.title = tr("unsupported");
      }
      li.appendChild(titleNode);
      if (shown.subtitle) {
        li.appendChild(el("div", "feed-subtitle", shown.subtitle));
      }
      var meta = el("div", "feed-meta");
      var origin = el("span", "meta-origin");
      var src = sources[entry[5]];
      var srcType = src[3] || "company";
      var hasIcon = Boolean(src[4]);
      var srcLink = el("a", "meta-source");
      srcLink.href = "./sources/" + src[2];
      var letter = monogramInitial(src[1]);
      if (hasIcon) {
        var icon = el("img", "source-icon");
        icon.src = iconsPrefix + src[0] + ".png";
        icon.width = 16;
        icon.height = 16;
        icon.alt = "";
        icon.loading = "lazy";
        icon.decoding = "async";
        icon.setAttribute("data-monogram", letter);
        srcLink.appendChild(icon);
      } else {
        srcLink.appendChild(makeMonogram(letter, false));
      }
      srcLink.appendChild(el("span", "", src[1]));
      origin.appendChild(srcLink);

      var badgeLabel = srcType === "individual" ? tr("typeBadgeIndividual") : tr("typeBadgeCompany");
      var typeBadge = el("button", "type-badge" + (state.type === srcType ? " is-active" : ""), badgeLabel);
      typeBadge.type = "button";
      typeBadge.setAttribute("data-type-badge", srcType);
      origin.appendChild(typeBadge);

      origin.appendChild(el("span", "meta-sep", "·"));
      if (entry[4]) {
        var timeNode = el("time", "", formatShortDate(entry[4]));
        timeNode.dateTime = entry[4];
        timeNode.title = entry[4];
        origin.appendChild(timeNode);
      } else {
        origin.appendChild(el("span", "", "—"));
      }
      meta.appendChild(origin);
      if (entry[6].length) {
        var tagWrap = el("div", "feed-tags");
        tagWrap.setAttribute("aria-label", tr("topics"));
        entry[6].forEach(function (tIdx) {
          var canon = tags[tIdx][0];
          var label = LANG === "en" ? tags[tIdx][1] : canon;
          var btn = el("button", "tag-pill" + (state.tags.indexOf(tIdx) >= 0 ? " is-active" : ""), label);
          btn.type = "button";
          btn.setAttribute("data-tag", canon);
          btn.addEventListener("click", function () { toggleTag(tIdx); });
          tagWrap.appendChild(btn);
        });
        meta.appendChild(tagWrap);
      }
      li.appendChild(meta);
      return li;
    }

    function appendBatch() {
      if (!data || renderedCount >= matched.length) {
        updateFooter();
        return;
      }
      var end = Math.min(renderedCount + BATCH_SIZE, matched.length);
      var lastGroup = feedList.lastElementChild && feedList.lastElementChild.classList.contains("date-group")
        ? feedList.lastElementChild : null;
      var lastDate = lastGroup ? lastGroup.getAttribute("data-date") : null;
      var currentOl = lastGroup ? lastGroup.querySelector(".feed-rows") : null;
      var frag = document.createDocumentFragment();

      for (var i = renderedCount; i < end; i += 1) {
        var entry = matched[i];
        var dateKey = entry[4] || "__undated__";
        if (dateKey !== lastDate || !currentOl) {
          var section = el("section", "date-group");
          section.setAttribute("data-date", dateKey);
          section.appendChild(el("h2", "date-heading", entry[4] || tr("undated")));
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
    }

    function updateFooter() {
      var total = matched.length;
      var left = Math.max(0, total - renderedCount);
      if (loadMoreBtn) {
        loadMoreBtn.hidden = left === 0;
        loadMoreBtn.textContent = left > 0 ? tr("loadNextLeft", { left: left }) : tr("loadNext");
      }
      if (feedEnd) {
        feedEnd.hidden = !(total > 0 && left === 0);
        feedEnd.textContent = tr("endOfFeed", { total: total });
      }
      if (drawerApply) {
        drawerApply.textContent = tr("showResults", { count: total });
      }
    }

    function updateControlsState() {
      var activeCount = state.tags.length + (state.domain ? 1 : 0) + (state.source ? 1 : 0) + (state.type ? 1 : 0);
      if (mobileTagsBadge) {
        mobileTagsBadge.hidden = activeCount === 0;
        mobileTagsBadge.textContent = String(activeCount);
      }
      var allBtn = document.getElementById("sidebar-all");
      if (allBtn) { allBtn.classList.toggle("is-active", !hasActiveFilters()); }

      var typeBtns = document.querySelectorAll("[data-type-btn]");
      for (var t = 0; t < typeBtns.length; t += 1) {
        var tVal = typeBtns[t].getAttribute("data-type-btn") || "";
        var tActive = tVal === state.type;
        typeBtns[t].classList.toggle("is-active", tActive);
        typeBtns[t].setAttribute("aria-pressed", tActive ? "true" : "false");
      }

      var typeBadges = feedList ? feedList.querySelectorAll("[data-type-badge]") : [];
      for (var b = 0; b < typeBadges.length; b += 1) {
        var bVal = typeBadges[b].getAttribute("data-type-badge") || "";
        typeBadges[b].classList.toggle("is-active", Boolean(state.type) && bVal === state.type);
      }

      var dBtns = document.querySelectorAll("[data-domain-btn]");
      for (var i = 0; i < dBtns.length; i += 1) {
        var dId = dBtns[i].getAttribute("data-domain-btn");
        var isActive = dId === "" ? !state.domain && !state.tags.length : dId === state.domain;
        dBtns[i].classList.toggle("is-active", isActive);
      }
      var tBtns = document.querySelectorAll("[data-tag-btn]");
      for (var j = 0; j < tBtns.length; j += 1) {
        var canon = tBtns[j].getAttribute("data-tag-btn");
        var idx = tagIndexByCanon[canon];
        tBtns[j].classList.toggle("is-active", state.tags.indexOf(idx) >= 0);
      }
      if (state.domain) {
        var grp = document.querySelector('.domain-group[data-domain="' + state.domain + '"]');
        if (grp) { grp.classList.add("is-open"); }
      }
      renderActiveBar();
    }

    function renderActiveBar() {
      if (!activeBar) { return; }
      if (!hasActiveFilters()) {
        activeBar.hidden = true;
        clear(activeBar);
        return;
      }
      activeBar.hidden = false;
      clear(activeBar);

      function addPill(text, onRemove) {
        var btn = el("button", "filter-pill", text + " ×");
        btn.type = "button";
        btn.addEventListener("click", onRemove);
        activeBar.appendChild(btn);
      }

      if (state.q) {
        addPill(tr("filterSearch", { q: state.q }), function () {
          state.q = "";
          setSearchInputs("");
          applyFilters();
        });
      }
      if (state.type) {
        var tName = state.type === "individual" ? tr("typeIndividual") : tr("typeCompany");
        addPill(tr("filterType", { name: tName }), function () {
          state.type = "";
          applyFilters();
        });
      }
      if (state.domain && domainById[state.domain]) {
        var d = domainById[state.domain];
        addPill(LANG === "en" ? d.en : d.zh, function () {
          state.domain = "";
          applyFilters();
        });
      }
      state.tags.forEach(function (tIdx) {
        var label = LANG === "en" ? tags[tIdx][1] : tags[tIdx][0];
        addPill(label, function () { toggleTag(tIdx); });
      });
      if (state.source && sourceById[state.source]) {
        addPill(tr("filterSource", { name: sourceById[state.source][1] }), function () {
          state.source = "";
          applyFilters();
        });
      }
      activeBar.appendChild(el("span", "filter-count", tr("shownCount", {
        shown: Math.min(renderedCount, matched.length),
        total: matched.length
      })));
      var clearBtn = el("button", "filter-clear", tr("clearFilters"));
      clearBtn.type = "button";
      clearBtn.addEventListener("click", resetFilters);
      activeBar.appendChild(clearBtn);
    }

    function applyFilters() {
      syncUrl();
      matched = computeMatches();
      focusIndex = -1;
      clear(feedList);
      renderedCount = 0;
      if (!matched.length) {
        feedList.appendChild(el("p", "empty-state", tr("emptyMatch")));
        updateFooter();
      } else {
        appendBatch();
      }
      updateControlsState();
    }

    function toggleTag(tIdx) {
      if (tIdx < 0) { return; }
      var pos = state.tags.indexOf(tIdx);
      if (pos >= 0) { state.tags.splice(pos, 1); } else { state.tags.push(tIdx); }
      applyFilters();
    }

    function selectDomain(dId) {
      state.domain = state.domain === dId ? "" : dId;
      applyFilters();
    }

    function selectType(nextType) {
      var resolved = resolveSourceType(nextType);
      state.type = state.type === resolved ? "" : resolved;
      applyFilters();
    }

    function setTypeExact(nextType) {
      var resolved = resolveSourceType(nextType);
      if (state.type === resolved) { return; }
      state.type = resolved;
      applyFilters();
    }

    function resetFilters() {
      state = { q: "", type: "", domain: "", tags: [], source: "" };
      setSearchInputs("");
      applyFilters();
    }

    function openDrawer() {
      if (!drawer) { return; }
      drawer.hidden = false;
      document.body.classList.add("drawer-open");
    }

    function closeDrawer() {
      if (!drawer) { return; }
      drawer.hidden = true;
      document.body.classList.remove("drawer-open");
    }

    function moveFocus(delta) {
      var rows = feedList.querySelectorAll(".feed-row");
      if (!rows.length) { return; }
      if (focusIndex >= 0 && rows[focusIndex]) {
        rows[focusIndex].classList.remove("is-focused");
      }
      focusIndex = focusIndex < 0
        ? (delta > 0 ? 0 : rows.length - 1)
        : Math.max(0, Math.min(rows.length - 1, focusIndex + delta));
      var target = rows[focusIndex];
      target.classList.add("is-focused");
      if (target.scrollIntoView) {
        target.scrollIntoView({ block: "nearest" });
      }
    }

    function bindUi() {
      function onSearchInput(e) {
        state.q = e.target.value;
        setSearchInputs(state.q);
        if (data) { applyFilters(); }
      }
      if (searchDesktop) { searchDesktop.addEventListener("input", onSearchInput); }
      if (searchMobile) { searchMobile.addEventListener("input", onSearchInput); }

      var allBtn = document.getElementById("sidebar-all");
      if (allBtn) { allBtn.addEventListener("click", resetFilters); }

      var toggles = document.querySelectorAll(".domain-toggle");
      for (var i = 0; i < toggles.length; i += 1) {
        toggles[i].addEventListener("click", function () {
          var group = this.closest(".domain-group");
          if (group) {
            var open = group.classList.toggle("is-open");
            this.setAttribute("aria-expanded", open ? "true" : "false");
          }
        });
      }

      var typeBtns = document.querySelectorAll("[data-type-btn]");
      for (var t = 0; t < typeBtns.length; t += 1) {
        typeBtns[t].addEventListener("click", function () {
          if (!data) { return; }
          setTypeExact(this.getAttribute("data-type-btn") || "");
        });
      }

      var dBtns = document.querySelectorAll("[data-domain-btn]");
      for (var j = 0; j < dBtns.length; j += 1) {
        dBtns[j].addEventListener("click", function () {
          var id = this.getAttribute("data-domain-btn");
          if (!data) { return; }
          if (!id) { resetFilters(); } else { selectDomain(id); }
        });
      }

      var tBtns = document.querySelectorAll("[data-tag-btn]");
      for (var k = 0; k < tBtns.length; k += 1) {
        tBtns[k].addEventListener("click", function () {
          if (!data) { return; }
          var canon = this.getAttribute("data-tag-btn");
          var idx = tagIndexByCanon[canon];
          if (idx !== undefined) { toggleTag(idx); }
        });
      }

      feedList.addEventListener("click", function (e) {
        if (!data || !e.target || !e.target.closest) { return; }
        var badge = e.target.closest("[data-type-badge]");
        if (badge) {
          e.preventDefault();
          selectType(badge.getAttribute("data-type-badge") || "");
          return;
        }
        var pill = e.target.closest("a.tag-pill[data-tag]");
        if (!pill) { return; }
        e.preventDefault();
        var canon = pill.getAttribute("data-tag");
        var idx = tagIndexByCanon[canon];
        if (idx !== undefined) { toggleTag(idx); }
      });

      if (loadMoreBtn) {
        loadMoreBtn.addEventListener("click", function () {
          appendBatch();
          if (hasActiveFilters()) { renderActiveBar(); }
        });
      }
      if (mobileTagsBtn) { mobileTagsBtn.addEventListener("click", openDrawer); }
      if (drawerBackdrop) { drawerBackdrop.addEventListener("click", closeDrawer); }
      if (drawerClose) { drawerClose.addEventListener("click", closeDrawer); }
      if (drawerApply) { drawerApply.addEventListener("click", closeDrawer); }
      if (drawerClear) { drawerClear.addEventListener("click", resetFilters); }

      document.addEventListener("keydown", function (e) {
        var tag = e.target && e.target.tagName ? e.target.tagName.toUpperCase() : "";
        var typing = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
        if (e.key === "Escape") {
          if (drawer && !drawer.hidden) { closeDrawer(); return; }
          if (typing && e.target.blur) { e.target.blur(); return; }
          if (hasActiveFilters()) { resetFilters(); return; }
          if (focusIndex >= 0) {
            var rows = feedList.querySelectorAll(".feed-row");
            if (rows[focusIndex]) { rows[focusIndex].classList.remove("is-focused"); }
            focusIndex = -1;
          }
          return;
        }
        if (typing || e.metaKey || e.ctrlKey || e.altKey) { return; }
        if (e.key === "/") {
          e.preventDefault();
          var input = (searchDesktop && searchDesktop.offsetParent !== null)
            ? searchDesktop : (searchMobile || searchDesktop);
          if (input) { input.focus(); input.select(); }
        } else if (e.key === "j") {
          moveFocus(1);
        } else if (e.key === "k") {
          moveFocus(-1);
        } else if ((e.key === "Enter" || e.key === "o") && focusIndex >= 0) {
          var focused = feedList.querySelectorAll(".feed-row")[focusIndex];
          var link = focused ? focused.querySelector("a.feed-title[href]") : null;
          if (link && SAFE_URL.test(link.href)) {
            window.open(link.href, "_blank", "noopener,noreferrer");
          }
        }
      });

      if (sentinel && typeof IntersectionObserver === "function") {
        var observer = new IntersectionObserver(function (items) {
          if (items.some(function (it) { return it.isIntersecting; })) {
            if (data && renderedCount < matched.length) {
              appendBatch();
              if (hasActiveFilters()) { renderActiveBar(); }
            }
          }
        }, { rootMargin: "320px 0px" });
        observer.observe(sentinel);
      }
    }

    function hydrate(payload) {
      data = payload;
      sources = payload.sources || [];
      domains = payload.domains || [];
      tags = payload.tags || [];
      entries = payload.entries || [];
      sources.forEach(function (s) { sourceById[s[0]] = s; });
      tags.forEach(function (row, idx) {
        tagIndexByCanon[row[0]] = idx;
        tagIndexByFold[norm(row[0])] = idx;
        if (row[1]) { tagIndexByFold[norm(row[1])] = idx; }
        if (TAG_EN[row[0]]) { tagIndexByFold[norm(TAG_EN[row[0]])] = idx; }
      });
      var tagDomains = {};
      domains.forEach(function (d) {
        domainById[d.id] = d;
        var set = {};
        (d.tags || []).forEach(function (tIdx) {
          set[tIdx] = true;
          tagDomains[tIdx] = (tagDomains[tIdx] || "") + " " + d.zh + " " + d.en;
        });
        domainTagSets[d.id] = set;
      });
      searchTexts = entries.map(function (entry) {
        var tText = entry[6].map(function (i) {
          return tags[i][0] + " " + tags[i][1] + " " + (tagDomains[i] || "");
        }).join(" ");
        return norm([
          entry[0], entry[1], entry[2],
          sources[entry[5]] ? sources[entry[5]][1] : "",
          tText
        ].join(" "));
      });

      state = readUrlState();
      setSearchInputs(state.q);
      if (hasActiveFilters()) {
        applyFilters();
      } else {
        matched = entries;
        renderedCount = Math.min(initialCount, matched.length);
        updateControlsState();
        updateFooter();
        syncLangSwitch();
      }
    }

    bindUi();
    fetch(indexUrl).then(function (resp) {
      if (!resp.ok) { throw new Error("HTTP " + resp.status); }
      return resp.json();
    }).then(hydrate).catch(function (err) {
      if (feedEnd) {
        feedEnd.hidden = false;
        feedEnd.textContent = tr("loadError") + err.message;
      }
    });
  }

  /* ---- Subscribe & AI Hub ---- */
  function initSubscribe() {
    var app = document.getElementById("subscribe-app");
    if (!app) { return; }
    var dataNode = document.getElementById("subscribe-data");
    if (!dataNode) { return; }

    var manifest;
    try {
      manifest = JSON.parse(dataNode.textContent || "{}");
    } catch (e) {
      return;
    }
    var links = manifest.links || {};
    var domains = manifest.domains || [];
    var domainById = {};
    domains.forEach(function (d) { domainById[d.id] = d; });

    function flashCopied(btn, ok) {
      var orig = btn.getAttribute("data-label-orig") || btn.textContent || "";
      if (!btn.getAttribute("data-label-orig")) {
        btn.setAttribute("data-label-orig", orig);
      }
      if (btn._copyTimer) { clearTimeout(btn._copyTimer); }
      btn.textContent = ok ? tr("copiedBtn") : tr("copyFailed");
      btn.classList.toggle("is-copied", Boolean(ok));
      btn._copyTimer = setTimeout(function () {
        btn.textContent = orig;
        btn.classList.remove("is-copied");
        btn._copyTimer = null;
      }, 1800);
    }

    function fallbackCopy(text) {
      if (!document.createElement || !document.body || !document.execCommand) {
        return false;
      }
      var area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      var ok = false;
      try { ok = Boolean(document.execCommand("copy")); } catch (e) { ok = false; }
      document.body.removeChild(area);
      return ok;
    }

    function copyText(text, btn) {
      if (typeof navigator !== "undefined" && navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(
          function () { flashCopied(btn, true); },
          function () { flashCopied(btn, fallbackCopy(text)); }
        );
        return;
      }
      flashCopied(btn, fallbackCopy(text));
    }

    app.addEventListener("click", function (e) {
      var target = e && e.target && e.target.closest ? e.target.closest("[data-copy-text]") : null;
      if (!target) { return; }
      var text = target.getAttribute("data-copy-text") || "";
      copyText(text, target);
    });

    /* ---- Interactive AI Prompt Builder ---- */
    var promptOutput = document.getElementById("prompt-output");
    var promptSummary = document.getElementById("prompt-summary");
    var promptCopyBtn = document.getElementById("prompt-copy-btn");
    var promptDomainBtns = app.querySelectorAll("[data-prompt-domain]");
    var promptFmtBtns = app.querySelectorAll("[data-prompt-format]");
    var pickedDomains = [];
    var promptFmt = "md";

    function orderedPickedDomains() {
      return domains.filter(function (d) { return pickedDomains.indexOf(d.id) >= 0; });
    }

    function buildPromptText() {
      var llms = links["meta-llms"] ? links["meta-llms"].url : "";
      var fresh = links["digest-fresh"] ? links["digest-fresh"].url : "";
      var fmtName = promptFmt === "json" ? "JSON" : "Markdown";
      var chosen = orderedPickedDomains();

      if (!chosen.length) {
        var winId = "digest-window-48h-" + promptFmt;
        var winUrl = links[winId] ? links[winId].url : "";
        if (LANG === "en") {
          return [
            "Generate a daily Engineering Blogs briefing at 10:30 Asia/Shanghai:",
            "1. Read the agent index first: " + llms,
            '2. Check freshness at ' + fresh + ' — if snapshot_id matches your last run, reply "No new posts" and stop.',
            "3. Fetch the last 48 hours digest (" + fmtName + "): " + winUrl,
            "4. Skip any post whose canonical URL (id) you already reported, pick up to 8 high-signal posts, and list: title, source, a short takeaway (note: editor notes in the feed are in Chinese), and link.",
            "5. Never fetch /data/entries.json (full browser positional index, ~340k tokens)."
          ].join("\n");
        }
        return [
          "请每天北京时间 10:30 为我生成「工程博客聚合」每日技术简报：",
          "1. 先打开说明文件：" + llms,
          "2. 检查新鲜度：" + fresh + " ；若 snapshot_id 与上次相同，直接回复「今日无新文章」并结束。",
          "3. 读取最近 48 小时摘要（" + fmtName + "）：" + winUrl,
          "4. 仅挑选文章规范链接（id）不在你已推送记录中的新文章，精选不超过 8 篇，逐条输出：中文标题、来源、一句话编辑理由、原文链接。",
          "5. 不要读取 /data/entries.json（浏览器全量位置数组，约 34 万 token）。"
        ].join("\n");
      }

      var names = chosen.map(function (d) { return LANG === "en" ? d.en : d.zh; });
      var lines = chosen.map(function (d) {
        var lid = "digest-domain-" + d.id + "-7d-" + promptFmt;
        var url = links[lid] ? links[lid].url : "";
        return "   - " + (LANG === "en" ? d.en : d.zh) + ": " + url;
      });
      if (LANG === "en") {
        return [
          "Generate a daily Engineering Blogs briefing at 10:30 Asia/Shanghai (Topics: " + names.join(", ") + "):",
          "1. Read the agent index first: " + llms,
          '2. Check freshness at ' + fresh + ' — if snapshot_id matches your last run, reply "No new posts" and stop.',
          "3. Fetch these 7-day domain digests (" + fmtName + "):",
          lines.join("\n"),
          "4. Merge and deduplicate by canonical article URL (id), skip previously reported items, pick up to 8 high-signal posts, and list: title, source, a short takeaway (note: editor notes are in Chinese), and link.",
          "5. Never fetch /data/entries.json (full browser positional index, ~340k tokens)."
        ].join("\n");
      }
      return [
        "请每天北京时间 10:30 为我生成「工程博客聚合」定向技术简报（关注领域：" + names.join("、") + "）：",
        "1. 先打开说明文件：" + llms,
        "2. 检查新鲜度：" + fresh + " ；若 snapshot_id 与上次相同，直接回复「今日无新文章」并结束。",
        "3. 分别读取以下领域 7 天摘要（" + fmtName + "）：",
        lines.join("\n"),
        "4. 合并多份结果并按文章规范链接（id）去重，跳过已推送记录，精选不超过 8 篇，逐条输出：中文标题、来源、一句话编辑理由、原文链接。",
        "5. 不要读取 /data/entries.json（浏览器全量位置数组，约 34 万 token）。"
      ].join("\n");
    }

    function renderPrompt() {
      var fmtName = promptFmt === "json" ? "JSON" : "Markdown";
      for (var i = 0; i < promptDomainBtns.length; i += 1) {
        var dId = promptDomainBtns[i].getAttribute("data-prompt-domain") || "";
        var active = dId === "" ? pickedDomains.length === 0 : pickedDomains.indexOf(dId) >= 0;
        promptDomainBtns[i].classList.toggle("is-active", active);
        promptDomainBtns[i].setAttribute("aria-pressed", active ? "true" : "false");
      }
      for (var j = 0; j < promptFmtBtns.length; j += 1) {
        var fVal = promptFmtBtns[j].getAttribute("data-prompt-format") || "";
        var fActive = fVal === promptFmt;
        promptFmtBtns[j].classList.toggle("is-active", fActive);
        promptFmtBtns[j].setAttribute("aria-pressed", fActive ? "true" : "false");
      }
      var text = buildPromptText();
      if (promptOutput) {
        promptOutput.value = text;
        promptOutput.textContent = text;
      }
      if (promptCopyBtn) {
        promptCopyBtn.setAttribute("data-copy-text", text);
      }
      if (promptSummary) {
        promptSummary.textContent = pickedDomains.length
          ? tr("promptSummaryDomains", { count: pickedDomains.length, fmt: fmtName })
          : tr("promptSummaryAll", { fmt: fmtName });
      }
    }

    for (var p = 0; p < promptDomainBtns.length; p += 1) {
      promptDomainBtns[p].addEventListener("click", function () {
        var dId = this.getAttribute("data-prompt-domain") || "";
        if (!dId) {
          pickedDomains = [];
        } else {
          var pos = pickedDomains.indexOf(dId);
          if (pos >= 0) { pickedDomains.splice(pos, 1); } else { pickedDomains.push(dId); }
        }
        renderPrompt();
      });
    }
    for (var q = 0; q < promptFmtBtns.length; q += 1) {
      promptFmtBtns[q].addEventListener("click", function () {
        promptFmt = this.getAttribute("data-prompt-format") === "json" ? "json" : "md";
        renderPrompt();
      });
    }

    /* ---- Interactive Custom Feed Builder ---- */
    var scopeBtns = app.querySelectorAll("[data-builder-scope]");
    var fmtBtns = app.querySelectorAll("[data-builder-format]");
    var langBtns = app.querySelectorAll("[data-builder-lang]");
    var builderUrl = document.getElementById("builder-url");
    var builderLabel = document.getElementById("builder-label");
    var builderMime = document.getElementById("builder-mime");
    var builderHint = document.getElementById("builder-hint");
    var builderNote = document.getElementById("builder-note");
    var builderLangNote = document.getElementById("builder-lang-note");
    var builderCopyBtn = document.getElementById("builder-copy-btn");
    var builderOpenLink = document.getElementById("builder-open-link");

    var bScope = "all";
    var bFormat = "rss";
    var bLang = LANG;

    var HINT_KEYS = {
      rss: "builderHintRss",
      atom: "builderHintAtom",
      json_feed: "builderHintJsonFeed",
      digest_md: "builderHintDigestMd",
      digest_json: "builderHintDigestJson"
    };

    function formatSupportedForScope(scope, fmt) {
      if (scope === "all") { return true; }
      if (scope === "company" || scope === "individual") {
        return fmt === "rss" || fmt === "json_feed";
      }
      return fmt !== "atom";
    }

    function resolveBuilder(scope, fmt, lang) {
      if (scope === "all") {
        if (fmt === "rss") { return { id: "feed-rss-" + lang, eff: "rss", usesLang: true, fallback: "" }; }
        if (fmt === "atom") { return { id: "feed-atom-" + lang, eff: "atom", usesLang: true, fallback: "" }; }
        if (fmt === "json_feed") { return { id: "feed-json-" + lang, eff: "json_feed", usesLang: true, fallback: "" }; }
        if (fmt === "digest_md") { return { id: "digest-window-48h-md", eff: "digest_md", usesLang: false, fallback: "" }; }
        return { id: "digest-window-48h-json", eff: "digest_json", usesLang: false, fallback: "" };
      }
      if (scope === "company" || scope === "individual") {
        if (fmt === "rss") { return { id: "feed-rss-" + lang + "-type-" + scope, eff: "rss", usesLang: true, fallback: "" }; }
        if (fmt === "json_feed") { return { id: "feed-json-" + lang + "-type-" + scope, eff: "json_feed", usesLang: true, fallback: "" }; }
        if (fmt === "atom") {
          return { id: "feed-rss-" + lang + "-type-" + scope, eff: "rss", usesLang: true, fallback: "builderFallbackAtom" };
        }
        var dId = fmt === "digest_md" ? "digest-window-48h-md" : "digest-window-48h-json";
        return { id: dId, eff: fmt, usesLang: false, fallback: "builderFallbackTypeDigest" };
      }
      if (fmt === "rss") { return { id: "feed-rss-" + lang + "-domain-" + scope, eff: "rss", usesLang: true, fallback: "" }; }
      if (fmt === "json_feed") { return { id: "feed-json-" + lang + "-domain-" + scope, eff: "json_feed", usesLang: true, fallback: "" }; }
      if (fmt === "digest_md") { return { id: "digest-domain-" + scope + "-7d-md", eff: "digest_md", usesLang: false, fallback: "" }; }
      if (fmt === "digest_json") { return { id: "digest-domain-" + scope + "-7d-json", eff: "digest_json", usesLang: false, fallback: "" }; }
      return { id: "feed-rss-" + lang + "-domain-" + scope, eff: "rss", usesLang: true, fallback: "builderFallbackAtom" };
    }

    function renderBuilder() {
      var res = resolveBuilder(bScope, bFormat, bLang);
      var item = links[res.id];
      if (!item) { return; }

      for (var i = 0; i < scopeBtns.length; i += 1) {
        var sVal = scopeBtns[i].getAttribute("data-builder-scope") || "";
        var sAct = sVal === bScope;
        scopeBtns[i].classList.toggle("is-active", sAct);
        scopeBtns[i].setAttribute("aria-pressed", sAct ? "true" : "false");
      }
      for (var j = 0; j < fmtBtns.length; j += 1) {
        var fVal = fmtBtns[j].getAttribute("data-builder-format") || "";
        var fAct = fVal === bFormat;
        fmtBtns[j].classList.toggle("is-active", fAct);
        fmtBtns[j].classList.toggle("is-muted", !formatSupportedForScope(bScope, fVal));
        fmtBtns[j].setAttribute("aria-pressed", fAct ? "true" : "false");
      }
      for (var k = 0; k < langBtns.length; k += 1) {
        var lVal = langBtns[k].getAttribute("data-builder-lang") || "";
        var lAct = lVal === bLang;
        langBtns[k].classList.toggle("is-active", lAct);
        langBtns[k].classList.toggle("is-muted", !res.usesLang);
        langBtns[k].setAttribute("aria-pressed", lAct ? "true" : "false");
      }

      if (builderLangNote) { builderLangNote.hidden = res.usesLang; }
      if (builderUrl) { builderUrl.textContent = item.url; }
      if (builderLabel) { builderLabel.textContent = LANG === "en" ? item.label_en : item.label_zh; }
      if (builderMime) { builderMime.textContent = item.media_type; }
      if (builderCopyBtn) { builderCopyBtn.setAttribute("data-copy-text", item.url); }
      if (builderOpenLink && SAFE_URL.test(item.url)) { builderOpenLink.href = item.url; }
      if (builderHint) { builderHint.textContent = tr(HINT_KEYS[res.eff] || "builderHintRss"); }
      if (builderNote) {
        builderNote.hidden = !res.fallback;
        builderNote.textContent = res.fallback ? tr(res.fallback) : "";
      }
    }

    for (var s = 0; s < scopeBtns.length; s += 1) {
      scopeBtns[s].addEventListener("click", function () {
        bScope = this.getAttribute("data-builder-scope") || "all";
        renderBuilder();
      });
    }
    for (var f = 0; f < fmtBtns.length; f += 1) {
      fmtBtns[f].addEventListener("click", function () {
        bFormat = this.getAttribute("data-builder-format") || "rss";
        renderBuilder();
      });
    }
    for (var l = 0; l < langBtns.length; l += 1) {
      langBtns[l].addEventListener("click", function () {
        bLang = this.getAttribute("data-builder-lang") === "en" ? "en" : "zh";
        renderBuilder();
      });
    }

    renderPrompt();
    renderBuilder();
  }

  initTheme();
  initSources();
  initFeed();
  initSubscribe();
})();
