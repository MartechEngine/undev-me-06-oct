# UI/UX Review Report

## Scope & Approach
- **Objective**: Evaluate the current frontend implementation against the planned information architecture and UX standards outlined in `docs/sitemap.md` and `docs/master-architecture-map.md`.
- **Methodology**: Review UI architecture documentation, then audit the frontend codebase in focused passes: shared components/design system, key page flows, hooks/state management, and cross-cutting UX concerns.
- **Deliverables**: Actionable findings categorized by severity (Critical, Major, Moderate, Minor) alongside recommended follow-ups and references to relevant files.

## Remediation Progress Checklist
- **Shared Components & Design System**
  - [✅] Replace mock project data in `frontend/src/components/global/AppHeader.tsx` with live queries, credit ledger wiring, and Evidence Drawer integration.
  - [✅] Consolidate global header implementations into a single sitemap-compliant component.
  - [✅] Align `frontend/src/components/global/Sidebar.tsx` navigation with sitemap taxonomy and guard non-project routes.
  - [✅] Enhance `frontend/src/components/common/DataReuseChips.tsx` with status, credit delta, and stale indicators.
  - [ ] Add ARIA labelling and `aria-busy` coordination to skeleton components in `frontend/src/components/ui/skeleton-library.tsx`.
  - [ ] Connect `frontend/src/components/global/GlobalAIAssistant.tsx` to live AI orchestration flows with credit usage and Evidence Drawer reuse.
  - [ ] Compose `AccessibilityProvider` within `frontend/src/components/AppProviders.tsx` to activate accessibility helpers.
- **Dashboard Page Flow (`frontend/src/app/[projectId]/dashboard/page.tsx`)**
  - [✅] Normalize internal links to kebab-case route schema and centralize route helpers.
  - [✅] Enrich dashboard widgets with Quick Actions, Data Reuse Chips, and credit estimators.
  - [✅] Stream SSE updates into card-level state for real-time hydration.
  - [✅] Improve empty states and loading accessibility messaging.
- **DCS & ACS Audit Dashboard (`frontend/src/app/[projectId]/dcs-acs/audit-dashboard/page.tsx`)**
  - [✅] Source Quick Action credit/TTL data from budget estimator APIs and wire refresh handlers.
  - [✅] Replace polling with SSE-driven orchestration updates and optimistic cache mutations.
  - [✅] Open Evidence Drawer for attachments with TTL and signed URL guidance.
  - [✅] Add domain validation messaging, competitor quota chips, and project settings quick links.
  - [✅] Apply accessibility announcements and `aria-busy` to long-running sections.
- - **Projects Overview (`frontend/src/app/[projectId]/projects/page.tsx`)**
  - [✅] Route "New Project" to the scoped wizard flow with required onboarding steps.
  - [✅] Populate project cards with real validation, integration, and credit usage data.
  - [✅] Fix `New Scan` CTA to target the selected project's ID.
  - [✅] Improve skeleton semantics and screen-reader support.
- **Hooks & Cross-Cutting UX**
  - [✅] Introduce centralized React Query key factories for credit-related caches.
  - [✅] Wrap `AppProviders` with `AccessibilityProvider` and provide safe fallbacks for hooks.
  - [✅] Extend SSE hooks with connection status, backoff, and offline handling.
  - [✅] Apply optimistic cache updates in mutation hooks for immediate UI feedback.
  - [✅] Document `useLoadingState` usage to propagate accessibility attributes.
- **Visual QA & Styling Consistency**
  - [✅] Consolidate header styling between `frontend/src/components/global/AppHeader.tsx` and `frontend/src/components/layout/AppHeader.tsx`.
  - [✅] Replace stretched bitmap logos in `frontend/src/components/layout/Sidebar.tsx` with SVG assets and tune animations.
  - [✅] Normalize module index page links to kebab-case paths with consistent CTA styling.
  - [✅] Define dashboard surface tokens to unify card treatments in `frontend/src/app/[projectId]/page.tsx`.
  - [✅] Smooth loading transitions and copy in `frontend/src/components/layout/ProjectSwitcher.tsx`.
  - [✅] Scope teal heading styles in `frontend/src/app/globals.css` to appropriate contexts.
  - [✅] Provide theme-aware overlays for glass surfaces to maintain contrast.

## Source Architecture Alignment
- **Sitemap alignment**: The sitemap prescribes a rich global header, floating AI assistant, sidebar hierarchy, and module-specific quick actions, credit estimators, and evidence-first workflows. It emphasizes consistency for Data Reuse Chips, Quick Actions, and SSE-driven components.
- **Master architecture themes**: The platform relies on canonical routes, short-lived signed URLs, and cross-module components (Evidence Drawer, Data Reuse Chips). Each module has defined workflows (e.g., DCS orchestration, Content Planner calendar) that should surface in the UI as coherent, accessible flows.

