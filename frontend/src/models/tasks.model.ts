import type { ActionItem } from "@/types";

/**
 * Wire-format request body for POST /api/push-to-tasks. Exactly one of
 * `tasklist_id`/`title` should be set: `tasklist_id` to push into an existing
 * Google Tasks list, `title` to create a new one.
 */
export interface PushToTasksRequestModel {
  tasklist_id?: string;
  title?: string;
  items: ActionItem[];
}

/** One item's result, as returned by POST /api/push-to-tasks. */
export interface PushItemResultModel {
  task: string;
  success: boolean;
  error: string | null;
  task_id: string | null;
}

/** Wire-format response body for POST /api/push-to-tasks. */
export interface PushToTasksResponseModel {
  results: PushItemResultModel[];
}

export interface TaskListModel {
  "kind": string;
  "id": string;
  "etag": string;
  "title": string;
  "updated": string;
  "selfLink": string;
}

export interface TaskListResponseModel {
  "kind": string;
  "etag": string;
  "nextPageToken": string | null;
  "items": TaskListModel[];
}