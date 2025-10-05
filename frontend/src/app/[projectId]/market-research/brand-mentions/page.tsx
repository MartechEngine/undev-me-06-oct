import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Progress } from "@/components/ui/progress";
import { TrendingUp, MessageCircle, ExternalLink, Search, Bell } from "lucide-react";
import PageTitle from "@/components/common/PageTitle";

const BrandMentions = () => {
  const mentions = [
    {
      id: 1,
      source: "Twitter",
      author: "@marketingguru",
      content: "Just tried this SEO tool - their DCS scoring system is incredibly detailed.",
      sentiment: "positive",
      reach: 12500,
      date: "2024-03-15"
    },
    {
      id: 2,
      source: "LinkedIn",
      author: "Sarah Chen",
      content: "Comparing SEO platforms for our agency. Interesting AI features but pricing seems steep.",
      sentiment: "neutral", 
      reach: 8900,
      date: "2024-03-14"
    }
  ];

  const sentimentStats = {
    positive: 67,
    neutral: 23, 
    negative: 10
  };

  return (
    <div className="container mx-auto p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <PageTitle subtitle="Monitor mentions of your brand across the web">
            Brand Mentions
          </PageTitle>
        </div>
        <div className="flex gap-2">
          <Button variant="outline">
            <Bell className="mr-2 h-4 w-4" />
            Set Alert
          </Button>
          <Button>
            <Search className="mr-2 h-4 w-4" />
            Search Mentions
          </Button>
        </div>
      </div>

      <Tabs defaultValue="overview" className="w-full">
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="mentions">All Mentions</TabsTrigger>
          <TabsTrigger value="sentiment">Sentiment</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-6">
          <div className="grid gap-6 md:grid-cols-4">
            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-lg">Total Mentions</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold text-primary">1,247</div>
                <div className="flex items-center gap-1 text-sm text-muted-foreground">
                  <TrendingUp className="h-4 w-4 text-green-500" />
                  +12% vs last month
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-lg">Sentiment Score</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold text-green-500">+0.67</div>
                <div className="flex items-center gap-1 text-sm text-muted-foreground">
                  <TrendingUp className="h-4 w-4 text-green-500" />
                  +0.08 vs last month
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-lg">Total Reach</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold text-blue-500">2.4M</div>
                <div className="flex items-center gap-1 text-sm text-muted-foreground">
                  <TrendingUp className="h-4 w-4 text-green-500" />
                  +28% vs last month
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-lg">Engagement</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-3xl font-bold text-purple-500">4.8%</div>
                <div className="text-sm text-muted-foreground">Average rate</div>
              </CardContent>
            </Card>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Sentiment Breakdown</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-sm">Positive</span>
                    <span className="text-sm font-medium">{sentimentStats.positive}%</span>
                  </div>
                  <Progress value={sentimentStats.positive} className="h-2" />
                  
                  <div className="flex items-center justify-between">
                    <span className="text-sm">Neutral</span>
                    <span className="text-sm font-medium">{sentimentStats.neutral}%</span>
                  </div>
                  <Progress value={sentimentStats.neutral} className="h-2" />
                  
                  <div className="flex items-center justify-between">
                    <span className="text-sm">Negative</span>
                    <span className="text-sm font-medium">{sentimentStats.negative}%</span>
                  </div>
                  <Progress value={sentimentStats.negative} className="h-2" />
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Top Sources</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <MessageCircle className="h-4 w-4 text-blue-500" />
                      <span className="text-sm">Twitter</span>
                    </div>
                    <div className="text-right">
                      <div className="text-sm font-medium">456</div>
                      <div className="text-xs text-muted-foreground">36.6%</div>
                    </div>
                  </div>
                  
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <MessageCircle className="h-4 w-4 text-blue-600" />
                      <span className="text-sm">LinkedIn</span>
                    </div>
                    <div className="text-right">
                      <div className="text-sm font-medium">321</div>
                      <div className="text-xs text-muted-foreground">25.7%</div>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="mentions" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>All Mentions</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex gap-4 mb-6">
                <Input placeholder="Search mentions..." />
                <Select>
                  <SelectTrigger className="w-[150px]">
                    <SelectValue placeholder="Source" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All Sources</SelectItem>
                    <SelectItem value="twitter">Twitter</SelectItem>
                    <SelectItem value="linkedin">LinkedIn</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Source</TableHead>
                    <TableHead>Author</TableHead>
                    <TableHead>Content</TableHead>
                    <TableHead>Sentiment</TableHead>
                    <TableHead>Reach</TableHead>
                    <TableHead>Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {mentions.map((mention) => (
                    <TableRow key={mention.id}>
                      <TableCell>
                        <Badge variant="outline">{mention.source}</Badge>
                      </TableCell>
                      <TableCell className="font-medium">{mention.author}</TableCell>
                      <TableCell className="max-w-md">
                        <p className="truncate">{mention.content}</p>
                      </TableCell>
                      <TableCell>
                        <Badge variant={mention.sentiment === "positive" ? "default" : "secondary"}>
                          {mention.sentiment}
                        </Badge>
                      </TableCell>
                      <TableCell>{mention.reach.toLocaleString()}</TableCell>
                      <TableCell>
                        <Button variant="ghost" size="sm">
                          <ExternalLink className="h-4 w-4" />
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="sentiment" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Sentiment Analysis</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid gap-6 md:grid-cols-2">
                <div>
                  <h4 className="font-medium mb-4">Positive Themes</h4>
                  <div className="space-y-2">
                    <div className="flex items-center justify-between text-sm">
                      <span>Feature appreciation</span>
                      <Badge>45%</Badge>
                    </div>
                    <div className="flex items-center justify-between text-sm">
                      <span>Customer support</span>
                      <Badge>32%</Badge>
                    </div>
                  </div>
                </div>

                <div>
                  <h4 className="font-medium mb-4">Negative Themes</h4>
                  <div className="space-y-2">
                    <div className="flex items-center justify-between text-sm">
                      <span>Pricing concerns</span>
                      <Badge variant="destructive">52%</Badge>
                    </div>
                    <div className="flex items-center justify-between text-sm">
                      <span>Technical issues</span>
                      <Badge variant="destructive">31%</Badge>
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
};

export default BrandMentions;