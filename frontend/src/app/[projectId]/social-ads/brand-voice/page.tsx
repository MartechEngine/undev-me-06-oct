"use client";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Save, RefreshCw, CheckCircle, Type, MessageSquare } from "lucide-react";
import PageTitle from "@/components/common/PageTitle";
import { useState } from "react";
import { useToast } from "@/components/ui/use-toast";

const BrandVoice = () => {
  const brandAttributes = [
    { id: "professional", label: "Professional", active: true },
    { id: "friendly", label: "Friendly", active: true },
    { id: "innovative", label: "Innovative", active: false },
    { id: "trustworthy", label: "Trustworthy", active: true }
  ];

  const { toast } = useToast();
  const [busy, setBusy] = useState<"analyze" | "save" | null>(null);

  return (
    <div className="container mx-auto p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <PageTitle subtitle="Define and maintain your brand's voice across all content">
            Brand Voice & Guidelines
          </PageTitle>
          {/* <h1 className="text-3xl font-bold tracking-tight">Brand Voice & Guidelines</h1>
          <p className="text-muted-foreground">Define and maintain your brand's voice across all content</p> */}
        </div>
        <div className="flex gap-2">
          <Button 
            variant="outline"
            disabled={busy !== null}
            aria-disabled={busy !== null}
            onClick={() => {
              setBusy("analyze");
              setTimeout(() => {
                setBusy(null);
                toast({ title: "Analysis Complete", description: "Content analysis has been updated." });
              }, 700);
            }}
          >
            <RefreshCw className="mr-2 h-4 w-4" />
            {busy === "analyze" ? "Analyzing…" : "Analyze Content"}
          </Button>
          <Button 
            disabled={busy !== null}
            aria-disabled={busy !== null}
            onClick={() => {
              setBusy("save");
              setTimeout(() => {
                setBusy(null);
                toast({ title: "Saved", description: "Brand voice settings have been saved." });
              }, 600);
            }}
          >
            <Save className="mr-2 h-4 w-4" />
            {busy === "save" ? "Saving…" : "Save Changes"}
          </Button>
        </div>
      </div>

      <Tabs defaultValue="voice" className="w-full" aria-label="Brand Voice tabs">
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="voice" aria-label="Brand Voice tab">Brand Voice</TabsTrigger>
          <TabsTrigger value="guidelines" aria-label="Guidelines tab">Guidelines</TabsTrigger>
          <TabsTrigger value="compliance" aria-label="Compliance tab">Compliance</TabsTrigger>
        </TabsList>

        <TabsContent value="voice" className="space-y-6">
          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <MessageSquare className="h-5 w-5" />
                  Voice Description
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="brand-voice">Brand Voice Description</Label>
                  <Textarea
                    id="brand-voice"
                    placeholder="Describe how your brand communicates..."
                    rows={6}
                  />
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Brand Attributes</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid gap-3">
                  {brandAttributes.map((attr) => (
                    <div key={attr.id} className="flex items-center justify-between">
                      <Label htmlFor={attr.id}>{attr.label}</Label>
                      <Switch id={attr.id} defaultChecked={attr.active} />
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="guidelines" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Type className="h-5 w-5" />
                Writing Guidelines
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label>Preferred Words & Phrases</Label>
                <div className="flex flex-wrap gap-2">
                  <Badge variant="secondary">optimization</Badge>
                  <Badge variant="secondary">insights</Badge>
                  <Badge variant="secondary">data-driven</Badge>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="compliance" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Compliance Monitor</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="flex items-center justify-between p-4 border rounded-lg">
                  <div className="flex items-center gap-3">
                    <CheckCircle className="h-5 w-5 text-green-500" />
                    <div>
                      <p className="font-medium">Brand terminology usage</p>
                      <p className="text-sm text-muted-foreground">0 violations</p>
                    </div>
                  </div>
                  <Badge variant="default">Active</Badge>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default BrandVoice;