import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import axios from "axios";
const API_BASE = "http://localhost:8000";

export const fetchHcps = createAsyncThunk("crm/fetchHcps", async () => (await axios.get(`${API_BASE}/hcps`)).data);
export const createHcp = createAsyncThunk("crm/createHcp", async (payload) => (await axios.post(`${API_BASE}/hcps`, payload)).data);
export const createInteraction = createAsyncThunk("crm/createInteraction", async (payload) => (await axios.post(`${API_BASE}/interactions`, payload)).data);
export const sendChatMessage = createAsyncThunk("crm/sendChatMessage", async ({ message, hcp_id }) => {
  const res = await axios.post(`${API_BASE}/agent/chat`, { message, hcp_id });
  return { userMessage: message, assistantMessage: res.data.answer, extractedHcpData: res.data.extracted_hcp_data };
});

const crmSlice = createSlice({
  name: "crm", initialState: { hcps: [], selectedHcpId: null, messages: [], loading: false, error: null, draftHcp: { first_name: '', last_name: '', address: '', pincode: '', hospital: '' } },
  reducers: {
    selectHcp: (state, action) => { state.selectedHcpId = action.payload; },
    addUserMessage: (state, action) => { state.messages.push({ role: "user", content: action.payload }); },
    updateDraftHcp: (state, action) => { state.draftHcp = { ...state.draftHcp, ...action.payload }; },
    clearDraftHcp: (state) => { state.draftHcp = { first_name: '', last_name: '', address: '', pincode: '', hospital: '' }; }
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchHcps.fulfilled, (state, action) => { state.hcps = action.payload; })
      .addCase(createHcp.fulfilled, (state, action) => { state.hcps.unshift(action.payload); state.selectedHcpId = action.payload.id; })
      .addCase(sendChatMessage.pending, (state) => { state.loading = true; })
      .addCase(sendChatMessage.fulfilled, (state, action) => { 
        state.loading = false; 
        state.messages.push({ role: "assistant", content: action.payload.assistantMessage }); 
        if (action.payload.extractedHcpData) {
          state.draftHcp = { ...state.draftHcp, ...action.payload.extractedHcpData };
        }
      })
      .addCase(sendChatMessage.rejected, (state, action) => { state.loading = false; state.error = action.error.message; });
  }
});
export const { selectHcp, addUserMessage, updateDraftHcp, clearDraftHcp } = crmSlice.actions;
export default crmSlice.reducer;