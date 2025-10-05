"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { FileText, Search, Download, AlertTriangle, CheckCircle, Clock } from "lucide-react";

const ImportHistory = () => {
  const imports = [
    {
      id: 1,
      fileName: "keywords-q1-2024.csv",
      type: "Keywords",
      date: "2024-03-15 14:30",
      status: "success",
      rowsProcessed: 1247,
      errors: 0,
      duration: "2m 14s"
    },
    {
      id: 2,
      fileName: "backlinks-feb.csv", 
      type: "Backlinks",
      date: "2024-02-28 09:15",
      status: "success",
      rowsProcessed: 3456,
      errors: 12,
      duration: "4m 33s"
    },
    {
      id: 3,
      fileName: "competitor-keywords.csv",
      type: "Keywords", 
      date: "2024-02-15 16:45",
      status: "partial",
      rowsProcessed: 892,
      errors: 45,
      duration: "1m 56s"
    }
  ];

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "success":
        return <CheckCircle className="h-4 w-4 text-green-500" />;
      case "partial":
        return <AlertTriangle className="h-4 w-4 text-yellow-500" />;
      case "failed":
        return <AlertTriangle className="h-4 w-4 text-red-500" />;
      default:
        return <Clock className="h-4 w-4 text-blue-500" />;
    }
  };

  return (
    <div className="container mx-auto p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Import History</h1>
          <p className="text-muted-foreground">View and manage your data import history</p>
        </div>
        <Button>
          <FileText className="mr-2 h-4 w-4" />
          New Import
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Filters & Search</CardTitle>
          <CardDescription>Find specific imports</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex gap-4">
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                <Input 
                  placeholder="Search by file name..." 
                  className="pl-9"
                />
              </div>
            </div>
            <Select>
              <SelectTrigger className="w-[180px]">
                <SelectValue placeholder="Filter by type" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Types</SelectItem>
                <SelectItem value="keywords">Keywords</SelectItem>
                <SelectItem value="backlinks">Backlinks</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Import History</CardTitle>
          <CardDescription>
            All your data imports with detailed status and error logs
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>File Name</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Date</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Rows</TableHead>
                <TableHead>Errors</TableHead>
                <TableHead>Duration</TableHead>
                <TableHead>Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {imports.map((item) => (
                <TableRow key={item.id}>
                  <TableCell className="font-medium">
                    <div className="flex items-center gap-2">
                      <FileText className="h-4 w-4 text-muted-foreground" />
                      {item.fileName}
                    </div>
                  </TableCell>
                  <TableCell>{item.type}</TableCell>
                  <TableCell>{item.date}</TableCell>
                  <TableCell>
                    <div className="flex items-center gap-2">
                      {getStatusIcon(item.status)}
                      <Badge variant={item.status === "success" ? "default" : "secondary"}>
                        {item.status}
                      </Badge>
                    </div>
                  </TableCell>
                  <TableCell>{item.rowsProcessed.toLocaleString()}</TableCell>
                  <TableCell>
                    <span className={item.errors > 0 ? "text-red-500" : "text-green-500"}>
                      {item.errors}
                    </span>
                  </TableCell>
                  <TableCell>{item.duration}</TableCell>
                  <TableCell>
                    <div className="flex items-center gap-1">
                      <Button variant="ghost" size="sm">
                        View Details
                      </Button>
                      {item.errors > 0 && (
                        <Button variant="ghost" size="sm">
                          <Download className="h-4 w-4" />
                        </Button>
                      )}
                    </div>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
};

export default ImportHistory;
