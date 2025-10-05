# Frontend Wiring Checklist

> ARCHIVED: This checklist has been consolidated into `docs/review-refactor-done.md`. See `docs/archive/FRONTEND_WIRING_CHECKLIST.md` for the archived copy.

Date: 2025-09-08
Owner: Frontend Lead

This checklist maps UI pages and flows to existing backend endpoints and SSE streams. Use it to verify wiring after scaffolding the frontend app.

## Environment
- [ ] Create `.env.local` with:
  - `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`
  - `NEXT_PUBLIC_SSE_BASE_URL=http://localhost:8000`
- [ ] Confirm backend is reachable from browser and CORS is enabled on FastAPI app.

## HTTP client and auth
- [ ] Implement `axios` client with baseURL from `NEXT_PUBLIC_API_BASE_URL`
- [ ] Request interceptor adds `Authorization: Bearer <token>` if present
- [ ] Response interceptor handles `{ error: { code, message, extra } }` and 401 logout
- [ ] Persist token in Zustand store + localStorage

## Pages and routes
- Next.js App Router: public routes under `src/app/(auth)/...`; authenticated app under `src/app/[projectId]/...`
- [ ] Public: `/auth/login` (or `/login`), `/auth/register` (or `/register`)
- [ ] Protected (project-scoped): `/[projectId]/dashboard`, `/[projectId]/projects`, `/[projectId]/projects/:id`, `/[projectId]/scans/new`, `/[projectId]/scans/:id`, `/[projectId]/billing`
- [ ] Guard protected routes if no token

## Auth wiring
- [ ] `POST /api/v1/auth/register` → Register form
- [ ] `POST /api/v1/auth/login` → Login form
- [ ] `GET /api/v1/users/me` → Load session on boot; render avatar/email
- [ ] `PUT /api/v1/users/me` → Profile update form

## Projects wiring
- [ ] `GET /api/v1/projects/` → Projects list page (DataTable)
- [ ] `POST /api/v1/projects/` → Create project modal
- [ ] `GET /api/v1/projects/{project_id}` → Project detail header
- [ ] `PATCH /api/v1/projects/{project_id}` → Edit project inline
- [ ] `POST /api/v1/projects/{project_id}/archive` → Archive action

## Scans and DCS wiring
- [ ] `POST /api/v1/scans/{project_id}/scans/` → New Scan form
- [ ] `GET /api/v1/scans/{project_id}/scans/recent` → Recent scans on project detail
- [ ] `GET /api/v1/scans/{scan_id}/summary` → Scan detail summary tab
- [ ] `GET /api/v1/scans/{scan_id}/issues` → Issues tab

## SSE wiring
- [ ] `GET /api/v1/sse/projects/{project_id}/scans/{scan_id}/events` → EventSource on Scan detail
- [ ] Render progress: stage, percentage, timestamps; show last event (heartbeat ok)
- [ ] Reconnect with backoff on network errors; handle auth token changes

## Credits & Payments wiring (DEV)
- [ ] `GET /api/v1/credits/balance` → Billing page balance card
- [ ] `GET /api/v1/credits/ledger` → Ledger table
- [ ] `GET /api/v1/credit-packs/` → Credit packs grid
- [ ] `POST /api/v1/payments/order` → Create order
- [ ] `POST /api/v1/payments/verify/{gateway}` → Verify (mock Razorpay)

## UI components
- [ ] Layout: Navbar (user menu), Sidebar (nav), Container
- [ ] Forms: reusable Input, Select, Button, Dialog/Modal
- [ ] Tables: basic DataTable (TanStack Table optional)
- [ ] Feedback: Toasts for success/error; skeleton loaders

## Testing (smoke)
- [ ] Login → `/` redirect and load profile
- [ ] Create project → appears in list; open detail
- [ ] Start scan → open detail; SSE updates progress; summary loads
- [ ] Open Billing → balance loads; create mock order; verify

## Nice-to-have (later)
- [ ] Route-level code splitting
- [ ] Theme (light/dark)
- [ ] Error boundaries per feature
- [ ] i18n strings
