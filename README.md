# ITCA Insights

Solución de Inteligencia de Negocios para analizar la matrícula y la deserción estudiantil de ITCA-FEPADE. Incluye una base transaccional con datos sintéticos, un proceso ETL hacia un Data Warehouse con DataMarts y cubo OLAP, minería de datos básica, una API REST y un portal web responsivo para coordinación y dirección académica.

## Componentes

| Servicio | Tecnología | Función |
|---|---|---|
| `db` | PostgreSQL 16 | Bases `itca_oltp` (transaccional), `itca_dw` (Data Warehouse) e `itca_portal` (usuarios de la API) |
| `seed` | Python 3.12 | Genera los datos sintéticos del OLTP y el CSV de periodos históricos |
| `etl` | Python 3.12, pandas | Extrae, limpia, seudonimiza, calcula indicadores, carga el DW, actualiza el cubo OLAP y ejecuta la minería |
| `api` | Laravel 12, Sanctum | API REST sobre el DW con autenticación por roles |
| `frontend` | Vue 3, Vite, Pinia, Vue Router, Axios, Chart.js | Portal web responsivo |

## Requisitos

- Docker Desktop (con Docker Compose v2).
- Puertos libres: `5432` (PostgreSQL), `8000` (API) y `5173` (portal).

## Puesta en marcha

```bash
git clone https://github.com/Manrique17/itca-insights.git
cd itca-insights
docker compose up -d --build
```

Los servicios arrancan en orden: base de datos, generación de datos, ETL, API y portal. Cuando `docker compose ps` muestre `api` y `frontend` como `healthy`, el sistema está listo.

| Recurso | URL |
|---|---|
| Portal web | http://127.0.0.1:5173 |
| API | http://127.0.0.1:8000/api |

> En Windows conviene usar `127.0.0.1` en lugar de `localhost`: la resolución IPv6 de `localhost` agrega varios segundos a cada petición.

### Usuarios de demostración

| Correo | Rol | Alcance |
|---|---|---|
| `direccion@itca.edu.sv` | Dirección | Toda la institución y comparativa institucional |
| `coordinacion.tds.ste@itca.edu.sv` | Coordinación | Técnico en Ingeniería de Desarrollo de Software, Santa Tecla |
| `coordinacion.tie.smi@itca.edu.sv` | Coordinación | Técnico en Ingeniería Eléctrica, San Miguel |

Contraseña de todos los usuarios: `Itca2026!`

## Comandos útiles

| Acción | Comando |
|---|---|
| Ver el estado de los servicios | `docker compose ps -a` |
| Ver los registros de un servicio | `docker compose logs -f api` |
| Volver a ejecutar el ETL | `docker compose run --rm etl` |
| Detener el sistema | `docker compose down` |
| Reiniciar desde cero (borra los datos) | `docker compose down -v && docker compose up -d --build` |

### Pruebas automatizadas

| Componente | Comando |
|---|---|
| Generador de datos | `docker compose run --rm --entrypoint pytest seed` |
| ETL | `docker compose run --rm --entrypoint pytest etl` |
| API | `docker compose exec api php artisan test` |
| Portal | `docker compose exec frontend npm test` |

## Power BI

Power BI Desktop se conecta directamente al Data Warehouse con el conector de PostgreSQL:

| Dato | Valor |
|---|---|
| Servidor | `127.0.0.1:5432` |
| Base de datos | `itca_dw` |
| Usuario | `dw_reader` (solo lectura) |
| Contraseña | `dw_reader_secret` |

El tablero y su informe exportado están en la carpeta `powerbi/`.

## Estructura

```
├── database/        Esquemas SQL (OLTP y DW), scripts de inicialización y generador de datos
├── etl/             Pipeline ETL, indicadores, cubo OLAP y minería de datos; CSV histórico en etl/data/
├── backend/         API REST en Laravel
├── frontend/        Portal web en Vue 3
├── powerbi/         Tablero de Power BI
├── docs/            Documentación de la API y de la refactorización
└── docker-compose.yml
```

## Documentación

- [Documentación de la API](docs/api.md)
- [Refactorización documentada](docs/refactorizacion.md)

## Solución de problemas

- **Un puerto ya está en uso:** cambia el puerto publicado con una variable de entorno, por ejemplo `DB_PORT=5433 docker compose up -d` (también existen `API_PORT` y `FRONTEND_PORT`).
- **Preparar una demostración sin internet:** ejecuta `docker compose pull` y `docker compose up -d --build` al menos una vez con conexión. Las imágenes y las dependencias quedan guardadas en Docker y el sistema vuelve a levantar sin descargar nada.
- **Los cambios en el código no se reflejan en el portal:** el servidor de desarrollo detecta los cambios por sondeo; si no se actualiza, ejecuta `docker compose restart frontend`.

Los datos son sintéticos. La carga de datos reales de ITCA-FEPADE está sujeta a autorización expresa.
