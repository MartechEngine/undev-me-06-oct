'use client';

import { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { 
  Clock, 
  CheckCircle, 
  AlertTriangle, 
  Activity,
  BarChart3,
  FileText,
  Zap
} from 'lucide-react';
import { useScanProgressWithTicket } from '@/lib/sse';
import { useScanSummary, useCancelScan } from '@/hooks/useApi';
import { useRouteParams } from '@/lib/useRouteParams';
import { useToast } from '@/components/ui/use-toast';

interface ScanProgress {
  stage: string;
  percentage: number;
  status: 'queued' | 'running' | 'completed' | 'failed';
  startedAt?: string;
  completedAt?: string;
  currentTask?: string;
}

export default function ScanDetailPage() {
  const { projectId, id: scanId } = useRouteParams<{ projectId: string; id: string }>();
  const cancelScan = useCancelScan();
  const [scanProgress, setScanProgress] = useState<ScanProgress>({
    stage: 'queued',
    percentage: 0,
    status: 'queued',
  });
  const { toast } = useToast();
  const [sseErrorShown, setSseErrorShown] = useState(false);

  // Validate scan ID - this must happen after hooks but before conditional logic
  const isValidScanId = scanId && scanId !== 'new';

  // Show error for invalid scan IDs
  useEffect(() => {
    if (!isValidScanId) {
      toast({
        title: 'Invalid Scan ID',
        description: 'The scan ID provided is not valid. Redirecting to dashboard.',
        variant: 'destructive',
      });
      setTimeout(() => {
        window.location.href = `/${projectId}/dcs-acs/audit-dashboard`;
      }, 2000);
    }
  }, [isValidScanId, projectId, toast]);

  // All hooks must be called unconditionally here
  // Narrow unknown SSE payloads
  type ScanEventPayload = {
    type: string;
    status?: string;
    stage?: string;
    current_task?: string;
    progress?: number;
    timestamp?: string;
    [k: string]: unknown;
  };
  const isScanEventPayload = (d: unknown): d is ScanEventPayload => {
    return typeof d === 'object' && d !== null && 'type' in d;
  };

  const { isConnected, error } = useScanProgressWithTicket(projectId, scanId, {
    onMessage: (event) => {
      console.log('SSE Event:', event);
      if (!isScanEventPayload(event.data)) return;
      const data = event.data as ScanEventPayload;
      const type = String(data.type || '');
      
      switch (type) {
        case 'scan_status': {
          const status = String(data.status || '').toLowerCase();
          setScanProgress((prev) => ({
            ...prev,
            status: status === 'completed' ? 'completed' : status === 'failed' ? 'failed' : 'running',
            stage: status || prev.stage,
            startedAt: prev.startedAt || String(data.timestamp || ''),
            completedAt: (status === 'completed' || status === 'failed') ? String(data.timestamp || '') : prev.completedAt,
            percentage: status === 'completed' ? 100 : prev.percentage,
          }));
          break;
        }
        case 'stage_changed': {
          const stage = String(data.stage || '').toLowerCase();
          setScanProgress((prev) => ({
            ...prev,
            stage,
            currentTask: data.current_task || prev.currentTask,
            status: stage === 'completed' ? 'completed' : (prev.status === 'queued' ? 'running' : prev.status),
            percentage: stage === 'completed' ? 100 : prev.percentage,
          }));
          break;
        }
        case 'scan_progress': {
          const progress = Number(data.progress || 0);
          const percentage = Math.max(0, Math.min(100, Math.round(progress * 100)));
          setScanProgress((prev) => ({
            ...prev,
            percentage: Math.max(prev.percentage, percentage),
            status: prev.status === 'queued' ? 'running' : prev.status,
          }));
          break;
        }
        default:
          break;
      }
    },
  });

  // Surface SSE stream failures via toast (once)
  useEffect(() => {
    if (error && !sseErrorShown) {
      setSseErrorShown(true);
      toast({
        title: 'Live updates unavailable',
        description: 'Lost connection to scan events stream. We will keep retrying in the background.',
        variant: 'destructive',
      });
    }
  }, [error, sseErrorShown, toast]);

  // Fetch scan summary when completed
  const { data: scanSummary, isLoading: isSummaryLoading } = useScanSummary(
    scanId,
    Number(projectId),
    { enabled: scanProgress.status === 'completed' && !!isValidScanId },
  );

  // Early return for invalid scan IDs (after all hooks are called)
  if (!isValidScanId) {
    return (
      <div className="space-y-6">
        <div className="text-center py-12">
          <AlertTriangle className="h-12 w-12 text-red-500 mx-auto mb-4" />
          <h1 className="text-2xl font-bold mb-2">Invalid Scan ID</h1>
          <p className="text-muted-foreground mb-4">The scan ID provided is not valid. Redirecting...</p>
        </div>
      </div>
    );
  }

  const getStageDisplay = (stage: string) => {
    const stages = {
      queued: 'Queued',
      reserving_credits: 'Reserving Credits',
      running_subtasks: 'Running Analysis',
      aggregating: 'Aggregating Results',
      ai_enrichment: 'AI Enhancement',
      scoring: 'Calculating Scores',
      completed: 'Completed',
      failed: 'Failed',
      initializing: 'Initializing',
      crawling: 'Crawling',
      analyzing_performance: 'Analyzing Performance',
    };
    return stages[stage as keyof typeof stages] || stage;
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'queued':
        return <Clock className="h-4 w-4 text-yellow-500" />;
      case 'running':
        return <Activity className="h-4 w-4 text-blue-500 animate-pulse" />;
      case 'completed':
        return <CheckCircle className="h-4 w-4 text-green-500" />;
      case 'failed':
        return <AlertTriangle className="h-4 w-4 text-red-500" />;
      default:
        return <Clock className="h-4 w-4 text-gray-500" />;
    }
  };

  return (
    <div className="space-y-6">
      {/* Legacy notice banner */}
      <Card className="border-amber-500/30 bg-amber-500/10">
        <CardContent className="p-4 text-sm text-amber-200 flex flex-col md:flex-row md:items-center md:justify-between gap-2">
          <div>
            <strong>Legacy view:</strong> This page is retained for debugging. For the best experience, use the DCS & ACS Audit Dashboard.
          </div>
          <Button variant="outline" size="sm" asChild>
            <a href={`/${projectId}/dcs-acs/audit-dashboard?scanId=${scanId}`}>Open Audit Dashboard</a>
          </Button>
        </CardContent>
      </Card>
      {/* Page Header */}
      <div className="flex items-center gap-2">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Scan Results</h1>
          <p className="text-muted-foreground">
            Viewing results for scan {scanId}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant={scanProgress.status === 'completed' ? 'default' : 'secondary'}>
            {getStageDisplay(scanProgress.stage)}
          </Badge>
          {/* Cancel Scan stub (enabled when running/queued) */}
          <Button
            variant="outline"
            size="sm"
            disabled={!projectId || !scanId || !['queued','running'].includes(scanProgress.status)}
            onClick={async () => {
              try {
                await cancelScan.mutateAsync({ projectId: Number(projectId), scanId });
                // Optimistic UI update
                setScanProgress((prev) => ({ ...prev, status: 'running', stage: 'cancel_requested' }));
              } catch (e) {
                console.error('Cancel failed', e);
              }
            }}
            aria-label="Cancel running scan"
          >
            Cancel Scan
          </Button>
          {scanProgress.status === 'completed' && (
            <Button
              className="bg-primary hover:bg-primary/90"
              size="sm"
              asChild
              aria-label="Open Audit Dashboard"
              title="Open Audit Dashboard"
            >
              <a href={`/${projectId}/dcs-acs/audit-dashboard`}>
                Open Audit Dashboard
              </a>
            </Button>
          )}
        </div>
      </div>

      {/* Progress Card */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center space-x-2">
            {getStatusIcon(scanProgress.status)}
            <span>Scan Progress</span>
            <Badge variant="outline" className="ml-auto">
              SSE: {isConnected ? 'Connected' : 'Disconnected'}
            </Badge>
          </CardTitle>
          <CardDescription>
            {scanProgress.currentTask || 'Monitoring scan progress in real-time'}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <div className="flex justify-between text-sm">
              <span>Progress</span>
              <span>{scanProgress.percentage}%</span>
            </div>
            <Progress value={scanProgress.percentage} className="w-full" />
          </div>
          
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span className="text-muted-foreground">Status:</span>
              <span className="ml-2 font-medium">{scanProgress.status}</span>
            </div>
            <div>
              <span className="text-muted-foreground">Stage:</span>
              <span className="ml-2 font-medium">{getStageDisplay(scanProgress.stage)}</span>
            </div>
            {scanProgress.startedAt && (
              <div>
                <span className="text-muted-foreground">Started:</span>
                <span className="ml-2 font-medium">
                  {new Date(scanProgress.startedAt).toLocaleTimeString()}
                </span>
              </div>
            )}
            {scanProgress.completedAt && (
              <div>
                <span className="text-muted-foreground">Completed:</span>
                <span className="ml-2 font-medium">
                  {new Date(scanProgress.completedAt).toLocaleTimeString()}
                </span>
              </div>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Results Tabs */}
      {scanProgress.status === 'completed' && (
        <Tabs defaultValue="summary" className="space-y-4">
          <TabsList>
            <TabsTrigger value="summary" className="flex items-center space-x-2">
              <BarChart3 className="h-4 w-4" />
              <span>Summary</span>
            </TabsTrigger>
            <TabsTrigger value="issues" className="flex items-center space-x-2">
              <AlertTriangle className="h-4 w-4" />
              <span>Issues</span>
            </TabsTrigger>
            <TabsTrigger value="report" className="flex items-center space-x-2">
              <FileText className="h-4 w-4" />
              <span>Report</span>
            </TabsTrigger>
          </TabsList>

          <TabsContent value="summary" className="space-y-4">
            {isSummaryLoading ? (
              <Card>
                <CardContent className="p-6">
                  <div className="flex items-center justify-center">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
                    <span className="ml-2">Loading summary...</span>
                  </div>
                </CardContent>
              </Card>
            ) : scanSummary ? (
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">DCS Score</CardTitle>
                    <BarChart3 className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{scanSummary.dcs_scores?.overall_score || 0}</div>
                    <p className="text-xs text-muted-foreground">
                      Overall performance score
                    </p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Total Issues</CardTitle>
                    <AlertTriangle className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{scanSummary.total_issues || 0}</div>
                    <p className="text-xs text-muted-foreground">
                      Critical: {scanSummary.critical_issues || 0}
                    </p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Pages Analyzed</CardTitle>
                    <FileText className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{scanSummary.pages_analyzed || 0}</div>
                    <p className="text-xs text-muted-foreground">
                      Crawled and analyzed
                    </p>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                    <CardTitle className="text-sm font-medium">Credits Used</CardTitle>
                    <Zap className="h-4 w-4 text-muted-foreground" />
                  </CardHeader>
                  <CardContent>
                    <div className="text-2xl font-bold">{scanSummary.cost_summary?.credits_spent || 0}</div>
                    <p className="text-xs text-muted-foreground">
                      Saved: {scanSummary.cost_summary?.credits_saved || 0}
                    </p>
                  </CardContent>
                </Card>
              </div>
            ) : (
              <Card>
                <CardContent className="p-6 text-center">
                  <p className="text-muted-foreground">No summary data available</p>
                </CardContent>
              </Card>
            )}
          </TabsContent>

          <TabsContent value="issues" className="space-y-4">
            <Card>
              <CardContent className="p-6 text-center">
                <AlertTriangle className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                <p className="text-muted-foreground">Issues list will be implemented here</p>
                <Button variant="outline" className="mt-4">
                  View All Issues
                </Button>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="report" className="space-y-4">
            <Card>
              <CardContent className="p-6 text-center">
                <FileText className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                <p className="text-muted-foreground">Detailed report will be available here</p>
                <Button variant="outline" className="mt-4">
                  Download Report
                </Button>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      )}

      {/* Loading State for Running Scans */}
      {scanProgress.status === 'running' && (
        <Card>
          <CardContent className="p-6 text-center">
            <Activity className="h-12 w-12 text-blue-500 mx-auto mb-4 animate-pulse" />
            <p className="text-lg font-medium mb-2">Scan in Progress</p>
            <p className="text-muted-foreground">
              Results will appear here once the scan is completed
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
