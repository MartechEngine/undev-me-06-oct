"use client";

import React, { useMemo, useRef, useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { 
  Grid3X3, 
  List, 
  Upload, 
  Search, 
  Filter, 
  Image, 
  FileText, 
  Video, 
  Download,
  Share2,
  Tag,
  Calendar,
  Eye,
  MoreHorizontal,
  Folder,
  FolderOpen,
  Star
} from "lucide-react";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { useParams } from "next/navigation";
import { useAssets, useListFolders, useUploadAsset, useUpdateAsset, useCreateFolder, useDeleteAsset, useListCollections, useCreateCollection } from "@/hooks/useApi";
import { useToast } from "@/components/ui/use-toast";
import { api } from "@/lib/api";
import { uploadViaSignedUrlWithProgress } from "@/lib/signedUpload";
import type { AssetResponse } from "@/lib/api";

const AssetLibrary = () => {
  const params = useParams<{ projectId: string }>();
  const projectId = useMemo(() => {
    const raw = params?.projectId;
    const n = Number(raw);
    return Number.isFinite(n) ? n : undefined;
  }, [params]);

  const [viewMode, setViewMode] = useState<"grid" | "list">("grid");
  const [searchTerm, setSearchTerm] = useState("");
  const [selectedFolder, setSelectedFolder] = useState<string>("all");
  const [selectedType, setSelectedType] = useState("all");
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [previewAsset, setPreviewAsset] = useState<AssetResponse | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [showCreateFolder, setShowCreateFolder] = useState(false);
  const [newFolderName, setNewFolderName] = useState("");
  const [newFolderColor, setNewFolderColor] = useState("");
  const [showEditTags, setShowEditTags] = useState(false);
  const [tagsInput, setTagsInput] = useState("");
  const [assetForTags, setAssetForTags] = useState<AssetResponse | null>(null);
  const [showMoveFolder, setShowMoveFolder] = useState(false);
  const [assetForMove, setAssetForMove] = useState<AssetResponse | null>(null);
  const [moveFolderId, setMoveFolderId] = useState<string>("");
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [assetForDelete, setAssetForDelete] = useState<AssetResponse | null>(null);
  const [showCreateCollection, setShowCreateCollection] = useState(false);
  const [newCollectionName, setNewCollectionName] = useState("");
  const [newCollectionPublic, setNewCollectionPublic] = useState(false);
  const [showAddToCollection, setShowAddToCollection] = useState(false);
  const [assetForAdd, setAssetForAdd] = useState<AssetResponse | null>(null);
  const [selectedCollectionId, setSelectedCollectionId] = useState<string>("");
  const { toast } = useToast();

  // Upload (GCS) modal state
  const [pendingFile, setPendingFile] = useState<File | null>(null);
  const [uploadTitle, setUploadTitle] = useState("");
  const [uploadTags, setUploadTags] = useState("");
  const [uploadFolderId, setUploadFolderId] = useState<string>("");
  const [uploadProgress, setUploadProgress] = useState<number>(0);
  const [showUploadDetails, setShowUploadDetails] = useState(false);

  const { data: folderList } = useListFolders(projectId ? { project_id: projectId } : undefined);
  const folderOptions = useMemo(() => {
    const base = [{ id: "all", name: "All Assets", count: 0 }];
    if (!folderList) return base;
    return [
      base[0],
      ...folderList.map((f) => ({ id: f.id, name: f.name, count: f.asset_count })),
    ];
  }, [folderList]);

  const assetsParams = useMemo(() => ({
    project_id: projectId,
    search: searchTerm || undefined,
    folder_id: selectedFolder !== "all" ? selectedFolder : undefined,
    asset_type: selectedType !== "all" ? selectedType : undefined,
    limit: 50,
    offset: 0,
  }), [projectId, searchTerm, selectedFolder, selectedType]);

  const { data: assetsResp } = useAssets(projectId ? assetsParams : undefined);
  const assets: AssetResponse[] = assetsResp || [];
  const { mutateAsync: updateAssetMeta } = useUpdateAsset();
  const { mutateAsync: createFolder } = useCreateFolder();
  const { mutateAsync: deleteAsset } = useDeleteAsset();
  const { data: collectionsList } = useListCollections(projectId ? { project_id: projectId } : undefined);
  const { mutateAsync: createCollection } = useCreateCollection();

  const getTypeIcon = (type: string) => {
    switch (type) {
      case "image":
      case "IMAGE":
        return <Image className="h-4 w-4" />;
      case "video":
      case "VIDEO":
        return <Video className="h-4 w-4" />;
      case "document":
      case "DOCUMENT":
      default:
        return <FileText className="h-4 w-4" />;
    }
  };

  const handleCopyLink = async (asset: AssetResponse) => {
    try {
      // Short TTL for sharing links
      const { data: signed } = await api.assetLibrary.getSignedUrl(asset.id, 120);
      await navigator.clipboard.writeText(signed.url);
      const exp = signed.expires_at ? new Date(signed.expires_at).toLocaleTimeString() : undefined;
      toast({
        title: "Link copied",
        description: exp ? `Expires at ${exp}` : "Authenticated link copied",
      });
    } catch {
      toast({ title: "Copy failed", description: "Could not copy link", variant: "destructive" });
    }
  };

  const openEditTags = (asset: AssetResponse) => {
    setAssetForTags(asset);
    setTagsInput((asset.tags || []).join(", "));
    setShowEditTags(true);
  };

  const saveTags = async () => {
    if (!assetForTags) return;
    const tags = tagsInput
      .split(",")
      .map((t) => t.trim())
      .filter(Boolean);
    try {
      await updateAssetMeta({ assetId: assetForTags.id, data: { tags } });
      toast({ title: "Tags updated", description: (assetForTags.title || assetForTags.filename) });
    } finally {
      setShowEditTags(false);
      setAssetForTags(null);
      setTagsInput("");
    }
  };

  const submitCreateFolder = async () => {
    if (!projectId || !newFolderName.trim()) return;
    try {
      await createFolder({ data: { name: newFolderName.trim(), color: newFolderColor || undefined }, project_id: projectId });
      toast({ title: "Folder created", description: newFolderName.trim() });
    } finally {
      setShowCreateFolder(false);
      setNewFolderName("");
      setNewFolderColor("");
    }
  };

  const openMoveFolder = (asset: AssetResponse) => {
    setAssetForMove(asset);
    setMoveFolderId("");
    setShowMoveFolder(true);
  };

  const submitMoveFolder = async () => {
    if (!assetForMove || !moveFolderId) return;
    try {
      await updateAssetMeta({ assetId: assetForMove.id, data: { folder_id: moveFolderId } });
      toast({ title: "Moved to folder", description: (folderList || []).find(f => f.id === moveFolderId)?.name });
    } finally {
      setShowMoveFolder(false);
      setAssetForMove(null);
      setMoveFolderId("");
    }
  };

  const openDeleteConfirm = (asset: AssetResponse) => {
    setAssetForDelete(asset);
    setShowDeleteConfirm(true);
  };

  const confirmDelete = async () => {
    if (!assetForDelete) return;
    try {
      await deleteAsset(assetForDelete.id);
      toast({ title: "Asset deleted", description: assetForDelete.title || assetForDelete.filename });
    } finally {
      setShowDeleteConfirm(false);
      setAssetForDelete(null);
    }
  };

  const submitCreateCollection = async () => {
    if (!projectId || !newCollectionName.trim()) return;
    try {
      await createCollection({ data: { name: newCollectionName.trim(), is_public: newCollectionPublic }, project_id: projectId });
      toast({ title: "Collection created", description: newCollectionName.trim() });
    } finally {
      setShowCreateCollection(false);
      setNewCollectionName("");
      setNewCollectionPublic(false);
    }
  };

  const openAddToCollection = (asset: AssetResponse) => {
    setAssetForAdd(asset);
    setSelectedCollectionId("");
    setShowAddToCollection(true);
  };

  const submitAddToCollection = async () => {
    if (!assetForAdd || !selectedCollectionId) return;
    try {
      await api.assetLibrary.addToCollection(selectedCollectionId, assetForAdd.id);
      toast({ title: "Added to collection", description: (collectionsList || []).find(c => c.id === selectedCollectionId)?.name });
    } catch {
      toast({ title: "Failed to add", description: "Please try again", variant: "destructive" });
    } finally {
      setShowAddToCollection(false);
      setAssetForAdd(null);
      setSelectedCollectionId("");
    }
  };

  const getTypeColor = (type: string) => {
    switch (type) {
      case "image":
      case "IMAGE":
        return "bg-blue-500/10 text-blue-400";
      case "video":
      case "VIDEO":
        return "bg-purple-500/10 text-purple-400";
      case "document":
      case "DOCUMENT":
        return "bg-orange-500/10 text-orange-400";
      default: return "bg-gray-500/10 text-gray-400";
    }
  };

  const handleUploadClick = () => fileInputRef.current?.click();
  const { mutateAsync: uploadAsset, isPending: isUploading } = useUploadAsset();
  const onFileChange: React.ChangeEventHandler<HTMLInputElement> = async (e) => {
    const file = e.target.files?.[0];
    if (!file || !projectId) return;
    try {
      if (process.env.NEXT_PUBLIC_STORAGE_PROVIDER === 'gcs') {
        // Open details modal first
        setPendingFile(file);
        setUploadTitle(file.name);
        setUploadTags("");
        setUploadFolderId("");
        setUploadProgress(0);
        setShowUploadDetails(true);
      } else {
        // Multipart to API path (local/dev storage)
        const form = new FormData();
        form.set("file", file);
        form.set("project_id", String(projectId));
        await uploadAsset(form);
        toast({ title: "Upload complete", description: file.name });
      }
    } catch {
      toast({ title: "Upload failed", description: "Please try again", variant: "destructive" });
    } finally {
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const startSignedUpload = async () => {
    if (!pendingFile || !projectId) return;
    try {
      const tagsArr = uploadTags
        .split(",")
        .map((t) => t.trim())
        .filter(Boolean);
      const asset = await uploadViaSignedUrlWithProgress({
        file: pendingFile,
        projectId,
        folderId: uploadFolderId || undefined,
        title: uploadTitle || pendingFile.name,
        tags: tagsArr,
        onProgress: (p) => setUploadProgress(p),
      });
      toast({ title: "Upload complete", description: asset.original_filename || pendingFile.name });
    } catch {
      toast({ title: "Upload failed", description: "Please try again", variant: "destructive" });
    } finally {
      setShowUploadDetails(false);
      setPendingFile(null);
      setUploadTitle("");
      setUploadTags("");
      setUploadFolderId("");
      setUploadProgress(0);
    }
  };

  const handleDownload = async (asset: AssetResponse) => {
    try {
      setDownloadingId(asset.id);
      const { data: signed } = await api.assetLibrary.getSignedUrl(asset.id);
      const filename = asset.original_filename || asset.filename || 'asset';
      // If local fallback URL (relative path), use authenticated fetch
      if (signed.url.startsWith('/')) {
        const resp = await fetch(signed.url, {
          method: 'GET',
          headers: { Authorization: typeof window !== 'undefined' ? `Bearer ${localStorage.getItem('auth_token') || ''}` : '' },
        });
        const blob = await resp.blob();
        const dlUrl = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = dlUrl;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(dlUrl);
      } else {
        // Signed external URL (e.g., GCS) — direct download via anchor
        const a = document.createElement('a');
        a.href = signed.url;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
      }
    } finally {
      setDownloadingId(null);
    }
  };

  const handlePreview = async (asset: AssetResponse) => {
    try {
      setPreviewAsset(asset);
      const { data: signed } = await api.assetLibrary.getSignedUrl(asset.id);
      if (signed.url.startsWith('/')) {
        // Need auth fetch to get blob preview
        const resp = await fetch(signed.url, {
          method: 'GET',
          headers: { Authorization: typeof window !== 'undefined' ? `Bearer ${localStorage.getItem('auth_token') || ''}` : '' },
        });
        const blob = await resp.blob();
        const url = URL.createObjectURL(blob);
        setPreviewUrl(url);
      } else {
        // Use signed external URL directly
        setPreviewUrl(signed.url);
      }
    } catch {
      setPreviewUrl(null);
    }
  };

  const closePreview = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(null);
    setPreviewAsset(null);
  };

  const toggleFavorite = async (asset: AssetResponse) => {
    try {
      await updateAssetMeta({ assetId: asset.id, data: { is_favorite: !asset.is_favorite } });
      toast({ title: asset.is_favorite ? "Removed from favorites" : "Marked as favorite", description: asset.title || asset.filename });
    } catch {
      toast({ title: "Update failed", description: "Could not update favorite", variant: "destructive" });
    }
  };

  return (
    <>
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <PageTitle subtitle="Manage and organize your content assets and AI-generated resources">
          Asset Library
        </PageTitle>
        <input ref={fileInputRef} onChange={onFileChange} type="file" hidden />
        <Button className="w-fit" onClick={handleUploadClick} disabled={!projectId || isUploading}>
          <Upload className="h-4 w-4 mr-2" />
          {isUploading ? "Uploading..." : "Upload Asset"}
        </Button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Sidebar */}
        <div className="lg:col-span-1">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="text-sm">Folders</CardTitle>
                <Button size="sm" variant="outline" onClick={() => setShowCreateFolder(true)}>New Folder</Button>
              </div>
            </CardHeader>
            <CardContent className="space-y-2">
              {folderOptions.map((folder) => (
                <Button
                  key={folder.id}
                  variant={selectedFolder === folder.id ? "default" : "ghost"}
                  className="w-full justify-between"
                  onClick={() => setSelectedFolder(folder.id)}
                >
                  <div className="flex items-center gap-2">
                    {selectedFolder === folder.id ? (
                      <FolderOpen className="h-4 w-4" />
                    ) : (
                      <Folder className="h-4 w-4" />
                    )}

    {/* Upload Details (GCS) Overlay */}
    {showUploadDetails && pendingFile && (
      <div className="fixed inset-0 z-[100] bg-black/60 flex items-center justify-center p-6" onClick={() => setShowUploadDetails(false)}>
        <div className="bg-background rounded-xl shadow-xl w-full max-w-lg" onClick={(e) => e.stopPropagation()}>
          <div className="px-4 py-3 border-b text-sm font-medium">Upload Details</div>
          <div className="p-4 space-y-4">
            <div className="text-xs text-muted-foreground">
              File: <span className="font-medium">{pendingFile.name}</span> · {Math.round(pendingFile.size/1024)} KB · {pendingFile.type || 'application/octet-stream'}
            </div>
            <div>
              <label className="text-xs text-muted-foreground">Title</label>
              <Input value={uploadTitle} onChange={(e) => setUploadTitle(e.target.value)} placeholder="Asset title" />
            </div>
            <div>
              <label className="text-xs text-muted-foreground">Tags</label>
              <Input value={uploadTags} onChange={(e) => setUploadTags(e.target.value)} placeholder="tag1, tag2, tag3" />
            </div>
            <div>
              <label className="text-xs text-muted-foreground">Folder</label>
              <Select value={uploadFolderId} onValueChange={setUploadFolderId}>
                <SelectTrigger className="w-full"><SelectValue placeholder="Choose folder (optional)" /></SelectTrigger>
                <SelectContent>
                  {(folderList || []).map((f) => (
                    <SelectItem key={f.id} value={f.id}>{f.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            {uploadProgress > 0 && (
              <div className="w-full bg-muted rounded h-2">
                <div className="bg-primary h-2 rounded" style={{ width: `${uploadProgress}%` }} />
                <div className="flex justify-end text-xs mt-1 text-muted-foreground">{uploadProgress}%</div>
              </div>
            )}
            <div className="flex justify-end gap-2">
              <Button variant="ghost" onClick={() => setShowUploadDetails(false)}>Cancel</Button>
              <Button onClick={startSignedUpload} disabled={!pendingFile}>Start Upload</Button>
            </div>
          </div>
        </div>
      </div>
    )}

    {/* Add to Collection Overlay */}
    {showAddToCollection && assetForAdd && (
      <div className="fixed inset-0 z-[100] bg-black/60 flex items-center justify-center p-6" onClick={() => setShowAddToCollection(false)}>
        <div className="bg-background rounded-xl shadow-xl w-full max-w-md" onClick={(e) => e.stopPropagation()}>
          <div className="px-4 py-3 border-b text-sm font-medium">Add to Collection</div>
          <div className="p-4 space-y-3">
            <div className="text-xs text-muted-foreground">Select a collection</div>
            <Select value={selectedCollectionId} onValueChange={setSelectedCollectionId}>
              <SelectTrigger className="w-full"><SelectValue placeholder="Choose collection" /></SelectTrigger>
              <SelectContent>
                {(collectionsList || []).map((c) => (
                  <SelectItem key={c.id} value={c.id}>{c.name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <div className="flex justify-end gap-2">
              <Button variant="ghost" onClick={() => setShowAddToCollection(false)}>Cancel</Button>
              <Button onClick={submitAddToCollection} disabled={!selectedCollectionId}>Add</Button>
            </div>
          </div>
        </div>
      </div>
    )}
                    <span className="text-sm">{folder.name}</span>
                  </div>
                  <Badge variant="outline" className="text-xs">
                    {folder.count}
                  </Badge>
                </Button>
              ))}
            </CardContent>
          </Card>
          {/* Collections */}
          <Card className="mt-6">
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="text-sm">Collections</CardTitle>
                <Button size="sm" variant="outline" onClick={() => setShowCreateCollection(true)}>New</Button>
              </div>
            </CardHeader>
            <CardContent className="space-y-2">
              {(collectionsList || []).map((c) => (
                <button
                  key={c.id}
                  className="w-full text-left flex items-center justify-between text-sm px-2 py-1 rounded hover:bg-accent/50"
                  onClick={() => {
                    if (projectId) window.location.href = `/${projectId}/content-toolkit/AssetLibrary/collections/${c.id}`;
                  }}
                >
                  <span className="truncate">{c.name}</span>
                  <Badge variant="outline" className="text-xs">{c.asset_count}</Badge>
                </button>
              ))}
              {!collectionsList?.length && (
                <div className="text-xs text-muted-foreground">No collections yet</div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Main Content */}
        <div className="lg:col-span-3 space-y-6">
          {/* Controls */}
          <div className="flex flex-col sm:flex-row gap-4 items-center">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search assets by name or tags..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10"
              />
            </div>
            
            <div className="flex items-center gap-2">
              <Select value={selectedType} onValueChange={setSelectedType}>
                <SelectTrigger className="w-32">
                  <Filter className="h-4 w-4 mr-2" />
                  <SelectValue placeholder="Type" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Types</SelectItem>
                  <SelectItem value="image">Images</SelectItem>
                  <SelectItem value="video">Videos</SelectItem>
                  <SelectItem value="document">Documents</SelectItem>
                </SelectContent>
              </Select>

              <div className="flex items-center border rounded-lg p-1">
                <Button
                  variant={viewMode === "grid" ? "default" : "ghost"}
                  size="sm"
                  onClick={() => setViewMode("grid")}
                >
                  <Grid3X3 className="h-4 w-4" />
                </Button>
                <Button
                  variant={viewMode === "list" ? "default" : "ghost"}
                  size="sm"
                  onClick={() => setViewMode("list")}
                >
                  <List className="h-4 w-4" />
                </Button>
              </div>
            </div>
          </div>

          {/* Assets Display */}
          <Card>
            <CardContent className="p-6">
              {viewMode === "grid" ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
                  {assets.map((asset) => (
                    <div key={asset.id} className="group relative">
                      <Card className="overflow-hidden hover:shadow-lg transition-shadow">
                        <div className="aspect-video relative bg-muted/20 flex items-center justify-center overflow-hidden">
                          <div className={`p-8 rounded-lg ${getTypeColor(asset.asset_type)}`}>
                            {getTypeIcon(asset.asset_type)}
                          </div>
                          
                          {/* Overlay Actions */}
                          <div className="absolute inset-0 bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center gap-2">
                            <Button size="sm" variant="secondary" onClick={() => handlePreview(asset)}>
                              <Eye className="h-4 w-4" />
                            </Button>
                            <Button size="sm" variant="secondary" onClick={() => handleDownload(asset)} disabled={downloadingId === asset.id}>
                              <Download className="h-4 w-4" />
                            </Button>
                            <Button size="sm" variant="secondary" onClick={() => handleCopyLink(asset)}>
                              <Share2 className="h-4 w-4" />
                            </Button>
                          </div>

                          {/* Badges */}
                          <div className="absolute top-2 left-2 flex gap-2">
                            {asset.is_favorite && (
                              <Badge className="bg-yellow-500/20 text-yellow-400">
                                <Star className="h-3 w-3" />
                              </Badge>
                            )}
                          </div>

                          <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                              <Button 
                                size="sm" 
                                variant="secondary" 
                                className="absolute top-2 right-2 h-8 w-8 p-0"
                              >
                                <MoreHorizontal className="h-4 w-4" />
                              </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent>
                              <DropdownMenuItem onClick={() => toggleFavorite(asset)}>
                                {asset.is_favorite ? 'Unfavorite' : 'Mark as Favorite'}
                              </DropdownMenuItem>
                              <DropdownMenuItem onClick={() => openEditTags(asset)}>Edit Tags</DropdownMenuItem>
                              <DropdownMenuItem onClick={() => openMoveFolder(asset)}>Move to Folder</DropdownMenuItem>
                              <DropdownMenuItem>Generate Variants</DropdownMenuItem>
                              <DropdownMenuItem onClick={() => openAddToCollection(asset)}>Add to Collection</DropdownMenuItem>
                              <DropdownMenuItem onClick={() => openDeleteConfirm(asset)}>Delete</DropdownMenuItem>
                            </DropdownMenuContent>
                          </DropdownMenu>
                        </div>

                        <CardContent className="p-4">
                          <h3 className="font-medium text-sm mb-2 line-clamp-1">{asset.title || asset.original_filename || asset.filename}</h3>
                          
                          <div className="flex items-center gap-2 text-xs text-muted-foreground mb-3">
                            <Badge variant="outline" className="text-xs">{asset.mime_type}</Badge>
                            <span>{Math.round(asset.file_size/1024)} KB</span>
                          </div>

                          <div className="flex flex-wrap gap-1 mb-3">
                            {asset.tags?.slice(0, 3).map((tag, index) => (
                              <Badge key={index} variant="secondary" className="text-xs">
                                <Tag className="h-2 w-2 mr-1" />
                                {tag}
                              </Badge>
                            ))}
                            {asset.tags && asset.tags.length > 3 && (
                              <Badge variant="outline" className="text-xs">
                                +{asset.tags.length - 3}
                              </Badge>
                            )}
                          </div>

                          <div className="flex items-center gap-2 text-xs text-muted-foreground">
                            <Calendar className="h-3 w-3" />
                            {new Date(asset.created_at).toLocaleDateString()}
                          </div>
                        </CardContent>
                      </Card>
                    </div>
                  ))}
                </div>
              ) : (
                /* List View */
                <div className="space-y-2">
                  {assets.map((asset) => (
                    <div key={asset.id} className="flex items-center gap-4 p-4 rounded-lg border hover:bg-accent/50 transition-colors">
                      <div className="w-12 h-12 rounded-lg bg-muted/20 flex items-center justify-center flex-shrink-0 overflow-hidden">
                        <div className={`p-2 rounded ${getTypeColor(asset.asset_type)}`}>
                          {getTypeIcon(asset.asset_type)}
                        </div>
                      </div>

                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                          <h3 className="font-medium truncate">{asset.title || asset.original_filename || asset.filename}</h3>
                          {asset.is_favorite && <Star className="h-4 w-4 text-yellow-400" />}
                        </div>
                        <div className="flex flex-wrap gap-2 text-sm text-muted-foreground">
                          <span>{asset.mime_type}</span>
                          <span>{Math.round(asset.file_size/1024)} KB</span>
                          <span>{new Date(asset.created_at).toLocaleDateString()}</span>
                        </div>
                      </div>

                      <div className="flex flex-wrap gap-1">
                        {asset.tags?.slice(0, 2).map((tag, index) => (
                          <Badge key={index} variant="secondary" className="text-xs">
                            {tag}
                          </Badge>
                        ))}
                      </div>

                      <div className="flex items-center gap-2">
                        <Button size="sm" variant="outline" onClick={() => handlePreview(asset)}>
                          <Eye className="h-4 w-4" />
                        </Button>
                        <Button size="sm" variant="outline" onClick={() => handleDownload(asset)} disabled={downloadingId === asset.id}>
                          <Download className="h-4 w-4" />
                        </Button>
                        <DropdownMenu>
                          <DropdownMenuTrigger asChild>
                            <Button size="sm" variant="outline">
                              <MoreHorizontal className="h-4 w-4" />
                            </Button>
                          </DropdownMenuTrigger>
                          <DropdownMenuContent>
                            <DropdownMenuItem onClick={() => toggleFavorite(asset)}>
                              {asset.is_favorite ? 'Unfavorite' : 'Mark as Favorite'}
                            </DropdownMenuItem>
                            <DropdownMenuItem onClick={() => openEditTags(asset)}>Edit Tags</DropdownMenuItem>
                            <DropdownMenuItem onClick={() => openMoveFolder(asset)}>Move to Folder</DropdownMenuItem>
                            <DropdownMenuItem>Generate Variants</DropdownMenuItem>
                            <DropdownMenuItem onClick={() => openDeleteConfirm(asset)}>Delete</DropdownMenuItem>
                          </DropdownMenuContent>
                        </DropdownMenu>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
    {/* Preview Overlay */}
    {previewAsset && previewUrl && (
      <div className="fixed inset-0 z-[100] bg-black/70 flex items-center justify-center p-6" onClick={closePreview}>
        <div className="bg-background rounded-xl shadow-xl max-w-5xl w-full overflow-hidden" onClick={(e) => e.stopPropagation()}>
          <div className="flex items-center justify-between px-4 py-2 border-b">
            <div className="text-sm font-medium truncate">
              {previewAsset.title || previewAsset.original_filename || previewAsset.filename}
            </div>
            <Button variant="ghost" onClick={closePreview}>Close</Button>
          </div>
          <div className="p-4 max-h-[70vh] overflow-auto">
            {previewAsset.mime_type?.startsWith('image/') ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={previewUrl} alt={previewAsset.title || previewAsset.filename} className="max-w-full h-auto mx-auto" />
            ) : previewAsset.mime_type?.startsWith('video/') ? (
              <video src={previewUrl} controls className="w-full max-h-[65vh]" />
            ) : (
              <div className="text-sm text-muted-foreground">
                Preview not available for this file type. You can download the file to view it locally.
              </div>
            )}
          </div>
        </div>
      </div>
    )}

    {/* Create Folder Overlay */}
    {showCreateFolder && (
      <div className="fixed inset-0 z-[100] bg-black/60 flex items-center justify-center p-6" onClick={() => setShowCreateFolder(false)}>
        <div className="bg-background rounded-xl shadow-xl w-full max-w-md" onClick={(e) => e.stopPropagation()}>
          <div className="px-4 py-3 border-b text-sm font-medium">Create Folder</div>
          <div className="p-4 space-y-3">
            <div>
              <label className="text-xs text-muted-foreground">Name</label>
              <Input value={newFolderName} onChange={(e) => setNewFolderName(e.target.value)} placeholder="Folder name" />
            </div>
            <div>
              <label className="text-xs text-muted-foreground">Color (optional)</label>
              <Input value={newFolderColor} onChange={(e) => setNewFolderColor(e.target.value)} placeholder="#RRGGBB or name" />
            </div>
            <div className="flex justify-end gap-2">
              <Button variant="ghost" onClick={() => setShowCreateFolder(false)}>Cancel</Button>
              <Button onClick={submitCreateFolder} disabled={!newFolderName.trim() || !projectId}>Create</Button>
            </div>
          </div>
        </div>
      </div>
    )}

    {/* Edit Tags Overlay */}
    {showEditTags && assetForTags && (
      <div className="fixed inset-0 z-[100] bg-black/60 flex items-center justify-center p-6" onClick={() => setShowEditTags(false)}>
        <div className="bg-background rounded-xl shadow-xl w-full max-w-md" onClick={(e) => e.stopPropagation()}>
          <div className="px-4 py-3 border-b text-sm font-medium">Edit Tags</div>
          <div className="p-4 space-y-3">
            <div className="text-xs text-muted-foreground">Comma-separated tags</div>
            <Input value={tagsInput} onChange={(e) => setTagsInput(e.target.value)} placeholder="tag1, tag2, tag3" />
            <div className="flex justify-end gap-2">
              <Button variant="ghost" onClick={() => setShowEditTags(false)}>Cancel</Button>
              <Button onClick={saveTags}>Save</Button>
            </div>
          </div>
        </div>
      </div>
    )}

    {/* Move to Folder Overlay */}
    {showMoveFolder && assetForMove && (
      <div className="fixed inset-0 z-[100] bg-black/60 flex items-center justify-center p-6" onClick={() => setShowMoveFolder(false)}>
        <div className="bg-background rounded-xl shadow-xl w-full max-w-md" onClick={(e) => e.stopPropagation()}>
          <div className="px-4 py-3 border-b text-sm font-medium">Move to Folder</div>
          <div className="p-4 space-y-3">
            <div className="text-xs text-muted-foreground">Select a destination folder</div>
            <Select value={moveFolderId} onValueChange={setMoveFolderId}>
              <SelectTrigger className="w-full"><SelectValue placeholder="Choose folder" /></SelectTrigger>
              <SelectContent>
                {(folderList || []).map((f) => (
                  <SelectItem key={f.id} value={f.id}>{f.name}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <div className="flex justify-end gap-2">
              <Button variant="ghost" onClick={() => setShowMoveFolder(false)}>Cancel</Button>
              <Button onClick={submitMoveFolder} disabled={!moveFolderId}>Move</Button>
            </div>
          </div>
        </div>
      </div>
    )}

    {/* Delete Confirm Overlay */}
    {showDeleteConfirm && assetForDelete && (
      <div className="fixed inset-0 z-[100] bg-black/60 flex items-center justify-center p-6" onClick={() => setShowDeleteConfirm(false)}>
        <div className="bg-background rounded-xl shadow-xl w-full max-w-md" onClick={(e) => e.stopPropagation()}>
          <div className="px-4 py-3 border-b text-sm font-medium">Delete Asset</div>
          <div className="p-4 space-y-3">
            <div className="text-sm">Are you sure you want to delete <span className="font-medium">{assetForDelete.title || assetForDelete.original_filename || assetForDelete.filename}</span>?</div>
            <div className="flex justify-end gap-2">
              <Button variant="ghost" onClick={() => setShowDeleteConfirm(false)}>Cancel</Button>
              <Button variant="destructive" onClick={confirmDelete}>Delete</Button>
            </div>
          </div>
        </div>
      </div>
    )}

    {/* Create Collection Overlay */}
    {showCreateCollection && (
      <div className="fixed inset-0 z-[100] bg-black/60 flex items-center justify-center p-6" onClick={() => setShowCreateCollection(false)}>
        <div className="bg-background rounded-xl shadow-xl w-full max-w-md" onClick={(e) => e.stopPropagation()}>
          <div className="px-4 py-3 border-b text-sm font-medium">Create Collection</div>
          <div className="p-4 space-y-3">
            <div>
              <label className="text-xs text-muted-foreground">Name</label>
              <Input value={newCollectionName} onChange={(e) => setNewCollectionName(e.target.value)} placeholder="Collection name" />
            </div>
            <div className="flex items-center gap-2">
              <input id="col-public" type="checkbox" checked={newCollectionPublic} onChange={(e) => setNewCollectionPublic(e.target.checked)} />
              <label htmlFor="col-public" className="text-xs text-muted-foreground">Public</label>
            </div>
            <div className="flex justify-end gap-2">
              <Button variant="ghost" onClick={() => setShowCreateCollection(false)}>Cancel</Button>
              <Button onClick={submitCreateCollection} disabled={!newCollectionName.trim() || !projectId}>Create</Button>
            </div>
          </div>
        </div>
      </div>
    )}
  </>
  );
};

export default AssetLibrary;