import { Stack, Typography } from "@mui/material";
import { styled } from "@mui/material/styles";

export const Row = styled(Stack)(({ theme }) => ({
  padding: `${theme.spacing(3)} 0`,
}));

export const TopLine = styled(Stack)({
  alignItems: "center",
  justifyContent: "space-between",
});

export const CheckboxAndTitle = styled(Stack)({
  alignItems: "center",
});

export const TaskTitle = styled(Typography)({
  fontWeight: 700,
});

export const Meta = styled(Stack)({
  alignItems: "center",
});
