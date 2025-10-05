-- Multi-domain backfill script
-- Purpose: populate projects.primary_domain_id / projects.primary_domain from project_domains
-- Safety: run inside explicit transaction with elevated statement_timeout

-- Preview helper: inspect current distribution
SELECT COUNT(*) AS projects_missing_primary_domain
FROM projects
WHERE primary_domain_id IS NULL
  AND status = 'active';

-- Main backfill
UPDATE projects p
SET primary_domain_id = sub.id,
    primary_domain = sub.domain
FROM (
    SELECT pd.project_id, pd.id, pd.domain
    FROM project_domains pd
    WHERE pd.is_primary = TRUE
) AS sub
WHERE p.id = sub.project_id
  AND (
      p.primary_domain_id IS NULL
      OR p.primary_domain_id <> sub.id
      OR p.primary_domain IS DISTINCT FROM sub.domain
  );

-- Verification queries
SELECT COUNT(*) AS projects_missing_after_backfill
FROM projects
WHERE primary_domain_id IS NULL
  AND status = 'active';

SELECT COUNT(*) AS duplicate_primary_domains
FROM project_domains
WHERE is_primary = TRUE
GROUP BY project_id
HAVING COUNT(*) > 1;

-- Optional: review recent project events
SELECT *
FROM project_events
WHERE event_type IN ('DOMAIN_PRIMARY_SET', 'DOMAIN_DEMOTED')
ORDER BY created_at DESC
LIMIT 20;
