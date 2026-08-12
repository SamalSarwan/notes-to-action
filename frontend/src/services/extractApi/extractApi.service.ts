import { ERROR_MESSAGES } from "@/constants/messages";
import { API_ROUTES } from "@/constants/routes";
import type { ExtractRequestModel, ExtractResponseModel } from "@/models/extract.model";
import { baseApi } from "@/services/baseApi";
import type { ExtractResult } from "@/types";

export const extractApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    extractActionItems: builder.mutation<ExtractResult, string>({
      query: (notes) => ({
        url: API_ROUTES.extractActionItems,
        method: "POST",
        body: { notes } satisfies ExtractRequestModel,
      }),
      // Wire (snake_case) -> app-internal (camelCase).
      transformResponse: (response: ExtractResponseModel): ExtractResult => ({
        meetingTitle: response.meeting_title,
        items: response.items,
      }),
      transformErrorResponse: (response): string =>
        (response.data as { error?: string } | undefined)?.error ?? ERROR_MESSAGES.requestFailed,
    }),
  }),
});

export const { useExtractActionItemsMutation } = extractApi;
