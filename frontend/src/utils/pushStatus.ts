import { PUSH_TO_TASKS_TEXT } from "@/constants/messages";
import type { ItemPushState } from "@/types";

/**
 * Formats an action item's push state into a human-readable label.
 * @param pushState - The item's current push state.
 * @returns A label for "pushing"/"pushed", or the raw error message for "error".
 */
export function getPushStatusLabel(pushState: ItemPushState): string {
  if (pushState.status === "pushing") return PUSH_TO_TASKS_TEXT.itemPushing;
  if (pushState.status === "pushed") return PUSH_TO_TASKS_TEXT.itemPushed;
  return pushState.error ?? "";
}

/**
 * Maps an action item's push state to a Typography `color` value.
 * @param pushState - The item's current push state.
 */
export function getPushStatusColor(pushState: ItemPushState): "text.secondary" | "success.main" | "error.main" {
  if (pushState.status === "pushed") return "success.main";
  if (pushState.status === "error") return "error.main";
  return "text.secondary";
}
