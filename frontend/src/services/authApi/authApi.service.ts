import { ERROR_MESSAGES } from "@/constants/messages";
import { API_ROUTES } from "@/constants/routes";
import type { GoogleAuthStatusModel } from "@/models/auth.model";
import { baseApi } from "@/services/baseApi";

// Connecting itself isn't an endpoint here — starting the OAuth flow is a
// real full-page browser navigation to API_ROUTES.googleAuth (so Google's
// own redirect chain works), not a fetch/XHR call. See HeaderContainer.
export const authApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getGoogleAuthStatus: builder.query<GoogleAuthStatusModel, void>({
      query: () => API_ROUTES.googleAuthStatus,
      transformErrorResponse: (response): string =>
        (response.data as { error?: string } | undefined)?.error ?? ERROR_MESSAGES.requestFailed,
      providesTags: ["GoogleAuth"],
    }),
    disconnectGoogle: builder.mutation<void, void>({
      query: () => ({ url: API_ROUTES.googleAuth, method: "DELETE" }),
      transformErrorResponse: (response): string =>
        (response.data as { error?: string } | undefined)?.error ?? ERROR_MESSAGES.requestFailed,
      invalidatesTags: ["GoogleAuth"],
    }),
  }),
});

export const { useGetGoogleAuthStatusQuery, useDisconnectGoogleMutation } = authApi;
