import { ERROR_MESSAGES } from "@/constants/messages";
import { API_ROUTES } from "@/constants/routes";
import type { PushItemResultModel, PushToTasksRequestModel, PushToTasksResponseModel, TaskListModel, TaskListResponseModel } from "@/models/tasks.model";
import { baseApi } from "@/services/baseApi";

export const taskApi = baseApi.injectEndpoints({
  endpoints: (builder) => ({
    pushActionItemsToTasks: builder.mutation<PushItemResultModel[], PushToTasksRequestModel>({
      query: (body) => ({
        url: API_ROUTES.pushToTasks,
        method: "POST",
        body,
      }),
      transformResponse: (response: PushToTasksResponseModel): PushItemResultModel[] => response.results,
      transformErrorResponse: (response): string =>
        (response.data as { error?: string } | undefined)?.error ?? ERROR_MESSAGES.requestFailed,
      // Pushing with `title` (no tasklist_id) creates a brand new Google
      // Tasks list — invalidate so getTasklists refetches and the new list
      // shows up in the autocomplete. Pushing into an existing tasklist_id
      // doesn't change the set of lists, so nothing to invalidate there;
      // same if the request itself failed (no list would exist to show).
      invalidatesTags: (_result, error, arg) => (!error && !arg.tasklist_id ? ["TaskList"] : []),
    }),
    getTasklists: builder.query<TaskListModel[], void>({
      query: () => API_ROUTES.taskLists,
      transformResponse: (response: TaskListResponseModel): TaskListModel[] => response.items,
      transformErrorResponse: (response): string =>
        (response.data as { error?: string } | undefined)?.error ?? ERROR_MESSAGES.requestFailed,
      providesTags: ["TaskList"],
    }),
  }),
});

export const { usePushActionItemsToTasksMutation, useGetTasklistsQuery } = taskApi;
