import type { useExtractActionItemsMutation } from "@/services/extractApi";
import type { Status } from "@/types";

/** The extract mutation's trigger function, typed off the hook itself (zero runtime cost). */
export type ExtractActionItemsTrigger = ReturnType<typeof useExtractActionItemsMutation>[0];

/**
 * Props for {@link NotesContainer}. `status`/`error` are derived by the page
 * from its extract mutation (the one thing genuinely shared with
 * `ResultsContainer`); the trigger + reset function are passed in too, but
 * `convert`/`fillSample` themselves — including resetting the `meeting`/
 * `push` slices when a sample loads — are this container's own business logic.
 */
export interface NotesContainerProps {
  status: Status;
  error: string | null;
  extractActionItems: ExtractActionItemsTrigger;
  resetExtractResult: () => void;
}
