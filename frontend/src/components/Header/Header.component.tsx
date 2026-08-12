import { Avatar, Box, Button, Chip, Divider, IconButton, Popover, Typography } from "@mui/material";
import { useState, type MouseEvent } from "react";

import { GOOGLE_AUTH_TEXT, NAV_TEXT } from "@/constants/messages";

import {
  AccountCard,
  AccountFooter,
  AccountHeader,
  Brand,
  GoogleAuthGroup,
  Nav,
} from "./Header.styles";
import type { HeaderProps } from "./Header.types";

/** Top navigation bar: brand mark and the Google connection control. */
export default function Header({
  connected,
  name,
  email,
  picture,
  isLoading,
  showConnectError,
  onConnect,
  onDisconnect,
}: HeaderProps) {
  const [anchorEl, setAnchorEl] = useState<HTMLElement | null>(null);

  return (
    <Nav as="nav">
      <Brand variant="h6">{NAV_TEXT.brand}</Brand>
      <GoogleAuthGroup>
        {showConnectError && (
          <Typography variant="body2" color="error">
            {GOOGLE_AUTH_TEXT.connectError}
          </Typography>
        )}
        {connected ? (
          <>
            <IconButton
              size="small"
              aria-label={GOOGLE_AUTH_TEXT.accountMenuLabel}
              onClick={(event: MouseEvent<HTMLElement>) => setAnchorEl(event.currentTarget)}
            >
              <Avatar
                src={picture ?? undefined}
                alt={name ?? GOOGLE_AUTH_TEXT.connectedLabel}
                sx={{ width: 28, height: 28 }}
              >
                {!picture && name ? name[0] : null}
              </Avatar>
            </IconButton>
            <Popover
              anchorEl={anchorEl}
              open={Boolean(anchorEl)}
              onClose={() => setAnchorEl(null)}
              anchorOrigin={{ vertical: "bottom", horizontal: "right" }}
              transformOrigin={{ vertical: "top", horizontal: "right" }}
              slotProps={{ paper: { sx: { mt: 1 } } }}
            >
              <AccountCard>
                <AccountHeader>
                  <Avatar
                    src={picture ?? undefined}
                    alt={name ?? GOOGLE_AUTH_TEXT.connectedLabel}
                    sx={{ width: 56, height: 56 }}
                  >
                    {!picture && name ? name[0] : null}
                  </Avatar>
                  <Box>
                    <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                      {name ?? GOOGLE_AUTH_TEXT.connectedLabel}
                    </Typography>
                    {email && (
                      <Typography variant="body2" color="text.secondary">
                        {email}
                      </Typography>
                    )}
                  </Box>
                </AccountHeader>
                <AccountFooter>
                  <Button
                    size="small"
                    color="error"
                    variant="contained"
                    disabled={isLoading}
                    onClick={() => {
                      setAnchorEl(null);
                      onDisconnect();
                    }}
                  >
                    {GOOGLE_AUTH_TEXT.logoutButton}
                  </Button>
                </AccountFooter>
              </AccountCard>
            </Popover>
          </>
        ) : (
          <>
            <Chip size="small" label={GOOGLE_AUTH_TEXT.notConnectedLabel} color="default" />
            <Button size="small" variant="outlined" disabled={isLoading} onClick={onConnect}>
              {GOOGLE_AUTH_TEXT.connectButton}
            </Button>
          </>
        )}
      </GoogleAuthGroup>
    </Nav>
  );
}
