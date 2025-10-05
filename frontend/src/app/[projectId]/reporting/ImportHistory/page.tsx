"use client";
import { useEffect } from "react";
import { useParams, useRouter } from "next/navigation";

export default function Page() {
  const { projectId } = useParams<{ projectId: string }>();
  const router = useRouter();
  useEffect(() => {
    if (projectId) router.replace(`/${projectId}/reporting/import-history`);
  }, [projectId, router]);
  return null;
}
