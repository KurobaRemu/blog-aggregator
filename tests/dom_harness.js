class ClassList {
  constructor(node) { this.node = node; }
  _list() { return (this.node.className || "").split(/\s+/).filter(Boolean); }
  _save(arr) { this.node.className = arr.join(" "); }
  contains(cls) { return this._list().includes(cls); }
  add(cls) {
    const list = this._list();
    if (!list.includes(cls)) { list.push(cls); this._save(list); }
  }
  remove(cls) { this._save(this._list().filter((c) => c !== cls)); }
  toggle(cls, force) {
    const has = this.contains(cls);
    const next = force === undefined ? !has : Boolean(force);
    if (next) { this.add(cls); } else { this.remove(cls); }
    return next;
  }
}

class Node {
  constructor(tag) {
    this.tagName = tag.toUpperCase();
    this.children = [];
    this.attributes = {};
    this.listeners = {};
    this.textContent = "";
    this.hidden = false;
    this.value = "";
    this.type = "";
    this.className = "";
    this.style = {};
    this.dataset = {};
    this.parent = null;
    this.classList = new ClassList(this);
  }
  get firstChild() { return this.children[0] || null; }
  get lastChild() { return this.children[this.children.length - 1] || null; }
  get lastElementChild() { return this.lastChild; }
  get parentNode() { return this.parent; }
  appendChild(child) {
    if (child.tagName === "#FRAGMENT") {
      child.children.slice().forEach((item) => this.appendChild(item));
      return child;
    }
    this.children.push(child);
    child.parent = this;
    return child;
  }
  replaceChild(next, old) {
    const idx = this.children.indexOf(old);
    if (idx >= 0) {
      this.children[idx] = next;
      next.parent = this;
      old.parent = null;
    }
    return old;
  }
  removeChild(child) {
    this.children = this.children.filter((item) => item !== child);
    child.parent = null;
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) {
    return Object.prototype.hasOwnProperty.call(this.attributes, name)
      ? this.attributes[name] : null;
  }
  addEventListener(name, handler) {
    (this.listeners[name] = this.listeners[name] || []).push(handler);
  }
  dispatchEvent(event) {
    event.target = event.target || this;
    event.preventDefault = event.preventDefault || (() => {});
    let cur = this;
    while (cur) {
      (cur.listeners[event.type] || []).forEach((fn) => fn.call(cur, event));
      cur = cur.parent;
    }
  }
  click() { this.dispatchEvent({ type: "click" }); }
  focus() { global.document.activeElement = this; }
  blur() { if (global.document.activeElement === this) { global.document.activeElement = null; } }
  select() {}
  scrollIntoView() {}
  closest(selector) {
    let cur = this;
    while (cur) {
      if (matchesSingle(cur, selector)) { return cur; }
      cur = cur.parent;
    }
    return null;
  }
  querySelectorAll(selector) { return queryAll(this, selector); }
  querySelector(selector) { return queryAll(this, selector)[0] || null; }
  set href(value) { this.attributes.href = value; }
  get href() { return this.attributes.href; }
  set rel(value) { this.attributes.rel = value; }
  get rel() { return this.attributes.rel; }
  set target(value) { this.attributes.target = value; }
  get target() { return this.attributes.target; }
  set title(value) { this.attributes.title = value; }
  get title() { return this.attributes.title; }
  set dateTime(value) { this.attributes.datetime = value; }
}

function matchesSingle(node, rawSelector) {
  const selector = rawSelector.trim();
  const attrs = [];
  const clean = selector.replace(/\[([^\]=]+)(?:="([^"]*)")?\]/g, (_m, k, v) => {
    attrs.push([k, v]);
    return "";
  });
  let idWanted = null;
  const withoutId = clean.replace(/#([A-Za-z0-9_-]+)/g, (_m, id) => {
    idWanted = id;
    return "";
  });
  const parts = withoutId.split(".");
  const tag = parts[0] || null;
  const classes = parts.slice(1).filter(Boolean);
  if (idWanted && node.id !== idWanted) { return false; }
  if (tag && node.tagName !== tag.toUpperCase()) { return false; }
  if (!classes.every((cls) => node.classList.contains(cls))) { return false; }
  return attrs.every(([name, val]) => {
    const actual = node.getAttribute(name);
    if (actual === null) { return false; }
    return val === undefined ? true : actual === val;
  });
}

