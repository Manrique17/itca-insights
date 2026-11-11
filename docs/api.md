# ITCA Insights — Documentación de la API

API REST construida con Laravel 12 sobre el Data Warehouse `itca_dw`. Expone los indicadores de matrícula, deserción y rendimiento académico que consume el portal Vue.js.

- **URL base:** `http://127.0.0.1:8000/api`
- **Formato:** JSON (UTF-8). Enviar `Accept: application/json`.
- **Autenticación:** token Bearer (Laravel Sanctum). Los tokens expiran a las 8 horas.
- **Conexión al DW:** solo lectura, con el rol `dw_reader`.

> En Windows se recomienda usar `127.0.0.1` en lugar de `localhost`: la resolución IPv6 de `localhost` agrega varios segundos de latencia a cada petición.

## Índice

| Método | Ruta | Descripción | Rol |
|---|---|---|---|
| POST | `/auth/login` | Inicia sesión y devuelve un token | Público |
| GET | `/auth/me` | Usuario autenticado | Todos |
| POST | `/auth/logout` | Revoca el token actual | Todos |
| GET | `/filters` | Opciones de filtro según el alcance del usuario | Todos |
| GET | `/summary` | Indicadores generales de un periodo | Todos |
| GET | `/enrollment/trends` | Evolución de la matrícula por periodo | Todos |
| GET | `/dropout` | Análisis de deserción | Todos |
| GET | `/careers/{code}` | Detalle de una carrera | Todos (coordinación solo su carrera) |
| GET | `/alerts` | Alertas de minería de datos | Todos |
| GET | `/institutional/comparison` | Comparativa entre sedes y carreras | Solo dirección |

## Convenciones

### Respuesta exitosa

```json
{
  "data": { },
  "meta": {
    "scope": { "period": "2025-I", "career": null, "campus": null, "modality": null, "shift": null },
    "data_updated_at": "2026-11-11 03:22:14.37738+00"
  }
}
```

- `meta.scope` indica el alcance **efectivamente aplicado** (después de las restricciones del rol).
- `meta.data_updated_at` es la fecha de la última ejecución exitosa del ETL.

### Errores

| Código | Situación | Cuerpo |
|---|---|---|
| 401 | Token ausente, inválido o expirado | `{ "message": "Unauthenticated." }` |
| 403 | El rol no tiene acceso al recurso | `{ "message": "This action is not available for your role." }` |
| 404 | Recurso inexistente | `{ "message": "Career not found." }` |
| 422 | Validación fallida | `{ "message": "...", "errors": { "campo": ["..."] } }` |
| 429 | Demasiados intentos de login (más de 10 por minuto) | `{ "message": "Too Many Attempts." }` |

### Filtros comunes (query string)

| Parámetro | Valores | Ejemplo |
|---|---|---|
| `period` | Código de periodo (`2020-I` … `2026-II`) | `period=2025-I` |
| `career` | Código de carrera (`TDS`, `IDS`, `THC`, `TIE`, `TIC`, `IMT`) | `career=IDS` |
| `campus` | Código de sede (`STE`, `SAN`, `SMI`, `ZAC`, `LUN`) | `campus=SMI` |
| `modality` | `in_person`, `virtual`, `blended` | `modality=virtual` |
| `shift` | `morning`, `afternoon`, `evening`, `weekend` | `shift=evening` |

Un valor que no existe en el Data Warehouse devuelve **422**.

### Alcance por rol

- **Dirección (`direction`):** ve toda la institución y puede combinar cualquier filtro.
- **Coordinación (`coordination`):** queda fijada a su carrera y sede asignadas. Si envía otros valores en `career` o `campus`, se ignoran y se aplica su asignación. Puede filtrar libremente por `period`, `modality` y `shift`.

### Valores `null`

- La deserción solo se confirma tras **dos ciclos consecutivos sin matrícula**. Por eso, en los dos periodos más recientes, `dropouts` y `dropout_rate` son `null` (no determinables), no `0`.
- El periodo en curso (`2026-II`) no tiene calificaciones: `failure_rate` y `avg_grade` son `null`.

---

## Autenticación

### `POST /auth/login`

```json
{ "email": "direccion@itca.edu.sv", "password": "Itca2026!" }
```

**200**

```json
{
  "data": {
    "token": "1|qmRCJHEU4cPppjFQPKN...",
    "user": {
      "id": 1,
      "name": "Dirección Académica",
      "email": "direccion@itca.edu.sv",
      "role": "direction",
      "scope": null
    }
  }
}
```

Para un coordinador, `scope` contiene su asignación: `{ "career_code": "TDS", "campus_code": "STE" }`.

**422:** credenciales incorrectas → `errors.email`.

### `GET /auth/me`

Devuelve el mismo objeto `user` del login.

### `POST /auth/logout`

**204** sin contenido. El token deja de ser válido.

### Usuarios de demostración

