class Node {
  constructor(tag) {
    this.tagName = tag.toUpperCase();
    this.children = [];
    this.attributes = {};
    this.listeners = {};
    this.textContent = "";
    this.hidden = false;
    this.value = "";
    this.checked = false;
    this.type = "";
    this.className = "";
    this.firstChild = null;
  }
  appendChild(child) {
    if (child.tagName === "#FRAGMENT") {
      child.children.forEach((item) => this.appendChild(item));
      return child;
    }
    this.children.push(child);
    this.firstChild = this.children[0];
    child.parent = this;
    return child;
  }
  removeChild(child) {
    this.children = this.children.filter((item) => item !== child);
    this.firstChild = this.children[0] || null;
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) { return this.attributes[name]; }
  addEventListener(name, handler) {
    (this.listeners[name] = this.listeners[name] || []).push(handler);
  }
  dispatchEvent(event) {
    event.preventDefault = event.preventDefault || (() => {});
    (this.listeners[event.type] || []).forEach((fn) => fn(event));
  }
  click() { this.dispatchEvent({ type: "click" }); }
  querySelectorAll(selector) { return queryAll(this, selector); }
  get lastChild() { return this.children[this.children.length - 1]; }
  set href(value) { this.attributes.href = value; }
  get href() { return this.attributes.href; }
  set rel(value) { this.attributes.rel = value; }
  get rel() { return this.attributes.rel; }
  set title(value) { this.attributes.title = value; }
  get title() { return this.attributes.title; }
  set dateTime(value) { this.attributes.datetime = value; }
}
function queryAll(root, selector) {
  const parts = selector.split(" ").slice(-1)[0].replace(/\[[^\]]+\]/g, "").split(".");
  const tag = parts[0] || null;
  const classes = parts.slice(1);
  const attrs = selector.match(/\[([^\]]+)\]/g) || [];
  const out = [];
  function walk(node) {
    for (const child of node.children) {
      if (tag && child.tagName !== tag.toUpperCase()) { /* skip */ }
      else if (classes.every((cls) => child.className.split(" ").includes(cls))
        && attrs.every((attr) => {
          const name = attr.slice(1, -1);
          return name in child.attributes;
        })) {
        out.push(child);
      }
      walk(child);
    }
  }
  walk(root);
  return out;
}
const ids = {
  "browse-form": "form", "browse-q": "input", "browse-tag": "input",
  "browse-category": "input", "browse-source": "select",
  "browse-backfill": "input", "browse-status": "select",
  "browse-status-bar": "div", "browse-results": "ol", "browse-more": "button",
  "browse-reset": "button", "browse-tag-list": "datalist",
  "browse-category-list": "datalist", "browse-tag-chips": "div",
  "browse-category-chips": "div",
  "lang-switch": "a",
};
const registry = {};
for (const [id, tag] of Object.entries(ids)) {
  const node = new Node(tag);
  node.id = id;
  registry[id] = node;
}
registry["browse-backfill"].type = "checkbox";
registry["lang-switch"].setAttribute("data-lang-base", "./en/browse.html");
registry["lang-switch"].setAttribute("href", "./en/browse.html");
const root = new Node("body");
Object.values(registry).forEach((node) => root.appendChild(node));
global.document = {
  getElementById: (id) => registry[id] || null,
  createElement: (tag) => new Node(tag),
  createDocumentFragment: () => {
    const fragment = new Node("#fragment");
    fragment.tagName = "#FRAGMENT";
    return fragment;
  },
  querySelectorAll: (selector) => queryAll(root, selector),
  querySelector: (selector) => queryAll(root, selector)[0] || null,
};
global.window = {
  location: { pathname: "/browse.html", search: "", hash: "" },
  history: {
    replaceState: (state, title, url) => {
      const at = url.indexOf("?");
      global.window.location.search = at < 0 ? "" : url.slice(at).split("#")[0];
    },
  },
};
global.fetch = () => { throw new Error("fetch should be replaced"); };
global.Event = class { constructor(type) { this.type = type; } };
require(process.argv[2]);
