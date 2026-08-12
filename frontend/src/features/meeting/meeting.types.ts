/** State for the (editable) current meeting title, and which existing Google Tasks list (if any) it points at. */
export interface MeetingState {
  title: string;
  /** The id of the existing tasklist the title currently matches, or null if it's free text for a new list. */
  selectedTasklistId: string | null;
}

/** An existing Google Tasks list the user picked from the autocomplete. */
export interface SelectedTasklist {
  id: string;
  title: string;
}