| Correo | Rol | Alcance |
|---|---|---|
| `direccion@itca.edu.sv` | direction | Toda la institución |
| `coordinacion.tds.ste@itca.edu.sv` | coordination | TDS / Santa Tecla |
| `coordinacion.tie.smi@itca.edu.sv` | coordination | TIE / San Miguel |

Contraseña de todos: `Itca2026!`

---

## Indicadores

### `GET /filters`

Opciones para los selectores del portal, ya limitadas al alcance del usuario.

```json
{
  "data": {
    "current_period": "2026-II",
    "periods": [
      { "code": "2020-I", "year": 2020, "cycle_number": 1, "is_in_progress": false, "dropout_determinable": true }
    ],
    "careers": [
      { "code": "IDS", "name": "Ingeniería en Desarrollo de Software", "level": "engineering", "duration_cycles": 10 }
    ],
    "campuses": [
      { "code": "STE", "name": "Sede Central Santa Tecla", "city": "Santa Tecla" }
    ],
    "modalities": ["blended", "in_person", "virtual"],
    "shifts": ["afternoon", "evening", "morning", "weekend"]
  }
}
```

### `GET /summary`

Indicadores del periodo indicado; si no se envía `period`, usa el periodo actual.

`GET /summary?period=2025-I`

```json
{
  "data": {
    "period": { "code": "2025-I", "year": 2025, "cycle_number": 1, "sequence": 11,
                "is_in_progress": false, "dropout_determinable": true },
    "enrollments": 695,
    "students": 695,
    "previous_enrollments": 638,
    "enrollment_variation_rate": 0.0893,
    "withdrawals": 23,
    "reinstatements": 18,
    "dropouts": 22,
    "dropout_rate": 0.0317,
    "failure_rate": 0.1992,
    "avg_grade": 7.33,
    "high_risk_active_students": 171,
    "bottleneck_modules": 12
  }
}
```

| Campo | Significado |
|---|---|
| `enrollment_variation_rate` | Variación de matrícula frente al periodo anterior (0.0893 = +8.93 %) |
| `dropout_rate` | Estudiantes cuyo último ciclo fue este periodo y luego desertaron ÷ matrículas del periodo |
| `failure_rate` | Materias reprobadas ÷ materias calificadas del periodo |
| `high_risk_active_students` | Estudiantes activos hoy clasificados en riesgo alto por la minería de datos |
| `bottleneck_modules` | Materias detectadas como cuello de botella |

### `GET /enrollment/trends`

Serie de los 14 periodos. Parámetro adicional opcional: `group_by` = `career` | `campus` | `modality` | `shift`.

`GET /enrollment/trends?group_by=shift`

```json
{
  "data": {
    "total": [
      { "period": "2020-I", "enrollments": 135, "students": 135, "withdrawals": 4, "reinstatements": 0, "variation_rate": null },
      { "period": "2020-II", "enrollments": 198, "students": 198, "withdrawals": 8, "reinstatements": 0, "variation_rate": 0.4667 }
    ],
    "breakdown": {
      "dimension": "shift",
      "series": [
        { "code": "afternoon", "label": "afternoon",
          "points": [ { "period": "2020-I", "enrollments": 3 }, { "period": "2020-II", "enrollments": 3 } ] }
      ]
    }
  }
}
```

Sin `group_by`, `breakdown` es `null`. Para `career` y `campus`, `label` contiene el nombre oficial.

### `GET /dropout`

Análisis de deserción en cuatro cortes. Ignora `period` porque muestra la historia completa.

```json
{
  "data": {
    "by_period": [
      { "period": "2025-I", "enrollments": 695, "dropouts": 22, "dropout_rate": 0.0317 },
      { "period": "2026-I", "enrollments": 695, "dropouts": null, "dropout_rate": null }
    ],
    "by_cohort": [
      { "cohort": "2020-I", "cohort_size": 135, "dropouts": 45, "graduates": 77, "active_students": 11, "dropout_rate": 0.3333 }
    ],
    "by_shift": [
      { "shift": "evening", "cohort_size": 382, "dropouts": 112, "graduates": 90, "active_students": 165, "dropout_rate": 0.2932 }
    ],
    "by_career": [
      { "career": "IDS", "label": "Ingeniería en Desarrollo de Software", "cohort_size": 209, "dropouts": 59,
        "graduates": 15, "active_students": 125, "dropout_rate": 0.2823 }
    ]
  }
}
```

- `by_period` sale del cubo OLAP (`olap.cube_enrollment`).
- `by_cohort`, `by_shift` y `by_career` salen del indicador del ETL `olap.ind_cohort_dropout`: desertores ÷ estudiantes que ingresaron.

### `GET /careers/{code}`

Detalle de una carrera. Un coordinador solo puede consultar su propia carrera (**403** en otro caso). Un código inexistente devuelve **404**.

`GET /careers/TDS`

