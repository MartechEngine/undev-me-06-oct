"use client";

import React from "react";
import Link from "next/link";
import { useProjectId, useRouteParams } from "@/lib/useRouteParams";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useReportDetail } from "@/hooks/useApi";
import { api } from "@/lib/api";
import type { ReportDetail, EvidenceManifest, EvidenceItem } from "@/lib/api";

const ReportDetailPage = () => {
  const { projectId, reportId } = useRouteParams<{ projectId: string; reportId: string }>();
  const { data: report, isLoading } = useReportDetail(reportId || "");

  // Attempt to fetch evidence manifest if a scan_id is present on the report metadata
  const [manifest, setManifest] = React.useState<EvidenceManifest | null>(null);
  const [loadingManifest, setLoadingManifest] = React.useState(false);
  const pidNum = useProjectId();

  React.useEffect(() => {
    const r = report as (ReportDetail & { metadata?: Record<string, unknown>; scan_id?: string | number }) | undefined;
    const scanId = r?.scan_id || r?.metadata?.scan_id || null;
    if (!pidNum || !scanId) {
      setManifest(null);
      return;
    }
    (async () => {
      try {
        setLoadingManifest(true);
        const resp = await api.artifacts.getScanManifest(pidNum, String(scanId));
        setManifest((resp.data as unknown as EvidenceManifest) || null);
      } catch {
        setManifest(null);
      } finally {
        setLoadingManifest(false);
      }
    })();
  }, [pidNum, report]);

  const downloadFromUrl = async (url?: string, fallbackName?: string) => {
    if (!url) return;
    try {
      const resp = await fetch(url);
      const blob = await resp.blob();
      const dlUrl = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = dlUrl;
      a.download = fallbackName || 'report';
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(dlUrl);
    } catch {
      // ignore for now; could add toast
    }
  };

  if (isLoading) {
    return <div className="flex items-center justify-center p-8">Loading report details...</div>;
  }

  type ReportOutputs = { pdf_url?: string; csv_url?: string; share_url?: string };
  type ReportMetadata = { pages_analyzed?: number; issues_found?: number; dcs_score?: number; scan_id?: string | number };
  type ReportWithExtras = ReportDetail & { metadata?: ReportMetadata; outputs?: ReportOutputs; project_id?: number };
  const reportData = (report as ReportWithExtras) || ({} as ReportWithExtras);
  const metadata: ReportMetadata = reportData.metadata || {};
  const outputs: ReportOutputs = reportData.outputs || {};

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">
            {reportData.title || `Report #${reportId}`}
          </h1>
          <p className="text-muted-foreground">{reportData.status || 'Unknown status'}</p>
        </div>
        <div className="flex items-center gap-2">
          <Link href={`/${projectId}/reporting/my-reports`} className="text-sm underline">Back to My Reports</Link>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Summary</CardTitle>
          <CardDescription>Basic report metadata</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            <div>
              <div className="text-xs text-muted-foreground">Report ID</div>
              <div className="font-medium">{reportId}</div>
            </div>
            <div>
              <div className="text-xs text-muted-foreground">Status</div>
              <Badge variant={reportData.status === 'completed' ? 'secondary' : 'outline'}>
                {reportData.status || 'unknown'}
              </Badge>
            </div>
            <div>
              <div className="text-xs text-muted-foreground">Updated</div>
              <div className="font-medium">
                {reportData.updated_at ? new Date(reportData.updated_at).toLocaleDateString() : '—'}
              </div>
            </div>
            <div>
              <div className="text-xs text-muted-foreground">Project</div>
              <div className="font-medium">{reportData.project_id || projectId}</div>
            </div>
          </div>
          
          {Object.keys(metadata).length > 0 && (
            <div className="mt-4 pt-4 border-t">
              <div className="text-xs text-muted-foreground mb-2">Metrics</div>
              <div className="grid grid-cols-2 md:grid-cols-3 gap-4 text-sm">
                {typeof metadata.pages_analyzed === 'number' && (
                  <div>
                    <div className="font-medium">{metadata.pages_analyzed}</div>
                    <div className="text-xs text-muted-foreground">Pages Analyzed</div>
                  </div>
                )}
                {typeof metadata.issues_found === 'number' && (
                  <div>
                    <div className="font-medium">{metadata.issues_found}</div>
                    <div className="text-xs text-muted-foreground">Issues Found</div>
                  </div>
                )}
                {typeof metadata.dcs_score === 'number' && (
                  <div>
                    <div className="font-medium">{metadata.dcs_score}</div>
                    <div className="text-xs text-muted-foreground">DCS Score</div>
                  </div>
                )}
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Actions</CardTitle>
          <CardDescription>Download or share report outputs</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center gap-2">
            <Button variant="outline" disabled={!outputs.pdf_url} onClick={() => downloadFromUrl(outputs.pdf_url, `${reportData.title || 'report'}.pdf`)}>
              Download PDF
            </Button>
            <Button variant="outline" disabled={!outputs.csv_url} onClick={() => downloadFromUrl(outputs.csv_url, `${reportData.title || 'report'}.csv`)}>
              Download CSV
            </Button>
            <Button variant="ghost" disabled={!outputs.share_url}>
              Share
            </Button>
          </div>
          <div className="text-xs text-muted-foreground mt-2">
            {reportData.status === 'completed' 
              ? 'Report outputs will be available once generated.' 
              : 'Actions will be enabled when report is completed.'}
          </div>
        </CardContent>
      </Card>

      {/* Evidence Appendix (if available via manifest) */}
      <Card>
        <CardHeader>
          <CardTitle>Evidence Appendix</CardTitle>
          <CardDescription>Signed links to evidence artifacts (short‑lived)</CardDescription>
        </CardHeader>
        <CardContent>
          {loadingManifest && (
            <div className="text-sm text-muted-foreground">Loading evidence...</div>
          )}
          {!loadingManifest && (!(manifest?.evidence) || (manifest?.evidence?.length ?? 0) === 0) && (
            <div className="text-sm text-muted-foreground">No evidence available.</div>
          )}
          {!loadingManifest && (manifest?.evidence?.length ?? 0) > 0 && (
            <div className="space-y-2">
              {(manifest?.evidence as EvidenceItem[]).map((e, idx) => (
                <div key={idx} className="flex items-center justify-between p-3 rounded border">
                  <div className="min-w-0">
                    <div className="text-sm font-medium truncate">{e.title || `Evidence #${idx + 1}`}</div>
                    <div className="text-xs text-muted-foreground truncate">{e.source || e.provider || '—'}</div>
                    {e.expires_at && (
                      <div className="text-[10px] text-muted-foreground">Expires: {new Date(e.expires_at).toLocaleString()}</div>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    {e.signed_url ? (
                      <a href={e.signed_url} target="_blank" rel="noreferrer" className="text-xs underline">Open</a>
                    ) : e.url ? (
                      <a href={e.url} target="_blank" rel="noreferrer" className="text-xs underline">Open</a>
                    ) : null}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default ReportDetailPage;
