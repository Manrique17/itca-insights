<script setup>
defineProps({
  code: { type: String, required: true },
})
</script>

<template>
  <section aria-labelledby="page-title">
    <h1 id="page-title">Carrera {{ code }}</h1>
    <p>Tendencia de matrícula, reprobación por materia y cohortes de la carrera.</p>
  </section>
</template>
