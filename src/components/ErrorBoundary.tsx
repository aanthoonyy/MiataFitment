import { Component, type ErrorInfo, type ReactNode } from "react";

import { Button } from "@/components/ui/button";
import { STRINGS } from "@/i18n/strings";

interface ErrorBoundaryProps {
  children: ReactNode;
  fallback: (retry: () => void) => ReactNode;
}

// React can only catch a render error from a class, so this is the one we have.
export class ErrorBoundary extends Component<ErrorBoundaryProps, { hasFailed: boolean }> {
  override state = { hasFailed: false };

  static getDerivedStateFromError() {
    return { hasFailed: true };
  }

  override componentDidCatch(error: unknown, info: ErrorInfo) {
    console.error("A component failed to render", error, info.componentStack);
  }

  retry = () => this.setState({ hasFailed: false });

  override render() {
    return this.state.hasFailed ? this.props.fallback(this.retry) : this.props.children;
  }
}

export function PageCrash() {
  return (
    <div role="alert" className="aero-sky fixed inset-0 flex items-center justify-center p-6">
      <div className="aero-glass max-w-sm rounded-3xl p-6 text-center">
        <h1 className="text-xl font-extrabold text-ink">{STRINGS.crash.pageTitle}</h1>
        <p className="mb-4 mt-2 text-sm text-muted-foreground">{STRINGS.crash.pageBlurb}</p>
        <Button onClick={() => window.location.reload()}>{STRINGS.crash.reload}</Button>
      </div>
    </div>
  );
}

export function PanelCrash({ onRetry }: { onRetry: () => void }) {
  return (
    <div role="alert" className="rounded-2xl border border-white bg-white/80 p-4 text-sm">
      <p className="mb-3 text-ink">{STRINGS.crash.panelBlurb}</p>
      <Button size="sm" onClick={onRetry}>
        {STRINGS.crash.retry}
      </Button>
    </div>
  );
}
