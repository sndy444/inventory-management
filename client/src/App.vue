<template>
  <div class="app-shell" :class="{ collapsed: sidebarCollapsed }">
    <!-- Backdrop only exists for the mobile drawer; clicking it closes the sidebar -->
    <div v-if="sidebarOpen" class="sidebar-backdrop" @click="sidebarOpen = false"></div>

    <aside id="app-sidebar" class="sidebar" :class="{ open: sidebarOpen }">
      <div class="sidebar-brand">
        <div class="sidebar-brand-text">
          <span class="sidebar-brand-name">{{ t('nav.companyName') }}</span>
          <span class="sidebar-brand-sub">{{ t('nav.subtitle') }}</span>
        </div>
        <!-- Desktop-only collapse toggle (hidden in drawer mode) -->
        <button
          class="sidebar-collapse"
          type="button"
          :aria-label="sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'"
          :title="sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'"
          :aria-expanded="!sidebarCollapsed"
          aria-controls="app-sidebar"
          @click="toggleCollapsed"
        >
          <svg viewBox="0 0 20 20" width="20" height="20" fill="none" stroke="currentColor"
               stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M3.5 4.5h13v11h-13z" />
            <path d="M8 4.5v11" />
          </svg>
        </button>
      </div>

      <nav class="sidebar-nav" aria-label="Primary">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="sidebar-link"
          :title="t(item.labelKey)"
          :aria-label="t(item.labelKey)"
        >
          <svg class="sidebar-icon" viewBox="0 0 20 20" width="20" height="20" fill="none"
               stroke="currentColor" stroke-width="1.75" stroke-linecap="round"
               stroke-linejoin="round" aria-hidden="true">
            <path v-for="d in item.icon" :key="d" :d="d" />
          </svg>
          <span class="sidebar-label">{{ t(item.labelKey) }}</span>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <ProfileMenu
          @show-profile-details="showProfileDetails = true"
          @show-tasks="showTasks = true"
        />
      </div>
    </aside>

    <div class="app-body">
      <header class="topbar">
        <button
          class="sidebar-toggle"
          type="button"
          aria-label="Toggle navigation"
          aria-controls="app-sidebar"
          :aria-expanded="sidebarOpen"
          @click="sidebarOpen = !sidebarOpen"
        >
          <svg viewBox="0 0 20 20" width="20" height="20" fill="none" stroke="currentColor"
               stroke-width="1.75" stroke-linecap="round" aria-hidden="true">
            <path d="M3 5h14M3 10h14M3 15h14" />
          </svg>
        </button>
        <FilterBar />
        <LanguageSwitcher />
      </header>
      <main class="main-content">
        <router-view />
      </main>
    </div>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])
    const route = useRoute()

    // Sidebar items: single source for nav. icon = array of SVG path strings (20px grid, stroke icons)
    const navItems = [
      { to: '/', labelKey: 'nav.overview', icon: ['M3 9.5L10 3l7 6.5', 'M5 8.5V17h10V8.5'] },
      { to: '/inventory', labelKey: 'nav.inventory', icon: ['M3 6.5L10 3l7 3.5v7L10 17l-7-3.5z', 'M3 6.5L10 10l7-3.5', 'M10 10v7'] },
      { to: '/orders', labelKey: 'nav.orders', icon: ['M5 3h10v14H5z', 'M8 7h4M8 10h4M8 13h2'] },
      { to: '/spending', labelKey: 'nav.finance', icon: ['M3 6h14v9H3z', 'M3 9h14', 'M6 12.5h2'] },
      { to: '/demand', labelKey: 'nav.demandForecast', icon: ['M3 16l4.5-5 3 3L17 5', 'M13 5h4v4'] },
      { to: '/restocking', labelKey: 'nav.restocking', icon: ['M16 10a6 6 0 11-1.76-4.24', 'M16 3.5v3h-3'] },
      { to: '/reports', labelKey: 'nav.reports', icon: ['M4 17V9M10 17V3M16 17v-5'] }
    ]

    // Mobile drawer state; closes on route change and Escape
    const sidebarOpen = ref(false)
    watch(() => route.path, () => { sidebarOpen.value = false })
    const onKeydown = (e) => {
      if (e.key === 'Escape') sidebarOpen.value = false
    }
    window.addEventListener('keydown', onKeydown)

    // Desktop collapse: a saved user choice wins; otherwise auto-collapse on tablet-width desktops.
    // (Below 900px the drawer is used and this state is ignored by CSS.)
    const STORAGE_KEY = 'sidebarCollapsed'
    const readPref = () => {
      try {
        const v = window.localStorage.getItem(STORAGE_KEY)
        return v === null ? null : v === 'true'
      } catch (e) {
        return null // storage unavailable (privacy mode etc.)
      }
    }
    const userPref = ref(readPref())
    const mq = window.matchMedia('(max-width: 1200px)')
    const isTablet = ref(mq.matches)
    const onMq = (e) => { isTablet.value = e.matches }
    mq.addEventListener('change', onMq)
    const sidebarCollapsed = computed(() => userPref.value ?? isTablet.value)
    const toggleCollapsed = () => {
      userPref.value = !sidebarCollapsed.value
      try {
        window.localStorage.setItem(STORAGE_KEY, String(userPref.value))
      } catch (e) {
        // ignore: choice just is not persisted
      }
    }

    onBeforeUnmount(() => {
      window.removeEventListener('keydown', onKeydown)
      mq.removeEventListener('change', onMq)
    })

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    onMounted(loadTasks)

    return {
      t,
      navItems,
      sidebarOpen,
      sidebarCollapsed,
      toggleCollapsed,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
/* ---------- Design tokens ---------- */
:root {
  /* Color */
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-surface-muted: #f1f5f9;
  --color-border: #e2e8f0;
  --color-border-strong: #cbd5e1;
  --color-text: #0f172a;
  --color-text-body: #334155;
  --color-text-muted: #64748b;
  --color-accent: #4f46e5;
  --color-accent-hover: #4338ca;
  --color-accent-soft: #eef2ff;
  --color-sidebar-bg: #0f172a;
  --color-sidebar-text: #cbd5e1;
  --color-sidebar-muted: #94a3b8;
  --color-sidebar-hover-bg: rgba(255, 255, 255, 0.06);
  --color-sidebar-active-bg: rgba(255, 255, 255, 0.1);
  --color-success: #059669;
  --color-success-soft: #d1fae5;
  --color-success-text: #065f46;
  --color-warning: #ea580c;
  --color-warning-soft: #fed7aa;
  --color-warning-text: #92400e;
  --color-danger: #dc2626;
  --color-danger-soft: #fecaca;
  --color-danger-text: #991b1b;
  --color-danger-bg: #fef2f2;
  --color-info-soft: #dbeafe;
  --color-info-text: #1e40af;
  --color-backdrop: rgba(15, 23, 42, 0.5);

  /* Spacing: 4px base scale */
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 24px;
  --space-6: 32px;
  --space-8: 48px;

  /* Shape and depth */
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-pill: 999px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);
  --shadow-lg: 0 10px 25px rgba(15, 23, 42, 0.12);
  --ring-focus: 0 0 0 3px rgba(79, 70, 229, 0.35);

  /* Type */
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  --text-xs: 0.75rem;
  --text-sm: 0.875rem;
  --text-base: 1rem;
  --text-lg: 1.125rem;
  --text-xl: 1.25rem;
  --text-2xl: 1.5rem;
  --text-3xl: 2.25rem;

  /* Layout */
  --sidebar-width: 240px;
  --sidebar-width-collapsed: 64px;
  --topbar-height: 68px; /* label-over-select filters (2px gap) + 2 x space-2 padding */
  --control-height: 36px;
  --content-max-width: 1600px;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: var(--font-sans);
  background: var(--color-bg);
  color: var(--color-text-body);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* Visible keyboard focus everywhere (mouse clicks do not trigger it) */
:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}

