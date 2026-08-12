import NotesPanel from "@/components/NotesPanel";
import { resetMeetingTitle } from "@/features/meeting";
import { resetPush } from "@/features/push";
import { useAppDispatch } from "@/store/hooks";

import type { NotesContainerProps } from "./NotesContainer.types";

/**
 * Owns the notes-side business logic: submitting notes for extraction, and
 * resetting the *other* containers' state when a sample is loaded (the
 * `meeting`/`push` slices don't reset themselves until a new extraction
 * actually succeeds, and filling sample notes doesn't trigger one — so this
 * has to happen explicitly here rather than via the matcher that normally
 * handles it). Renders the presentational `NotesPanel`.
 */
export default function NotesContainer({ status, error, extractActionItems, resetExtractResult }: NotesContainerProps) {
  const dispatch = useAppDispatch();

  const convert = (notes: string) => {
    if (!notes.trim() || status === "loading") return;
    extractActionItems(notes);
  };

  const fillSample = () => {
    dispatch(resetMeetingTitle());
    dispatch(resetPush());
    resetExtractResult();
  };

  return <NotesPanel status={status} error={error} onConvert={convert} onFillSample={fillSample} />;
}
