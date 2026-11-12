# Refactorización documentada: `useAsyncData`

Portal ITCA Insights (Vue 3, Composition API). Requisito B5 del proyecto de suficiencia.

## 1. Situación inicial

Las seis vistas del portal (resumen, matrícula, deserción, detalle de carrera, alertas y comparativa) consultan la API de la misma forma. Cada una repetía su propio bloque de estado y carga: variables `loading`, `error` y de datos, una función `load()`, `onMounted(load)` y un `watch` sobre los filtros globales de Pinia.

Versión anterior de `SummaryView.vue` (commit `003fc35`):

```js
const summary = ref(null)
const trend = ref([])
const dropoutByCareer = ref([])
const updatedAt = ref('')
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    await filters.ensureOptions()
    const { period, ...history } = filters.queryParams
    const [summaryResponse, trendResponse, dropoutResponse] = await Promise.all([
      fetchSummary(filters.queryParams),
      fetchEnrollmentTrends(history),
      fetchDropout(history),
    ])
    summary.value = summaryResponse.data
    trend.value = trendResponse.data.total
    dropoutByCareer.value = dropoutResponse.data.by_career
    updatedAt.value = summaryResponse.meta.data_updated_at
  } catch (e) {
    error.value = e.userMessage ?? 'No se pudo cargar el resumen.'
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch(() => filters.queryParams, load, { deep: true })
```

El mismo patrón, con pequeñas variaciones, estaba copiado en las otras cinco vistas.

## 2. Problemas detectados

| # | Problema | Consecuencia |
|---|---|---|
| 1 | **Código duplicado** en 6 vistas | Un cambio en el manejo de errores o de carga había que repetirlo seis veces, con riesgo de olvidar alguna |
| 2 | **Condición de carrera** | Si el usuario cambiaba de periodo dos veces seguidas y la primera respuesta llegaba después de la segunda, la vista mostraba los datos del periodo anterior aunque el selector indicara el nuevo |
| 3 | **Petición duplicada en la primera carga** | `load()` llamaba a `ensureOptions()`, que fija el periodo actual; ese cambio disparaba el `watch` y se hacía una segunda petición idéntica |
| 4 | **Responsabilidades mezcladas** | La vista conocía detalles de infraestructura (filtros, opciones, secuencia de carga) en lugar de solo decir qué datos necesita |

Los problemas 2 y 3 no eran visibles a simple vista. Se comprobaron con pruebas automatizadas (sección 5).

## 3. Mejora aplicada

La lógica se extrajo a dos *composables* en `frontend/src/composables/`:

**`useAsyncData(fetcher, options)`** es genérico y no depende de Pinia. Administra `data`, `meta`, `loading`, `error` y `updatedAt`. Cada llamada a `reload()` recibe un número de secuencia; si llega la respuesta de una petición que ya fue superada por otra más reciente, se descarta. Eso elimina la condición de carrera.

```js
async function reload() {
  const request = ++latestRequest
  loading.value = true
  error.value = ''
  try {
    const response = await fetcher()
    if (request !== latestRequest) return
    data.value = response.data
    meta.value = response.meta
  } catch (e) {
    if (request !== latestRequest) return
    error.value = e?.userMessage ?? fallbackMessage
  } finally {
    if (request === latestRequest) loading.value = false
  }
}
```

**`useDashboardData(fetcher, { sources, fallbackMessage })`** conecta `useAsyncData` con los filtros globales. Espera a que existan las opciones de filtro, consulta una sola vez y vuelve a consultar cuando cambia la selección o cualquier fuente adicional, por ejemplo el desglose en Matrícula o el código de carrera en el detalle.

Versión nueva de `SummaryView.vue`:

```js
const { data, loading, error, updatedAt, reload } = useDashboardData(
  async (params) => {
    const { period, ...history } = params
    const [summaryResponse, trendResponse, dropoutResponse] = await Promise.all([
      fetchSummary(params),
      fetchEnrollmentTrends(history),
      fetchDropout(history),
    ])
    return {
      data: {
        summary: summaryResponse.data,
        trend: trendResponse.data.total,
        dropoutByCareer: dropoutResponse.data.by_career,
      },
      meta: summaryResponse.meta,
    }
  },
  { fallbackMessage: 'No se pudo cargar el resumen.' },
)
```

Las vistas de una sola consulta quedaron en una línea efectiva. Por ejemplo, `DropoutView.vue`:

```js
const { data: dropout, loading, error, updatedAt, reload } = useDashboardData(
  ({ period, ...params }) => fetchDropout(params),
  { fallbackMessage: 'No se pudo cargar la deserción.' },
)
```

Las plantillas no cambiaron, salvo el botón de reintento, que ahora llama a `reload`.

## 4. Resultados medidos

Líneas del bloque `<script setup>` de cada vista:

| Vista | Antes | Después |
|---|---:|---:|
| Resumen | 67 | 60 |
| Matrícula | 73 | 57 |
| Deserción | 59 | 41 |
| Detalle de carrera | 74 | 55 |
| Alertas | 44 | 26 |
| Comparativa | 55 | 37 |
| **Total vistas** | **372** | **276** |

- Se eliminaron 96 líneas duplicadas de las vistas. La lógica vive ahora en un solo lugar, en 70 líneas de *composables* probadas de forma aislada.
- Peticiones al abrir el resumen: **2 antes, 1 después**.
- La condición de carrera quedó **corregida**.

## 5. Verificación

Antes de modificar el código se escribió una prueba que reproduce la condición de carrera (`tests/views.spec.js`, "ignores a slow response that arrives after a newer selection"):

1. Se selecciona un periodo cuya respuesta tarda.
2. Se selecciona otro periodo cuya respuesta llega primero.
3. Llega la respuesta lenta.
4. Se espera que la vista muestre los datos del segundo periodo.

| Prueba | Con el código anterior (`003fc35`) | Con `useAsyncData` |
|---|---|---|
| Respuesta lenta tras una selección nueva | Falla: muestra los datos viejos | Pasa |
| Una sola petición en la primera carga | Falla: 2 llamadas | Pasa |

Además se agregaron 6 pruebas unitarias para `useAsyncData` (`tests/useAsyncData.spec.js`): estado inicial, datos y metadatos, mensaje de error de la API, mensaje genérico, respuestas superpuestas y errores de peticiones superadas. La suite completa del frontend pasó de 46 a 53 pruebas, todas en verde.

## 6. Justificación

- **DRY (no repetirse):** una sola implementación del ciclo carga, éxito y error.
- **Corrección:** la secuencia de peticiones resuelve un error real que la duplicación había multiplicado por seis.
- **Responsabilidad única:** las vistas solo describen qué datos piden y cómo se muestran; el *composable* se encarga del cuándo y del estado.
- **Testabilidad:** el comportamiento asíncrono se prueba una vez, sin montar componentes.
- **Composition API:** es el mecanismo idiomático de Vue 3 para reutilizar lógica con estado entre componentes, sin *mixins*.
