# DunaWeb

Réplica de la base de datos **Style DunaSoft** (VFP9 / DBF) en **Supabase local**, con WebApp moderna y sincronización desde la instalación Dunasoft (fuente de verdad: DBF).

## Arquitectura

```
Style DunaSoft (VFP9) ── DBF master ──► duna-sync ──► Supabase PostgreSQL
                                              │
WebApp (Next.js) ◄────────────────────────────┘
```

- **DBF Dunasoft**: fuente de verdad del ERP
- **Supabase local**: réplica para la WebApp (~127 tablas en schema `dunasoft`)
- **duna-sync**: servicio Python DBF → Postgres (solo lectura en fase 1)
- **web**: Next.js + Supabase JS client

## Requisitos

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (para Supabase local)
- [Supabase CLI](https://supabase.com/docs/guides/cli) (`supabase`)
- Python 3.11+
- Node.js 20+

## Rutas Dunasoft (configurables)

Por defecto apuntan a la copia en este workspace:

| Variable | Valor por defecto |
|----------|-------------------|
| `DBF_DIR` | `C:\Duna\260603-Style-Dunasoft\dbf` |
| `DBF_EXTRA` | `EMPRESA.DBF`, `Export\_menus.dbf` |

## Inicio rápido

### 1. Supabase local

```powershell
cd C:\Duna\DunaWeb
supabase start
supabase db reset   # aplica migrations/20260605120000_dunasoft_schema.sql
```

Studio: http://localhost:54323  
Postgres: `postgresql://postgres:postgres@127.0.0.1:54322/postgres`

### 2. Regenerar schema desde DBF (opcional)

```powershell
python tools/dbf_schema_gen.py
supabase db reset
```

### 3. Servicio de sincronización

```powershell
cd sync
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy config.example.env .env
python duna_sync.py --once --hot-only
python duna_sync.py
```

### 4. WebApp

```powershell
cd web
copy .env.local.example .env.local
npm install
npm run dev
```

Abrir http://localhost:3000

## Estructura del repo

```
DunaWeb/
├── supabase/migrations/   # Schema Postgres generado desde DBF
├── sync/                  # duna-sync (Python)
├── tools/dbf_schema_gen.py
├── web/                   # Next.js App Router
└── README.md
```

## Integración con Dunasoft VFP

Ver plan de inyección: entrada en `_menus.dbf` + formulario `mi_webapp.scx` con `_webbrowser4` apuntando a `http://localhost:3000`.

Contexto del export ReFox: `C:\Duna\Export\CONTEXTO-MODIFICACIONES.md`

## Fases

1. **Hecho**: schema completo DBF → SQL, skeleton sync, WebApp base
2. **Siguiente**: validar conteos fila a fila, sync tablas calientes, pantalla Clientes
3. **Futuro**: sync_outbox PG→DBF, entrada menú VFP, RLS por permisos ACCESOS

## Licencia

Uso interno. Revisar implicaciones legales antes de redistribuir datos o lógica derivada de Dunasoft.
