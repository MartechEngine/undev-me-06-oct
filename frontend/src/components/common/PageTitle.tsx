import React from "react";

interface PageTitleProps {
  children: React.ReactNode;
  className?: string;
  subtitle?: React.ReactNode;
}

/**
 * Standardized page title component to enforce consistent typography and color across the app.
 * Usage: <PageTitle>Project Dashboard</PageTitle>
 */
export const PageTitle: React.FC<PageTitleProps> = ({ children, className, subtitle }) => {
  return (
    <div className={"mb-2 " + (className ?? "")}>
      <h1 className="text-3xl md:text-4xl font-bold tracking-tight">{children}</h1>
      {subtitle ? (
        <p className="mt-1 text-sm text-muted-foreground">{subtitle}</p>
      ) : null}
    </div>
  );
};

export default PageTitle;
