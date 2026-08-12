import type { ReactNode } from "react";

/** Props for {@link ErrorBoundary}. */
export interface ErrorBoundaryProps {
  /** The subtree this boundary protects. */
  children: ReactNode;
}

/** Internal state for {@link ErrorBoundary}. */
export interface ErrorBoundaryState {
  /** Whether a descendant threw during rendering. */
  hasError: boolean;
}
