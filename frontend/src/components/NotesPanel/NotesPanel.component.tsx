import { Button, TextField } from "@mui/material";
import { useState } from "react";

import { NOTES_PANEL_TEXT } from "@/constants/messages";
import { SAMPLE_NOTES } from "@/data/sampleNotes";
import { getConvertButtonLabel } from "@/utils/status";

import { ActionRow, Description, ErrorText, Label, Panel } from "./NotesPanel.styles";
import type { NotesPanelProps } from "./NotesPanel.types";

/** Left-hand panel: paste meeting notes, convert them, or load a sample. */
export default function NotesPanel({ status, error, onConvert, onFillSample }: NotesPanelProps) {
  const [notes, setNotes] = useState("");
  const convertDisabled = !notes.trim() || status === "loading";

  const handleFillSample = () => {
    setNotes(SAMPLE_NOTES);
    onFillSample();
  };

  return (
    <Panel>
      <Label component="h6" variant="caption">
        {NOTES_PANEL_TEXT.sectionLabel}
      </Label>
      <Description variant="body2" color="text.secondary">
        {NOTES_PANEL_TEXT.description}
      </Description>
      <TextField
        label={NOTES_PANEL_TEXT.fieldLabel}
        placeholder={NOTES_PANEL_TEXT.placeholder}
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
        fullWidth
        multiline
        minRows={14}
      />
      <ActionRow direction="row" spacing={2}>
        <Button variant="contained" onClick={() => onConvert(notes)} disabled={convertDisabled}>
          {getConvertButtonLabel(status)}
        </Button>
        <Button variant="text" onClick={handleFillSample}>
          {NOTES_PANEL_TEXT.sampleButton}
        </Button>
      </ActionRow>
      {error && (
        <ErrorText variant="body2" color="error">
          {error}
        </ErrorText>
      )}
    </Panel>
  );
}
