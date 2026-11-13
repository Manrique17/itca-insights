<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const email = ref('')
const password = ref('')
const error = ref('')
const submitting = ref(false)

// Only same-site paths are accepted as redirect targets.
const destination = computed(() => {
  const target = route.query.redirect
  return typeof target === 'string' && target.startsWith('/') && !target.startsWith('//') ? target : '/'
})

async function submit() {
  error.value = ''
  submitting.value = true
  try {
    await auth.login(email.value.trim(), password.value)
    await router.replace(destination.value)
  } catch (e) {
    error.value = e.userMessage ?? 'No se pudo iniciar sesión. Inténtalo de nuevo.'
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <main class="login">
    <section class="intro" aria-labelledby="login-title">
      <p class="brand">
        <span class="brand-mark" aria-hidden="true"></span>
        ITCA-FEPADE
      </p>
      <h1 id="login-title">ITCA Insights</h1>
      <p class="lead">Matrícula, deserción y rendimiento académico para coordinación y dirección.</p>
    </section>

    <form class="form" novalidate @submit.prevent="submit">
      <h2>Inicia sesión</h2>

      <div class="field">
        <label for="email">Correo institucional</label>
        <input
          id="email"
          v-model="email"
          type="email"
          name="email"
          autocomplete="username"
          inputmode="email"
          required
          :aria-invalid="error ? 'true' : 'false'"
          :aria-describedby="error ? 'login-error' : undefined"
        />
      </div>

      <div class="field">
        <label for="password">Contraseña</label>
        <input
          id="password"
          v-model="password"
          type="password"
          name="password"
          autocomplete="current-password"
          required
          :aria-invalid="error ? 'true' : 'false'"
          :aria-describedby="error ? 'login-error' : undefined"
        />
      </div>

      <p v-if="error" id="login-error" class="error" role="alert">{{ error }}</p>

      <button class="submit" type="submit" :disabled="submitting || !email || !password">
        {{ submitting ? 'Iniciando sesión…' : 'Iniciar sesión' }}
      </button>
    </form>
  </main>
</template>

<style scoped>
.login {
  display: grid;
  grid-template-columns: 1fr;
  align-content: center;
  gap: var(--space-6);
  min-height: 100vh;
  padding: var(--space-5) var(--space-4);
  max-width: 64rem;
  margin: 0 auto;
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  color: var(--color-ink-muted);
  font-weight: 600;
}

.brand-mark {
  width: 1.25rem;
  height: 1.25rem;
  border-radius: var(--radius-sm);
  background: linear-gradient(135deg, var(--color-loss) 0 50%, var(--color-warning) 50% 100%);
}

.intro h1 {
  margin-top: var(--space-3);
  font-size: var(--text-2xl);
  font-weight: 750;
  letter-spacing: -0.02em;
}

.lead {
  margin-top: var(--space-3);
  font-size: var(--text-md);
  color: var(--color-ink-muted);
  max-width: 32ch;
}

.form {
  display: grid;
  gap: var(--space-4);
  padding: var(--space-5);
  background: var(--color-surface);
  border: 1px solid var(--color-rule);
  border-top: 4px solid var(--color-brand);
  border-radius: var(--radius-md);
}

.field {
  display: grid;
  gap: var(--space-1);
}

label {
  font-weight: 600;
  font-size: var(--text-sm);
}

input {
  padding: var(--space-3);
  border: 1px solid var(--color-rule-strong);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  min-height: 2.75rem;
}

input[aria-invalid='true'] {
  border-color: var(--color-loss);
}

.error {
  padding: var(--space-3);
  border-left: 3px solid var(--color-loss);
  background: var(--color-loss-soft);
  color: var(--color-loss);
  font-size: var(--text-sm);
}

.submit {
  min-height: 2.75rem;
  border: 0;
  border-radius: var(--radius-sm);
  background: var(--color-brand);
  color: #fff;
  font-weight: 650;
  cursor: pointer;
  transition: background-color var(--duration-fast);
}

.submit:hover:not(:disabled) {
  background: #8c2d25;
}

.submit:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

@media (min-width: 48rem) {
  .login {
    grid-template-columns: 1.1fr 1fr;
    align-items: center;
    gap: var(--space-7);
    padding-inline: var(--space-6);
  }

  .form {
    padding: var(--space-6);
  }
}
</style>
