# Documentation Mapping Proposal

This file proposes where each doc should live in the new taxonomy and what action to take.

Columns: `file` | `target` | `action` | `notes`

- docs/ARCHITECTURE_IMPROVEMENTS_SUMMARY.md | architecture/ARCHITECTURE_IMPROVEMENTS_SUMMARY.md | keep | umbrella overview
- docs/02_DATABASE_ARCHITECTURE.md | architecture/02_DATABASE_ARCHITECTURE.md | keep | schema patterns
- docs/06_ORCHESTRATOR_STATE_MACHINE.md | architecture/06_ORCHESTRATOR_STATE_MACHINE.md | keep | state machine
- docs/27_UNIFIED_MONITORING_AND_OBSERVABILITY.md | architecture/27_UNIFIED_MONITORING_AND_OBSERVABILITY.md | keep | observability
- docs/22_CROSS_COMPONENT_INTEGRATION_PATTERNS.md | architecture/22_CROSS_COMPONENT_INTEGRATION_PATTERNS.md | keep | move from root if elsewhere

- docs/API_FALLBACK_STRATEGY.md | adr/ADR-0001_api_fallback_strategy.md | convert_to_adr | create ADR from content
- docs/LangChain-LangGraph.md | rfcs/LangChain-LangGraph.md | keep | decision summarized in ADR-0002
- docs/PHASE_7_RAG_IMPLEMENTATION.md | rfcs/PHASE_7_RAG_IMPLEMENTATION.md | keep | status: completed
- docs/local-llm.md | dev/local-llm.md | keep | implemented

- docs/01.1_DB_MIGRATIONS_PLAYBOOK.md | playbooks/DB_MIGRATIONS_PLAYBOOK.md | merge | merge with 03_DATABASE_MIGRATIONS_PLAYBOOK.md
- docs/03_DATABASE_MIGRATIONS_PLAYBOOK.md | playbooks/DB_MIGRATIONS_PLAYBOOK.md | merge | merge into single canonical
- docs/23_DEPLOYMENT_AND_CONFIGURATION.md | playbooks/DEPLOYMENT_AND_CONFIGURATION.md | keep | split dev config to dev/ as needed
- docs/01_DOCKER_DEVELOPMENT_SETUP.md | dev/DOCKER_DEVELOPMENT_SETUP.md | move | link from playbooks

- docs/06.1_SSE_ECHO_AND_EVENT_VALIDATION.md | runbooks/SSE_ECHO_AND_EVENT_VALIDATION.md | keep | runbook
- docs/DCS_SCORING_RESILIENCE.md | runbooks/DCS_SCORING_RESILIENCE.md | keep | runbook

- docs/CODE_REVIEW_FIX_CHECKLIST.md | checklists/CODE_REVIEW_FIX_CHECKLIST.md | keep | checklist
- docs/FRONTEND_WIRING_CHECKLIST.md | checklists/FRONTEND_WIRING_CHECKLIST.md | keep | checklist
- docs/25_QUICK_ACTIONS_STANDARDIZATION.md | checklists/QUICK_ACTIONS_STANDARDIZATION.md | keep | checklist

- docs/CODEBASE_REVIEW_PLAN.md | rfcs/CODEBASE_REVIEW_PLAN.md | keep | plan template
- docs/CODEBASE_REVIEW_FINDINGS.md | status/CODEBASE_REVIEW_FINDINGS.md | keep | live findings
- docs/CROSS_VERIFICATION_MATRIX.md | status/CROSS_VERIFICATION_MATRIX.md | keep | matrix
- PROGRESS.md | status/PROGRESS.md | move | from repo root
- ROADMAP.md | status/ROADMAP.md | move | from repo root
- TODO.md | status/TODO.md | move | from repo root (or convert to issues later)
- finding-11-sept.md | status/finding-11-sept.md | move | fold into findings log when convenient

- docs/10_SEO_TOOLKIT_FEATURES.md | product/10_SEO_TOOLKIT_FEATURES.md | keep |
- docs/11_CONTENT_TOOLKIT.md | product/11_CONTENT_TOOLKIT.md | keep |
- docs/12_AI_WORKSPACE_AND_ASSISTANT.md | product/12_AI_WORKSPACE_AND_ASSISTANT.md | keep |
- docs/13_CREATIVE_AND_SOCIAL_TOOLS.md | product/13_CREATIVE_AND_SOCIAL_TOOLS.md | keep |
- docs/14_MARKET_RESEARCH_TOOLS.md | product/14_MARKET_RESEARCH_TOOLS.md | keep |
- docs/15_REPORTING_SYSTEM.md | product/15_REPORTING_SYSTEM.md | keep |
- docs/16_GLOBAL_AI_ASSISTANT.md | product/16_GLOBAL_AI_ASSISTANT.md | keep |
- docs/17_SETTINGS_AND_PREFERENCES.md | product/17_SETTINGS_AND_PREFERENCES.md | keep |
- docs/19_DASHBOARD_AND_ANALYTICS.md | product/19_DASHBOARD_AND_ANALYTICS.md | keep |
- docs/21_FRONTEND_COMPONENTS_LIBRARY.md | product/21_FRONTEND_COMPONENTS_LIBRARY.md | keep | cross-link to dev/

- docs/18_SYSTEM_INTEGRATIONS.md | integration/18_SYSTEM_INTEGRATIONS.md | keep |
- docs/PAYMENT_GATEWAY_ARCHITECTURE.md | integration/PAYMENT_GATEWAY_ARCHITECTURE.md | keep |
- docs/07.1_STORES_KEYS_AND_SIGNED_URLS.md | integration/07.1_STORES_KEYS_AND_SIGNED_URLS.md | keep |

- docs/backend-frontend-wiring.md | dev/backend-frontend-wiring.md | keep |
- docs/FRONTEND_PLAN.md | dev/FRONTEND_PLAN.md | keep |
- docs/00_DEVELOPMENT_SEQUENCE_OVERVIEW.md | dev/00_DEVELOPMENT_SEQUENCE_OVERVIEW.md | keep |
- docs/00_FILE_ORGANIZATION_SUMMARY.md | dev/00_FILE_ORGANIZATION_SUMMARY.md | keep | gradually superseded by docs/README.md

- docs/12.1_PROJECT_MEMORY_SERVICE.md | archive/12.1_PROJECT_MEMORY_SERVICE.md | archive | add DEPRECATED banner linking to rag-api
- docs/20_API_ENDPOINTS_SPECIFICATION.md | archive/20_API_ENDPOINTS_SPECIFICATION.md | archive | prefer OpenAPI (`backend/docs/openapi.json`)

Notes:
- Moves are not executed yet. This is a proposal for approval.
- After approval: move files, add redirect stubs for commonly referenced docs, and add YAML front‑matter to key docs.
