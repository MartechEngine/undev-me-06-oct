import React from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { AlertTriangle, AlertCircle, Info } from "lucide-react";
import { useProjectIdParam } from "@/hooks/useRouteParams";
import { useLatestDCSIssues } from "@/hooks/useApi";

export const SiteIssuesCard: React.FC = () => {
  const projectId = useProjectIdParam();
  const projectIdNum = Number(projectId || 0);
  const { data, isLoading, error } = useLatestDCSIssues(projectIdNum, { page: 1, page_size: 5 });

  // Map API issues into display entries; graceful fallback if API not ready
  const issues = React.useMemo(() => {
    const apiIssues = (data?.issues || []) as Array<{
      name?: string;
      title?: string;
      severity?: string;
      affected_pages_count?: number;
    }>;
    if (!apiIssues.length) return null;
    return apiIssues.map((iss) => {
      const sev = String(iss.severity || '').toLowerCase();
      const type = sev === 'critical' ? 'critical' : sev === 'high' ? 'warning' : sev === 'medium' ? 'warning' : 'notice';
      const icon = type === 'critical' ? <AlertTriangle size={16} /> : type === 'warning' ? <AlertCircle size={16} /> : <Info size={16} />;
      return {
        type: type as 'critical' | 'warning' | 'notice',
        count: Number(iss.affected_pages_count || 0),
        title: String(iss.name || iss.title || 'Untitled Issue'),
        pages: Number(iss.affected_pages_count || 0),
        icon,
      };
    });
  }, [data]);

  const getIssueColor = (type: string) => {
    switch (type) {
      case "critical": return "text-red-400";
      case "warning": return "text-orange-400";
      case "notice": return "text-blue-400";
      default: return "text-muted-foreground";
    }
  };

  return (
    <Card className="glass-card border-white/10">
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <AlertTriangle size={20} className="text-red-400" />
          Site Issues Need Attention
        </CardTitle>
        <CardDescription>
          {isLoading ? 'Loading latest issues…' : (issues?.length ? `${issues.length} Issues from latest scan` : 'No issues found in the latest scan')}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {(issues || [
          // Fallback sample when no API issues
          { type: 'critical' as const, count: 5, title: 'Missing meta descriptions', pages: 847, icon: <AlertTriangle size={16} /> },
          { type: 'warning' as const, count: 23, title: 'Broken internal links', pages: 23, icon: <AlertCircle size={16} /> },
          { type: 'warning' as const, count: 156, title: 'Slow loading pages', pages: 156, icon: <AlertCircle size={16} /> },
        ]).map((issue, index) => (
          <div key={index} className="flex items-center justify-between p-3 rounded-lg glass-button hover:bg-white/5 transition-all">
            <div className="flex items-center gap-3">
              <div className={getIssueColor(issue.type)}>
                {issue.icon}
              </div>
              <div>
                <div className="font-medium">{issue.title}</div>
                <div className="text-sm text-muted-foreground">
                  {issue.pages} pages affected
                </div>
              </div>
            </div>
            <Button variant="ghost" size="sm" className="text-primary hover:bg-primary/20">
            </Button>
          </div>
        ))}
        
        <div className="pt-4 border-t border-white/10">
          <Button className="w-full">
            Fix All Issues
          </Button>
        </div>
      </CardContent>
    </Card>
  );
};