import type { TaskListModel } from "@/models/tasks.model";
import type { ActionItem, ItemPushState, Status } from "@/types";

/** Props for {@link ResultsPanel} — the right-hand results section. */
export interface ResultsPanelProps {
  /** Current request lifecycle state; drives which of the four states renders. */
  status: Status;
  /** Title inferred for the meeting, populated once `status` is `"done"`; editable before pushing. Also doubles as the task-list-name field. */
  meetingTitle: string;
  /** Updates the title from free-text typing (creates a new list on push). */
  onMeetingTitleChange: (title: string) => void;
  /** Called when the user picks an existing task list from the autocomplete (reuses it on push). */
  onTasklistSelected: (tasklist: TaskListModel) => void;
  /** The user's existing Google Tasks lists, for the autocomplete's options. */
  taskList: TaskListModel[] | undefined;
  /**
   * The autocomplete's controlled "selected option" — the matching
   * TaskListModel when an existing list is picked, or the typed text
   * otherwise. Needed alongside `meetingTitle` (which only controls the
   * displayed text) so MUI's Autocomplete tracks selection changes
   * correctly even when the same option is picked again after typing
   * something else in between.
   */
  selectedTaskListOption: TaskListModel | string;
  /** Extracted action items, populated once `status` is `"done"`. */
  items: ActionItem[];
  /** Indices of items currently checked for the next Google Tasks push. */
  selected: number[];
  /** Toggles the checkbox for the item at `index`. */
  onToggleSelected: (index: number) => void;
  /** Push status for items that have been pushed or are pushing, keyed by index. */
  pushStatusByIndex: Record<number, ItemPushState>;
  /** Whether a push request is currently in flight. */
  isPushing: boolean;
  /** Whether the backend currently holds a valid Google credential — pushing is disabled until it does. */
  googleConnected: boolean;
  /** Pushes the currently selected items to Google Tasks. */
  onPushSelected: () => void;
}