The subsequent sections document issues and opportunities identified while auditing the implementation.

## Shared Components & Design System Audit
- **Severity:** Major  
  **Finding:** `frontend/src/components/global/AppHeader.tsx` hard-codes `mockProjects`, randomized domain counts, and a stubbed evidence drawer action. This diverges from the required project selector, credit ledger, and evidence workflow outlined in `docs/sitemap.md` and `docs/master-architecture-map.md`, preventing real project context and cross-module evidence access.  
  **Recommendation:** Replace mock data with live project queries, wire the credit ledger to recent transactions, and integrate the shared Evidence Drawer component with signed URL handling.
- **Severity:** Major  
  **Finding:** Two competing headers (`AppHeader.tsx` and `GlobalHeader.tsx`) coexist with divergent styling and functionality. This leads to inconsistent global navigation and risks double-rendering across layouts.  
  **Recommendation:** Consolidate on a single header component that satisfies the sitemap requirements (project selector, global search, credits/top-up drawer, notifications, user menu) and expose it via providers/layouts.
- **Severity:** Major  
  **Finding:** `frontend/src/components/global/Sidebar.tsx` derives navigation from `layout/navigation.ts`, but the child routes do not match the sitemap taxonomy (e.g., `/dcs-acs/Issues` capitalized; missing quick actions and contextual cues). The component also assumes `/{projectId}` prefixes without resilient fallback, so non-project routes (auth, onboarding) break.  
  **Recommendation:** Align navigation data with sitemap IA, normalize routes (kebab-case, consistent casing), and guard for routes that lack a `projectId` context.
- **Severity:** Moderate  
  **Finding:** `frontend/src/components/common/DataReuseChips.tsx` only shows TTL text and a generic “Refresh” button. It omits credit delta indicators, stale badges, and disabled states described under “Data Reuse Chips” in the sitemap.  
  **Recommendation:** Extend the chip model to include `status`, `creditDelta`, and stale markers; surface accessible tooltips and disable refresh when no handler exists.
- **Severity:** Moderate  
  **Finding:** Skeleton components in `frontend/src/components/ui/skeleton-library.tsx` apply muted backgrounds but no ARIA labelling or `aria-busy` coordination with parent containers, limiting accessible loading feedback.  
  **Recommendation:** Wrap skeleton usage with `role="status"`, connect parent containers via `aria-busy`, and provide live-region announcements for long-running loads.
- **Severity:** Moderate  
  **Finding:** `frontend/src/components/global/GlobalAIAssistant.tsx` renders static suggestion copy and logs messages to the console instead of invoking the AI orchestration flows described in the sitemap (credit estimation, SSE streaming, Evidence chips).  
  **Recommendation:** Replace the mock interactions with a service hook that calls the AI workspace endpoints, surface credit usage, and reuse the Evidence Drawer for AI-sourced citations.
- **Severity:** Minor  
  **Finding:** `frontend/src/components/ui/accessibility-components.tsx` provides rich helpers (skip links, announcements), but the provider is not composed inside `AppProviders.tsx`, so downstream components never receive accessibility context.  
  **Recommendation:** Wrap the root layout/providers with `AccessibilityProvider` and document usage so skip links and announcements align with the sitemap’s accessibility mandate.

## Page Flow Review – Dashboard (`frontend/src/app/[projectId]/dashboard/page.tsx`)
- **Severity:** Critical  
  **Finding:** Primary CTA links point to mixed-case routes such as `/${projectId}/dcs-acs/AuditDashboard` and `/${projectId}/seo-toolkit/RankTracking`, but the actual filesystem routes are kebab-case (e.g., `audit-dashboard/`, `rank-tracker/`). This breaks navigation for the platform’s top actions.  
  **Recommendation:** Normalize all internal links to the actual route schema (kebab-case) and consider centralizing route generation helpers to prevent regressions.
- **Severity:** Major  
  **Finding:** Dashboard widgets surface audit, issues, keywords, and competitor data but omit the sitemap-mandated Quick Actions (credit estimates, Evidence Drawer shortcuts, Data Reuse Chips). Current cards show static buttons without TTL awareness or credit deltas.  
  **Recommendation:** Enrich each widget with the planned quick actions, reuse `DataReuseChips`, and display credit estimators sourced from the scan cost metadata.
- **Severity:** Major  
  **Finding:** Live SSE banner toggles via `useDashboardEvents` yet none of the cards progressively hydrate. Users still wait for full query completion (no optimistic updates, skeletons are visual only).  
  **Recommendation:** Stream SSE updates into card-level stores (e.g., React Query `setQueryData`) so live scan progress, credit updates, and rank changes animate in real time as described in `docs/sitemap.md`.