/* ---------- App shell ---------- */
.app-shell {
  /* --sidebar-w is the live width; the grid column and sidebar both follow it */
  --sidebar-w: var(--sidebar-width);
  display: grid;
  grid-template-columns: var(--sidebar-w) minmax(0, 1fr);
  min-height: 100vh;
  transition: grid-template-columns 0.2s ease;
}

.app-shell.collapsed {
  --sidebar-w: var(--sidebar-width-collapsed);
}

.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--color-sidebar-bg);
  color: var(--color-sidebar-text);
  /* overflow stays visible so the profile dropdown can extend outside the 64px rail;
     the nav list scrolls on its own instead */
  overflow: visible;
  z-index: 200;
}

.sidebar-brand {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-2);
  padding: var(--space-5) var(--space-4) var(--space-4);
}

.sidebar-brand-text {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  min-width: 0;
}

.sidebar-collapse {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: var(--control-height);
  height: var(--control-height);
  background: transparent;
  border: none;
  border-radius: var(--radius-md);
  color: var(--color-sidebar-muted);
  cursor: pointer;
}

.sidebar-collapse:hover {
  background: var(--color-sidebar-hover-bg);
  color: #ffffff;
}

.sidebar-collapse:focus-visible {
  outline: 2px solid #a5b4fc;
  outline-offset: -2px;
}

