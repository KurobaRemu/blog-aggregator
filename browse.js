(function () {
  "use strict";

  var PAGE_SIZE = 100;
  var HOT_LIMIT = 12;
  var FLAG_BACKFILL = 1;
  var FLAG_PENDING = 2;
  var FLAG_KEEP = 4;
  var SAFE_URL = /^https?:\/\//i;

  var form = document.getElementById("browse-form");
  var fields = {
    q: document.getElementById("browse-q"),
    tag: document.getElementById("browse-tag"),
    category: document.getElementById("browse-category"),
    source: document.getElementById("browse-source"),
    backfill: document.getElementById("browse-backfill"),
    status: document.getElementById("browse-status")
  };
  var statusBar = document.getElementById("browse-status-bar");
  var results = document.getElementById("browse-results");
  var moreButton = document.getElementById("browse-more");
  var resetButton = document.getElementById("browse-reset");

  var sources = [];
  var tags = [];
  var categories = [];
  var entries = [];
  var searchTexts = [];
  var currentMatched = [];
  var visibleCount = 0;

  function normalize(value) {
    return String(value || "").trim().split(/\s+/).filter(Boolean).join(" ").toLowerCase();
  }

  function element(tag, className, text) {
    var node = document.createElement(tag);
    if (className) { node.className = className; }
    if (text !== undefined) { node.textContent = text; }
    return node;
  }

  function clear(node) {
    while (node.firstChild) { node.removeChild(node.firstChild); }
  }

  function decodeName(value, table) {
    var label = normalize(value);
    if (!label) { return ""; }
    for (var index = 0; index < table.length; index += 1) {
      if (normalize(table[index][0]) === label) { return table[index][0]; }
    }
    if (/[;,]/.test(value)) {
      return value.split(/[;,]/).map(function (part) {
        var norm = normalize(part);
        if (!norm) { return ""; }
        return decodeName(part, table) || part.trim();
      }).filter(Boolean).join(", ");
    }
    return String(value).trim();
  }

  function readUrlState() {
    var params = new URLSearchParams(window.location.search);
    return {
      q: params.get("q") || "",
      tag: params.get("tag") || "",
      category: params.get("category") || "",
      source: params.get("source") || "",
      status: params.get("status") || "all",
      backfill: params.has("backfill") ? params.get("backfill") === "1" : true
    };
  }

  function applyState(state) {
    fields.q.value = state.q;
    fields.tag.value = state.tag ? decodeName(state.tag, tags) : "";
    fields.category.value = state.category ? decodeName(state.category, categories) : "";
    fields.source.value = state.source;
    fields.status.value = ["all", "keep", "pending"].indexOf(state.status) >= 0
      ? state.status : "all";
    fields.backfill.checked = state.backfill;
  }

  function currentState() {
    return {
      q: fields.q.value,
      tag: fields.tag.value,
      category: fields.category.value,
      source: fields.source.value,
      status: fields.status.value,
      backfill: fields.backfill.checked
    };
  }

  function syncUrl(state) {
    var params = new URLSearchParams();
    if (state.q) { params.set("q", state.q); }
    if (state.tag) { params.set("tag", state.tag); }
    if (state.category) { params.set("category", state.category); }
    if (state.source) { params.set("source", state.source); }
    if (state.status !== "all") { params.set("status", state.status); }
    if (!state.backfill) { params.set("backfill", "0"); }
    var query = params.toString();
    window.history.replaceState(null, "", window.location.pathname +
      (query ? "?" + query : "") + window.location.hash);
  }

  function matchIndex(table, text) {
    var key = normalize(text);
    for (var index = 0; index < table.length; index += 1) {
      if (normalize(table[index][0]) === key) { return index; }
    }
    return -1;
  }

  function hasAll(indices, wanted) {
    for (var i = 0; i < wanted.length; i += 1) {
      if (indices.indexOf(wanted[i]) < 0) { return false; }
    }
    return true;
  }

  function matches(entry, entryIndex, state, tagWords, catWords) {
    if (!state.backfill && (entry[4] & FLAG_BACKFILL)) { return false; }
    if (state.status === "keep" && !(entry[4] & FLAG_KEEP)) { return false; }
    if (state.status === "pending" && !(entry[4] & FLAG_PENDING)) { return false; }
    if (state.source !== "" && sources[entry[3]][0] !== state.source) { return false; }
    if (!hasAll(entry[5], tagWords)) { return false; }
    if (!hasAll(entry[6], catWords)) { return false; }
    var q = normalize(state.q);
    if (!q) { return true; }
    var words = q.split(" ");
    var haystack = searchTexts[entryIndex];
    return words.every(function (word) { return haystack.indexOf(word) >= 0; });
  }

  function appendBadge(parent, className, text) {
    parent.appendChild(element("span", "badge " + className, text));
  }

  function appendChip(parent, className, text, onSelect) {
    var chip = element("button", className, text);
    chip.type = "button";
    chip.addEventListener("click", onSelect);
    parent.appendChild(chip);
  }

  function appendEntry(entry, list) {
    var item = element("li", "entry");
    var main = element("div", "entry-main");
    var url = entry[1];
    var title;
    if (SAFE_URL.test(url)) {
      title = element("a", "entry-title", entry[0]);
      title.href = url;
      title.rel = "noopener noreferrer";
    } else {
      title = element("span", "entry-title entry-title-plain", entry[0]);
      title.title = "不支持的链接协议";
    }
    main.appendChild(title);
    if (entry[4] & FLAG_BACKFILL) { appendBadge(main, "badge-backfill", "存量"); }
    if (entry[4] & FLAG_PENDING) { appendBadge(main, "badge-pending", "未判定"); }
    var topics = element("span", "topics");
    topics.setAttribute("aria-label", "主题");
    entry[5].forEach(function (index) {
      var name = tags[index][0];
      appendChip(topics, "topic", name, function () { setTag(name); });
    });
    if (entry[5].length) { main.appendChild(topics); }
    item.appendChild(main);

    var meta = element("div", "entry-meta");
    var source = element("a", "source-link", sources[entry[3]][1]);
    source.href = "./sources/" + sources[entry[3]][2];
    meta.appendChild(source);
    entry[6].forEach(function (index) {
      meta.appendChild(element("span", "sep", "·"));
      var name = categories[index][0];
      var link = element("a", "category-link", name);
      link.href = "./browse.html?category=" + encodeURIComponent(name);
      link.addEventListener("click", function (event) {
        event.preventDefault();
        setCategory(name);
      });
      meta.appendChild(link);
    });
    meta.appendChild(element("span", "sep", "·"));
    if (entry[2]) {
      var time = element("time", "published", entry[2]);
      time.dateTime = entry[2];
      meta.appendChild(time);
    } else {
      meta.appendChild(element("span", "published muted", "—"));
    }
    item.appendChild(meta);
    list.appendChild(item);
  }

  function appendBatch(matched, start) {
    var end = Math.min(start + PAGE_SIZE, matched.length);
    var fragment = document.createDocumentFragment();
    for (var index = start; index < end; index += 1) {
      appendEntry(matched[index], fragment);
    }
    results.appendChild(fragment);
    return end;
  }

  function wordsFor(value, table) {
    if (!normalize(value)) { return []; }
    var exact = matchIndex(table, value);
    if (exact >= 0) { return [exact]; }
    var parts = value.split(/[;,]/);
    var valid = [];
    for (var index = 0; index < parts.length; index += 1) {
      if (!normalize(parts[index])) { continue; }
      var found = matchIndex(table, parts[index]);
      if (found < 0) { return null; }
      valid.push(found);
    }
    return valid;
  }

  function matchedEntries(state, tagWords, catWords) {
    return entries.filter(function (entry, index) {
      return matches(entry, index, state, tagWords, catWords);
    });
  }

  function setStatus(total) {
    statusBar.textContent = total
      ? "共命中 " + total + " 条 / 已显示 " + visibleCount + " 条"
      : "无匹配条目，试试清除筛选条件。";
    moreButton.hidden = visibleCount >= total;
    moreButton.textContent = "加载更多（剩余 " + (total - visibleCount) + " 条）";
  }

  function render() {
    var state = currentState();
    syncUrl(state);
    var tagWords = wordsFor(state.tag, tags);
    var catWords = wordsFor(state.category, categories);
    currentMatched = tagWords === null || catWords === null
      ? [] : matchedEntries(state, tagWords, catWords);
    clear(results);
    visibleCount = appendBatch(currentMatched, 0);
    setStatus(currentMatched.length);
  }

  function setTag(name) {
    fields.tag.value = name === fields.tag.value ? "" : name;
    render();
  }

  function setCategory(name) {
    fields.category.value = name === fields.category.value ? "" : name;
    render();
  }

  function fillOptions() {
    var all = element("option", "", "全部来源");
    all.value = "";
    fields.source.appendChild(all);
    sources.forEach(function (source) {
      var option = element("option", "", source[1] + "（" + source[3] + "）");
      option.value = source[0];
      fields.source.appendChild(option);
    });
  }

  function fillNames(listId, chipId, table, setter) {
    var list = document.getElementById(listId);
    var chips = document.getElementById(chipId);
    table.forEach(function (row) {
      var option = element("option", "");
      option.value = row[0];
      list.appendChild(option);
    });
    table.slice(0, HOT_LIMIT).forEach(function (row) {
      appendChip(chips, "chip", row[0], function () { setter(row[0]); });
    });
  }

  function init(payload) {
    sources = payload.sources;
    tags = payload.tags;
    categories = payload.categories;
    entries = payload.entries;
    var counts = {};
    searchTexts = entries.map(function (entry) {
      counts[entry[3]] = (counts[entry[3]] || 0) + 1;
      return normalize([
        entry[0],
        sources[entry[3]][1],
        entry[5].map(function (index) { return tags[index][0]; }).join(" "),
        entry[6].map(function (index) { return categories[index][0]; }).join(" ")
      ].join(" "));
    });
    sources.forEach(function (source, index) {
      source.push(counts[index] || 0);
    });
    fillOptions();
    fillNames("browse-tag-list", "browse-tag-chips", tags, setTag);
    fillNames("browse-category-list", "browse-category-chips", categories, setCategory);
    applyState(readUrlState());
    form.addEventListener("submit", function (event) { event.preventDefault(); });
    form.addEventListener("input", render);
    form.addEventListener("change", render);
    resetButton.addEventListener("click", function () {
      applyState({ q: "", tag: "", category: "", source: "", status: "all", backfill: true });
      render();
    });
    moreButton.addEventListener("click", function () {
      visibleCount = appendBatch(currentMatched, visibleCount);
      setStatus(currentMatched.length);
    });
    render();
  }

  fetch("./browse-index.json").then(function (response) {
    if (!response.ok) { throw new Error("HTTP " + response.status); }
    return response.json();
  }).then(init).catch(function (error) {
    statusBar.textContent = "索引加载失败：" + error.message;
  });
})();
