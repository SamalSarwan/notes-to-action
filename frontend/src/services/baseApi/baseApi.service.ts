import { createApi, fetchBaseQuery } from "@reduxjs/toolkit/query/react";

/**
 * The empty base API every other service injects its endpoints into (see
 * `services/extractApi`, `services/taskApi`). `prepareHeaders` is the
 * one place any request gets its auth header attached — this app has no
 * auth today (personal, single-user, backend has zero auth of its own), so
 * `getAuthToken()` always returns null for now. It's scaffolded here so a
 * future auth token source has exactly one place to plug in.
 */
export const baseApi = createApi({
  reducerPath: "api",
  tagTypes: ["TaskList", "GoogleAuth"],
  baseQuery: fetchBaseQuery({
    baseUrl: "", // routes in @/constants/routes already include the /api prefix
    prepareHeaders: (headers) => {
      const token = getAuthToken();
      if (token) headers.set("Authorization", `Bearer ${token}`);
      return headers;
    },
  }),
  endpoints: () => ({}),
});

function getAuthToken(): string | null {
  return null;
}
