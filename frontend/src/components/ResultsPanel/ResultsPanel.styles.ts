import { Stack, Typography } from "@mui/material";
import { styled } from "@mui/material/styles";

export const TitleRow = styled(Stack)(({ theme }) => ({
  justifyContent: "space-between",
  alignItems: "baseline",
  marginBottom: theme.spacing(2),
}));

// Cast needed because MUI v9's styled() drops the `component` prop from
// Typography's exposed type when wrapping it — a typing gap, not a runtime
// one: `component` still flows through and Typography still honors it.
export const Label = styled(Typography)({
  fontWeight: 800,
  letterSpacing: "0.08em",
  textTransform: "uppercase",
}) as typeof Typography;

export const List = styled(Stack)({});

export const ActionListContainer = styled(Stack)({
  
});
