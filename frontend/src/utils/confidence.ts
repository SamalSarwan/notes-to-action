import type { Confidence } from "@/types";

/**
 * Formats a confidence level into a human-readable tag label.
 * @param confidence - The confidence level to format.
 * @returns e.g. "Low confidence" for `"low"`.
 */
export function getConfidenceLabel(confidence: Confidence): string {
  return `${confidence.charAt(0).toUpperCase()}${confidence.slice(1)} confidence`;
}