- **Severity:** Moderate  
  **Finding:** Empty states and skeletons lack contextual guidance (e.g., “No scans yet” does not link to Quick Audit vs Deep Audit options, and skeletons provide no ARIA messaging).  
  **Recommendation:** Add onboarding copy that references key flows (Quick Audit, credit estimator) and tie loading states to `aria-busy` plus `AccessibilityAnnouncement` for screen readers.

## Page Flow Review – DCS & ACS Audit Dashboard (`frontend/src/app/[projectId]/dcs-acs/audit-dashboard/page.tsx`)
- **Severity:** Major  
  **Finding:** Quick Action buttons (Quick/Deep audit) rely on static credit copy and `DataReuseChips` with hard-coded TTL values and empty refresh handlers (`onRefresh: () => {}`), so users never see accurate credit deltas or cache freshness. This contradicts the Data Reuse pattern in `docs/sitemap.md`.  
  **Recommendation:** Fetch TTL/credit data from the budget estimator response, display saved vs fresh costs, and disable refresh buttons unless wired to actual mutation hooks.
- **Severity:** Major  
  **Finding:** Live orchestration feedback polls every 4 seconds via `useQuery` instead of streaming through the unified SSE pipeline highlighted in the architecture map. As a result, stages/progress feel laggy and do not emit intermediate toasts or evidence cues.  
  **Recommendation:** Subscribe to `useDashboardEvents` (or a scan-specific SSE channel) for real-time stage updates, mutate React Query cache optimistically, and surface heartbeat/failure states inline.
- **Severity:** Moderate  
  **Finding:** Evidence attachments trigger `router.push` fallback to `/reporting/my-reports` when the Evidence Drawer should open with contextual artifacts and TTL badges. Current copy also omits guidance on signed URL expiry.  
  **Recommendation:** Replace the navigation fallback with the shared Evidence Drawer entry point, display TTL countdowns, and add copy warning about short-lived signed URLs per `docs/master-architecture-map.md`.
- **Severity:** Moderate  
  **Finding:** Primary domain selector defaults correctly but provides no affordance for force-refreshing validation or checking competitor limits (max four). Error toasts are generic.  
  **Recommendation:** Add inline validation messaging, show competitor quota chips, and surface project settings quick links when no primary domain exists.
- **Severity:** Minor  
  **Finding:** Loading states provide visual feedback only; alerts and skeletons lack `aria-live` messaging despite the availability of `AccessibilityAnnouncement`.  
  **Recommendation:** Wrap long-running sections with accessibility helpers to announce state changes and mark the container `aria-busy="true"` while data loads.

## Page Flow Review – Projects Overview (`frontend/src/app/[projectId]/projects/page.tsx`)
- **Severity:** Major  
  **Finding:** “New Project” button links to `/projects/new`, ignoring the scoped `/{projectId}` context and bypassing the multi-step wizard/validation described in `docs/master-architecture-map.md`. This breaks the required onboarding flow and fails to capture competitor domains or integrations.  
  **Recommendation:** Route to the project creation wizard under the canonical path (`/projects/new` in root layout or modal), enforce primary domain entry, and surface competitor limit guidance.
- **Severity:** Major  
  **Finding:** Project cards display placeholder metrics (`project.dcsScore`, `criticalIssues`) without surfacing domain validation status, integration chips, or credit usage. Users cannot see required context before opening a project.  
  **Recommendation:** Replace placeholders with real data fetched from project summaries, add validation badges (verified, pending), integration indicators (GSC/GA connected), and quick actions matching the sitemap (e.g., “Validate Domain”, “Open Planner”).
- **Severity:** Moderate  
  **Finding:** The CTA `New Scan` builds a URL using the current `projectId` instead of the card’s project, e.g., `/${projectId}/scans/new?project=${project.id}`, which is incorrect when browsing another project’s card.  
  **Recommendation:** Use the card’s `project.id` in the path (`/${project.id}/scans/new`) or open a scoped modal to avoid leaking to the wrong project workspace.
- **Severity:** Minor  
  **Finding:** Loading skeletons lack semantic structure and screen-reader announcements, so blind users receive no feedback during initial load.  
  **Recommendation:** Apply `aria-busy` to the grid, wrap skeletons with `AccessibilityAnnouncement`, and ensure skeleton cards mimic heading hierarchies for assistive tech.

## Hooks & Cross-Cutting UX Concerns
- **Severity:** Major  
  **Finding:** `frontend/src/hooks/useApi.ts` couples query keys to raw strings without central constants, leading to inconsistent cache invalidation (e.g., credits use `['credits']`, header SSE invalidates `['credits','balance']`). This causes stale UI when the header or dashboard updates credit balances.  
  **Recommendation:** Introduce a query key factory (e.g., `queryKeys.credits.balance(projectId)`) and refactor `useCreditBalance()` and SSE handlers to share it, ensuring cache mutations hydrate all subscribers.
