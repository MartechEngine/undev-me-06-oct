# Frontend Plan

Date: 2025-09-08
Owner: Frontend Lead (with Cascade)

## Objectives (Phase FE-1)
- Auth UX: Register, Login, Profile (view/update)
- Projects: List, Create, Detail, Archive
- Scans: Create scan, Recent scans list, Scan detail with SSE progress (events)
- Credits & Payments (Mock): View balance/ledger, Create order and verify (mock Razorpay in dev)
- Global UI Shell: Navbar, Sidebar, Protected routes

## Stack & Tooling
- Build: Next.js (App Router) + TypeScript
- Styling: TailwindCSS (+ shadcn/ui)
- Data/State: TanStack Query (server cache), Zustand (auth/session)
- HTTP: Axios with interceptors (JWT Bearer) or fetch
- Routing: Next.js App Router (nested layouts, protected segments)
- SSE: EventSource with typed events; reconnection and privacy redaction assumptions
- Testing: Jest + React Testing Library; Playwright for e2e

## Environment
- `.env.local` (and commit `.env.example`)
  - `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`
  - `NEXT_PUBLIC_SSE_BASE_URL=http://localhost:8000`
  - `NEXT_PUBLIC_USE_MOCK_APIS=true` (optional, to reflect backend toggles)

## Project Structure (frontend-nextjs/)
- `src/app/` — Next.js App Router (layouts + pages)
- `src/app/(auth)/` — login/register routes
- `src/lib/api.ts` — axios client or fetch wrappers with interceptors
- `src/api/hooks/` — React Query hooks (auth, projects, scans, credits, payments)
- `src/store/auth.ts` — Zustand store for auth/session
- `src/components/` — shared components (Navbar, Sidebar, Layouts, Forms, Tables, SSEBadge)
- `src/features/` — feature slices
  - `auth/` — pages: Login, Register; hooks: useLogin, useRegister
  - `projects/` — pages: List, Detail; hooks: useProjects, useProject
  - `scans/` — pages: NewScan, ScanDetail; hooks: useCreateScan, useRecentScans, useScanSummary
  - `credits/` — pages: Balance, Ledger; hooks: useCreditBalance, useCreditLedger
  - `payments/` — page: PurchaseCredits; hooks: useCreateOrder, useVerifyPayment
- `src/lib/` — helpers (date, number, SSE utilities, error envelope)
- `src/styles/` — Tailwind styles

## API Contracts (backend parity)
- Auth:
  - `POST /api/v1/auth/register`
  - `POST /api/v1/auth/login`
  - `GET /api/v1/users/me`
  - `PUT /api/v1/users/me`
- Projects:
  - `GET /api/v1/projects/`
  - `POST /api/v1/projects/`
  - `GET /api/v1/projects/{project_id}`
  - `PATCH /api/v1/projects/{project_id}`
  - `POST /api/v1/projects/{project_id}/archive`
- Scans & DCS:
  - `POST /api/v1/scans/{project_id}/scans/`
  - `GET /api/v1/scans/{project_id}/scans/recent`
  - `GET /api/v1/scans/{scan_id}/summary`
  - `GET /api/v1/scans/{scan_id}/issues`
- SSE:
  - `GET /api/v1/sse/projects/{project_id}/scans/{scan_id}/events`
  - `GET /api/v1/dashboard/sse/stats`
- Credits & Payments:
  - `GET /api/v1/credits/balance`
  - `GET /api/v1/credits/ledger`
  - `GET /api/v1/credit-packs/`
  - `POST /api/v1/payments/order`
  - `POST /api/v1/payments/verify/{gateway}`

## Auth Model
- Persist access token in memory + localStorage (on login)
- Axios interceptors attach `Authorization: Bearer <token>`
- 401 → clear session and redirect to login
- Profile page consumes `/users/me` and `PUT /users/me`

## SSE Handling
- Use `EventSource` with `NEXT_PUBLIC_SSE_BASE_URL`
- Subscribe on Scan Detail page with project_id/scan_id
- Show a live progress card; handle reconnect with backoff

## Error Envelope & UX
- Standardize error handling in Axios interceptor: map backend `{ error: { code, message, extra } }` to UI toasts/banners
- Provide inline form errors on Auth and Project forms

## Roles & Feature Flags (Dev Phase)
- Gate admin-only features (if any) via `super_admin` check from `/users/me`
- Respect backend dev toggles (mock gateways, auto-verify, etc.)

## Milestones
- M0: Scaffold app + Tailwind + Router + Query + Zustand + Axios client
- M1: Auth pages + profile
- M2: Projects CRUD (list/create/detail/archive)
- M3: Scans create/recent/detail with SSE
- M4: Credits/Payments minimal flows (dev mock)
- M5: Polish & smoke tests

## Definition of Done (FE-1)
- Routes protected by auth guard
- Can complete end-to-end flows for Auth, Projects, Scans (with SSE), Credits/Payments (dev)
- Basic error handling and loading states implemented
- .env documented and working
