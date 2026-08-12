import { createSlice, type PayloadAction } from "@reduxjs/toolkit";

import { extractApi } from "@/services/extractApi";

import type { PushSettledEntry, PushState, PushTargetKey } from "./push.types";

const initialState: PushState = { selected: [], pushStatusByIndex: {} };

const pushSlice = createSlice({
  name: "push",
  initialState,
  reducers: {
    toggleSelected(state, action: PayloadAction<number>) {
      const i = action.payload;
      const pos = state.selected.indexOf(i);
      if (pos === -1) state.selected.push(i);
      else state.selected.splice(pos, 1);
    },
    markPushing(state, action: PayloadAction<{ indices: number[]; targetKey: PushTargetKey }>) {
      const { indices, targetKey } = action.payload;
      for (const i of indices) {
        state.pushStatusByIndex[i] ??= {};
        state.pushStatusByIndex[i][targetKey] = { status: "pushing" };
      }
    },
    markPushSettled(state, action: PayloadAction<{ entries: PushSettledEntry[]; targetKey: PushTargetKey }>) {
      const { entries, targetKey } = action.payload;
      const pushed = new Set<number>();
      for (const { index, itemState } of entries) {
        state.pushStatusByIndex[index] ??= {};
        state.pushStatusByIndex[index][targetKey] = itemState;
        if (itemState.status === "pushed") pushed.add(index);
      }
      // Auto-deselect successes so re-clicking "push selected" only retries
      // failures, instead of creating duplicate Google Tasks.
      if (pushed.size > 0) state.selected = state.selected.filter((i) => !pushed.has(i));
    },
    resetPush(state) {
      state.selected = [];
      state.pushStatusByIndex = {};
    },
  },
  extraReducers: (builder) => {
    // A fresh extraction invalidates any selection/push status left over
    // from the previous item list.
    builder.addMatcher(extractApi.endpoints.extractActionItems.matchFulfilled, (state) => {
      state.selected = [];
      state.pushStatusByIndex = {};
    });
  },
});

export const { toggleSelected, markPushing, markPushSettled, resetPush } = pushSlice.actions;
export const pushReducer = pushSlice.reducer;
