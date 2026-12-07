(function () {
  "use strict";

  var BATCH_SIZE = 40;
  var SAFE_URL = /^https?:\/\//i;
  var TAG_EN = {"分布式系统":"Distributed Systems","微服务":"Microservices","事件驱动":"Event-Driven","API设计":"API Design","系统设计":"System Design","缓存":"Caching","并发编程":"Concurrency","实时通信":"Realtime","数据库":"Databases","PostgreSQL":"PostgreSQL","MySQL":"MySQL","SQL":"SQL","Redis":"Redis","数据工程":"Data Engineering","流处理":"Stream Processing","搜索与索引":"Search & Indexing","Kubernetes":"Kubernetes","Docker":"Docker","AWS":"AWS","Serverless":"Serverless","Linux":"Linux","网络与协议":"Networking","平台工程":"Platform Engineering","SRE":"SRE","性能优化":"Performance","可观测性":"Observability","事故复盘":"Incident Review","调试":"Debugging","容量与高可用":"Capacity & HA","AI工程":"AI Engineering","AI Agent":"AI Agent","LLM":"LLM","机器学习":"Machine Learning","推荐系统":"Recommendations","Go":"Go","Rust":"Rust","Python":"Python","Java":"Java","Ruby":"Ruby","JavaScript":"JavaScript","TypeScript":"TypeScript","C/C++":"C/C++","编译器与运行时":"Compilers & Runtimes","类型系统":"Type Systems","函数式编程":"Functional Programming","前端工程":"Frontend","React":"React","CSS":"CSS","Web性能":"Web Performance","iOS":"iOS","Android":"Android","CI/CD":"CI/CD","测试工程":"Testing","构建与工具链":"Build & Tooling","Git":"Git","软件工程":"Software Engineering","安全":"Security","权限与认证":"Auth & Access"};
  var UI = {"zh":{"themeToDark":"夜间","themeToLight":"日间","allPosts":"全部文章","clearFilters":"清除","showResults":"查看结果 ({count})","filterSearch":"搜索：{q}","filterSource":"来源：{name}","filterType":"类型：{name}","typeCompany":"公司团队","typeIndividual":"个人博客","typeBadgeCompany":"公司","typeBadgeIndividual":"个人","shownCount":"显示 {shown} / {total} 篇","loadNext":"加载下一批","loadNextLeft":"加载下一批（剩余 {left} 篇）","endOfFeed":"已展示全部 {total} 篇文章","emptyMatch":"没有找到匹配的文章，试试放宽筛选条件。","undated":"更早","loadError":"文章索引加载失败：","topics":"主题标签","unsupported":"不支持的链接协议"},"en":{"themeToDark":"Dark","themeToLight":"Light","allPosts":"All posts","clearFilters":"Clear","showResults":"Show results ({count})","filterSearch":"Search: {q}","filterSource":"Source: {name}","filterType":"Type: {name}","typeCompany":"Teams","typeIndividual":"Indie","typeBadgeCompany":"Team","typeBadgeIndividual":"Indie","shownCount":"Showing {shown} / {total}","loadNext":"Load next batch","loadNextLeft":"Load next batch ({left} left)","endOfFeed":"End of feed · {total} posts","emptyMatch":"No matching posts. Try clearing some filters.","undated":"Undated","loadError":"Failed to load feed index: ","topics":"Topics","unsupported":"Unsupported link"}};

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

  initTheme();
  initSources();
  initFeed();
})();
