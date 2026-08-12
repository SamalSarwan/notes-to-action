import { createTheme } from "@mui/material/styles";

/** MUI theme carrying the app's palette, typography, and spacing scale. */
export const theme = createTheme({
  // Matches the design's own 4px-per-step scale, so theme.spacing(N) lines
  // up with the original space-N tokens (spacing(8) === 32px, not MUI's
  // default 64px).
  spacing: 4,
  shape: {
    borderRadius: 8,
  },
  palette: {
    background: {
      default: "#f3f2f2",
    },
    text: {
      primary: "#201e1d",
    },
    divider: "rgba(32, 30, 29, 0.4)",
    primary: {
      main: "#ec3013",
      dark: "#ae1800",
    },
  },
  typography: {
    fontFamily: '"Archivo", system-ui, sans-serif',
  },
});
