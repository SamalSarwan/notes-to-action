import { Button, Typography } from "@mui/material";

import { ERROR_BOUNDARY_TEXT } from "@/constants/messages";

import { Container, Title } from "./ErrorFallback.styles";

/**
 * The "something went wrong, reload" screen shared by every error-catching
 * mechanism in the app — React's own {@link ErrorBoundary} for render/lifecycle
 * errors outside the router, and the router's `errorElement` for errors thrown
 * while rendering a route (which React's error boundaries never see, since
 * React Router's data router catches those itself before they can bubble out).
 */
export default function ErrorFallback() {
  return (
    <Container direction="column" spacing={3}>
      <Title variant="h5">{ERROR_BOUNDARY_TEXT.title}</Title>
      <Typography variant="body2" color="text.secondary">
        {ERROR_BOUNDARY_TEXT.description}
      </Typography>
      <Button variant="contained" onClick={() => window.location.reload()}>
        {ERROR_BOUNDARY_TEXT.reloadButton}
      </Button>
    </Container>
  );
}
