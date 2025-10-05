import React, { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { 
  HelpCircle, 
  MessageSquare, 
  ExternalLink, 
  Book,
  Video,
  Send,
  CheckCircle,
  AlertCircle,
  Clock
} from "lucide-react";

const SupportSettings = () => {
  const [supportTicket, setSupportTicket] = useState({
    subject: "",
    category: "",
    message: "",
    priority: "medium"
  });

  const docsUrl = process.env.NEXT_PUBLIC_DOCS_URL || "https://docs.martechengine.dev";
  const apiDocsUrl = `${docsUrl}/api`;
  const tutorialsUrl = `${docsUrl}/tutorials`;
  const troubleshootingUrl = `${docsUrl}/troubleshooting`;
  const supportEmail = process.env.NEXT_PUBLIC_SUPPORT_EMAIL || "support@martechengine.dev";

  const helpResources = [
    {
      title: "Getting Started Guide",
      description: "Learn the basics of SEO auditing and DCS/ACS scoring",
      icon: <Book size={20} className="text-primary" />,
      link: docsUrl,
      type: "Documentation"
    },
    {
      title: "Video Tutorials", 
      description: "Step-by-step video guides for all major features",
      icon: <Video size={20} className="text-primary" />,
      link: tutorialsUrl,
      type: "Video"
    },
    {
      title: "API Documentation",
      description: "Technical documentation for API integrations",
      icon: <Book size={20} className="text-primary" />,
      link: apiDocsUrl, 
      type: "API Docs"
    },
    {
      title: "Troubleshooting",
      description: "Common issues and solutions",
      icon: <HelpCircle size={20} className="text-primary" />,
      link: troubleshootingUrl,
      type: "Support"
    }
  ];

  const systemStatus = [
    { service: "Site Auditing", status: "Operational", uptime: "99.9%" },
    { service: "AI Analysis", status: "Operational", uptime: "99.8%" },
    { service: "Rank Tracking", status: "Operational", uptime: "99.9%" },
    { service: "Integrations", status: "Operational", uptime: "99.7%" },
    { service: "Reporting", status: "Minor Issues", uptime: "98.2%" }
  ];

  const getStatusColor = (status: string) => {
    switch (status) {
      case "Operational":
        return "bg-primary/20 text-primary";
      case "Minor Issues":
        return "bg-amber-500/20 text-amber-300";
      case "Major Outage":
        return "bg-destructive/20 text-destructive";
      default:
        return "bg-muted/20 text-muted-foreground";
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "Operational":
        return <CheckCircle size={14} />;
      case "Minor Issues":
        return <AlertCircle size={14} />;
      case "Major Outage":
        return <AlertCircle size={14} />;
      default:
        return <Clock size={14} />;
    }
  };

  const handleSubmitTicket = () => {
    // Placeholder for future backend ticket endpoint
    console.log('Submitting support ticket (placeholder):', supportTicket);
  };

  return (
    <div className="space-y-6">
      {/* Help Center */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <HelpCircle size={18} className="text-primary" />
            Help Center
          </CardTitle>
          <CardDescription>
            Access documentation, tutorials, and learning resources
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {helpResources.map((resource, index) => (
              <div key={index} className="p-4 rounded-lg glass-button">
                <div className="flex items-start justify-between mb-3">
                  <div className="flex items-start gap-3">
                    {resource.icon}
                    <div>
                      <div className="font-medium">{resource.title}</div>
                      <div className="text-sm text-muted-foreground">{resource.description}</div>
                    </div>
                  </div>
                  <Badge variant="outline" className="glass-button text-xs">
                    {resource.type}
                  </Badge>
                </div>
                <a href={resource.link} target="_blank" rel="noopener noreferrer" className="w-full">
                  <Button variant="outline" size="sm" className="w-full glass-button">
                    <ExternalLink size={14} className="mr-1" />
                    Open Resource
                  </Button>
                </a>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Contact Support */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <MessageSquare size={18} className="text-primary" />
            Contact Support
          </CardTitle>
          <CardDescription>
            Get help from our support team for technical issues or questions
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label htmlFor="subject">Subject</Label>
              <Input 
                id="subject"
                value={supportTicket.subject}
                onChange={(e) => setSupportTicket({...supportTicket, subject: e.target.value})}
                placeholder="Brief description of your issue"
                className="glass-button"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="category">Category</Label>
              <Select value={supportTicket.category} onValueChange={(value) => setSupportTicket({...supportTicket, category: value})}>
                <SelectTrigger className="glass-button">
                  <SelectValue placeholder="Select category" />
                </SelectTrigger>
                <SelectContent className="glass-card">
                  <SelectItem value="technical">Technical Issue</SelectItem>
                  <SelectItem value="billing">Billing & Credits</SelectItem>
                  <SelectItem value="feature">Feature Request</SelectItem>
                  <SelectItem value="integration">Integration Support</SelectItem>
                  <SelectItem value="other">Other</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="priority">Priority</Label>
            <Select value={supportTicket.priority} onValueChange={(value) => setSupportTicket({...supportTicket, priority: value})}>
              <SelectTrigger className="glass-button">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="glass-card">
                <SelectItem value="low">Low - General question</SelectItem>
                <SelectItem value="medium">Medium - Feature not working</SelectItem>
                <SelectItem value="high">High - Blocking my work</SelectItem>
                <SelectItem value="urgent">Urgent - System down</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="message">Message</Label>
            <Textarea 
              id="message"
              value={supportTicket.message}
              onChange={(e) => setSupportTicket({...supportTicket, message: e.target.value})}
              placeholder="Please describe your issue in detail. Include steps to reproduce if it's a technical issue."
              className="glass-button min-h-[120px]"
            />
          </div>

          <div className="flex items-center gap-2">
            <Button onClick={handleSubmitTicket} className="btn-primary">
              <Send size={16} className="mr-2" />
              Submit Support Ticket
            </Button>
            <a href={`mailto:${supportEmail}`} className="text-sm underline">or email {supportEmail}</a>
          </div>
        </CardContent>
      </Card>

      {/* System Status */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <CheckCircle size={18} className="text-primary" />
              System Status
            </div>
            <Button variant="outline" size="sm" className="glass-button">
              <ExternalLink size={14} className="mr-1" />
              Status Page
            </Button>
          </CardTitle>
          <CardDescription>
            Real-time status of all platform services
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {systemStatus.map((service, index) => (
              <div key={index} className="flex items-center justify-between p-3 rounded-lg glass-button">
                <div className="flex items-center gap-3">
                  <div className="flex items-center gap-2">
                    {getStatusIcon(service.status)}
                    <span className="font-medium text-sm">{service.service}</span>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-xs text-muted-foreground">
                    {service.uptime} uptime
                  </span>
                  <Badge className={getStatusColor(service.status)}>
                    {service.status}
                  </Badge>
                </div>
              </div>
            ))}
          </div>
          
          <div className="mt-6 p-4 rounded-lg bg-primary/10 border border-primary/30">
            <div className="flex items-start gap-3">
              <CheckCircle size={20} className="text-primary mt-0.5" />
              <div>
                <h4 className="font-medium text-primary">All Systems Operational</h4>
                <p className="text-sm text-muted-foreground mt-1">
                  Last updated: {new Date().toLocaleString()}
                </p>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default SupportSettings;