import { useMemo } from "react";

import HeaderContainer from "@/containers/HeaderContainer";
import NotesContainer from "@/containers/NotesContainer";
import ResultsContainer from "@/containers/ResultsContainer";
import { useExtractActionItemsMutation } from "@/services/extractApi";
import { usePushActionItemsToTasksMutation } from "@/services/taskApi";
import type { Status } from "@/types";

import { Content, Root } from "./HomePage.styles";

/**
 * The app's only page today: owns the two API calls (extract, push-to-tasks)
 * — the one thing genuinely shared between the notes and results sections —
 * and derives the primitives both containers need from them. Everything
 * else (submitting notes, resetting on sample-load, meeting title,
 * selection, push status) is business logic owned by `NotesContainer`/
 * `ResultsContainer`; this page has none of its own.
 */
export default function HomePage() {
  const [extractActionItems, extractResult] = useExtractActionItemsMutation();
  const [pushActionItemsToTasks, pushResult] = usePushActionItemsToTasksMutation();

  const status: Status = extractResult.isLoading
    ? "loading"
    : extractResult.isSuccess
      ? "done"
      : "idle";
  // extractApi's transformErrorResponse always returns a string at runtime,
  // but this RTK Query version doesn't propagate that through to the hook's
  // inferred `.error` type — cast to the type we know it actually is.
  const error = (extractResult.error as string | undefined) ?? null;
  const items = useMemo(() => extractResult.data?.items ?? [], [extractResult.data]);

  return (
    <Root>
      <HeaderContainer />
      <Content>
        <NotesContainer
          status={status}
          error={error}
          extractActionItems={extractActionItems}
          resetExtractResult={extractResult.reset}
        />
        <ResultsContainer
          status={status}
          items={items}
          pushActionItemsToTasks={pushActionItemsToTasks}
          isPushing={pushResult.isLoading}
        />
      </Content>
    </Root>
  );
}
