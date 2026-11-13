<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const props = defineProps({
  role: { type: String, default: null },
  userName: { type: String, default: '' },
  roleLabel: { type: String, default: '' },
})

defineEmits(['logout'])

const router = useRouter()
const route = useRoute()
const menuOpen = ref(false)

const navItems = computed(() =>
  router
    .getRoutes()
    .filter((r) => r.meta.nav)
    .filter((r) => !r.meta.roles || r.meta.roles.includes(props.role))
    .map((r) => ({ name: r.name, label: r.meta.nav, path: r.path })),
)

const toggleButton = ref(null)
const mainContent = ref(null)

// After navigating, move focus to the new content so screen readers announce the change.
watch(
  () => route.path,
  async (current, previous) => {
    menuOpen.value = false
    if (previous !== undefined && current !== previous) {
      await nextTick()
      mainContent.value?.focus({ preventScroll: true })
    }
  },
)

function onKeydown(event) {
  if (event.key === 'Escape' && menuOpen.value) {
    menuOpen.value = false
    toggleButton.value?.focus()
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <a class="skip-link" href="#main-content">Saltar al contenido</a>
  <div class="shell">
    <header class="masthead">
      <RouterLink class="brand" :to="{ name: 'summary' }" aria-label="ITCA Insights, ir al resumen">
        <span class="brand-mark" aria-hidden="true"></span>
        <span class="brand-text">ITCA <strong>Insights</strong></span>
      </RouterLink>
      <button
        ref="toggleButton"
        class="menu-toggle"
        type="button"
        aria-controls="primary-nav"
        :aria-expanded="menuOpen"
        @click="menuOpen = !menuOpen"
      >
        <span class="visually-hidden">{{ menuOpen ? 'Cerrar menú' : 'Abrir menú' }}</span>
        <span class="menu-icon" :class="{ open: menuOpen }" aria-hidden="true"></span>
      </button>
    </header>

    <nav id="primary-nav" class="nav" :class="{ open: menuOpen }" aria-label="Secciones del portal">
      <div class="nav-inner">
        <ul>
          <li v-for="item in navItems" :key="item.name">
            <RouterLink :to="{ name: item.name }" class="nav-link" exact-active-class="active">
              {{ item.label }}
            </RouterLink>
          </li>
        </ul>
        <div v-if="userName" class="session">
          <p class="session-name">{{ userName }}</p>
          <p class="session-role">{{ roleLabel }}</p>
          <button type="button" class="session-logout" @click="$emit('logout')">Cerrar sesión</button>
        </div>
      </div>
    </nav>

    <main id="main-content" ref="mainContent" class="content" tabindex="-1">
      <slot />
    </main>

    <footer class="footer">
      <p>ITCA-FEPADE, Escuela de Computación</p>
    </footer>
  </div>
</template>

<style scoped>
.shell {
  display: grid;
  grid-template-columns: 1fr;
  grid-template-rows: auto auto 1fr auto;
  grid-template-areas:
    'masthead'
    'nav'
    'content'
    'footer';
  min-height: 100vh;
}

.masthead {
  grid-area: masthead;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  padding: var(--space-3) var(--space-4);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-rule);
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  text-decoration: none;
  font-size: var(--text-md);
  font-weight: 450;
}

.brand strong {
  font-weight: 750;
}

.brand-mark {
  width: 1.5rem;
  height: 1.5rem;
  border-radius: var(--radius-sm);
  background: linear-gradient(135deg, var(--color-loss) 0 50%, var(--color-warning) 50% 100%);
}

.menu-toggle {
  display: inline-grid;
  place-items: center;
  width: 2.75rem;
  height: 2.75rem;
  border: 1px solid var(--color-rule);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  cursor: pointer;
}

.menu-icon,
.menu-icon::before,
.menu-icon::after {
  display: block;
  width: 1.25rem;
  height: 2px;
  background: var(--color-ink);
  transition: transform var(--duration-base) var(--ease-out), background-color var(--duration-fast);
}

.menu-icon {
  position: relative;
}

.menu-icon::before,
.menu-icon::after {
  content: '';
  position: absolute;
  left: 0;
}

.menu-icon::before {
  top: -6px;
}

.menu-icon::after {
  top: 6px;
}

.menu-icon.open {
  background: transparent;
}

.menu-icon.open::before {
  transform: translateY(6px) rotate(45deg);
}

.menu-icon.open::after {
  transform: translateY(-6px) rotate(-45deg);
}

.nav {
  grid-area: nav;
  display: grid;
  grid-template-rows: 0fr;
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-rule);
  transition: grid-template-rows var(--duration-base) var(--ease-out);
}

.nav-inner {
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}

.session {
  display: grid;
  gap: var(--space-1);
  margin-top: auto;
  padding: var(--space-4);
  border-top: 1px solid var(--color-rule);
}

.session-name {
  font-weight: 650;
  font-size: var(--text-sm);
}

.session-role {
  color: var(--color-ink-muted);
  font-size: var(--text-sm);
}

.session-logout {
  justify-self: start;
  margin-top: var(--space-2);
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--color-rule-strong);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  cursor: pointer;
}

.session-logout:hover {
  border-color: var(--color-ink);
}

.nav.open {
  grid-template-rows: 1fr;
}

.nav ul {
  list-style: none;
  margin: 0;
  padding: 0;
}

.nav-link {
  display: block;
  padding: var(--space-3) var(--space-4);
  text-decoration: none;
  color: var(--color-ink-muted);
  border-left: 3px solid transparent;
}

.nav-link:hover {
  color: var(--color-ink);
  background: var(--color-paper);
}

.nav-link.active {
  color: var(--color-ink);
  font-weight: 650;
  border-left-color: var(--color-brand);
  background: var(--color-paper);
}

.content {
  grid-area: content;
  width: 100%;
  max-width: var(--content-max);
  padding: var(--space-5) var(--space-4);
  outline: none;
}

.footer {
  grid-area: footer;
  padding: var(--space-4);
  color: var(--color-ink-muted);
  font-size: var(--text-sm);
  border-top: 1px solid var(--color-rule);
}

@media (min-width: 64rem) {
  .shell {
    grid-template-columns: var(--nav-width) 1fr;
    grid-template-rows: auto 1fr auto;
    grid-template-areas:
      'masthead masthead'
      'nav content'
      'nav footer';
  }

  .menu-toggle {
    display: none;
  }

  .nav {
    grid-template-rows: 1fr;
    border-bottom: 0;
    border-right: 1px solid var(--color-rule);
    padding-top: var(--space-4);
  }

  .content {
    padding: var(--space-6);
  }

  .footer {
    padding-inline: var(--space-6);
  }
}
</style>
