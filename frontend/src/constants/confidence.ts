import type { Confidence } from "@/types";

/**
 * Colors for each confidence level's tag (Tailwind green-800 / orange-600 /
 * red-800 — kept as literal hex since this is a one-off semantic mapping,
 * not part of the shared theme palette).
 */
export const CONFIDENCE_COLORS: Record<Confidence, string> = {
  low: "#166534",
  medium: "#ea580c",
  high: "#991b1b",
};
