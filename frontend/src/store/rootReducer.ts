import { combineReducers } from "@reduxjs/toolkit";

import { meetingReducer } from "@/features/meeting";
import { pushReducer } from "@/features/push";
import { baseApi } from "@/services/baseApi";

export const rootReducer = combineReducers({
  meeting: meetingReducer,
  push: pushReducer,
  [baseApi.reducerPath]: baseApi.reducer,
});

export type RootState = ReturnType<typeof rootReducer>;
