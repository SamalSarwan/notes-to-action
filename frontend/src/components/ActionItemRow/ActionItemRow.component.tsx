import { Checkbox, Typography } from "@mui/material";

import ConfidenceTag from "@/components/ConfidenceTag";
import { ACTION_ITEM_TEXT } from "@/constants/messages";
import { getPushStatusColor, getPushStatusLabel } from "@/utils/pushStatus";

import { CheckboxAndTitle, Meta, Row, TaskTitle, TopLine } from "./ActionItemRow.styles";
import type { ActionItemRowProps } from "./ActionItemRow.types";

/** A single extracted action item: task, confidence tag, owner, and deadline. */
export default function ActionItemRow({ item, selected, onToggleSelected, pushState }: ActionItemRowProps) {
  return (
    <Row direction="column" spacing={1}>
      <TopLine direction="row" spacing={2}>
        <CheckboxAndTitle direction="row" spacing={1}>
          <Checkbox checked={selected} onChange={onToggleSelected} size="small" disabled={pushState?.status === "pushed"} />
          <TaskTitle variant="subtitle1">{item.task}</TaskTitle>
        </CheckboxAndTitle>
        <ConfidenceTag confidence={item.confidence} />
      </TopLine>
      <Meta direction="row" spacing={4}>
        <Typography variant="caption" color="text.secondary">
          {item.owner}
        </Typography>
        <Typography variant="caption" color="text.secondary">
          {item.deadline ?? ACTION_ITEM_TEXT.noDeadline}
        </Typography>
        {pushState && (
          <Typography variant="caption" color={getPushStatusColor(pushState)}>
            {getPushStatusLabel(pushState)}
          </Typography>
        )}
      </Meta>
    </Row>
  );
}
