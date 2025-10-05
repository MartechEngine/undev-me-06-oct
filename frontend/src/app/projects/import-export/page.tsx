'use client';

import React from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { useImportProjects, useExportProjects } from '@/hooks/useApi';

export default function ProjectsImportExportPage() {
  const importMutation = useImportProjects();
  const exportMutation = useExportProjects();
  const [file, setFile] = React.useState<File | null>(null);
  const [includeArchived, setIncludeArchived] = React.useState(false);
  const [resultMsg, setResultMsg] = React.useState<string | null>(null);
  const [errors, setErrors] = React.useState<Array<{ row: number; message: string }> | null>(null);

  const onDownloadTemplate = () => {
    const headers = ['name', 'primary_domain', 'description'];
    const csv = `${headers.join(',')}\nAcme Co,acme.com,An example project`;
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'projects_template.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  const onImport = async () => {
    if (!file) return;
    setResultMsg(null);
    setErrors(null);
    try {
      const resp = await importMutation.mutateAsync(file);
      const data = resp.data as unknown as { imported: number; failed: number; errors?: Array<{ row: number; message: string }> };
      setResultMsg(`Imported ${data.imported} project(s). Failed: ${data.failed}`);
      setErrors(data.errors || null);
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Import failed';
      setResultMsg(msg);
    }
  };

  const onExport = async () => {
    setResultMsg(null);
    try {
      const resp = await exportMutation.mutateAsync({ include_archived: includeArchived });
      const blob = resp.data as unknown as Blob;
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `projects_export_${includeArchived ? 'all' : 'active'}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Export failed';
      setResultMsg(msg);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="text-2xl">Import / Export</CardTitle>
          <CardDescription>Upload or download data for projects.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Import */}
          <div className="space-y-3">
            <Label htmlFor="csv-file">Import Projects (CSV)</Label>
            <Input
              id="csv-file"
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="glass-button"
            />
            <div className="flex gap-2">
              <Button variant="outline" onClick={onDownloadTemplate}>Download CSV Template</Button>
              <Button onClick={onImport} disabled={!file || importMutation.isPending}>
                {importMutation.isPending ? 'Importing…' : 'Import CSV'}
              </Button>
            </div>
          </div>

          {/* Export */}
          <div className="space-y-3 pt-4">
            <Label>Export Projects</Label>
            <div className="flex items-center gap-3">
              <label className="text-sm flex items-center gap-2">
                <input 
                  type="checkbox" 
                  checked={includeArchived} 
                  onChange={(e) => setIncludeArchived(e.target.checked)}
                />
                Include archived
              </label>
              <Button onClick={onExport} disabled={exportMutation.isPending}>
                {exportMutation.isPending ? 'Exporting…' : 'Export CSV'}
              </Button>
            </div>
          </div>

          {/* Results */}
          {resultMsg && (
            <div className="text-sm text-muted-foreground">
              {resultMsg}
            </div>
          )}
          {errors && errors.length > 0 && (
            <div className="text-xs text-destructive">
              <div className="font-medium mb-1">Errors:</div>
              <ul className="list-disc pl-5 space-y-1">
                {errors.map((er, i) => (
                  <li key={i}>Row {er.row}: {er.message}</li>
                ))}
              </ul>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
