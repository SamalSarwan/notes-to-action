import { Typography } from "@mui/material";

import { NAV_TEXT } from "@/constants/messages";

import { Brand, Nav } from "./Header.styles";

/** Top navigation bar: brand mark and a one-line description of the tool. */
export default function Header() {
  return (
    <Nav as="nav">
      <Brand variant="h6">{NAV_TEXT.brand}</Brand>
      <Typography variant="body2" color="text.secondary">
        {NAV_TEXT.subtitle}
      </Typography>
    </Nav>
  );
}