function queryAll(root, selector) {
  const chain = selector.trim().split(/\s+/);
  let frontier = [root];
  for (let i = 0; i < chain.length; i += 1) {
    const sel = chain[i];
    const next = [];
    const seen = new Set();
    function walk(node) {
      for (const child of node.children) {
        if (matchesSingle(child, sel) && !seen.has(child)) {
          seen.add(child);
          next.push(child);
        }
        walk(child);
      }
    }
    frontier.forEach((n) => walk(n));
    frontier = next;
  }
  return frontier;
}

const registry = {};
function reg(id, tag, parent) {
  const node = new Node(tag);
  node.id = id;
  registry[id] = node;
  if (parent) { parent.appendChild(node); }
  return node;
}

const body = new Node("body");
const docEl = new Node("html");
docEl.lang = "zh-CN";
docEl.dataset = {};

const langSwitch = reg("lang-switch", "a", body);
langSwitch.setAttribute("data-lang-base", "./en/index.html");
langSwitch.setAttribute("href", "./en/index.html");

const themeBtn = reg("theme-toggle", "button", body);
const sunIcon = new Node("svg");
sunIcon.setAttribute("data-icon", "sun");
const moonIcon = new Node("svg");
moonIcon.setAttribute("data-icon", "moon");
const themeLabel = new Node("span");
themeLabel.className = "theme-label";
themeBtn.appendChild(sunIcon);
themeBtn.appendChild(moonIcon);
themeBtn.appendChild(themeLabel);

const feedApp = reg("feed-app", "div", body);
feedApp.setAttribute("data-index-url", "./data/entries.json");
feedApp.setAttribute("data-initial-count", "0");
reg("sidebar-all", "button", feedApp);
reg("active-filters", "div", feedApp);
reg("feed-list", "div", feedApp);
reg("feed-sentinel", "div", feedApp);
reg("feed-load-more", "button", feedApp);
reg("feed-end", "div", feedApp);
const searchDesktop = reg("feed-search", "input", body);
searchDesktop.offsetParent = body;
reg("feed-search-mobile", "input", body);
reg("mobile-tags-btn", "button", body);
reg("mobile-tags-badge", "span", body);
const drawer = reg("tag-drawer", "div", body);
drawer.hidden = true;
reg("drawer-backdrop", "div", drawer);
reg("drawer-close", "button", drawer);
reg("drawer-clear", "button", drawer);
reg("drawer-apply", "button", drawer);

const docListeners = {};
const storage = {};
global.localStorage = {
  getItem: (k) => (Object.prototype.hasOwnProperty.call(storage, k) ? storage[k] : null),
  setItem: (k, v) => { storage[k] = String(v); },
  removeItem: (k) => { delete storage[k]; },
};

global.document = {
  documentElement: docEl,
  body,
  activeElement: null,
  getElementById: (id) => registry[id] || null,
  createElement: (tag) => new Node(tag),
  createDocumentFragment: () => {
    const f = new Node("#fragment");
    f.tagName = "#FRAGMENT";
    return f;
  },
  querySelectorAll: (sel) => queryAll(body, sel),
  querySelector: (sel) => queryAll(body, sel)[0] || null,
  addEventListener: (type, fn) => {
    (docListeners[type] = docListeners[type] || []).push(fn);
  },
  dispatchEvent: (event) => {
    event.preventDefault = event.preventDefault || (() => {});
    (docListeners[event.type] || []).forEach((fn) => fn(event));
  },
};

global.window = {
  location: { pathname: "/index.html", search: "", hash: "" },
  history: {
    replaceState: (_state, _title, url) => {
      const at = url.indexOf("?");
      global.window.location.search = at < 0 ? "" : url.slice(at).split("#")[0];
    },
  },
  matchMedia: () => ({ matches: false }),
  open: (url) => { global.__openedUrls = (global.__openedUrls || []).concat(url); },
};

global.fetch = () => { throw new Error("fetch should be replaced"); };
global.Event = class { constructor(type) { this.type = type; } };
global.__domHelpers = { Node, reg, registry, body, feedApp };
require(process.argv[2]);
