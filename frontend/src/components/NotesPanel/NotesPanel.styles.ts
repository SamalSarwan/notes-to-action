import { Box, Stack, Typography } from "@mui/material";
import { styled } from "@mui/material/styles";

export const Panel = styled(Box)(({ theme }) => ({
  paddingRight: theme.spacing(8),
  [theme.breakpoints.up("md")]: {
    borderRight: `2px solid ${theme.palette.divider}`,
  },
}));

// Cast needed because MUI v9's styled() drops the `component` prop from
// Typography's exposed type when wrapping it — a typing gap, not a runtime
// one: `component` still flows through and Typography still honors it.
export const Label = styled(Typography)(({ theme }) => ({
  fontWeight: 800,
  letterSpacing: "0.08em",
  textTransform: "uppercase",
  marginBottom: theme.spacing(2),
})) as typeof Typography;

export const Description = styled(Typography)(({ theme }) => ({
  marginBottom: theme.spacing(4),
}));

export const ActionRow = styled(Stack)(({ theme }) => ({
  alignItems: "center",
  marginTop: theme.spacing(3),
}));

export const ErrorText = styled(Typography)(({ theme }) => ({
  marginTop: theme.spacing(2),
}));
