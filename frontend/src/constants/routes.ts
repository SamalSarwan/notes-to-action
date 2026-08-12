/** Backend API route paths. */
export const API_ROUTES = {
  extractActionItems: "/api/extract",
  pushToTasks: "/api/push-to-tasks",
  taskLists: "/api/task-lists",
  // Used both as a real browser navigation target (GET, connect) and as the
  // DELETE mutation's url (disconnect) — see services/authApi.
  googleAuth: "/api/auth/google",
  googleAuthStatus: "/api/auth/google/status",
} as const;
