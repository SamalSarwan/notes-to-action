import type { ItemPushState } from "@/types";

/**
 * A push target's identity: `existing:<tasklistId>` for a picked existing
 * list, `new:<title text>` for a typed name (a new list gets created).
 * Push status is tracked per (item, target) — pushing an item to one list
 * doesn't mean it's "pushed" relative to a different one.
 */
export type PushTargetKey = string;

/** State for selecting and pushing action items to Google Tasks. */
export interface PushState {
  /** Indices of items currently checked for the next push. */
  selected: number[];
  /** Push status per item, per target it's been pushed to. */
  pushStatusByIndex: Record<number, Record<PushTargetKey, ItemPushState>>;
}

/** One index's settled push outcome, as dispatched after a push mutation resolves. */
export interface PushSettledEntry {
  index: number;
  itemState: ItemPushState;
}
