import { Button, Chip, Typography } from "@mui/material";

import { GOOGLE_AUTH_TEXT, NAV_TEXT } from "@/constants/messages";

import { Brand, GoogleAuthGroup, Nav } from "./Header.styles";
import type { HeaderProps } from "./Header.types";

/** Top navigation bar: brand mark, a one-line description, and the Google connection control. */
export default function Header({
  connected,
  isLoading,
  showConnectError,
  onConnect,
  onDisconnect,
}: HeaderProps) {
  return (
    <Nav as="nav">
      <Brand variant="h6">{NAV_TEXT.brand}</Brand>
      <Typography variant="body2" color="text.secondary">
        {NAV_TEXT.subtitle}
      </Typography>
      <GoogleAuthGroup>
        {showConnectError && (
          <Typography variant="body2" color="error">
            {GOOGLE_AUTH_TEXT.connectError}
          </Typography>
        )}
        <Chip
          size="small"
          label={connected ? GOOGLE_AUTH_TEXT.connectedLabel : GOOGLE_AUTH_TEXT.notConnectedLabel}
          color={connected ? "success" : "default"}
        />
        <Button
          size="small"
          variant="outlined"
          disabled={isLoading}
          onClick={connected ? onDisconnect : onConnect}
        >
          {connected ? GOOGLE_AUTH_TEXT.disconnectButton : GOOGLE_AUTH_TEXT.connectButton}
        </Button>
      </GoogleAuthGroup>
    </Nav>
  );
}
