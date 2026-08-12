/** Props for {@link Header} — the top navigation bar. */
export interface HeaderProps {
  /** Whether the backend currently holds a valid Google credential. */
  connected: boolean;
  /** The connected Google account's display name, if available (best-effort — may be null even when connected). */
  name: string | null;
  /** The connected Google account's email address, if available. */
  email: string | null;
  /** The connected Google account's profile photo URL, if available. */
  picture: string | null;
  /** True while the connection status or a disconnect request is in flight. */
  isLoading: boolean;
  /** True if the last Google connect attempt failed (surfaced via the OAuth callback redirect). */
  showConnectError: boolean;
  /** Starts the Google OAuth flow — a real browser navigation, not an API call. */
  onConnect: () => void;
  /** Disconnects the currently-connected Google account. */
  onDisconnect: () => void;
}
