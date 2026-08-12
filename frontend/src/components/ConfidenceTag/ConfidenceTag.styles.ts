import { Chip } from "@mui/material";
import { styled } from "@mui/material/styles";

import { CONFIDENCE_COLORS } from "@/constants/confidence";
import type { Confidence } from "@/types";

export const Tag = styled(Chip, {
  shouldForwardProp: (prop) => prop !== "confidence",
})<{ confidence: Confidence }>(({ confidence }) => ({
  borderColor: CONFIDENCE_COLORS[confidence],
  color: CONFIDENCE_COLORS[confidence],
  fontSize: 11,
  height: "auto",
  padding: "2px 4px",
}));
