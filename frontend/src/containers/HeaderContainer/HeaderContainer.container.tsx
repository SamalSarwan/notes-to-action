import { useEffect, useState } from "react";

import Header from "@/components/Header";
import { API_ROUTES } from "@/constants/routes";
import { useDisconnectGoogleMutation, useGetGoogleAuthStatusQuery } from "@/services/authApi";

/**
 * Owns the Google connection status/disconnect mutation and the one piece of
 * page-load logic tied to it: the OAuth callback redirects back here with
 * `?google=error` on failure (success is silent — the status query below
 * already reflects reality on mount). Renders the presentational `Header`.
 */
export default function HeaderContainer() {
  const { data: authStatus, isLoading: isStatusLoading } = useGetGoogleAuthStatusQuery();
  const [disconnectGoogle, { isLoading: isDisconnecting }] = useDisconnectGoogleMutation();
  const [showConnectError] = useState(
    () => new URLSearchParams(window.location.search).get("google") === "error",
  );

  // Strips the ?google=error marker from the URL once it's been read into
  // state above — a DOM/history side effect, not a React state update, so
  // it belongs in an effect even though the value it reads doesn't change.
  useEffect(() => {
    if (!showConnectError) return;
    const params = new URLSearchParams(window.location.search);
    params.delete("google");
    const query = params.toString();
    window.history.replaceState(null, "", window.location.pathname + (query ? `?${query}` : ""));
  }, [showConnectError]);

  return (
    <Header
      connected={authStatus?.connected ?? false}
      name={authStatus?.name ?? null}
      email={authStatus?.email ?? null}
      picture={authStatus?.picture ?? null}
      isLoading={isStatusLoading || isDisconnecting}
      showConnectError={showConnectError}
      onConnect={() => {
        window.location.href = API_ROUTES.googleAuth;
      }}
      onDisconnect={() => void disconnectGoogle()}
    />
  );
}
