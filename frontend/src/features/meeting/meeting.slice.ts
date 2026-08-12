import { createSlice, type PayloadAction } from "@reduxjs/toolkit";

import { extractApi } from "@/services/extractApi";

import type { MeetingState, SelectedTasklist } from "./meeting.types";

const initialState: MeetingState = { title: "", selectedTasklistId: null };

const meetingSlice = createSlice({
  name: "meeting",
  initialState,
  reducers: {
    // Free-text typing: sets the title, and clears any previously selected
    // existing list — typing invalidates that selection.
    setMeetingTitle(state, action: PayloadAction<string>) {
      state.title = action.payload;
      state.selectedTasklistId = null;
    },
    // Picking an existing list from the autocomplete: title + id move together.
    selectTasklist(state, action: PayloadAction<SelectedTasklist>) {
      state.title = action.payload.title;
      state.selectedTasklistId = action.payload.id;
    },
    resetMeetingTitle(state) {
      state.title = "";
      state.selectedTasklistId = null;
    },
  },
  extraReducers: (builder) => {
    // Auto-populate the title whenever a new extraction succeeds. Edits
    // after that go through setMeetingTitle and are never overwritten.
    builder.addMatcher(extractApi.endpoints.extractActionItems.matchFulfilled, (state, action) => {
      state.title = action.payload.meetingTitle;
      state.selectedTasklistId = null;
    });
  },
});

export const { setMeetingTitle, selectTasklist, resetMeetingTitle } = meetingSlice.actions;
export const meetingReducer = meetingSlice.reducer;
