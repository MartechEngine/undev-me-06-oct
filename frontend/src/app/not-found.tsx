'use client';

import { useRouter } from "next/navigation";
import Link from "next/link";
import { Button } from "@/components/ui/button";

const NotFound = () => {
  const router = useRouter();

  // Optional: could log client-side if needed

  return (
    <div className="min-h-screen flex items-center justify-center bg-background">
      <div className="text-center max-w-md animate-scale-in px-6">
        <h1 className="text-7xl font-bold text-gradient mb-4">404</h1>
        <p className="text-xl text-muted-foreground mb-6">
          Oops! This page doesn't exist or has been moved to another dimension.
        </p>
        <div className="flex items-center justify-center gap-3">
          <Button
            className="bg-primary text-primary-foreground hover:bg-primary/90"
            onClick={() => router.back()}
          >
            Go Back
          </Button>
          <Link href="/projects">
            <Button variant="outline" className="glass-button">Projects</Button>
          </Link>
        </div>
      </div>
    </div>
  );
};

export default NotFound;
