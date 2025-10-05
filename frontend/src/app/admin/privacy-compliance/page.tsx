"use client";

import React, { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { useToast } from "@/components/ui/use-toast";
import {
  Lock,
  FileText,
  Download,
  Upload,
  Shield,
  Users,
  Database,
  Mail,
  AlertCircle,
  CheckCircle,
  Clock,
  Globe,
} from "lucide-react";
import PageTitle from "@/components/common/PageTitle";

interface PrivacyRequest {
  id: string;
  type: "access" | "erasure" | "portability" | "rectification";
  user: string;
  status: "pending" | "processing" | "completed" | "denied";
  submittedDate: string;
  deadline: string;
  description: string;
}

export default function PrivacyCompliance() {
  const [selectedTab, setSelectedTab] = useState("subjects");
  const { toast } = useToast();

  // Mock data - in real app this would come from API
  const privacyRequests: PrivacyRequest[] = [
    {
      id: "REQ-001",
      type: "access",
      user: "john.doe@example.com",
      status: "pending",
      submittedDate: "2024-01-15T10:00:00Z",
      deadline: "2024-01-22T10:00:00Z",
      description: "Request for personal data access under GDPR Article 15",
    },
    {
      id: "REQ-002",
      type: "erasure",
      user: "jane.smith@example.com",
      status: "processing",
      submittedDate: "2024-01-14T14:30:00Z",
      deadline: "2024-01-21T14:30:00Z",
      description: "Right to erasure request - account deletion",
    },
  ];

  const handleProcessRequest = (requestId: string) => {
    toast({
      title: "Request processed",
      description: "Privacy request has been processed successfully.",
    });
  };

  const handleGenerateReport = () => {
    toast({
      title: "Report generated",
      description: "Privacy compliance report has been generated and downloaded.",
    });
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "completed":
        return <Badge className="bg-green-500">Completed</Badge>;
      case "processing":
        return <Badge className="bg-blue-500">Processing</Badge>;
      case "pending":
        return <Badge className="bg-yellow-500">Pending</Badge>;
      case "denied":
        return <Badge variant="destructive">Denied</Badge>;
      default:
        return <Badge variant="outline">{status}</Badge>;
    }
  };

  const getTypeBadge = (type: string) => {
    switch (type) {
      case "access":
        return <Badge variant="outline">Data Access</Badge>;
      case "erasure":
        return <Badge variant="destructive">Data Erasure</Badge>;
      case "portability":
        return <Badge className="bg-blue-500">Portability</Badge>;
      case "rectification":
        return <Badge className="bg-orange-500">Rectification</Badge>;
      default:
        return <Badge variant="outline">{type}</Badge>;
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <PageTitle subtitle="Manage data privacy, GDPR/CCPA compliance, and regulatory requirements">
        Privacy & Compliance Management
      </PageTitle>

      <Tabs value={selectedTab} onValueChange={setSelectedTab}>
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="subjects">Data Subject Management</TabsTrigger>
          <TabsTrigger value="retention">Data Retention & Processing</TabsTrigger>
          <TabsTrigger value="monitoring">Compliance Monitoring</TabsTrigger>
          <TabsTrigger value="reporting">Export & Reporting</TabsTrigger>
        </TabsList>

        <TabsContent value="subjects" className="space-y-6">
          {/* Compliance Overview */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Pending Requests</CardTitle>
                <Clock className="h-4 w-4 text-orange-500" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">3</div>
                <p className="text-xs text-muted-foreground">
                  Require attention
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Compliance Score</CardTitle>
                <CheckCircle className="h-4 w-4 text-green-600" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">94%</div>
                <p className="text-xs text-muted-foreground">
                  GDPR compliance
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Data Subjects</CardTitle>
                <Users className="h-4 w-4 text-blue-500" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">1,247</div>
                <p className="text-xs text-muted-foreground">
                  Registered users
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Data Volume</CardTitle>
                <Database className="h-4 w-4 text-purple-500" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">2.4 TB</div>
                <p className="text-xs text-muted-foreground">
                  Personal data stored
                </p>
              </CardContent>
            </Card>
          </div>

          {/* Privacy Request Queue */}
          <Card>
            <CardHeader>
              <CardTitle>Privacy Request Queue</CardTitle>
              <CardDescription>
                Manage data subject rights requests (GDPR/CCPA)
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {privacyRequests.map((request) => (
                  <div key={request.id} className="flex items-center justify-between p-4 border rounded-lg">
                    <div className="flex items-center space-x-4">
                      <div className="p-2 bg-muted rounded-full">
                        {request.type === "access" && <FileText className="h-4 w-4" />}
                        {request.type === "erasure" && <Shield className="h-4 w-4" />}
                        {request.type === "portability" && <Download className="h-4 w-4" />}
                        {request.type === "rectification" && <AlertCircle className="h-4 w-4" />}
                      </div>
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          {getTypeBadge(request.type)}
                          <span className="font-medium">{request.id}</span>
                          {getStatusBadge(request.status)}
                        </div>
                        <p className="text-sm text-muted-foreground mb-1">
                          {request.description}
                        </p>
                        <div className="flex items-center gap-4 text-xs text-muted-foreground">
                          <span>{request.user}</span>
                          <span>Submitted: {new Date(request.submittedDate).toLocaleDateString()}</span>
                          <span>Due: {new Date(request.deadline).toLocaleDateString()}</span>
                        </div>
                      </div>
                    </div>
                    <div className="flex gap-2">
                      <Button variant="outline" size="sm">
                        View Details
                      </Button>
                      <Button size="sm" onClick={() => handleProcessRequest(request.id)}>
                        Process
                      </Button>
                    </div>
                  </div>
                ))}
              </div>

              {privacyRequests.length === 0 && (
                <div className="text-center py-8">
                  <CheckCircle className="h-12 w-12 text-green-500 mx-auto mb-4" />
                  <h3 className="text-lg font-medium mb-2">No pending requests</h3>
                  <p className="text-muted-foreground">
                    All privacy requests have been processed.
                  </p>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="retention" className="space-y-6">
          {/* Retention Policies */}
          <Card>
            <CardHeader>
              <CardTitle>Data Retention Policies</CardTitle>
              <CardDescription>
                Configure automated data retention and cleanup rules
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="space-y-4">
                  <h4 className="font-medium">User Account Data</h4>
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Active accounts</span>
                      <Badge variant="outline">Indefinite</Badge>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Inactive accounts</span>
                      <Badge variant="outline">2 years</Badge>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Deleted accounts</span>
                      <Badge variant="outline">30 days</Badge>
                    </div>
                  </div>
                </div>
                <div className="space-y-4">
                  <h4 className="font-medium">Analytics Data</h4>
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Usage analytics</span>
                      <Badge variant="outline">1 year</Badge>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Performance metrics</span>
                      <Badge variant="outline">6 months</Badge>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Error logs</span>
                      <Badge variant="outline">90 days</Badge>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Processing Activities */}
          <Card>
            <CardHeader>
              <CardTitle>Data Processing Activities</CardTitle>
              <CardDescription>
                Registry of data processing activities and lawful basis
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div className="p-4 border rounded-lg">
                    <h4 className="font-medium mb-2">Service Provision</h4>
                    <p className="text-sm text-muted-foreground mb-2">
                      Processing necessary for contract performance
                    </p>
                    <Badge className="bg-green-500">GDPR Art. 6(1)(b)</Badge>
                  </div>
                  <div className="p-4 border rounded-lg">
                    <h4 className="font-medium mb-2">Analytics & Improvement</h4>
                    <p className="text-sm text-muted-foreground mb-2">
                      Legitimate interest in improving services
                    </p>
                    <Badge className="bg-blue-500">GDPR Art. 6(1)(f)</Badge>
                  </div>
                  <div className="p-4 border rounded-lg">
                    <h4 className="font-medium mb-2">Marketing Communications</h4>
                    <p className="text-sm text-muted-foreground mb-2">
                      Consent-based marketing activities
                    </p>
                    <Badge className="bg-yellow-500">GDPR Art. 6(1)(a)</Badge>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Data Mapping */}
          <Card>
            <CardHeader>
              <CardTitle>Data Flow Visualization</CardTitle>
              <CardDescription>
                Visual representation of personal data flows
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="p-8 border-2 border-dashed rounded-lg text-center">
                <Globe className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                <h3 className="text-lg font-medium mb-2">Data Flow Diagram</h3>
                <p className="text-muted-foreground mb-4">
                  Interactive visualization of data collection, processing, and storage flows
                </p>
                <Button variant="outline">
                  Generate Data Flow Map
                </Button>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="monitoring" className="space-y-6">
          {/* Privacy Impact Assessments */}
          <Card>
            <CardHeader>
              <CardTitle>Privacy Impact Assessments (PIA)</CardTitle>
              <CardDescription>
                Manage data protection impact assessments and risk mitigation
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="p-4 border rounded-lg">
                  <h4 className="font-medium mb-2">New Feature PIA</h4>
                  <p className="text-sm text-muted-foreground mb-3">
                    Assessment for upcoming analytics features
                  </p>
                  <div className="flex items-center justify-between">
                    <Badge className="bg-yellow-500">In Progress</Badge>
                    <span className="text-xs text-muted-foreground">Due: Jan 30</span>
                  </div>
                </div>
                <div className="p-4 border rounded-lg">
                  <h4 className="font-medium mb-2">Third-party Integration</h4>
                  <p className="text-sm text-muted-foreground mb-3">
                    Assessment for new payment processor
                  </p>
                  <div className="flex items-center justify-between">
                    <Badge className="bg-orange-500">Review Required</Badge>
                    <span className="text-xs text-muted-foreground">Due: Jan 25</span>
                  </div>
                </div>
                <div className="p-4 border rounded-lg">
                  <h4 className="font-medium mb-2">Data Export Feature</h4>
                  <p className="text-sm text-muted-foreground mb-3">
                    PIA completed for user data export functionality
                  </p>
                  <div className="flex items-center justify-between">
                    <Badge className="bg-green-500">Completed</Badge>
                    <span className="text-xs text-muted-foreground">Jan 15</span>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Compliance Monitoring */}
          <Card>
            <CardHeader>
              <CardTitle>Compliance Monitoring</CardTitle>
              <CardDescription>
                Real-time compliance status and regulatory adherence
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="space-y-4">
                  <h4 className="font-medium">GDPR Compliance</h4>
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Data Protection Officer</span>
                      <Badge className="bg-green-500">Assigned</Badge>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Privacy Policy</span>
                      <Badge className="bg-green-500">Current</Badge>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Cookie Consent</span>
                      <Badge className="bg-yellow-500">Update Needed</Badge>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Data Subject Rights</span>
                      <Badge className="bg-green-500">Compliant</Badge>
                    </div>
                  </div>
                </div>
                <div className="space-y-4">
                  <h4 className="font-medium">CCPA Compliance</h4>
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Do Not Sell</span>
                      <Badge className="bg-green-500">Implemented</Badge>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Data Deletion</span>
                      <Badge className="bg-green-500">Available</Badge>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Opt-out Requests</span>
                      <Badge className="bg-green-500">Processing</Badge>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Privacy Notice</span>
                      <Badge className="bg-green-500">Published</Badge>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="reporting" className="space-y-6">
          {/* Data Export Tools */}
          <Card>
            <CardHeader>
              <CardTitle>Data Export Tools</CardTitle>
              <CardDescription>
                Export user data, system reports, and compliance documentation
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="space-y-4">
                  <h4 className="font-medium">Subject Data Export</h4>
                  <div className="space-y-3">
                    <div className="space-y-2">
                      <Label htmlFor="user-email">User Email</Label>
                      <Input id="user-email" placeholder="user@example.com" />
                    </div>
                    <Button className="w-full">
                      <Download className="h-4 w-4 mr-2" />
                      Export User Data
                    </Button>
                  </div>
                </div>
                <div className="space-y-4">
                  <h4 className="font-medium">System Data Dumps</h4>
                  <div className="space-y-3">
                    <div className="space-y-2">
                      <Label htmlFor="data-type">Data Type</Label>
                      <select id="data-type" className="w-full p-2 border rounded-md">
                        <option>User Profiles</option>
                        <option>Analytics Data</option>
                        <option>Audit Logs</option>
                        <option>Complete Database</option>
                      </select>
                    </div>
                    <Button variant="outline" className="w-full">
                      <Download className="h-4 w-4 mr-2" />
                      Export System Data
                    </Button>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Privacy Reports */}
          <Card>
            <CardHeader>
              <CardTitle>Privacy Reports</CardTitle>
              <CardDescription>
                Generate comprehensive privacy compliance reports
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="p-4 border rounded-lg">
                  <h4 className="font-medium mb-2">GDPR Compliance Report</h4>
                  <p className="text-sm text-muted-foreground mb-3">
                    Comprehensive GDPR compliance status and recommendations
                  </p>
                  <Button onClick={handleGenerateReport} className="w-full">
                    <FileText className="h-4 w-4 mr-2" />
                    Generate Report
                  </Button>
                </div>
                <div className="p-4 border rounded-lg">
                  <h4 className="font-medium mb-2">Data Processing Summary</h4>
                  <p className="text-sm text-muted-foreground mb-3">
                    Summary of all data processing activities and lawful basis
                  </p>
                  <Button variant="outline" className="w-full">
                    <FileText className="h-4 w-4 mr-2" />
                    Generate Report
                  </Button>
                </div>
                <div className="p-4 border rounded-lg">
                  <h4 className="font-medium mb-2">Consent Analytics</h4>
                  <p className="text-sm text-muted-foreground mb-3">
                    Analysis of consent rates and withdrawal patterns
                  </p>
                  <Button variant="outline" className="w-full">
                    <FileText className="h-4 w-4 mr-2" />
                    Generate Report
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Audit Trail */}
          <Card>
            <CardHeader>
              <CardTitle>Audit Trail</CardTitle>
              <CardDescription>
                Complete log of privacy-related actions and data access
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <h4 className="font-medium">Privacy Audit Logs</h4>
                    <p className="text-sm text-muted-foreground">
                      Complete record of all privacy-related system activities
                    </p>
                  </div>
                  <Button variant="outline">
                    <Download className="h-4 w-4 mr-2" />
                    Export Logs
                  </Button>
                </div>

                <div className="p-4 bg-muted rounded-lg">
                  <div className="text-sm space-y-2">
                    <div className="flex items-center justify-between">
                      <span>Recent Activity Summary</span>
                      <Badge variant="outline">Last 30 days</Badge>
                    </div>
                    <div className="grid grid-cols-3 gap-4 text-center">
                      <div>
                        <div className="text-lg font-bold">247</div>
                        <div className="text-xs text-muted-foreground">Data Access Events</div>
                      </div>
                      <div>
                        <div className="text-lg font-bold">12</div>
                        <div className="text-xs text-muted-foreground">Privacy Requests</div>
                      </div>
                      <div>
                        <div className="text-lg font-bold">0</div>
                        <div className="text-xs text-muted-foreground">Security Incidents</div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
