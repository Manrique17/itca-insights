<template>
  <section aria-labelledby="page-title" class="not-found">
    <h1 id="page-title">Esta página no existe</h1>
    <p>Revisa la dirección o vuelve al resumen general.</p>
    <RouterLink :to="{ name: 'summary' }">Ir al resumen</RouterLink>
  </section>
</template>

<style scoped>
.not-found {
  display: grid;
  gap: var(--space-3);
  justify-items: start;
}
</style>
