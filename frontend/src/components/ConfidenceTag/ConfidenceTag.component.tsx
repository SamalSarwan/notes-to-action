import { getConfidenceLabel } from "@/utils/confidence";

import { Tag } from "./ConfidenceTag.styles";
import type { ConfidenceTagProps } from "./ConfidenceTag.types";

/** Colored chip showing an action item's extraction confidence. */
export default function ConfidenceTag({ confidence }: ConfidenceTagProps) {
  return <Tag variant="outlined" label={getConfidenceLabel(confidence)} confidence={confidence} />;
}
