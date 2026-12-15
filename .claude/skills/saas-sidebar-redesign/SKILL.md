---
name: saas-sidebar-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface with a vertical left sidebar instead of a top nav bar, consistent spacing, and a polished professional look. Use when asked to modernize, restyle, or "SaaS-ify" a Vue 3 app, move navigation to a sidebar, or establish a design system for an existing Vue UI.
---

# SaaS Sidebar Redesign (Vue 3)

Convert a Vue 3 app from a top-nav layout to a SaaS-style shell: fixed left sidebar, slim top bar, scrollable content area, and a shared token-based design system. Behavior, routes, data flow, and i18n keys must not change; this is a visual and layout refactor.

## Ground rules

1. **Read project rules first.** Check `CLAUDE.md` (root and `client/`) for design constraints (palette, "no emojis", chart style) and delegation rules (for example, "any .vue change goes to the vue-expert subagent"). Project rules override this skill's defaults.
2. **Preserve behavior.** Keep route paths, `router-link` targets, active-state logic, emitted events, props, `t('...')` i18n keys, and API calls untouched.
3. **No new dependencies.** Use inline SVG for icons and plain CSS with custom properties. Do not add a UI library or icon package.
4. **Tokens, not magic numbers.** Every color, spacing, radius, shadow, and font size in new CSS comes from a CSS variable.
5. **Comment non-obvious CSS/logic** (sticky offsets, z-index stacking, mobile breakpoints, why a `min-width: 0` exists).

## Step 1: Discover

Before editing, read and note:
- The root component (`App.vue`): header/nav markup, global `<style>` block, any layout wrappers.
- The router file (`main.js` / `router/index.js`): the full route list; this becomes the sidebar items.
- Shared chrome that lives in the header (language switcher, profile menu, filter bar, notifications) and which components own it.
- Existing global classes reused by views (`.card`, `.page-header`, `.stats-grid`, `.badge`, tables) and hard-coded colors/spacing scattered across views.
- Responsive rules and any `position: sticky/fixed` elements (modals, filter bars) that depend on the old header height.

Summarize the plan to the user in a few lines (what moves where) before large edits.

## Step 2: Design tokens

Define once in the global stylesheet (`:root`). Adjust the palette to the project's brand; default to a restrained slate scale with one accent.

```css
:root {
  /* Color */
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-border: #e2e8f0;
  --color-text: #0f172a;
  --color-text-muted: #64748b;
  --color-accent: #2563eb;
  --color-accent-soft: #eff6ff;
  --color-sidebar-bg: #0f172a;
  --color-sidebar-text: #cbd5e1;
  --color-sidebar-active-bg: rgba(255, 255, 255, 0.08);
  --color-success: #16a34a;
  --color-warning: #d97706;
  --color-danger: #dc2626;

  /* Spacing: 4px base scale. Use only these. */
  --space-1: 4px;  --space-2: 8px;  --space-3: 12px;
  --space-4: 16px; --space-5: 24px; --space-6: 32px; --space-8: 48px;

  /* Shape and depth */
  --radius-sm: 6px; --radius-md: 8px; --radius-lg: 12px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);

  /* Type */
  --font-sans: Inter, -apple-system, "Segoe UI", Roboto, sans-serif;
  --text-xs: 12px; --text-sm: 14px; --text-base: 16px; --text-xl: 20px; --text-2xl: 24px;

  /* Layout */
  --sidebar-width: 240px;
  --sidebar-width-collapsed: 64px;
  --topbar-height: 56px;
}
```

## Step 3: App shell

Replace the top-nav markup in the root component with this structure (keep existing child components and modals):

