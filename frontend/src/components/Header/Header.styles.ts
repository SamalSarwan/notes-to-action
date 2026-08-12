import { Box, Typography } from "@mui/material";
import { styled } from "@mui/material/styles";

export const Nav = styled(Box)(({ theme }) => ({
  display: "flex",
  alignItems: "center",
  gap: theme.spacing(4),
  padding: `${theme.spacing(3)} ${theme.spacing(4)}`,
  borderBottom: `2px solid ${theme.palette.divider}`,
}));

export const Brand = styled(Typography)({
  marginRight: "auto",
  fontSize: 18,
  fontWeight: 800,
});

export const GoogleAuthGroup = styled(Box)(({ theme }) => ({
  display: "flex",
  alignItems: "center",
  gap: theme.spacing(2),
}));