.sidebar-brand-name {
  color: #ffffff;
  font-size: var(--text-lg);
  font-weight: 700;
  letter-spacing: -0.025em;
  overflow-wrap: anywhere;
}

.sidebar-brand-sub {
  color: var(--color-sidebar-muted);
  font-size: var(--text-xs);
}

.sidebar-nav {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-2) var(--space-3);
}

.sidebar-link {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-height: var(--control-height);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-md);
  color: var(--color-sidebar-text);
  text-decoration: none;
  font-size: var(--text-sm);
  font-weight: 500;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.sidebar-icon {
  flex-shrink: 0;
}

/* min-width: 0 + wrapping keeps long translated labels inside the 240px column */
.sidebar-label {
  min-width: 0;
  overflow-wrap: anywhere;
}

.sidebar-link:hover {
  background: var(--color-sidebar-hover-bg);
  color: #ffffff;
}

/* Exact match for '/', prefix match for the rest: vue-router's own classes handle both */
.sidebar-link.router-link-active {
  background: var(--color-sidebar-active-bg);
  color: #ffffff;
}

/* Accent bar so the active state is not conveyed by color alone */
.sidebar-link.router-link-active::before {
  content: '';
  position: absolute;
  left: calc(-1 * var(--space-3));
  top: var(--space-2);
  bottom: var(--space-2);
  width: 3px;
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
  background: var(--color-accent);
}

.sidebar-link:focus-visible,
.sidebar-toggle:focus-visible {
  outline: 2px solid #a5b4fc;
  outline-offset: -2px;
}

.sidebar-footer {
  padding: var(--space-3);
  border-top: 1px solid var(--color-sidebar-hover-bg);
}

.app-body {
  /* min-width: 0 stops wide tables/charts from stretching the grid column */
  min-width: 0;
  display: flex;
  flex-direction: column;
}

/* Sticky top bar. Height is --topbar-height unless filters wrap on narrow screens */
.topbar {
  position: sticky;
  top: 0;
  z-index: 100;
  display: flex;
  align-items: center;
  gap: var(--space-4);
  min-height: var(--topbar-height);
  padding: var(--space-2) var(--space-6);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}

.sidebar-toggle {
  display: none;
  align-items: center;
  justify-content: center;
  width: var(--control-height);
  height: var(--control-height);
  flex-shrink: 0;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  color: var(--color-text-body);
  cursor: pointer;
}

.sidebar-backdrop {
  display: none;
}

.main-content {
  flex: 1;
  width: 100%;
  max-width: var(--content-max-width);
  margin: 0 auto;
  padding: var(--space-6);
}

/* Icons-only rail (desktop only; the drawer below 900px always shows full labels) */
@media (min-width: 901px) {
  .app-shell.collapsed .sidebar-brand {
    flex-direction: column;
    align-items: center;
    padding: var(--space-4) var(--space-2);
  }

  .app-shell.collapsed .sidebar-brand-text,
  .app-shell.collapsed .sidebar-label {
    /* visually hidden but still available to screen readers */
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip: rect(0 0 0 0);
    white-space: nowrap;
  }

  .app-shell.collapsed .sidebar-nav {
    padding: var(--space-2);
    align-items: center;
  }

  .app-shell.collapsed .sidebar-link {
    justify-content: center;
    width: var(--control-height);
    padding: var(--space-2);
  }

  .app-shell.collapsed .sidebar-link.router-link-active::before {
    left: calc(-1 * var(--space-2));
  }

  .app-shell.collapsed .sidebar-footer {
    padding: var(--space-2);
  }
}

@media (prefers-reduced-motion: reduce) {
  .app-shell,
  .sidebar {
    transition: none;
  }
}

/* Below ~900px the sidebar becomes an off-canvas drawer */
@media (max-width: 900px) {
  .app-shell {
    grid-template-columns: minmax(0, 1fr);
  }

  .sidebar {
    position: fixed;
    inset: 0 auto 0 0;
    width: var(--sidebar-width);
    transform: translateX(-100%);
    transition: transform 0.2s ease;
    z-index: 300;
  }

  .sidebar.open {
    transform: translateX(0);
    box-shadow: var(--shadow-lg);
  }

  .sidebar-backdrop {
    display: block;
    position: fixed;
    inset: 0;
    background: var(--color-backdrop);
    z-index: 250;
  }

  .sidebar-toggle {
    display: inline-flex;
  }

  .sidebar-collapse {
    display: none;
  }

  .topbar {
    padding: var(--space-2) var(--space-4);
  }

  .main-content {
    padding: var(--space-4);
  }
}

