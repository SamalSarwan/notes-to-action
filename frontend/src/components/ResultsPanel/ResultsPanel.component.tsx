import { Autocomplete, Box, Button, Divider, TextField, Typography } from "@mui/material";
import { Fragment } from "react";

import ActionItemRow from "@/components/ActionItemRow";
import { GOOGLE_AUTH_TEXT, PUSH_TO_TASKS_TEXT, RESULTS_PANEL_TEXT } from "@/constants/messages";

import { ActionListContainer, Label, List, TitleRow } from "./ResultsPanel.styles";
import type { ResultsPanelProps } from "./ResultsPanel.types";

/** Right-hand panel: idle, loading, empty, and populated states for extraction results. */
export default function ResultsPanel({
  status,
  meetingTitle,
  onMeetingTitleChange,
  onTasklistSelected,
  taskList,
  selectedTaskListOption,
  items,
  selected,
  onToggleSelected,
  pushStatusByIndex,
  isPushing,
  googleConnected,
  onPushSelected,
}: ResultsPanelProps) {
  return (
    <Box>
      <TitleRow direction="row">
        <Label component="h6" variant="caption">
          {RESULTS_PANEL_TEXT.sectionLabel}
        </Label>
        {status === "done" && (
          <Label variant="body2" color="text.secondary">
            {items.length} {RESULTS_PANEL_TEXT.countSuffix}
          </Label>
        )}
      </TitleRow>

      {status === "done" && (
        <Autocomplete
          freeSolo
          disablePortal
          options={taskList ?? []}
          getOptionLabel={(option) => (typeof option === "string" ? option : option.title)}
          isOptionEqualToValue={(option, val) => typeof val !== "string" && option.id === val.id}
          value={selectedTaskListOption}
          inputValue={meetingTitle}
          onInputChange={(_event, value, reason) => {
            // "input"/"clear" are genuine user edits — update the free-text
            // title. "reset" is MUI syncing the displayed text right after
            // an option is picked (onChange already handles that below) —
            // acting on it here would immediately clobber the just-set
            // selectedTasklistId back to null.
            if (reason === "input" || reason === "clear") onMeetingTitleChange(value);
          }}
          onChange={(_event, value) => {
            if (value && typeof value !== "string") onTasklistSelected(value);
          }}
          renderInput={(params) => (
            <TextField
              {...params}
              label="Task list (pick existing, or type a name to create one)"
              required
            />
          )}
        />
      )}

      {status === "idle" && (
        <Typography variant="body2" color="text.secondary">
          {RESULTS_PANEL_TEXT.idle}
        </Typography>
      )}

      {status === "loading" && (
        <Typography variant="body2" color="error">
          {RESULTS_PANEL_TEXT.loading}
        </Typography>
      )}

      {status === "done" &&
        (items.length > 0 ? (
          <ActionListContainer>
            <List direction="column">
              {items.map((item, i) => (
                <Fragment key={i}>
                  <ActionItemRow
                    item={item}
                    selected={selected.includes(i)}
                    onToggleSelected={() => onToggleSelected(i)}
                    pushState={pushStatusByIndex[i]}
                  />
                  {i !== items.length - 1 && <Divider />}
                </Fragment>
              ))}
            </List>
            <Button
              variant="contained"
              size="small"
              disabled={selected.length === 0 || isPushing || !meetingTitle || !googleConnected}
              onClick={onPushSelected}
            >
              {isPushing
                ? PUSH_TO_TASKS_TEXT.pushButtonPushing
                : `${PUSH_TO_TASKS_TEXT.pushButton} (${selected.length})`}
            </Button>
            {!googleConnected && (
              <Typography variant="body2" color="text.secondary">
                {GOOGLE_AUTH_TEXT.pushRequiresConnection}
              </Typography>
            )}
          </ActionListContainer>
        ) : (
          <Typography variant="body2" color="text.secondary">
            {RESULTS_PANEL_TEXT.empty}
          </Typography>
        ))}
    </Box>
  );
}