```json
{
  "data": {
    "career": { "code": "TDS", "name": "Técnico en Ingeniería de Desarrollo de Software", "level": "technician", "duration_cycles": 4 },
    "summary": { "...": "mismo formato que /summary, limitado a la carrera" },
    "trend": [ { "period": "2020-I", "enrollments": 59, "students": 59, "withdrawals": 2, "reinstatements": 0, "variation_rate": null } ],
    "modules": [
      { "code": "TDS011", "name": "Fundamentos de Programación", "curriculum_cycle": 1, "credits": 4,
        "graded": 773, "failed": 302, "failure_rate": 0.3907, "avg_grade": 6.39,
        "is_bottleneck": true, "severity": "medium" }
    ],
    "cohorts": [
      { "cohort": "2020-I", "cohort_size": 59, "dropouts": 23, "graduates": 34, "active_students": 2, "dropout_rate": 0.3898 }
    ],
    "risk": { "high": 63, "medium": 78, "low": 87 }
  }
}
```

`modules` viene en el orden del plan de estudios (ciclo y código).

### `GET /alerts`

Resultados de la minería de datos, que el portal muestra como tarjetas de alerta.

```json
{
  "data": {
    "bottlenecks": [
      { "module": "THC012", "module_name": "Matemática Aplicada", "curriculum_cycle": 1,
        "career": "THC", "career_name": "Técnico en Hardware Computacional",
        "failure_rate": 0.4043, "dropout_after_failure_rate": 0.2647, "career_dropout_rate": 0.1719,
        "dropout_lift": 1.5401, "students_failed": 70, "severity": "high" }
    ],
    "risk": {
      "segments": { "high": 171, "medium": 246, "low": 273 },
      "top_rules": [
        { "rule": "R5_LOW_AVERAGE", "students": 139 },
        { "rule": "R1_EARLY_FAILURE", "students": 129 }
      ]
    },
    "correlation": {
      "career": null, "students": 1454,
      "early_dropouts": 160, "early_retained": 200, "rest_dropouts": 164, "rest_retained": 930,
      "dropout_rate_early": 0.4444, "dropout_rate_rest": 0.1499,
      "phi": 0.3055, "lift": 1.9945, "relative_risk": 2.9648
    }
  }
}
```

| Campo | Significado |
|---|---|
| `bottlenecks` | Materias con reprobación ≥ 30 % cuyos reprobados desertan al menos 1.2 veces más que el promedio de su carrera. Severidad `high` si la reprobación es ≥ 40 % y el lift ≥ 1.5 |
| `dropout_lift` | Deserción de quienes reprobaron la materia ÷ deserción de la carrera |
| `risk.segments` | Estudiantes activos por segmento de riesgo |
| `risk.top_rules` | Reglas que más disparan el riesgo alto (ver tabla de reglas) |
| `correlation` | Tabla 2×2: reprobación temprana (≥ 2 materias en el primer ciclo) × deserción. `career: null` es el valor institucional; un coordinador recibe el de su carrera |

**Reglas de riesgo**

| Regla | Segmento | Condición |
|---|---|---|
| `R1_EARLY_FAILURE` | Alto | 2 o más materias reprobadas en el primer ciclo |
| `R2_ACCUMULATED_FAILURE` | Alto | 4 o más reprobadas y promedio < 6.5 |
| `R3_WITHDRAWAL_WITH_FAILURES` | Alto | Retiro previo y 2 o más reprobadas en los dos primeros ciclos |
| `R4_SINGLE_EARLY_FAILURE` | Medio | Exactamente 1 reprobada en el primer ciclo |
| `R5_LOW_AVERAGE` | Medio | Promedio < 7.0 |
| `R6_RISKY_SHIFT_WITH_FAILURES` | Medio | Jornada nocturna o fin de semana y 2 o más reprobadas |

### `GET /institutional/comparison`

**Solo dirección** (coordinación recibe **403**). Ranking de sedes y carreras ordenado de mayor a menor deserción.

```json
{
  "data": {
    "campuses": [
      { "campus": "STE", "label": "Sede Central Santa Tecla", "enrollments": 427,
        "enrollment_variation_rate": -0.0206, "cohort_size": 909, "dropout_rate": 0.2332,
        "failure_rate": 0.1893, "high_risk_active_students": 102 }
    ],
    "careers": [
      { "career": "IDS", "label": "Ingeniería en Desarrollo de Software", "enrollments": 125,
        "enrollment_variation_rate": -0.0234, "cohort_size": 209, "dropout_rate": 0.2823,
        "failure_rate": 0.1557, "high_risk_active_students": 24 }
    ]
  }
}
```

- `enrollments` y `enrollment_variation_rate` usan el periodo seleccionado (por defecto, el actual).
- `dropout_rate` y `failure_rate` usan toda la historia, para que el ranking sea estable.

---

## Ejemplo con curl

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"direccion@itca.edu.sv","password":"Itca2026!"}' | jq -r .data.token)

curl -s "http://127.0.0.1:8000/api/summary?period=2025-I&career=TDS" \
  -H "Authorization: Bearer $TOKEN" -H "Accept: application/json"
```
