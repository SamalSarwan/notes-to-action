/**
 * Registers window-level listeners for errors React's error boundaries
 * can't catch on their own: errors thrown in event handlers, timers, and
 * unhandled promise rejections (React boundaries only catch errors thrown
 * during rendering/lifecycle methods). Logs them — there's no telemetry
 * backend for this personal tool, so logging is the whole "handling."
 */
export function registerGlobalErrorHandlers(): void {
  window.addEventListener("error", (event) => {
    console.error("Uncaught error:", event.error ?? event.message);
  });

  window.addEventListener("unhandledrejection", (event) => {
    console.error("Unhandled promise rejection:", event.reason);
  });
}
