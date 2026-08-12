import { Stack, Typography } from "@mui/material";
import { styled } from "@mui/material/styles";

export const Container = styled(Stack)(({ theme }) => ({
  alignItems: "center",
  justifyContent: "center",
  minHeight: "100vh",
  padding: theme.spacing(4),
  textAlign: "center",
}));

export const Title = styled(Typography)({
  fontWeight: 800,
});
