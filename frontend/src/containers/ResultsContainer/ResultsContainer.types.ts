import type { usePushActionItemsToTasksMutation } from "@/services/taskApi";
import type { ActionItem, Status } from "@/types";

/** The push mutation's trigger function, typed off the hook itself (zero runtime cost). */
export type PushActionItemsTrigger = ReturnType<typeof usePushActionItemsToTasksMutation>[0];

/**
 * Props for {@link ResultsContainer}. `items`/`status` come from the page's
 * own extract API call; the push mutation's trigger + loading flag are
 * passed in too (the API call itself stays page-owned), but everything else
 * about pushing — meeting title, selection, per-item push status — is this
 * container's own business logic (Redux state it owns and dispatches to).
 */
export interface ResultsContainerProps {
  status: Status;
  items: ActionItem[];
  pushActionItemsToTasks: PushActionItemsTrigger;
  isPushing: boolean;
}
