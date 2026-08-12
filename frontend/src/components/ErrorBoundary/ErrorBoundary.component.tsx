import { Component, type ErrorInfo } from "react";

import ErrorFallback from "@/components/ErrorFallback";

import type { ErrorBoundaryProps, ErrorBoundaryState } from "./ErrorBoundary.types";

/**
 * Catches errors thrown during rendering anywhere in its subtree and shows
 * a fallback UI instead of leaving the app blank. React error boundaries
 * only catch render/lifecycle errors — event handler and async errors are
 * caught separately by the global listeners registered in `main.tsx`
 * (see `utils/globalErrorHandlers.ts`). Errors thrown while rendering a
 * *route* are caught first by the router's own `errorElement` (see
 * `router.tsx`), which never reaches this boundary — this one exists for
 * whatever isn't covered by the route tree.
 */
export default class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = { hasError: false };

  /** Flips the boundary into its fallback-UI state once a descendant throws. */
  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true };
  }

  /** Logs the error — there's no telemetry backend for this personal tool. */
  componentDidCatch(error: Error, errorInfo: ErrorInfo): void {
    console.error("Uncaught render error:", error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return <ErrorFallback />;
    }

    return this.props.children;
  }
}
