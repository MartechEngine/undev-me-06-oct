import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { TrendingUp, BarChart3, Zap, Users, Heart, MessageCircle } from "lucide-react";
import PageTitle from "@/components/common/PageTitle";

const ViralPredictor = () => {
  const viralScores = [
    {
      content: "5 SEO mistakes that are killing your traffic (with data)",
      platform: "LinkedIn",
      viralScore: 87,
      predictedReach: "25k-40k",
      engagement: "High"
    },
    {
      content: "This keyword research trick increased our organic traffic by 340%",
      platform: "Twitter", 
      viralScore: 92,
      predictedReach: "50k-75k",
      engagement: "Very High"
    }
  ];

  const getScoreColor = (score: number) => {
    if (score >= 80) return "text-green-500";
    if (score >= 60) return "text-yellow-500";
    return "text-red-500";
  };

  return (
    <div className="container mx-auto p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <PageTitle subtitle="AI-powered analysis to predict content virality">
            Viral Content Predictor
          </PageTitle>
        </div>
        <Button>
          <Zap className="mr-2 h-4 w-4" />
          Analyze Content
        </Button>
      </div>

      <Tabs defaultValue="predictor" className="w-full">
        <TabsList className="grid w-full grid-cols-2">
          <TabsTrigger value="predictor">Viral Predictor</TabsTrigger>
          <TabsTrigger value="insights">Insights</TabsTrigger>
        </TabsList>

        <TabsContent value="predictor" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Content Analysis</CardTitle>
              <CardDescription>
                Enter your content to get viral potential predictions
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-medium">Content Text</label>
                <Textarea 
                  placeholder="Enter your post content..."
                  rows={4}
                />
              </div>
              
              <div className="grid gap-4 md:grid-cols-2">
                <Select>
                  <SelectTrigger>
                    <SelectValue placeholder="Select platform" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="linkedin">LinkedIn</SelectItem>
                    <SelectItem value="twitter">Twitter/X</SelectItem>
                    <SelectItem value="facebook">Facebook</SelectItem>
                  </SelectContent>
                </Select>
                
                <Select>
                  <SelectTrigger>
                    <SelectValue placeholder="Content type" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="educational">Educational</SelectItem>
                    <SelectItem value="promotional">Promotional</SelectItem>
                    <SelectItem value="entertainment">Entertainment</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              
              <Button className="w-full">
                <BarChart3 className="mr-2 h-4 w-4" />
                Analyze Viral Potential
              </Button>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Previous Analyses</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {viralScores.map((item, index) => (
                  <div key={index} className="p-4 border rounded-lg space-y-3">
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <p className="font-medium">{item.content}</p>
                        <div className="flex items-center gap-2 mt-1">
                          <Badge variant="outline">{item.platform}</Badge>
                          <span className="text-sm text-muted-foreground">
                            Reach: {item.predictedReach}
                          </span>
                        </div>
                      </div>
                      <div className="text-right">
                        <div className={`text-2xl font-bold ${getScoreColor(item.viralScore)}`}>
                          {item.viralScore}%
                        </div>
                        <Badge>{item.engagement}</Badge>
                      </div>
                    </div>
                    <Progress value={item.viralScore} className="h-2" />
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="insights" className="space-y-6">
          <div className="grid gap-6 md:grid-cols-3">
            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-lg">Engagement Metrics</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Heart className="h-4 w-4 text-red-500" />
                      <span className="text-sm">Avg. Likes</span>
                    </div>
                    <span className="font-bold">2.4k</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <MessageCircle className="h-4 w-4 text-blue-500" />
                      <span className="text-sm">Avg. Comments</span>
                    </div>
                    <span className="font-bold">156</span>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-lg">Best Content</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="text-sm">
                    <div className="font-medium">Educational posts</div>
                    <div className="text-muted-foreground">3.2x more engagement</div>
                  </div>
                  <div className="text-sm">
                    <div className="font-medium">Data-driven content</div>
                    <div className="text-muted-foreground">2.8x more shares</div>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-lg">Optimal Times</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-sm">LinkedIn</span>
                    <span className="text-sm font-medium">9:00 AM</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm">Twitter</span>
                    <span className="text-sm font-medium">12:00 PM</span>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default ViralPredictor;