- **Severity:** Major  
  **Finding:** `frontend/src/hooks/useAccessibility.tsx` throws when used outside `AccessibilityProvider`, yet `AppProviders` never composes the provider. Components calling `useAccessibility()` risk runtime crashes.  
  **Recommendation:** Wrap the root provider tree (`AppProviders`) with `AccessibilityProvider` and expose a safe no-op version for environments where accessibility is disabled.
- **Severity:** Moderate  
  **Finding:** Several hooks (e.g., `useDashboardEvents`, `useRealtimeOptimizations`) subscribe to SSE but do not expose backoff or offline handling. UI components show “live” banners even if the connection drops.  
  **Recommendation:** Extend SSE hooks to emit connection status, heartbeat timestamps, and auto-retry metadata so components can surface warnings per the sitemap’s real-time UX requirements.
- **Severity:** Moderate  
  **Finding:** Mutations in `useCreateScan`, `useArchiveProject`, and `useUpdateProjectSettings` perform `invalidateQueries` but never optimistically update derived caches (dashboards, project cards). Users experience stale cards until refetch completes.  
  **Recommendation:** Apply `queryClient.setQueryData` to hydrate critical views immediately (e.g., update `['projects']` list after archiving) and broadcast React Query events for dependent widgets.
- **Severity:** Minor  
  **Finding:** `frontend/src/hooks/useLoadingState.ts` provides standard pending/success/error helpers but callers rarely propagate `aria-busy`/`role` attributes, missing an accessibility opportunity.  
  **Recommendation:** Document hook usage to return structured props (e.g., `loadingProps`) that components can spread onto wrappers, standardizing accessible state announcements.

## Visual QA & Styling Consistency
- **Severity:** Major  
  **Finding:** Two distinct global headers (`frontend/src/components/global/AppHeader.tsx` vs `frontend/src/components/layout/AppHeader.tsx`) ship different visual treatments—mock badges, gradients, command palette affordances—which produces visible jump cuts between layouts.  
  **Recommendation:** Consolidate on a single header component with consistent spacing, credit chip styling, and command palette entry, then remove the mock-driven variant.
- **Severity:** Major  
  **Finding:** `frontend/src/components/layout/Sidebar.tsx` stretches bitmap logos via `.logo` (scale 1.7) and applies heavy `logo-glow`, causing blurry edges in both themes. Collapsed and expanded states also share the same animation, making the caret appear misaligned.  
  **Recommendation:** Swap to SVG assets sized for both states, tune the glow to match the brand palette, and adjust the toggle animation to rotate around the icon center.
- **Severity:** Major  
  **Finding:** Module index pages such as `frontend/src/app/[projectId]/content-toolkit/page.tsx` link to PascalCase paths (`/ContentPlanner`, `/AIWriter`). On the router they resolve through redirect logic, but visually the URLs and link casing feel inconsistent with the lowercase sitemap taxonomy.  
  **Recommendation:** Normalize link destinations and labels to kebab-case, and style the cards with consistent iconography/CTA patterns rather than plain `glass-button` surfaces.
- **Severity:** Moderate  
  **Finding:** `frontend/src/app/[projectId]/page.tsx` mixes `glass-card` containers with raw bordered panels, so the dashboard alternates between frosted and flat surfaces. This dilutes the intended hierarchy and makes the radial background compete with card shadows.  
  **Recommendation:** Define a small set of dashboard surface tokens (primary card, secondary panel, inline chip) and refactor card usage to keep depth consistent.
- **Severity:** Moderate  
  **Finding:** `frontend/src/components/layout/ProjectSwitcher.tsx` falls back to generic labels (`Project ${id}`) and a default count (`options.length`) even when project names load. Visually, the subtitle toggles between "Loading projects…" and counts without smooth transitions, which feels jittery.  
  **Recommendation:** Apply skeleton placeholders in the trigger, fade between states, and ensure the subtitle reflects favorite/recent counts once data is ready.
- **Severity:** Moderate  
  **Finding:** `frontend/src/app/globals.css` forces all `h1` elements to `--primary`, so headings turn bright teal regardless of context (e.g., modals, forms). This clashes with body text and breaks brand contrast in light mode.  
  **Recommendation:** Scope the teal gradient to hero treatments only and let headings inherit context-aware color tokens.
- **Severity:** Minor  
  **Finding:** Glass surfaces (`.glass-card`, `.glass-button`, `.glass-nav`) rely on `rgba(255,255,255,0.x)` for both light and dark themes, leading to washed-out buttons under the light palette.  
  **Recommendation:** Provide light-theme-specific overlays using dark neutrals (e.g., `rgba(0,0,0,0.04)`) and adjust hover border colors for adequate contrast.
