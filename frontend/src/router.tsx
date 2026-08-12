import { createBrowserRouter } from "react-router-dom";

import RouteErrorFallback from "@/components/RouteErrorFallback";
import HomePage from "@/pages/HomePage";

/**
 * The app's route table. Rendered via <RouterProvider> in main.tsx.
 *
 * The outer entry is a pathless layout route: it has no `element` (so React
 * Router defaults it to `<Outlet />`) and exists only to hold `errorElement`
 * once. Because `errorElement` bubbles down to every route in `children`,
 * new pages just get added to `children` below and automatically inherit
 * the same error fallback — no need to repeat `errorElement` per route.
 */
export const router = createBrowserRouter([
  {
    errorElement: <RouteErrorFallback />,
    children: [{ path: "/", element: <HomePage /> }],
  },
]);