```vue
<div class="app-shell">
  <aside class="sidebar" :class="{ open: sidebarOpen }">
    <div class="sidebar-brand">...logo / company name...</div>
    <nav class="sidebar-nav" aria-label="Primary">
      <router-link v-for="item in navItems" :key="item.to" :to="item.to" class="sidebar-link">
        <svg class="sidebar-icon" ...><!-- inline 20x20 icon --></svg>
        <span>{{ t(item.labelKey) }}</span>
      </router-link>
    </nav>
    <div class="sidebar-footer">...profile menu...</div>
  </aside>

  <div class="app-body">
    <header class="topbar">
      <button class="sidebar-toggle" aria-label="Toggle navigation">...</button>
      <!-- page-level actions: language switcher, filter bar trigger -->
    </header>
    <main class="main-content"><router-view /></main>
  </div>
</div>
```

Guidance:
- Drive `navItems` from a single array (`{ to, labelKey, icon }`) rather than repeating `router-link` blocks. Use the router's own active class (`router-link-exact-active` for `/`, `router-link-active` for others) instead of `$route.path ===` comparisons, unless the existing logic has special cases.
- Layout CSS: `.app-shell { display: grid; grid-template-columns: var(--sidebar-width) 1fr; min-height: 100vh; }`. Sidebar is `position: sticky; top: 0; height: 100vh; overflow-y: auto`. `.app-body` gets `min-width: 0` so wide tables and charts do not blow out the grid.
- Active link: accent-colored left indicator or soft background, never only a color change (accessibility).
- Icons: one consistent set, 20px, `stroke="currentColor"`, `stroke-width="1.75"`, `fill="none"`. Never emojis if the project forbids them.
- Move any sticky element that used the old header offset (filter bars, table headers) to `top: var(--topbar-height)`.
- Relocate header widgets (language switcher, profile menu) to the sidebar footer or the top bar; check their dropdowns still open in the right direction (a sidebar-footer menu should open upward).
- Mobile (below ~900px): sidebar becomes an off-canvas drawer toggled by the top bar button, with a backdrop and `Escape` to close; close it on route change.

## Step 4: Consistency pass

Apply across all views and shared components:
- **Page header:** one pattern (`h2` + muted description, `--space-5` below).
- **Cards:** `--color-surface`, 1px `--color-border`, `--radius-lg`, `--shadow-sm`, `--space-5` padding.
- **Grids/gaps:** replace ad-hoc `px` values with `--space-*`; page padding `--space-6`, card gap `--space-5`, inline gap `--space-3`.
- **Tables:** uppercase `--text-xs` muted header on a subtle background, `--space-3 --space-4` cell padding, row hover, no heavy borders.
- **Badges/status:** pill radius, soft tinted background with matching text (success/warning/danger/info).
- **Buttons/inputs:** shared heights (36px), `--radius-md`, visible `:focus-visible` ring using the accent, disabled states.
- **Modals:** consistent radius, shadow, padding, and backdrop.
- **Typography:** one font stack, limited size scale, muted secondary text.
- Search for leftover hard-coded colors and spacing (`grep -rn "#[0-9a-fA-F]\{3,6\}" client/src/views`) and convert the repeated ones to tokens. Do not rewrite chart internals that depend on specific data-viz colors unless they clash.

Work in this order to keep the app runnable at each step: tokens, shell (root component), shared components (filter bar, modals, menus), then each view.

## Step 5: Verify

1. Run the production build (`npm run build`); it must pass.
2. Start the dev server and check every route in a browser (Playwright MCP if available): sidebar highlights the active route, content is not clipped or overlapped, no horizontal page scroll at 1280px.
3. Resize to about 800px: drawer opens/closes, content reflows.
4. Exercise language switching and the profile menu/modals; long translated labels (for example Japanese) must not wrap or overflow the sidebar.
5. Check the browser console for new errors.
6. Keyboard test: Tab reaches every sidebar link with a visible focus ring.
7. Take before/after screenshots of two or three key pages and share them with the user.

## Definition of done

- No top nav bar remains; navigation lives in the left sidebar with an active indicator.
- All colors, spacing, radii, and shadows in touched files come from tokens.
- Every route renders correctly at desktop and tablet widths.
- Routes, i18n keys, props/events, and API usage are unchanged; build passes.
- Summary lists files changed, tokens introduced, and anything intentionally left alone.
