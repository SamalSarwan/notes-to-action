import type { Status } from "@/types";

/** Props for {@link NotesPanel} — the left-hand "paste notes, convert" section. */
export interface NotesPanelProps {
  /** Current request lifecycle state; drives the convert button's label/disabled state. */
  status: Status;
  /** Error message from the last failed conversion, if any. */
  error: string | null;
  /** Called with the current textarea contents when the user clicks "Convert to actions". */
  onConvert: (notes: string) => void;
  /** Called when the user clicks "Try sample notes" (after the textarea is filled locally). */
  onFillSample: () => void;
}
