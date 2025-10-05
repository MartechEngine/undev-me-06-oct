import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /* config options here */
  eslint: {
    // Don't block production builds on ESLint errors; we'll fix lints separately
    ignoreDuringBuilds: true,
  },
  async redirects() {
    return [
      // Project root -> Dashboard landing (only numeric IDs)
      // Avoid matching /login, /register, /favicon.ico, etc.
      { source: "/:projectId(\\d+)", destination: "/:projectId/dashboard", permanent: false },
      // Legacy scans detail -> canonical DCS & ACS Audit Dashboard with scanId context
      { source: "/:projectId(\\d+)/scans/:id", destination: "/:projectId/dcs-acs/audit-dashboard?scanId=:id", permanent: false },
      // Start new audit -> Command Center
      { source: "/:projectId(\\d+)/scans/new", destination: "/:projectId/dcs-acs/audit-dashboard", permanent: false },
      // TitleCase -> kebab-case redirects (post-folder-renames)
      // DCS & ACS
      { source: "/:projectId/dcs-acs/AuditDashboard", destination: "/:projectId/dcs-acs/audit-dashboard", permanent: true },
      // Disabled to avoid redirect loop on Windows when folder name is uppercase 'Issues'
      // { source: "/:projectId/dcs-acs/Issues", destination: "/:projectId/dcs-acs/issues", permanent: true },
      { source: "/:projectId/dcs-acs/ACSDeepDive", destination: "/:projectId/dcs-acs/acs-deep-dive", permanent: true },
      { source: "/:projectId/dcs-acs/LLMTxtGenerator", destination: "/:projectId/dcs-acs/llm-txt-generator", permanent: true },
      { source: "/:projectId/dcs-acs/SchemaManager", destination: "/:projectId/dcs-acs/schema-manager", permanent: true },
      { source: "/:projectId/dcs-acs/OnPageChecker", destination: "/:projectId/dcs-acs/on-page-checker", permanent: true },
      { source: "/:projectId/dcs-acs/CrawledPages", destination: "/:projectId/dcs-acs/crawled-pages", permanent: true },
      { source: "/:projectId/dcs-acs/HistoryCompare", destination: "/:projectId/dcs-acs/history-compare", permanent: true },
      { source: "/:projectId/dcs-acs/AISummary", destination: "/:projectId/dcs-acs/ai-summary", permanent: true },
      { source: "/:projectId/dcs-acs/VisualHealthCheck", destination: "/:projectId/dcs-acs/visual-health-check", permanent: true },
      { source: "/:projectId/dcs-acs/CompetitiveSnapshot", destination: "/:projectId/dcs-acs/competitive-snapshot", permanent: true },
      // Legacy Site Audit -> canonical DCS & ACS Audit Dashboard
      { source: "/:projectId/seo-toolkit/site-audit", destination: "/:projectId/dcs-acs/audit-dashboard", permanent: true },
      // SEO Toolkit
      { source: "/:projectId/seo-toolkit/KeywordExplorer", destination: "/:projectId/seo-toolkit/keyword-explorer", permanent: true },
      { source: "/:projectId/seo-toolkit/KeywordResearch", destination: "/:projectId/seo-toolkit/keyword-research", permanent: true },
      { source: "/:projectId/seo-toolkit/ContentGapAnalysis", destination: "/:projectId/seo-toolkit/content-gap-analysis", permanent: true },
      { source: "/:projectId/seo-toolkit/TopicIdeas", destination: "/:projectId/seo-toolkit/topic-ideas", permanent: true },
      { source: "/:projectId/seo-toolkit/KeywordManager", destination: "/:projectId/seo-toolkit/keyword-manager", permanent: true },
      { source: "/:projectId/seo-toolkit/RankTracking", destination: "/:projectId/seo-toolkit/rank-tracker", permanent: true },
      { source: "/:projectId/seo-toolkit/SERPFeatures", destination: "/:projectId/seo-toolkit/serp-features", permanent: true },
      { source: "/:projectId/seo-toolkit/LocalSEO", destination: "/:projectId/seo-toolkit/local-seo", permanent: true },
      { source: "/:projectId/seo-toolkit/Competitors", destination: "/:projectId/seo-toolkit/competitors", permanent: true },
      { source: "/:projectId/seo-toolkit/Backlinks", destination: "/:projectId/seo-toolkit/backlinks", permanent: true },
      { source: "/:projectId/seo-toolkit/LinkIntersect", destination: "/:projectId/seo-toolkit/link-intersect", permanent: true },
      { source: "/:projectId/seo-toolkit/Outreach", destination: "/:projectId/seo-toolkit/outreach", permanent: true },
      { source: "/:projectId/seo-toolkit/LinkBuilding", destination: "/:projectId/seo-toolkit/link-building", permanent: true },
      { source: "/:projectId/seo-toolkit/PerformanceHub", destination: "/:projectId/seo-toolkit/performance-hub", permanent: true },
      { source: "/:projectId/seo-toolkit/SiteAudit", destination: "/:projectId/seo-toolkit/site-audit", permanent: true },
      // Content Toolkit
      { source: "/:projectId/content-toolkit/AIWriter", destination: "/:projectId/content-toolkit/ai-writer", permanent: true },
      { source: "/:projectId/content-toolkit/AssetLibrary", destination: "/:projectId/content-toolkit/asset-library", permanent: true },
      { source: "/:projectId/content-toolkit/CompetitorContent", destination: "/:projectId/content-toolkit/competitor-content", permanent: true },
      { source: "/:projectId/content-toolkit/ContentAudit", destination: "/:projectId/content-toolkit/content-audit", permanent: true },
      { source: "/:projectId/content-toolkit/ContentBenchmarking", destination: "/:projectId/content-toolkit/content-benchmarking", permanent: true },
      { source: "/:projectId/content-toolkit/ContentFreshness", destination: "/:projectId/content-toolkit/content-freshness", permanent: true },
      { source: "/:projectId/content-toolkit/ContentPlanner", destination: "/:projectId/content-toolkit/content-planner", permanent: true },
      { source: "/:projectId/content-toolkit/ContentRepurpose", destination: "/:projectId/content-toolkit/content-repurpose", permanent: true },
      // Market Research
      { source: "/:projectId/market-research/BrandMentions", destination: "/:projectId/market-research/brand-mentions", permanent: true },
      { source: "/:projectId/market-research/CompetitorResearch", destination: "/:projectId/market-research/competitor-research", permanent: true },
      { source: "/:projectId/market-research/MarketExplorer", destination: "/:projectId/market-research/market-explorer", permanent: true },
      { source: "/:projectId/market-research/PerformanceHub", destination: "/:projectId/market-research/performance-hub", permanent: true },
      // Social & Ads
      { source: "/:projectId/social-ads/AICreativeStudio", destination: "/:projectId/social-ads/ai-creative-studio", permanent: true },
      { source: "/:projectId/social-ads/SocialPlanner", destination: "/:projectId/social-ads/social-planner", permanent: true },
      { source: "/:projectId/social-ads/BrandVoice", destination: "/:projectId/social-ads/brand-voice", permanent: true },
      { source: "/:projectId/social-ads/ViralPredictor", destination: "/:projectId/social-ads/viral-predictor", permanent: true },
      // AI Workspace
      { source: "/:projectId/ai-assistant/StrategyGenerator", destination: "/:projectId/ai-assistant/strategy-generator", permanent: true },
      { source: "/:projectId/ai-assistant/PromptLibrary", destination: "/:projectId/ai-assistant/prompt-library", permanent: true },
      // Reporting
      { source: "/:projectId/reporting/MyReports", destination: "/:projectId/reporting/my-reports", permanent: true },
      { source: "/:projectId/reporting/Templates", destination: "/:projectId/reporting/templates", permanent: true },
      { source: "/:projectId/reporting/Scheduler", destination: "/:projectId/reporting/scheduler", permanent: true },
      { source: "/:projectId/reporting/Exports", destination: "/:projectId/reporting/exports", permanent: true },
      { source: "/:projectId/reporting/ImportHistory", destination: "/:projectId/reporting/import-history", permanent: true },
    ];
  },
};

export default nextConfig;
