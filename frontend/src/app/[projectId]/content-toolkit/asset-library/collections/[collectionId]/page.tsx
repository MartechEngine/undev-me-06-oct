"use client";

import React, { useMemo } from "react";
import { useParams, useRouter } from "next/navigation";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { useToast } from "@/components/ui/use-toast";
import { ArrowLeft, Trash2, Tag, Calendar } from "lucide-react";

export default function CollectionDetailPage() {
  const params = useParams<{ projectId: string; collectionId: string }>();
  const router = useRouter();
  const queryClient = useQueryClient();
  const { toast } = useToast();

  const projectId = useMemo(() => {
    const n = Number(params?.projectId);
    return Number.isFinite(n) ? n : undefined;
  }, [params]);

  const collectionId = String(params?.collectionId || "");

  const { data, isLoading } = useQuery({
    queryKey: ["assetLibrary", "collection", collectionId, "assets"],
    queryFn: async () => {
      const resp = await api.assetLibrary.listCollectionAssets(collectionId);
      return resp.data as Array<{
        item_id: string;
        id: string;
        filename: string;
        original_filename: string;
        file_size: number;
        mime_type: string;
        title?: string;
        tags?: string[];
        created_at: string;
      }>;
    },
    enabled: !!collectionId,
  });

  const removeMutation = useMutation({
    mutationFn: async ({ itemId }: { itemId: string }) => {
      await api.assetLibrary.removeCollectionItem(collectionId, itemId);
    },
    onSuccess: () => {
      toast({ title: "Removed from collection" });
      queryClient.invalidateQueries({ queryKey: ["assetLibrary", "collection", collectionId, "assets"] });
    },
    onError: () => {
      toast({ title: "Failed to remove", description: "Please try again", variant: "destructive" });
    },
  });

  const onBack = () => {
    if (projectId) router.push(`/${projectId}/content-toolkit/AssetLibrary`);
    else router.back();
  };

  return (
    <div className="p-6 md:p-8 space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Button variant="outline" size="sm" onClick={onBack}>
            <ArrowLeft className="h-4 w-4 mr-2" /> Back
          </Button>
          <h1 className="text-2xl font-semibold">Collection</h1>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-sm">Assets</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="text-sm text-muted-foreground">Loading...</div>
          ) : !data?.length ? (
            <div className="text-sm text-muted-foreground">No assets in this collection</div>
          ) : (
            <div className="space-y-2">
              {data.map((a) => (
                <div key={a.item_id} className="flex items-center justify-between p-3 border rounded-lg">
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="flex flex-col min-w-0">
                      <div className="text-sm font-medium truncate">{a.title || a.original_filename || a.filename}</div>
                      <div className="text-xs text-muted-foreground flex items-center gap-2">
                        <Badge variant="outline" className="text-2xs">{a.mime_type}</Badge>
                        <span>{Math.round(a.file_size / 1024)} KB</span>
                        <span className="inline-flex items-center gap-1"><Calendar className="h-3 w-3" /> {new Date(a.created_at).toLocaleDateString()}</span>
                      </div>
                      <div className="flex flex-wrap gap-1 mt-1">
                        {(a.tags || []).slice(0, 3).map((t, i) => (
                          <Badge key={i} variant="secondary" className="text-2xs inline-flex items-center gap-1">
                            <Tag className="h-3 w-3" /> {t}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Button variant="outline" size="sm" onClick={() => removeMutation.mutate({ itemId: a.item_id })}>
                      <Trash2 className="h-4 w-4 mr-2" /> Remove
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
