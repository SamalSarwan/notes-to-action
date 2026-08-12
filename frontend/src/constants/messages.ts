/** Copy for the top navigation bar. */
export const NAV_TEXT = {
  brand: "NOTES → ACTIONS",
  subtitle: "Turn raw meeting notes into a clean action list",
} as const;

/** Copy for the notes input panel, including all convert-button label states. */
export const NOTES_PANEL_TEXT = {
  sectionLabel: "01 — Input",
  description:
    "Paste your meeting notes. Tasks, owners, dates and confidence get pulled out automatically.",
  fieldLabel: "Meeting notes",
  placeholder: "Paste your meeting notes here...",
  convertIdle: "Convert to actions",
  convertLoading: "Converting…",
  convertDone: "Convert again",
  sampleButton: "Try sample notes",
} as const;

/** Copy for the results panel across its idle/loading/empty/populated states. */
export const RESULTS_PANEL_TEXT = {
  sectionLabel: "02 — Action items",
  idle: "Paste notes on the left and convert to see action items here.",
  loading: "Extracting action items…",
  empty:
    "No action items found in that text. Try notes with clearer commitments — who's doing what, and by when.",
  countSuffix: "found",
} as const;

/** Copy used when rendering a single action item. */
export const ACTION_ITEM_TEXT = {
  noDeadline: "No date set",
} as const;

/** Fallback error copy shown when the backend or network fails. */
export const ERROR_MESSAGES = {
  requestFailed: "Request failed",
  unknownError: "Something went wrong",
} as const;

/** Copy for pushing selected action items to Google Tasks. */
export const PUSH_TO_TASKS_TEXT = {
  pushButton: "Push selected to Google Tasks",
  pushButtonPushing: "Pushing…",
  itemPushing: "Pushing…",
  itemPushed: "Pushed to Google Tasks",
} as const;

/** Copy for the Google connect control and account popover in the header. */
export const GOOGLE_AUTH_TEXT = {
  connectButton: "Connect to Google",
  logoutButton: "Log out",
  connectedLabel: "Google connected",
  notConnectedLabel: "Google not connected",
  connectError: "Couldn't connect to Google — try again.",
  pushRequiresConnection: "Connect to Google above to push action items.",
  accountMenuLabel: "Google account",
} as const;

/** Copy for the runtime-error fallback UI. */
export const ERROR_BOUNDARY_TEXT = {
  title: "Something went wrong",
  description: "The page hit an unexpected error. Try reloading.",
  reloadButton: "Reload page",
} as const;
