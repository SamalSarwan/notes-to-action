import { useMemo } from "react";

import ResultsPanel from "@/components/ResultsPanel";
import { ERROR_MESSAGES } from "@/constants/messages";
import { selectTasklist, setMeetingTitle } from "@/features/meeting";
import { markPushing, markPushSettled, toggleSelected } from "@/features/push";
import { useGetGoogleAuthStatusQuery } from "@/services/authApi";
import { useGetTasklistsQuery } from "@/services/taskApi";
import { useAppDispatch, useAppSelector } from "@/store/hooks";
import type { ItemPushState } from "@/types";

import type { ResultsContainerProps } from "./ResultsContainer.types";

/**
 * Owns all business logic for the results/push section: reads and dispatches
 * to the `meeting`/`push` slices, builds the push request, and drives the
 * push mutation the page passed in. Renders the presentational `ResultsPanel`.
 */
export default function ResultsContainer({
  status,
  items,
  pushActionItemsToTasks,
  isPushing,
}: ResultsContainerProps) {
  const dispatch = useAppDispatch();
  const { data: tasklists } = useGetTasklistsQuery();
  const { data: googleAuthStatus } = useGetGoogleAuthStatusQuery();
  const googleConnected = googleAuthStatus?.connected ?? false;

  const meetingTitle = useAppSelector((state) => state.meeting.title);
  const selectedTasklistId = useAppSelector((state) => state.meeting.selectedTasklistId);
  const selected = useAppSelector((state) => state.push.selected);
  const pushStatusByIndex = useAppSelector((state) => state.push.pushStatusByIndex);

  // Push status is tracked per (item, target) — "already pushed" only means
  // something relative to whichever list is currently picked/typed. Picking
  // a different existing list, or typing a different new name, changes this
  // key, so items that haven't been pushed *there* naturally read as unpushed.
  const targetKey = selectedTasklistId ? `existing:${selectedTasklistId}` : `new:${meetingTitle}`;

  // The Autocomplete's controlled "selected option" — MUI needs this (not
  // just the displayed inputValue text) to notice re-selecting the same
  // list after the user typed something else in between; without it, MUI
  // treats picking the same option twice as a no-op and never fires onChange.
  const selectedTaskListOption = selectedTasklistId
    ? (tasklists?.find((t) => t.id === selectedTasklistId) ?? meetingTitle)
    : meetingTitle;

  const currentPushStatusByIndex = useMemo(() => {
    const result: Record<number, ItemPushState> = {};
    for (const [indexStr, byTarget] of Object.entries(pushStatusByIndex)) {
      const itemState = byTarget[targetKey];
      if (itemState) result[Number(indexStr)] = itemState;
    }
    return result;
  }, [pushStatusByIndex, targetKey]);

  const onPushSelected = async () => {
    if (selected.length === 0 || isPushing || !meetingTitle.trim() || !googleConnected) return;
    // Snapshot so a fresh extraction landing mid-flight doesn't get this
    // response's status painted onto an unrelated new item list.
    const requestItems = items;

    dispatch(markPushing({ indices: selected, targetKey }));
    try {
      const results = await pushActionItemsToTasks(
        selectedTasklistId
          ? { tasklist_id: selectedTasklistId, items: selected.map((i) => requestItems[i]) }
          : { title: meetingTitle, items: selected.map((i) => requestItems[i]) },
      ).unwrap();
      if (items !== requestItems) return;

      dispatch(
        markPushSettled({
          targetKey,
          entries: selected.map((i, k) => ({
            index: i,
            itemState: (results[k].success
              ? { status: "pushed" }
              : { status: "error", error: results[k].error ?? undefined }) as ItemPushState,
          })),
        }),
      );
    } catch (err) {
      if (items !== requestItems) return;
      const message = typeof err === "string" ? err : ERROR_MESSAGES.unknownError;
      dispatch(
        markPushSettled({
          targetKey,
          entries: selected.map((i) => ({
            index: i,
            itemState: { status: "error", error: message },
          })),
        }),
      );
    }
  };

  return (
    <ResultsPanel
      status={status}
      meetingTitle={meetingTitle}
      onMeetingTitleChange={(title) => dispatch(setMeetingTitle(title))}
      onTasklistSelected={(tasklist) => dispatch(selectTasklist(tasklist))}
      taskList={tasklists}
      selectedTaskListOption={selectedTaskListOption}
      items={items}
      selected={selected}
      onToggleSelected={(index) => dispatch(toggleSelected(index))}
      pushStatusByIndex={currentPushStatusByIndex}
      isPushing={isPushing}
      googleConnected={googleConnected}
      onPushSelected={onPushSelected}
    />
  );
}
