import { NOTES_PANEL_TEXT } from "@/constants/messages";
import type { Status } from "@/types";

/**
 * Picks the convert button's label for the current request status.
 * @param status - The current request lifecycle state.
 * @returns The label to show on the convert button.
 */
export function getConvertButtonLabel(status: Status): string {
  if (status === "loading") return NOTES_PANEL_TEXT.convertLoading;
  if (status === "done") return NOTES_PANEL_TEXT.convertDone;
  return NOTES_PANEL_TEXT.convertIdle;
}
