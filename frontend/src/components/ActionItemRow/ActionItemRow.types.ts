import type { ActionItem, ItemPushState } from "@/types";

/** Props for {@link ActionItemRow} — a single row in the results list. */
export interface ActionItemRowProps {
  /** The action item to render. */
  item: ActionItem;
  /** Whether this item is checked for the next Google Tasks push. */
  selected: boolean;
  /** Toggles this item's checkbox. */
  onToggleSelected: () => void;
  /** This item's current push status, if a push has been attempted. */
  pushState?: ItemPushState;
}
