import type { ActionItem } from "@/types";

/** Wire-format request body for POST /api/extract. */
export interface ExtractRequestModel {
  notes: string;
}

/** Wire-format response body for POST /api/extract. */
export interface ExtractResponseModel {
  meeting_title: string;
  items: ActionItem[];
}
