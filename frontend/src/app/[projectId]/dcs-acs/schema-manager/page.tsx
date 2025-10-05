"use client";

import React, { useMemo, useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Code, Plus, Eye, Download, CheckCircle, AlertCircle, Zap, HelpCircle } from "lucide-react";
import { toast } from "sonner";
import { useParams } from "next/navigation";
import { usePrimaryDomain } from "@/hooks/useProjects";

type SchemaKey = "article" | "product" | "faq";

const SchemaManager = () => {
  const [selectedSchema, setSelectedSchema] = useState<SchemaKey>("article");
  const [schemaCode, setSchemaCode] = useState(`{
  "@context": "https://schema.org",
  "@type": "Article",
  "headline": "Your Article Headline",
  "author": {
    "@type": "Person",
    "name": "Author Name"
  },
  "datePublished": "2024-01-01",
  "dateModified": "2024-01-01",
  "description": "Article description",
  "mainEntityOfPage": {
    "@type": "WebPage",
    "@id": "https://example.com/article"
  }
}`);

  const schemaTypes = [
    { value: "article", label: "Article", icon: "📝" },
    { value: "product", label: "Product", icon: "🛍️" },
    { value: "faq", label: "FAQ", icon: "❓" },
    { value: "breadcrumb", label: "Breadcrumb", icon: "🧭" },
    { value: "organization", label: "Organization", icon: "🏢" },
    { value: "local-business", label: "Local Business", icon: "🏪" },
    { value: "event", label: "Event", icon: "📅" },
    { value: "recipe", label: "Recipe", icon: "🍳" }
  ];

  const competitorSchemas = [
    {
      competitor: "competitor1.com",
      schemas: ["Article", "Organization", "BreadcrumbList"],
      coverage: 85,
      status: "strong"
    },
    {
      competitor: "competitor2.com", 
      schemas: ["Article", "FAQ", "Product"],
      coverage: 92,
      status: "excellent"
    },
    {
      competitor: "competitor3.com",
      schemas: ["Article", "LocalBusiness"],
      coverage: 67,
      status: "moderate"
    }
  ];

  const handleGenerateSchema = () => {
    const templates: Record<SchemaKey, string> = {
      article: `{
  "@context": "https://schema.org",
  "@type": "Article",
  "headline": "Your Article Headline",
  "author": {
    "@type": "Person",
    "name": "Author Name"
  },
  "datePublished": "2024-01-01",
  "dateModified": "2024-01-01",
  "description": "Article description",
  "mainEntityOfPage": {
    "@type": "WebPage",
    "@id": "https://example.com/article"
  }
}`,
      product: `{
  "@context": "https://schema.org",
  "@type": "Product",
  "name": "Product Name",
  "description": "Product description",
  "brand": {
    "@type": "Brand",
    "name": "Brand Name"
  },
  "offers": {
    "@type": "Offer",
    "price": "99.99",
    "priceCurrency": "USD",
    "availability": "https://schema.org/InStock"
  }
}`,
      faq: `{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [{
    "@type": "Question",
    "name": "What is your return policy?",
    "acceptedAnswer": {
      "@type": "Answer",
      "text": "Our return policy allows returns within 30 days..."
    }
  }]
}`
    } as const;

    setSchemaCode(templates[selectedSchema] ?? templates.article);
    toast.success("Schema template generated!");
  };

  const handleValidateSchema = () => {
    try {
      JSON.parse(schemaCode);
      toast.success("Schema is valid JSON-LD!");
    } catch (error) {
      toast.error("Invalid JSON-LD format");
    }
  };

  const handlePreview = () => {
    const blob = new Blob([schemaCode], { type: 'application/ld+json' });
    const url = URL.createObjectURL(blob);
    window.open(url, '_blank');
  };

  const { projectId } = useParams<{ projectId: string }>();
  const primaryDomain = usePrimaryDomain(Number(projectId || 0));
  const defaultUrl = useMemo(() => primaryDomain ? (primaryDomain.startsWith('http') ? primaryDomain : `https://${primaryDomain}`) : '', [primaryDomain]);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <PageTitle subtitle="Build, validate, and manage structured data for better AI understanding">
            Schema Manager
          </PageTitle>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="default"
            size="sm"
            onClick={() => {
              toast.info("FAQ generation from PAA data coming soon! This will analyze SERP People Also Ask questions and generate FAQ schema automatically.");
            }}
            aria-label="Create FAQ schema from PAA data"
          >
            <HelpCircle className="h-4 w-4 mr-2" />
            Create FAQ from PAA
          </Button>
          <Badge variant="secondary" className="glass-card">
            <Zap size={14} className="mr-1" />
            AI Builder
          </Badge>
          <Badge variant="outline" className="border-emerald-500/50 text-emerald-400">
            <CheckCircle size={14} className="mr-1" />
            Rich Results Ready
          </Badge>
        </div>
      </div>

      <Tabs defaultValue="builder" className="space-y-6">
        <TabsList className="glass-nav">
          <TabsTrigger value="builder">Schema Builder</TabsTrigger>
          <TabsTrigger value="validator">Validator</TabsTrigger>
          <TabsTrigger value="gaps">Competitor Gaps</TabsTrigger>
          <TabsTrigger value="manager">My Schemas</TabsTrigger>
        </TabsList>

        <TabsContent value="builder" className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="space-y-4">
              <Card className="glass-card border-white/10">
                <CardHeader>
                  <CardTitle className="text-lg">Schema Type</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <Select value={selectedSchema} onValueChange={(v) => setSelectedSchema(v as SchemaKey)}>
                    <SelectTrigger className="glass-button">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {schemaTypes.map((type) => (
                        <SelectItem key={type.value} value={type.value}>
                          <div className="flex items-center gap-2">
                            <span>{type.icon}</span>
                            <span>{type.label}</span>
                          </div>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>

                  <Button onClick={handleGenerateSchema} className="w-full glass-button">
                    <Plus size={16} className="mr-2" />
                    Generate Template
                  </Button>
                </CardContent>
              </Card>

              <Card className="glass-card border-white/10">
                <CardHeader>
                  <CardTitle className="text-lg">Quick Properties</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="name">Name/Title</Label>
                    <Input id="name" placeholder="Enter name or title" className="glass-button" />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="description">Description</Label>
                    <Textarea id="description" placeholder="Enter description" className="glass-button" rows={3} />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="url">URL</Label>
                    <Input id="url" placeholder="https://example.com" className="glass-button" defaultValue={defaultUrl} />
                  </div>
                </CardContent>
              </Card>
            </div>

            <div className="lg:col-span-2 space-y-4">
              <Card className="glass-card border-white/10">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Code size={20} />
                    JSON-LD Editor
                  </CardTitle>
                  <CardDescription>
                    Edit your schema markup directly
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <Textarea
                    value={schemaCode}
                    onChange={(e) => setSchemaCode(e.target.value)}
                    className="min-h-[400px] font-mono text-sm glass-button"
                    placeholder="Enter your JSON-LD schema..."
                  />
                </CardContent>
              </Card>

              <div className="flex items-center gap-3">
                <Button onClick={handleValidateSchema} className="glass-button">
                  <CheckCircle size={16} className="mr-2" />
                  Validate
                </Button>
                <Button variant="outline" onClick={handlePreview} className="glass-button">
                  <Eye size={16} className="mr-2" />
                  Preview
                </Button>
                <Button variant="outline" className="glass-button">
                  <Download size={16} className="mr-2" />
                  Export
                </Button>
              </div>
            </div>
          </div>
        </TabsContent>

        <TabsContent value="gaps" className="space-y-6">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Competitor Schema Analysis</CardTitle>
              <CardDescription>
                Identify schema opportunities by analyzing competitor implementations
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {competitorSchemas.map((comp, index) => (
                  <div key={index} className="p-4 rounded-lg border border-white/10 bg-white/5">
                    <div className="flex items-center justify-between mb-3">
                      <div className="flex items-center gap-2">
                        <span className="font-medium">{comp.competitor}</span>
                        <Badge 
                          variant={comp.status === 'excellent' ? 'default' : comp.status === 'strong' ? 'secondary' : 'outline'}
                          className="text-xs"
                        >
                          {comp.coverage}% Coverage
                        </Badge>
                      </div>
                      <Button size="sm" variant="outline" className="glass-button text-xs">
                        Analyze
                      </Button>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {comp.schemas.map((schema, idx) => (
                        <Badge key={idx} variant="outline" className="text-xs">
                          {schema}
                        </Badge>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="validator" className="space-y-6">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Schema Validation</CardTitle>
              <CardDescription>
                Test and validate your structured data
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-3">
                <div className="flex items-center justify-between p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/20">
                  <div className="flex items-center gap-2">
                    <CheckCircle size={16} className="text-emerald-400" />
                    <span className="font-medium">JSON-LD Syntax</span>
                  </div>
                  <Badge variant="outline" className="border-emerald-500/50 text-emerald-400">Valid</Badge>
                </div>
                <div className="flex items-center justify-between p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/20">
                  <div className="flex items-center gap-2">
                    <CheckCircle size={16} className="text-emerald-400" />
                    <span className="font-medium">Schema.org Compliance</span>
                  </div>
                  <Badge variant="outline" className="border-emerald-500/50 text-emerald-400">Valid</Badge>
                </div>
                <div className="flex items-center justify-between p-3 rounded-lg bg-yellow-500/10 border border-yellow-500/20">
                  <div className="flex items-center gap-2">
                    <AlertCircle size={16} className="text-yellow-400" />
                    <span className="font-medium">Required Properties</span>
                  </div>
                  <Badge variant="outline" className="border-yellow-500/50 text-yellow-400">2 Missing</Badge>
                </div>
              </div>

              <Button className="w-full glass-button">
                <Eye size={16} className="mr-2" />
                Test in Google Rich Results
              </Button>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="manager" className="space-y-6">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Deployed Schemas</CardTitle>
              <CardDescription>
                Manage all structured data across your site
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                <div className="flex items-center justify-between p-3 rounded-lg border border-white/10 bg-white/5">
                  <div className="flex items-center gap-3">
                    <Badge variant="secondary">Article</Badge>
                    <span className="text-sm">/blog/seo-guide</span>
                    <Badge variant="outline" className="border-emerald-500/50 text-emerald-400">
                      <CheckCircle size={12} className="mr-1" />
                      Active
                    </Badge>
                  </div>
                  <Button size="sm" variant="outline" className="glass-button text-xs">
                    Edit
                  </Button>
                </div>
                <div className="flex items-center justify-between p-3 rounded-lg border border-white/10 bg-white/5">
                  <div className="flex items-center gap-3">
                    <Badge variant="secondary">FAQ</Badge>
                    <span className="text-sm">/support/faq</span>
                    <Badge variant="outline" className="border-emerald-500/50 text-emerald-400">
                      <CheckCircle size={12} className="mr-1" />
                      Active
                    </Badge>
                  </div>
                  <Button size="sm" variant="outline" className="glass-button text-xs">
                    Edit
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default SchemaManager;