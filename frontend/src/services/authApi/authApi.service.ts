import { ERROR_MESSAGES } from "@/constants/messages";
import { API_ROUTES } from "@/constants/routes";
import type { GoogleAuthStatusModel } from "@/models/auth.model";
import { baseApi } from "@/services/baseApi";

export const authApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    getGoogleAuthStatus: builder.query<boolean, void>({
      query: () => API_ROUTES.googleAuthStatus,
      transformResponse: (response: GoogleAuthStatusModel): boolean => response.connected,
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
