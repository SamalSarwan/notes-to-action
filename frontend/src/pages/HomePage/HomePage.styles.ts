import { Box } from "@mui/material";
import { styled } from "@mui/material/styles";

export const Root = styled(Box)({
  minHeight: "100vh",
});

export const Content = styled(Box)(({ theme }) => ({
  maxWidth: 1160,
  margin: "0 auto",
  padding: `${theme.spacing(6)} ${theme.spacing(5)}`,
  display: 'flex',
  flexDirection: 'column',
  gap: theme.spacing(8),
  [theme.breakpoints.up("md")]: {
    display: "grid",
    gridTemplateColumns: "1fr 1fr",
    gap: theme.spacing(8),
    padding: `${theme.spacing(8)} ${theme.spacing(5)}`,
  }
}));
