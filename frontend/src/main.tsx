import { CssBaseline, ThemeProvider } from "@mui/material";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { Provider } from "react-redux";
import { RouterProvider } from "react-router-dom";

import ErrorBoundary from "@/components/ErrorBoundary";
import { store } from "@/store/store";
import { registerGlobalErrorHandlers } from "@/utils/globalErrorHandlers";

import { router } from "./router";
import { theme } from "./theme";

import "./index.css";

registerGlobalErrorHandlers();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <Provider store={store}>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <ErrorBoundary>
          <RouterProvider router={router} />
        </ErrorBoundary>
      </ThemeProvider>
    </Provider>
  </StrictMode>,
);
