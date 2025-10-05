'use client';

import React, { useState } from "react";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Brain, Send, Sparkles } from "lucide-react";
import { usePathname } from "next/navigation";

const GlobalAIAssistant: React.FC = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [message, setMessage] = useState("");
  const pathname = usePathname();

  const getContextualSuggestions = () => {
    const path = pathname;

    if (path.includes('site-audit')) {
      return [
        "Show me all critical performance issues",
        "Compare this scan to the previous one",
        "Suggest fixes for the top 5 issues",
        "Analyze competitor performance gaps"
      ];
    } else if (path.includes('keyword-research') || path.includes('seo-toolkit')) {
      return [
        "Find long-tail keywords for my industry",
        "Analyze competitor keyword gaps",
        "Suggest content topics for these keywords",
        "Show keyword difficulty trends"
      ];
    } else if (path.includes('dashboard')) {
      return [
        "Analyze my overall SEO performance",
        "What are my biggest opportunities?",
        "Create a weekly SEO action plan",
        "Compare my metrics to industry benchmarks"
      ];
    } else if (path.includes('dcs-acs')) {
      return [
        "Analyze my technical SEO health",
        "Fix the highest priority issues",
        "Compare my site to competitors",
        "Create an optimization roadmap"
      ];
    } else if (path.includes('content-toolkit')) {
      return [
        "Analyze my content performance",
        "Suggest new content topics",
        "Identify content gaps",
        "Optimize existing content"
      ];
    } else {
      return [
        "Help me improve my SEO strategy",
        "Find quick wins for better rankings",
        "Analyze my content performance",
        "Create an optimization roadmap"
      ];
    }
  };

  const suggestions = getContextualSuggestions();

  const handleSuggestionClick = (suggestion: string) => {
    setMessage(suggestion);
  };

  const handleSend = () => {
    if (message.trim()) {
      // Mock AI response - in a real implementation, this would call an API
      console.log("Sending message:", message);
      setMessage("");

      // Mock response after a delay
      setTimeout(() => {
        console.log("AI Response: I understand your request. Let me analyze your data and provide insights...");
      }, 1000);
    }
  };

  return (
    <>
      <Sheet open={isOpen} onOpenChange={setIsOpen}>
        <SheetTrigger asChild>
          <Button
            className="fixed bottom-6 right-6 h-14 w-14 rounded-full shadow-lg hover:shadow-xl z-50"
            size="icon"
          >
            <Brain size={24} />
          </Button>
        </SheetTrigger>

        <SheetContent side="right" className="w-[400px] glass-card border-l border-white/10 p-0">
          <div className="flex flex-col h-full">
            <SheetHeader className="p-6 pb-4 border-b border-white/10">
              <SheetTitle className="flex items-center gap-2">
                <Brain size={20} className="text-primary" />
                AI Assistant
              </SheetTitle>
              <p className="text-sm text-muted-foreground">
                Your context-aware SEO companion
              </p>
            </SheetHeader>

            <ScrollArea className="flex-1 p-6">
              <div className="space-y-4">
                <div>
                  <h4 className="text-sm font-medium mb-3 flex items-center gap-2">
                    <Sparkles size={14} className="text-primary" />
                    Suggested Actions
                  </h4>
                  <div className="space-y-2">
                    {suggestions.map((suggestion, index) => (
                      <Button
                        key={index}
                        variant="outline"
                        className="w-full text-left justify-start h-auto p-3 glass-button text-wrap"
                        onClick={() => handleSuggestionClick(suggestion)}
                      >
                        {suggestion}
                      </Button>
                    ))}
                  </div>
                </div>

                <div className="space-y-3">
                  <div className="flex items-start gap-3">
                    <div className="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center flex-shrink-0">
                      <Brain size={16} className="text-primary" />
                    </div>
                    <div className="glass-card p-3 rounded-lg">
                      <p className="text-sm">
                        Hello! I'm your AI assistant. I can help you analyze your SEO data,
                        suggest optimizations, and answer questions about your performance.
                      </p>
                    </div>
                  </div>

                  {/* Mock conversation examples */}
                  <div className="flex items-start gap-3">
                    <div className="w-8 h-8 rounded-full bg-muted flex items-center justify-center flex-shrink-0">
                      <span className="text-xs font-medium">U</span>
                    </div>
                    <div className="glass-card p-3 rounded-lg ml-auto max-w-[80%]">
                      <p className="text-sm">
                        Can you analyze my keyword performance?
                      </p>
                    </div>
                  </div>

                  <div className="flex items-start gap-3">
                    <div className="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center flex-shrink-0">
                      <Brain size={16} className="text-primary" />
                    </div>
                    <div className="glass-card p-3 rounded-lg">
                      <p className="text-sm">
                        Based on your data, your top keywords have improved by 15% this month.
                        I recommend focusing on long-tail opportunities for better results.
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </ScrollArea>

            <div className="p-6 pt-4 border-t border-white/10">
              <div className="flex gap-2">
                <Input
                  placeholder="Ask me anything about your SEO..."
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  onKeyPress={(e) => e.key === 'Enter' && handleSend()}
                  className="glass-button"
                />
                <Button
                  onClick={handleSend}
                  disabled={!message.trim()}
                  className="bg-primary hover:bg-primary/90"
                >
                  <Send size={16} />
                </Button>
              </div>
              <p className="text-xs text-muted-foreground mt-2">
                Press Enter to send • AI responses use credits
              </p>
            </div>
          </div>
        </SheetContent>
      </Sheet>
    </>
  );
};

export default GlobalAIAssistant;
