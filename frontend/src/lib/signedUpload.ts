import { api } from "./api";

export async function sha256Hex(file: File): Promise<string> {
  const buf = await file.arrayBuffer();
  const hashBuffer = await crypto.subtle.digest("SHA-256", buf);
  const hashArray = Array.from(new Uint8Array(hashBuffer));
  return hashArray.map((b) => b.toString(16).padStart(2, "0")).join("");
}

export async function uploadViaSignedUrl(params: {
  file: File;
  projectId?: number;
  folderId?: string;
  title?: string;
  description?: string;
  alt_text?: string;
  tags?: string[];
}) {
  const { file, projectId, folderId, title, description, alt_text, tags } = params;

  // 1) Request a signed upload URL from backend
  const { data: up } = await api.assetLibrary.createSignedUploadUrl({
    original_filename: file.name,
    content_type: file.type || "application/octet-stream",
    project_id: projectId,
    folder_id: folderId,
  });

  // 2) Upload file to signed URL via PUT
  const putResp = await fetch(up.upload_url, {
    method: "PUT",
    headers: {
      "Content-Type": file.type || "application/octet-stream",
    },
    body: file,
  });
  if (!putResp.ok) {
    throw new Error(`Signed upload failed with status ${putResp.status}`);
  }

  // 3) Compute checksum and finalize
  const checksum_sha256 = await sha256Hex(file);
  const { data: asset } = await api.assetLibrary.finalizeExternalUpload({
    original_filename: file.name,
    storage_uri: up.storage_uri,
    file_size: file.size,
    mime_type: file.type || "application/octet-stream",
    checksum_sha256,
    project_id: projectId,
    folder_id: folderId,
    title,
    description,
    alt_text,
    tags,
  });
  return asset;
}

export async function uploadViaSignedUrlWithProgress(params: {
  file: File;
  projectId?: number;
  folderId?: string;
  title?: string;
  description?: string;
  alt_text?: string;
  tags?: string[];
  onProgress?: (percent: number) => void;
}) {
  const { file, projectId, folderId, title, description, alt_text, tags, onProgress } = params;

  const { data: up } = await api.assetLibrary.createSignedUploadUrl({
    original_filename: file.name,
    content_type: file.type || "application/octet-stream",
    project_id: projectId,
    folder_id: folderId,
  });

  // Use XHR for progress
  await new Promise<void>((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("PUT", up.upload_url);
    xhr.setRequestHeader("Content-Type", file.type || "application/octet-stream");
    xhr.upload.onprogress = (evt) => {
      if (!evt.lengthComputable) return;
      const percent = Math.round((evt.loaded / evt.total) * 100);
      onProgress?.(percent);
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) resolve();
      else reject(new Error(`Signed upload failed with status ${xhr.status}`));
    };
    xhr.onerror = () => reject(new Error("Network error during signed upload"));
    xhr.send(file);
  });

  const checksum_sha256 = await sha256Hex(file);
  const { data: asset } = await api.assetLibrary.finalizeExternalUpload({
    original_filename: file.name,
    storage_uri: up.storage_uri,
    file_size: file.size,
    mime_type: file.type || "application/octet-stream",
    checksum_sha256,
    project_id: projectId,
    folder_id: folderId,
    title,
    description,
    alt_text,
    tags,
  });
  return asset;
}
