<script setup>
import { computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AppLayout from '@/layouts/AppLayout.vue'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const usesAppLayout = computed(() => route.meta.layout !== 'blank')

async function signOut() {
  await auth.logout()
  router.push({ name: 'login' })
}

// An expired token clears the session from the HTTP client; send the user back to log in.
watch(
  () => auth.isAuthenticated,
  (authenticated) => {
    if (!authenticated && !route.meta.public) {
      router.push({ name: 'login', query: { redirect: route.fullPath } })
    }
  },
)
</script>

<template>
  <AppLayout
    v-if="usesAppLayout"
    :role="auth.role"
    :user-name="auth.user?.name"
    :role-label="auth.roleLabel"
    @logout="signOut"
  >
    <RouterView v-slot="{ Component, route: current }">
      <Transition name="route" mode="out-in">
        <component :is="Component" :key="current.path" />
      </Transition>
    </RouterView>
  </AppLayout>
  <RouterView v-else />
</template>
