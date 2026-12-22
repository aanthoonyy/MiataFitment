import type { ReactNode } from "react";

export interface ErrorBoundaryProps {
  children: ReactNode;
  fallback: (retry: () => void) => ReactNode;
}

export interface SecondaryLinkProps {
  href: string;
  icon: React.ReactNode;
  label: string;
}
