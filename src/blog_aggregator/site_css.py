"""Direction C（Editorial Ink-on-Paper Minimalism）全站样式表。"""

from __future__ import annotations

STYLE_CSS = """\
:root {
  color-scheme: light;
  --bg: #FAF9F5;
  --bg-elevated: #F4F2EC;
  --bg-hover: #EFECE3;
  --text: #1A1917;
  --text-secondary: #57534E;
  --text-muted: #78716C;
  --text-faint: #A8A29E;
  --border: #E7E3DA;
  --border-strong: #D6D0C4;
  --link: #8C3B1F;
  --link-hover: #6D2812;
  --ok: #2F7D4A;
  --warn: #B4690E;
  --err: #B83227;
  --header-bg: rgba(250, 249, 245, 0.92);
  --scrim: rgba(26, 25, 23, 0.44);
  --focus-ring: rgba(140, 59, 31, 0.24);
  --pill-active-bg: #1A1917;
  --pill-active-fg: #FAF9F5;
}

:root[data-theme="dark"] {
  color-scheme: dark;
  --bg: #121210;
  --bg-elevated: #1B1A17;
  --bg-hover: #24231F;
  --text: #ECEAE3;
  --text-secondary: #B5B0A5;
  --text-muted: #8C877D;
  --text-faint: #635F57;
  --border: #2A2823;
  --border-strong: #3B3831;
  --link: #D98A63;
  --link-hover: #E5A685;
  --ok: #4CA96A;
  --warn: #D9953B;
  --err: #DF5B50;
  --header-bg: rgba(18, 18, 16, 0.92);
  --scrim: rgba(0, 0, 0, 0.64);
  --focus-ring: rgba(217, 138, 99, 0.28);
  --pill-active-bg: #ECEAE3;
  --pill-active-fg: #121210;
}

@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    color-scheme: dark;
    --bg: #121210;
    --bg-elevated: #1B1A17;
    --bg-hover: #24231F;
    --text: #ECEAE3;
    --text-secondary: #B5B0A5;
    --text-muted: #8C877D;
    --text-faint: #635F57;
    --border: #2A2823;
    --border-strong: #3B3831;
    --link: #D98A63;
    --link-hover: #E5A685;
    --ok: #4CA96A;
    --warn: #D9953B;
    --err: #DF5B50;
    --header-bg: rgba(18, 18, 16, 0.92);
    --scrim: rgba(0, 0, 0, 0.64);
    --focus-ring: rgba(217, 138, 99, 0.28);
    --pill-active-bg: #ECEAE3;
    --pill-active-fg: #121210;
  }
}

*, *::before, *::after {
  box-sizing: border-box;
}

/* 作者样式里的 display（来源卡片是 flex，窄屏健康表是 block）会盖掉
   浏览器对 hidden 的默认 display:none，切 tab 时列表看起来不刷新。 */
[hidden] {
  display: none !important;
}

html {
  -webkit-text-size-adjust: 100%;
  background: var(--bg);
}

body {
  margin: 0;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--bg);
  color: var(--text);
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC",
    "Hiragino Sans GB", "Noto Sans SC", system-ui, sans-serif;
  font-size: 15px;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
  overflow-x: clip;
}

body.drawer-open {
  overflow: hidden;
}

a {
  color: var(--link);
  text-decoration: none;
}

a:hover {
  color: var(--link-hover);
  text-decoration: underline;
  text-underline-offset: 3px;
}

button, input {
  font: inherit;
  color: inherit;
}

:focus-visible {
  outline: 2px solid var(--link);
  outline-offset: 2px;
}

.num, time, .count, .site-meta, .filter-count {
  font-variant-numeric: tabular-nums;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  border: 0;
}

/* Header */
.site-header {
  position: sticky;
  top: 0;
  z-index: 30;
  background: var(--header-bg);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--border);
}

.header-inner {
  max-width: 1120px;
  margin: 0 auto;
  padding: 0 24px;
  min-height: 54px;
  display: flex;
  align-items: center;
  gap: 20px;
}

.brand-group {
  display: flex;
  align-items: baseline;
  gap: 10px;
  min-width: 0;
  flex-shrink: 0;
}

.site-title {
  color: var(--text);
  font-size: 0.98rem;
  font-weight: 700;
  letter-spacing: -0.01em;
  white-space: nowrap;
}

.site-title:hover {
  color: var(--text);
  text-decoration: none;
}

.site-meta {
  color: var(--text-muted);
  font-size: 0.78rem;
  white-space: nowrap;
}

.nav {
  display: flex;
  align-items: center;
  gap: 18px;
  flex-shrink: 0;
}

.nav a {
  position: relative;
  padding: 15px 0;
  color: var(--text-muted);
  font-size: 0.88rem;
  font-weight: 500;
  white-space: nowrap;
}

.nav a:hover {
  color: var(--text);
  text-decoration: none;
}

.nav a.active {
  color: var(--text);
  font-weight: 600;
}

.nav a.active::after {
  content: "";
  position: absolute;
  left: 0;
  right: 0;
  bottom: -1px;
  height: 2px;
  background: var(--text);
}

.header-tools {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.search-wrap {
  position: relative;
  display: flex;
  align-items: center;
  width: 248px;
}

.search-icon {
  position: absolute;
  left: 10px;
  width: 14px;
  height: 14px;
  color: var(--text-faint);
  pointer-events: none;
}

.search-input {
  width: 100%;
  height: 34px;
  padding: 0 32px 0 30px;
  border: 1px solid var(--border);
  border-radius: 7px;
  background: var(--bg-elevated);
  color: var(--text);
  font-size: 0.85rem;
  transition: border-color 0.15s, background-color 0.15s;
}

.search-input::placeholder {
  color: var(--text-faint);
}

.search-input:focus {
  outline: none;
  border-color: var(--border-strong);
  background: var(--bg);
  box-shadow: 0 0 0 3px var(--focus-ring);
}

.search-kbd {
  position: absolute;
  right: 8px;
  padding: 1px 5px;
  border: 1px solid var(--border-strong);
  border-radius: 4px;
  color: var(--text-faint);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.7rem;
  line-height: 1.3;
  pointer-events: none;
}

.search-input:focus + .search-kbd,
.search-input:not(:placeholder-shown) + .search-kbd {
  opacity: 0;
}

.tool-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  height: 32px;
  padding: 0 10px;
  border: 1px solid var(--border);
  border-radius: 7px;
  background: transparent;
  color: var(--text-secondary);
  font-size: 0.8rem;
  font-weight: 500;
  cursor: pointer;
  white-space: nowrap;
  transition: background-color 0.12s, border-color 0.12s, color 0.12s;
}

.tool-btn:hover {
  background: var(--bg-hover);
  border-color: var(--border-strong);
  color: var(--text);
  text-decoration: none;
}

.theme-icon {
  width: 14px;
  height: 14px;
  flex-shrink: 0;
}

.mobile-feed-bar,
.domain-rail {
  display: none;
}

/* Main Layout */
.site-main {
  flex: 1;
  width: 100%;
}

.feed-shell {
  max-width: 1120px;
  margin: 0 auto;
  padding: 24px 24px 48px;
  display: grid;
  grid-template-columns: 236px minmax(0, 740px);
  gap: 48px;
  align-items: start;
}

.page-shell {
  max-width: 1120px;
  margin: 0 auto;
  padding: 28px 24px 56px;
}

.detail-shell {
  max-width: 780px;
  margin: 0 auto;
  padding: 28px 24px 56px;
}

/* Desktop Sidebar */
.sidebar {
  position: sticky;
  top: 74px;
  max-height: calc(100vh - 94px);
  overflow-y: auto;
  padding-right: 6px;
  scrollbar-width: thin;
}

.sidebar-all {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 7px 10px;
  margin-bottom: 10px;
  border: 0;
  border-radius: 7px;
  background: transparent;
  color: var(--text-secondary);
  font-size: 0.88rem;
  font-weight: 500;
  cursor: pointer;
  text-align: left;
}

.sidebar-all:hover {
  background: var(--bg-hover);
  color: var(--text);
}

.sidebar-all.is-active {
  background: var(--bg-hover);
  color: var(--text);
  font-weight: 600;
}

/* Source-type Segmented Filter */
.type-seg {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 2px;
  padding: 3px;
  margin-bottom: 12px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--bg-elevated);
}

.type-seg-btn {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1px;
  padding: 5px 4px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--text-muted);
  font-size: 0.76rem;
  font-weight: 500;
  line-height: 1.2;
  cursor: pointer;
  white-space: nowrap;
  transition: background-color 0.12s, color 0.12s;
}

.type-seg-btn:hover {
  color: var(--text);
}

.type-seg-btn.is-active {
  background: var(--bg);
  color: var(--text);
  font-weight: 600;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06);
}

.type-seg-btn .count {
  font-size: 0.68rem;
  color: var(--text-faint);
}

.type-seg-btn.is-active .count {
  color: var(--text-muted);
}

.mobile-type-bar {
  display: none;
}

.drawer-type-wrap {
  margin-bottom: 14px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border);
}

.drawer-type-wrap .type-seg {
  margin-bottom: 0;
}

.domain-group {
  border-top: 1px solid var(--border);
  padding: 6px 0;
}

.domain-head {
  display: flex;
  align-items: center;
  gap: 4px;
}

.domain-btn {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 5px 8px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--text-secondary);
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
  text-align: left;
}

.domain-btn:hover {
  background: var(--bg-hover);
  color: var(--text);
}

.domain-btn.is-active {
  background: var(--bg-hover);
  color: var(--link);
}

.domain-toggle {
  width: 24px;
  height: 24px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 0;
  border-radius: 5px;
  background: transparent;
  color: var(--text-faint);
  cursor: pointer;
  flex-shrink: 0;
}

.domain-toggle:hover {
  background: var(--bg-hover);
  color: var(--text);
}

.domain-toggle svg {
  width: 12px;
  height: 12px;
  transition: transform 0.15s ease;
}

.domain-group.is-open .domain-toggle svg {
  transform: rotate(90deg);
}

.domain-tags {
  display: none;
  flex-direction: column;
  gap: 1px;
  padding: 4px 0 4px 6px;
}

.domain-group.is-open .domain-tags {
  display: flex;
}

.sidebar-tag {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  width: 100%;
  padding: 4px 8px;
  border: 0;
  border-radius: 5px;
  background: transparent;
  color: var(--text-secondary);
  font-size: 0.81rem;
  cursor: pointer;
  text-align: left;
}

.sidebar-tag:hover {
  background: var(--bg-hover);
  color: var(--text);
}

.sidebar-tag.is-active {
  background: var(--pill-active-bg);
  color: var(--pill-active-fg);
  font-weight: 500;
}

.sidebar-tag.is-active .count {
  color: var(--pill-active-fg);
  opacity: 0.78;
}

.sidebar-tag.is-zero {
  color: var(--text-faint);
}

.count {
  color: var(--text-faint);
  font-size: 0.75rem;
  flex-shrink: 0;
}

/* Active Filters */
.active-filters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-bottom: 16px;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--bg-elevated);
}

.active-filters[hidden] {
  display: none;
}

.filter-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 2px 9px;
  border: 1px solid var(--border-strong);
  border-radius: 999px;
  background: var(--bg);
  color: var(--text);
  font-size: 0.78rem;
  cursor: pointer;
}

.filter-pill:hover {
  border-color: var(--link);
  color: var(--link);
}

.filter-count {
  margin-left: auto;
  color: var(--text-muted);
  font-size: 0.78rem;
}

.filter-clear {
  border: 0;
  background: transparent;
  color: var(--link);
  font-size: 0.78rem;
  font-weight: 600;
  cursor: pointer;
  padding: 2px 6px;
}

.filter-clear:hover {
  text-decoration: underline;
}

/* Feed Stream */
.date-group + .date-group {
  margin-top: 24px;
}

.date-heading {
  margin: 0;
  padding: 0 0 6px;
  border-bottom: 1px solid var(--border-strong);
  color: var(--text-muted);
  font-size: 0.74rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  font-variant-numeric: tabular-nums;
}

.feed-rows {
  margin: 0;
  padding: 0;
  list-style: none;
}

.feed-row {
  padding: 14px 4px;
  border-bottom: 1px solid var(--border);
  transition: background-color 0.1s;
}

.feed-row:hover {
  background: var(--bg-elevated);
}

.feed-row.is-focused {
  background: var(--bg-elevated);
  box-shadow: inset 3px 0 0 var(--link);
  padding-left: 10px;
}

.feed-title {
  display: inline;
  color: var(--text);
  font-size: 1.02rem;
  font-weight: 600;
  line-height: 1.44;
  letter-spacing: -0.005em;
  overflow-wrap: anywhere;
}

.feed-title:hover {
  color: var(--link);
  text-decoration: underline;
  text-underline-offset: 3px;
}

.feed-title-plain {
  color: var(--text-secondary);
}

.feed-subtitle {
  margin-top: 2px;
  color: var(--text-muted);
  font-size: 0.83rem;
  line-height: 1.42;
  overflow-wrap: anywhere;
}

.feed-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 10px;
  margin-top: 6px;
  font-size: 0.8rem;
  color: var(--text-muted);
}

.meta-origin {
  display: inline-flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  min-width: 0;
}

.meta-source {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--text-secondary);
  font-weight: 500;
  min-width: 0;
}

.meta-source:hover {
  color: var(--link);
}

.source-icon {
  width: 16px;
  height: 16px;
  border-radius: 3px;
  object-fit: contain;
  flex-shrink: 0;
  display: inline-block;
  background: rgba(255, 255, 255, 0.72);
  box-shadow: 0 0 0 1px rgba(26, 25, 23, 0.08);
}

:root[data-theme="dark"] .source-icon {
  background: rgba(250, 249, 245, 0.92);
  padding: 1px;
  box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.12);
}

@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) .source-icon {
    background: rgba(250, 249, 245, 0.92);
    padding: 1px;
    box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.12);
  }
}

.source-monogram {
  width: 16px;
  height: 16px;
  border-radius: 3px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: var(--bg-hover);
  border: 1px solid var(--border-strong);
  color: var(--text-secondary);
  font-size: 0.64rem;
  font-weight: 700;
  line-height: 1;
  text-transform: uppercase;
  user-select: none;
}

.source-icon-lg {
  width: 26px;
  height: 26px;
  border-radius: 5px;
}

.source-monogram-lg {
  width: 26px;
  height: 26px;
  border-radius: 5px;
  font-size: 0.85rem;
}

.type-badge {
  display: inline-flex;
  align-items: center;
  padding: 0 5px;
  height: 17px;
  border: 1px solid var(--border);
  border-radius: 4px;
  background: transparent;
  color: var(--text-muted);
  font-size: 0.68rem;
  font-weight: 500;
  line-height: 1;
  white-space: nowrap;
  flex-shrink: 0;
  cursor: pointer;
  transition: border-color 0.12s, background-color 0.12s, color 0.12s;
}

.type-badge:hover {
  border-color: var(--border-strong);
  background: var(--bg-hover);
  color: var(--text);
  text-decoration: none;
}

.type-badge.is-active {
  border-color: var(--pill-active-bg);
  background: var(--pill-active-bg);
  color: var(--pill-active-fg);
}

.type-badge-static {
  cursor: default;
}

.type-badge-static:hover {
  border-color: var(--border);
  background: transparent;
  color: var(--text-muted);
}

.meta-sep {
  color: var(--text-faint);
}

.feed-tags {
  display: inline-flex;
  flex-wrap: wrap;
  gap: 5px;
}

.tag-pill {
  display: inline-flex;
  align-items: center;
  padding: 1px 8px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: var(--bg-elevated);
  color: var(--text-secondary);
  font-size: 0.73rem;
  line-height: 1.5;
  cursor: pointer;
  white-space: nowrap;
  transition: border-color 0.12s, background-color 0.12s, color 0.12s;
}

.tag-pill:hover {
  border-color: var(--border-strong);
  background: var(--bg-hover);
  color: var(--text);
  text-decoration: none;
}

.tag-pill.is-active {
  border-color: var(--pill-active-bg);
  background: var(--pill-active-bg);
  color: var(--pill-active-fg);
}

.feed-footer-ctrl {
  margin-top: 24px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}

.load-more-btn {
  padding: 8px 18px;
  border: 1px solid var(--border-strong);
  border-radius: 8px;
  background: var(--bg-elevated);
  color: var(--text);
  font-size: 0.85rem;
  font-weight: 500;
  cursor: pointer;
}

.load-more-btn:hover {
  background: var(--bg-hover);
}

.feed-end {
  color: var(--text-faint);
  font-size: 0.8rem;
  font-variant-numeric: tabular-nums;
  padding: 8px 0;
}

.empty-state {
  margin: 32px 0;
  padding: 28px 20px;
  border: 1px dashed var(--border-strong);
  border-radius: 8px;
  text-align: center;
  color: var(--text-muted);
  font-size: 0.9rem;
}

.noscript-note {
  margin: 18px 0 0;
  padding: 10px 14px;
  border-left: 2px solid var(--border-strong);
  color: var(--text-muted);
  font-size: 0.84rem;
}

/* Mobile Bottom-Sheet Tag Drawer */
.drawer {
  position: fixed;
  inset: 0;
  z-index: 60;
  display: flex;
  align-items: flex-end;
}

.drawer[hidden] {
  display: none;
}

.drawer-backdrop {
  position: absolute;
  inset: 0;
  background: var(--scrim);
}

.drawer-sheet {
  position: relative;
  z-index: 1;
  width: 100%;
  max-height: 78vh;
  border-radius: 16px 16px 0 0;
  background: var(--bg);
  border-top: 1px solid var(--border-strong);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.drawer-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px;
  border-bottom: 1px solid var(--border);
}

.drawer-title {
  margin: 0;
  font-size: 0.96rem;
  font-weight: 600;
}

.drawer-close {
  width: 32px;
  height: 32px;
  border: 0;
  border-radius: 7px;
  background: transparent;
  color: var(--text-muted);
  font-size: 1.25rem;
  line-height: 1;
  cursor: pointer;
}

.drawer-body {
  flex: 1;
  overflow-y: auto;
  padding: 12px 16px 20px;
  -webkit-overflow-scrolling: touch;
}

.drawer-domain + .drawer-domain {
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid var(--border);
}

.drawer-domain-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.drawer-domain-btn {
  border: 0;
  background: transparent;
  padding: 2px 0;
  color: var(--text);
  font-size: 0.84rem;
  font-weight: 600;
  cursor: pointer;
}

.drawer-domain-btn.is-active {
  color: var(--link);
}

.drawer-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}

.drawer-tag {
  min-height: 34px;
  padding: 5px 11px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: var(--bg-elevated);
  color: var(--text-secondary);
  font-size: 0.82rem;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.drawer-tag.is-active {
  border-color: var(--pill-active-bg);
  background: var(--pill-active-bg);
  color: var(--pill-active-fg);
}

.drawer-tag.is-active .count {
  color: var(--pill-active-fg);
  opacity: 0.78;
}

.drawer-footer {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  border-top: 1px solid var(--border);
  background: var(--bg);
}

.drawer-clear {
  height: 40px;
  padding: 0 16px;
  border: 1px solid var(--border-strong);
  border-radius: 8px;
  background: transparent;
  color: var(--text-secondary);
  font-size: 0.88rem;
  cursor: pointer;
}

.drawer-apply {
  flex: 1;
  height: 40px;
  border: 0;
  border-radius: 8px;
  background: var(--pill-active-bg);
  color: var(--pill-active-fg);
  font-size: 0.9rem;
  font-weight: 600;
  cursor: pointer;
}

/* Sources Directory & Feed Health */
.page-head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px 24px;
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border);
}

.page-head h1 {
  margin: 0;
  font-size: 1.5rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  line-height: 1.25;
}

.page-sub {
  margin: 4px 0 0;
  color: var(--text-muted);
  font-size: 0.86rem;
}

.sources-controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 20px;
}

.source-search-wrap {
  position: relative;
  display: flex;
  align-items: center;
  flex: 1 1 260px;
  max-width: 380px;
}

.segmented-tabs {
  display: inline-flex;
  padding: 3px;
  border: 1px solid var(--border);
  border-radius: 9px;
  background: var(--bg-elevated);
}

.seg-tab {
  padding: 6px 14px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--text-muted);
  font-size: 0.84rem;
  font-weight: 500;
  cursor: pointer;
  white-space: nowrap;
}

.seg-tab.is-active {
  background: var(--bg);
  color: var(--text);
  font-weight: 600;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06);
}

.source-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
}

.source-card {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 15px 16px;
  border: 1px solid var(--border);
  border-radius: 9px;
  background: var(--bg-elevated);
  transition: border-color 0.14s, background-color 0.14s;
}

.source-card:hover {
  border-color: var(--border-strong);
  background: var(--bg-hover);
}

.source-card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.source-card-head {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  min-width: 0;
}

.source-card-name {
  color: var(--text);
  font-size: 0.96rem;
  font-weight: 600;
  line-height: 1.35;
  overflow-wrap: anywhere;
}

.health-source-link {
  display: inline-flex;
  align-items: center;
  gap: 7px;
}

.source-hero-title {
  display: flex;
  align-items: center;
  gap: 10px;
}

.sources-controls-right {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.source-card-name:hover {
  color: var(--link);
}

.source-card-count {
  color: var(--text-muted);
  font-size: 0.76rem;
  white-space: nowrap;
  flex-shrink: 0;
}

.source-card-meta {
  color: var(--text-muted);
  font-size: 0.78rem;
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.source-card-latest {
  margin: 0;
  color: var(--text-secondary);
  font-size: 0.84rem;
  line-height: 1.45;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.source-card-tags {
  margin-top: auto;
  padding-top: 4px;
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

/* Health Panel */
.health-summary {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 16px;
  margin-bottom: 14px;
  font-size: 0.82rem;
  color: var(--text-secondary);
}

.health-stat {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.status-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 0.82rem;
  font-weight: 500;
  white-space: nowrap;
}

.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
}

.dot-ok { background: var(--ok); }
.dot-low { background: var(--text-faint); }
.dot-stale { background: var(--warn); }
.dot-down { background: var(--err); }

.health-table-wrap {
  border: 1px solid var(--border);
  border-radius: 9px;
  overflow: hidden;
  background: var(--bg);
}

.health-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.84rem;
}

.health-table th,
.health-table td {
  padding: 10px 12px;
  border-bottom: 1px solid var(--border);
  text-align: left;
  vertical-align: top;
}

.health-table th {
  background: var(--bg-elevated);
  color: var(--text-muted);
  font-size: 0.74rem;
  font-weight: 600;
  letter-spacing: 0.04em;
  white-space: nowrap;
}

.health-table tbody tr:last-child td {
  border-bottom: 0;
}

.health-table .col-err {
  color: var(--err);
  overflow-wrap: anywhere;
  max-width: 260px;
}

.health-table .muted-cell {
  color: var(--text-muted);
}

.table-note {
  margin: 12px 0 0;
  color: var(--text-faint);
  font-size: 0.78rem;
}

/* Source Detail Page */
.back-link {
  display: inline-block;
  margin-bottom: 14px;
  color: var(--text-muted);
  font-size: 0.84rem;
  font-weight: 500;
}

.back-link:hover {
  color: var(--link);
}

.source-hero {
  padding-bottom: 18px;
  margin-bottom: 20px;
  border-bottom: 1px solid var(--border-strong);
}

.source-hero h1 {
  margin: 0;
  font-size: 1.55rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  line-height: 1.25;
}

.source-hero-meta {
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 12px;
  color: var(--text-muted);
  font-size: 0.84rem;
}

.source-ext-links {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  margin-left: auto;
}

.source-ext-links a {
  font-size: 0.82rem;
  font-weight: 500;
}

.disclosure-group {
  margin-top: 32px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

details.low-disclosure {
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--bg-elevated);
  color: var(--text-muted);
  font-size: 0.84rem;
}

details.low-disclosure summary {
  padding: 10px 14px;
  cursor: pointer;
  color: var(--text-muted);
  font-weight: 500;
}

.disclosure-body {
  padding: 0 14px 14px;
}

.ops-kv {
  margin: 0;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 10px 16px;
}

.ops-kv dt {
  color: var(--text-faint);
  font-size: 0.74rem;
}

.ops-kv dd {
  margin: 2px 0 0;
  color: var(--text-secondary);
  overflow-wrap: anywhere;
}

.filtered-list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.filtered-item {
  padding: 10px 0;
  border-top: 1px solid var(--border);
}

.filtered-reasons {
  margin-top: 4px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  font-size: 0.78rem;
  color: var(--text-muted);
  overflow-wrap: anywhere;
}

.error-text {
  color: var(--err);
}

/* Footer */
.site-footer {
  margin-top: auto;
  border-top: 1px solid var(--border);
  color: var(--text-faint);
  font-size: 0.78rem;
}

.footer-inner {
  max-width: 1120px;
  margin: 0 auto;
  padding: 16px 24px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 6px 16px;
}

.footer-left {
  display: inline-flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 8px;
}

.footer-sep {
  color: var(--text-faint);
}

.footer-link {
  color: var(--text-muted);
  font-weight: 500;
}

.footer-link:hover {
  color: var(--link);
}

/* Subscribe & AI Hub */
.sub-shell {
  max-width: 960px;
}

.sub-hero {
  padding-bottom: 22px;
  margin-bottom: 28px;
  border-bottom: 1px solid var(--border-strong);
}

.sub-kicker {
  margin: 0 0 6px;
  color: var(--link);
  font-size: 0.74rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.sub-hero h1 {
  margin: 0;
  font-size: 1.65rem;
  font-weight: 700;
  letter-spacing: -0.025em;
  line-height: 1.24;
}

.sub-lede {
  margin: 8px 0 0;
  color: var(--text-secondary);
  font-size: 0.94rem;
  line-height: 1.55;
  max-width: 68ch;
}

.sub-meta-row {
  margin-top: 12px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 8px;
  color: var(--text-muted);
  font-size: 0.8rem;
}

.sub-guard {
  margin: 14px 0 0;
  padding: 9px 13px;
  border-left: 2px solid var(--border-strong);
  background: var(--bg-elevated);
  border-radius: 0 6px 6px 0;
  color: var(--text-muted);
  font-size: 0.81rem;
  line-height: 1.5;
}

.sub-section {
  margin-bottom: 40px;
}

.sub-section-head {
  margin-bottom: 16px;
}

.sub-section-head h2 {
  margin: 0;
  font-size: 1.18rem;
  font-weight: 700;
  letter-spacing: -0.015em;
  line-height: 1.3;
}

.sub-section-sub {
  margin: 4px 0 0;
  color: var(--text-muted);
  font-size: 0.85rem;
}

.sub-card-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.sub-card {
  display: flex;
  flex-direction: column;
  gap: 9px;
  padding: 16px;
  border: 1px solid var(--border);
  border-radius: 9px;
  background: var(--bg-elevated);
  transition: border-color 0.14s;
}

.sub-card:hover {
  border-color: var(--border-strong);
}

.sub-card-featured {
  border-left: 3px solid var(--link);
}

.sub-card-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
}

.sub-card-title {
  margin: 0;
  font-size: 0.96rem;
  font-weight: 600;
  color: var(--text);
  line-height: 1.35;
}

.sub-badge {
  display: inline-flex;
  align-items: center;
  padding: 1px 7px;
  border: 1px solid var(--border-strong);
  border-radius: 999px;
  background: var(--bg);
  color: var(--text-muted);
  font-size: 0.68rem;
  font-weight: 600;
  letter-spacing: 0.03em;
  white-space: nowrap;
  flex-shrink: 0;
}

.sub-card-featured .sub-badge {
  border-color: var(--link);
  color: var(--link);
}

.sub-card-desc {
  margin: 0;
  color: var(--text-secondary);
  font-size: 0.82rem;
  line-height: 1.5;
}

.sub-url-row {
  padding: 7px 10px;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--bg);
  overflow-x: auto;
}

.sub-url-code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.77rem;
  color: var(--text-secondary);
  overflow-wrap: anywhere;
  word-break: break-word;
}

.sub-url-lg {
  flex: 1;
  min-width: 0;
  padding: 8px 11px;
  border: 1px solid var(--border);
  border-radius: 7px;
  background: var(--bg);
  font-size: 0.82rem;
  color: var(--text);
}

.sub-card-actions {
  margin-top: auto;
  padding-top: 2px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.sub-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  height: 32px;
  padding: 0 12px;
  border: 1px solid var(--border-strong);
  border-radius: 7px;
  background: var(--bg);
  color: var(--text);
  font-size: 0.8rem;
  font-weight: 500;
  cursor: pointer;
  white-space: nowrap;
  transition: background-color 0.12s, border-color 0.12s, color 0.12s;
}

.sub-btn:hover {
  background: var(--bg-hover);
  color: var(--text);
  text-decoration: none;
}

.sub-btn-primary {
  border-color: var(--pill-active-bg);
  background: var(--pill-active-bg);
  color: var(--pill-active-fg);
}

.sub-btn-primary:hover {
  background: var(--link);
  border-color: var(--link);
  color: #FAF9F5;
}

.sub-btn-ghost {
  border-color: var(--border);
  background: transparent;
  color: var(--text-secondary);
}

.sub-btn-ghost:hover {
  border-color: var(--border-strong);
  color: var(--link);
}

.sub-btn-sm {
  height: 26px;
  padding: 0 9px;
  font-size: 0.74rem;
}

.sub-btn.is-copied,
.sub-chip-copy.is-copied {
  border-color: var(--ok);
  color: var(--ok);
  background: var(--bg);
}

.sub-quick-strip {
  margin-top: 14px;
  padding: 10px 14px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--bg-elevated);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 10px;
}

.sub-quick-label {
  color: var(--text-muted);
  font-size: 0.8rem;
  font-weight: 500;
}

.sub-panel {
  margin-top: 18px;
  padding: 18px 20px;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--bg-elevated);
}

.sub-panel-head {
  margin-bottom: 14px;
}

.sub-panel-title {
  margin: 0;
  font-size: 1rem;
  font-weight: 600;
  color: var(--text);
}

.sub-panel-sub {
  margin: 3px 0 0;
  color: var(--text-muted);
  font-size: 0.82rem;
}

.sub-controls {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.sub-control-row {
  display: flex;
  flex-direction: column;
  gap: 7px;
}

.sub-control-inline {
  flex-direction: row;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 12px;
}

.sub-control-label {
  color: var(--text-muted);
  font-size: 0.76rem;
  font-weight: 600;
  letter-spacing: 0.03em;
  min-width: 56px;
}

.sub-pill-group {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.sub-pill {
  padding: 5px 11px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: var(--bg);
  color: var(--text-secondary);
  font-size: 0.79rem;
  font-weight: 500;
  line-height: 1.3;
  cursor: pointer;
  transition: background-color 0.12s, border-color 0.12s, color 0.12s;
}

.sub-pill:hover {
  border-color: var(--border-strong);
  color: var(--text);
}

.sub-pill.is-active {
  border-color: var(--pill-active-bg);
  background: var(--pill-active-bg);
  color: var(--pill-active-fg);
}

.sub-wrap-tabs {
  flex-wrap: wrap;
}

.seg-tab.is-muted {
  opacity: 0.62;
}

.sub-inline-note {
  color: var(--text-muted);
  font-size: 0.78rem;
}

.sub-prompt-bar {
  margin-top: 16px;
  margin-bottom: 8px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 12px;
}

.sub-prompt-summary {
  color: var(--text-muted);
  font-size: 0.79rem;
  font-weight: 500;
}

.sub-prompt-box {
  width: 100%;
  min-height: 170px;
  padding: 12px 14px;
  border: 1px solid var(--border-strong);
  border-radius: 8px;
  background: var(--bg);
  color: var(--text);
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.8rem;
  line-height: 1.58;
  resize: vertical;
}

.sub-prompt-box:focus {
  outline: none;
  border-color: var(--link);
  box-shadow: 0 0 0 3px var(--focus-ring);
}

.sub-builder-result {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
}

.sub-result-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.sub-result-title {
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--text);
}

.sub-mime-pill {
  padding: 1px 7px;
  border: 1px solid var(--border);
  border-radius: 5px;
  background: var(--bg);
  color: var(--text-muted);
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.71rem;
}

.sub-result-bar {
  display: flex;
  align-items: stretch;
  gap: 8px;
}

.sub-result-actions {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}

.sub-builder-note {
  margin: 9px 0 0;
  padding: 7px 11px;
  border-left: 2px solid var(--link);
  background: var(--bg);
  border-radius: 0 6px 6px 0;
  color: var(--text-secondary);
  font-size: 0.8rem;
}

.sub-builder-hint {
  margin: 8px 0 0;
  color: var(--text-muted);
  font-size: 0.81rem;
}

.sub-ref-block + .sub-ref-block {
  margin-top: 24px;
}

.sub-ref-title {
  margin: 0 0 10px;
  color: var(--text-secondary);
  font-size: 0.86rem;
  font-weight: 600;
  letter-spacing: 0.02em;
}

.sub-table-wrap {
  border: 1px solid var(--border);
  border-radius: 9px;
  overflow: hidden;
  background: var(--bg);
}

.sub-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.83rem;
}

.sub-table th,
.sub-table td {
  padding: 10px 13px;
  border-bottom: 1px solid var(--border);
  text-align: left;
  vertical-align: middle;
}

.sub-table th {
  background: var(--bg-elevated);
  color: var(--text-muted);
  font-size: 0.73rem;
  font-weight: 600;
  letter-spacing: 0.04em;
  white-space: nowrap;
}

.sub-table tbody tr:last-child td {
  border-bottom: 0;
}

.sub-td-lead {
  font-weight: 600;
  color: var(--text);
  white-space: nowrap;
}

.sub-id-tag {
  margin-left: 4px;
  padding: 1px 5px;
  border: 1px solid var(--border);
  border-radius: 4px;
  background: var(--bg-elevated);
  color: var(--text-muted);
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.7rem;
  font-weight: 500;
}

.sub-chip-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.sub-chip {
  display: inline-flex;
  align-items: center;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--bg-elevated);
  overflow: hidden;
}

.sub-chip-link {
  padding: 2px 7px;
  color: var(--text-secondary);
  font-size: 0.76rem;
  font-weight: 500;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}

.sub-chip-link:hover {
  color: var(--link);
  text-decoration: none;
  background: var(--bg-hover);
}

.sub-chip-copy {
  padding: 2px 6px;
  border: 0;
  border-left: 1px solid var(--border);
  background: transparent;
  color: var(--text-muted);
  font-size: 0.7rem;
  cursor: pointer;
  transition: background-color 0.12s, color 0.12s;
}

.sub-chip-copy:hover {
  background: var(--bg-hover);
  color: var(--text);
}

.sub-archive-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.sub-archive-card {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 16px;
  border: 1px solid var(--border);
  border-radius: 9px;
  background: var(--bg-elevated);
}

.sub-tpl-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: auto;
}

.sub-tpl-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 6px 9px;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--bg);
}

.sub-endpoint-link code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.8rem;
}

.sub-td-desc {
  color: var(--text-secondary);
}

.sub-td-actions {
  text-align: right;
  white-space: nowrap;
}

/* Tablet */
@media (max-width: 959px) {
  .header-inner {
    padding: 0 14px;
    min-height: 48px;
    gap: 10px;
  }

  .site-meta,
  .header-search-desktop,
  .theme-label {
    display: none;
  }

  .nav {
    gap: 12px;
  }

  .nav a {
    padding: 12px 0;
    font-size: 0.85rem;
  }

  .tool-btn {
    height: 30px;
    padding: 0 8px;
    font-size: 0.78rem;
  }

  .mobile-feed-bar {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 0 14px 10px;
  }

  .mobile-feed-bar .search-wrap {
    flex: 1;
    width: auto;
    min-width: 0;
  }

  .mobile-feed-bar .search-input {
    height: 36px;
    padding-right: 12px;
    font-size: 16px;
  }

  .mobile-tags-btn {
    height: 36px;
    padding: 0 12px;
    border: 1px solid var(--border);
    border-radius: 7px;
    background: var(--bg-elevated);
    color: var(--text);
    font-size: 0.84rem;
    font-weight: 500;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    white-space: nowrap;
    flex-shrink: 0;
    cursor: pointer;
  }

  .mobile-tags-badge {
    min-width: 18px;
    height: 18px;
    padding: 0 5px;
    border-radius: 999px;
    background: var(--pill-active-bg);
    color: var(--pill-active-fg);
    font-size: 0.72rem;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }

  .mobile-tags-badge[hidden] {
    display: none;
  }

  .domain-rail {
    display: flex;
    align-items: center;
    gap: 6px;
    overflow-x: auto;
    scrollbar-width: none;
    -webkit-overflow-scrolling: touch;
    padding: 8px 14px;
    border-bottom: 1px solid var(--border);
    background: var(--bg);
  }

  .domain-rail::-webkit-scrollbar {
    display: none;
  }

  .rail-pill {
    padding: 5px 11px;
    border: 1px solid var(--border);
    border-radius: 999px;
    background: var(--bg-elevated);
    color: var(--text-secondary);
    font-size: 0.8rem;
    white-space: nowrap;
    flex-shrink: 0;
    cursor: pointer;
  }

  .rail-pill.is-active {
    border-color: var(--pill-active-bg);
    background: var(--pill-active-bg);
    color: var(--pill-active-fg);
    font-weight: 500;
  }

  .feed-shell {
    display: block;
    padding: 14px 14px 40px;
  }

  .sidebar {
    display: none;
  }

  .mobile-type-bar {
    display: block;
    margin-bottom: 12px;
  }

  .mobile-type-bar .type-seg {
    margin-bottom: 0;
  }

  .mobile-type-bar .type-seg-btn {
    flex-direction: row;
    gap: 5px;
    padding: 6px 8px;
    font-size: 0.8rem;
  }

  .feed-meta {
    flex-direction: column;
    align-items: flex-start;
    gap: 6px;
  }

  .page-shell,
  .detail-shell {
    padding: 18px 14px 44px;
  }

  .source-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .footer-inner {
    padding: 14px;
  }
}

/* Mobile (< 768px) — Stacked health cards + single-column sources */
@media (max-width: 767px) {
  .source-grid {
    grid-template-columns: minmax(0, 1fr);
    gap: 10px;
  }

  .sources-controls {
    flex-direction: column;
    align-items: stretch;
  }

  .sources-controls-right {
    flex-direction: column;
    align-items: stretch;
  }

  .source-search-wrap {
    flex: none;
    width: 100%;
    max-width: none;
  }

  .segmented-tabs {
    width: 100%;
  }

  .seg-tab {
    flex: 1;
    text-align: center;
  }

  .source-ext-links {
    margin-left: 0;
    width: 100%;
  }

  .health-table-wrap {
    border: 0;
    background: transparent;
  }

  .health-table,
  .health-table tbody,
  .health-table tr,
  .health-table td {
    display: block;
    width: 100%;
  }

  .health-table thead {
    display: none;
  }

  .health-table tbody tr {
    margin-bottom: 10px;
    padding: 12px 14px;
    border: 1px solid var(--border);
    border-radius: 9px;
    background: var(--bg-elevated);
  }

  .health-table td {
    padding: 4px 0;
    border: 0;
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 12px;
    font-size: 0.82rem;
  }

  .health-table td::before {
    content: attr(data-label);
    color: var(--text-faint);
    font-size: 0.74rem;
    flex-shrink: 0;
  }

  .health-table td:first-child {
    padding-bottom: 6px;
    margin-bottom: 4px;
    border-bottom: 1px solid var(--border);
    font-size: 0.92rem;
    font-weight: 600;
  }

  .health-table td:first-child::before {
    display: none;
  }

  .health-table .col-err {
    max-width: none;
    text-align: right;
  }

  .sub-card-grid,
  .sub-archive-grid {
    grid-template-columns: minmax(0, 1fr);
    gap: 10px;
  }

  .sub-panel {
    padding: 14px;
  }

  .sub-result-bar {
    flex-direction: column;
  }

  .sub-result-actions {
    width: 100%;
  }

  .sub-result-actions .sub-btn {
    flex: 1;
  }

  .sub-table-wrap {
    border: 0;
    background: transparent;
  }

  .sub-table,
  .sub-table tbody,
  .sub-table tr,
  .sub-table td {
    display: block;
    width: 100%;
  }

  .sub-table thead {
    display: none;
  }

  .sub-table tbody tr {
    margin-bottom: 10px;
    padding: 12px 14px;
    border: 1px solid var(--border);
    border-radius: 9px;
    background: var(--bg-elevated);
  }

  .sub-table td {
    padding: 5px 0;
    border: 0;
  }

  .sub-table td::before {
    content: attr(data-label);
    display: block;
    margin-bottom: 4px;
    color: var(--text-faint);
    font-size: 0.72rem;
    font-weight: 500;
  }

  .sub-table td:first-child {
    padding-bottom: 7px;
    margin-bottom: 5px;
    border-bottom: 1px solid var(--border);
    white-space: normal;
  }

  .sub-table td:first-child::before,
  .sub-table td.sub-td-actions::before {
    display: none;
  }

  .sub-td-actions {
    text-align: left;
    padding-top: 6px;
  }
}

@media (max-width: 559px) {
  .header-inner {
    flex-wrap: wrap;
    row-gap: 0;
    padding-top: 6px;
  }

  .brand-group {
    order: 1;
  }

  .header-tools {
    order: 2;
  }

  .nav {
    order: 3;
    flex-basis: 100%;
    gap: 16px;
    margin-top: 4px;
    border-top: 1px solid var(--border);
  }

  .nav a {
    padding: 9px 0;
  }
}
"""