/* ---------- Shared components ---------- */
.page-header {
  margin-bottom: var(--space-5);
}

.page-header h2 {
  font-size: var(--text-2xl);
  font-weight: 700;
  color: var(--color-text);
  margin-bottom: var(--space-1);
  letter-spacing: -0.025em;
}

.page-header p {
  color: var(--color-text-muted);
  font-size: var(--text-sm);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: var(--space-5);
  margin-bottom: var(--space-5);
}

.stat-card {
  background: var(--color-surface);
  padding: var(--space-5);
  border-radius: var(--radius-lg);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.stat-card:hover {
  border-color: var(--color-border-strong);
  box-shadow: var(--shadow-md);
}

.stat-label {
  color: var(--color-text-muted);
  font-size: var(--text-sm);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: var(--text-3xl);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.stat-card.warning .stat-value { color: var(--color-warning); }
.stat-card.success .stat-value { color: var(--color-success); }
.stat-card.danger .stat-value { color: var(--color-danger); }
.stat-card.info .stat-value { color: var(--color-accent); }

.card {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  padding: var(--space-5);
  border: 1px solid var(--color-border);
  box-shadow: var(--shadow-sm);
  margin-bottom: var(--space-5);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--color-border);
}

.card-title {
  font-size: var(--text-lg);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--color-bg);
  border-top: 1px solid var(--color-border);
  border-bottom: 1px solid var(--color-border);
}

th {
  text-align: left;
  padding: var(--space-3) var(--space-4);
  font-weight: 600;
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

td {
  padding: var(--space-3) var(--space-4);
  border-top: 1px solid var(--color-surface-muted);
  color: var(--color-text-body);
  font-size: var(--text-sm);
}

tbody tr {
  transition: background-color 0.15s ease;
}

tbody tr:hover {
  background: var(--color-bg);
}

/* Badges: pill with soft tinted background */
.badge {
  display: inline-block;
  padding: var(--space-1) var(--space-3);
  border-radius: var(--radius-pill);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.badge.success,
.badge.increasing {
  background: var(--color-success-soft);
  color: var(--color-success-text);
}

.badge.warning,
.badge.medium {
  background: var(--color-warning-soft);
  color: var(--color-warning-text);
}

.badge.danger,
.badge.decreasing,
.badge.high {
  background: var(--color-danger-soft);
  color: var(--color-danger-text);
}

.badge.info,
.badge.low {
  background: var(--color-info-soft);
  color: var(--color-info-text);
}

.badge.stable {
  background: var(--color-accent-soft);
  color: var(--color-accent-hover);
}

/* Grid items default to min-width:auto, so wide chart content stretched the 1fr columns
   and caused page-level horizontal scroll at tablet widths. Let them shrink instead. */
.charts-grid > *,
.kpi-grid > * {
  min-width: 0;
}

/* Shared buttons (opt-in classes; existing view buttons keep their scoped styles) */
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  height: var(--control-height);
  padding: 0 var(--space-4);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-md);
  background: var(--color-surface);
  color: var(--color-text-body);
  font-family: inherit;
  font-size: var(--text-sm);
  font-weight: 500;
  cursor: pointer;
  transition: background-color 0.15s ease, border-color 0.15s ease;
}

.btn:hover:not(:disabled) { background: var(--color-bg); }

.btn-primary {
  background: var(--color-accent);
  border-color: var(--color-accent);
  color: #ffffff;
}

.btn-primary:hover:not(:disabled) {
  background: var(--color-accent-hover);
  border-color: var(--color-accent-hover);
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* Base form controls. :where() keeps specificity at 0 so scoped view styles still win */
:where(select, input[type='text'], input[type='number'], input[type='search'], input[type='date']) {
  height: var(--control-height);
  padding: 0 var(--space-3);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-md);
  background: var(--color-surface);
  color: var(--color-text);
  font-family: inherit;
  font-size: var(--text-sm);
}

:where(select, input):focus-visible {
  outline: none;
  border-color: var(--color-accent);
  box-shadow: var(--ring-focus);
}

/* Shared modal look; modal components can adopt these classes */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: var(--color-backdrop);
  display: flex;
  align-items: center;
  justify-content: center;
}

.modal-content {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-lg);
}

.loading {
  text-align: center;
  padding: var(--space-8);
  color: var(--color-text-muted);
  font-size: var(--text-sm);
}

.error {
  background: var(--color-danger-bg);
  border: 1px solid var(--color-danger-soft);
  color: var(--color-danger-text);
  padding: var(--space-4);
  border-radius: var(--radius-md);
  margin: var(--space-4) 0;
  font-size: var(--text-sm);
}
</style>
