import { useRouteError } from "react-router-dom";

import ErrorFallback from "@/components/ErrorFallback";

/**
 * `errorElement` for the router's root layout route (see `router.tsx`).
 * React Router's data router catches errors thrown while rendering a route
 * itself, before they can reach a React `ErrorBoundary` further out — this
 * is the router-native equivalent of `componentDidCatch`, showing the same
 * fallback UI as `ErrorBoundary` so the two are indistinguishable to the user.
 */
export default function RouteErrorFallback() {
  const error = useRouteError();
  console.error("Uncaught route error:", error);

  return <ErrorFallback />;
}
