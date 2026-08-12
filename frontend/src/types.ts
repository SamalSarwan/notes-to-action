/** Lifecycle state of an extraction request. */
export type Status = "idle" | "loading" | "done";

/** How explicit the underlying commitment was in the source text. */
export type Confidence = "high" | "medium" | "low";

/** A single action item extracted from meeting notes. */
export interface ActionItem {
  /** Concise, imperative restatement of the task. */
  task: string;
  /** Name of the person responsible, or "unassigned". */
  owner: string;
  /** Deadline as stated in the text, or null if none was given. */
  deadline: string | null;
  /** How explicit the commitment was in the source text. */
  confidence: Confidence;
}

/** Result of POST /api/extract: a title for the meeting plus its action items. */
export interface ExtractResult {
  meetingTitle: string;
  items: ActionItem[];
}

/** Lifecycle state of a single action item's push to Google Tasks. */
export type PushStatus = "pushing" | "pushed" | "error";

/** Push state tracked per action item while/after pushing to Google Tasks. */
export interface ItemPushState {
  status: PushStatus;
  error?: string;
}
