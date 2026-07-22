import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { api } from '../api/client';

export const fetchComplaints = createAsyncThunk(
  'complaints/fetchAll',
  async (filters = {}) => api.listComplaints(filters)
);

export const fetchComplaintById = createAsyncThunk(
  'complaints/fetchOne',
  async (id) => api.getComplaint(id)
);

export const createComplaint = createAsyncThunk(
  'complaints/create',
  async (payload) => api.createComplaint(payload)
);

export const uploadComplaint = createAsyncThunk(
  'complaints/upload',
  async (file) => api.uploadComplaint(file)
);

export const updateComplaint = createAsyncThunk(
  'complaints/update',
  async ({ id, payload }) => api.updateComplaint(id, payload)
);

export const analyzeComplaint = createAsyncThunk(
  'complaints/analyze',
  async (id) => {
    const analysis = await api.analyzeComplaint(id);
    return { id, analysis };
  }
);

const complaintsSlice = createSlice({
  name: 'complaints',
  initialState: {
    items: [],
    current: null,
    status: 'idle',        // list loading status
    analyzeStatus: 'idle',
    error: null,
  },
  reducers: {
    clearCurrent(state) {
      state.current = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchComplaints.pending, (state) => { state.status = 'loading'; })
      .addCase(fetchComplaints.fulfilled, (state, action) => {
        state.status = 'succeeded';
        state.items = action.payload;
      })
      .addCase(fetchComplaints.rejected, (state, action) => {
        state.status = 'failed';
        state.error = action.error.message;
      })
      .addCase(fetchComplaintById.fulfilled, (state, action) => {
        state.current = action.payload;
      })
      .addCase(createComplaint.fulfilled, (state, action) => {
        state.current = action.payload;
      })
      .addCase(uploadComplaint.fulfilled, (state, action) => {
        state.current = action.payload;
      })
      .addCase(updateComplaint.fulfilled, (state, action) => {
        state.current = action.payload;
      })
      .addCase(analyzeComplaint.pending, (state) => { state.analyzeStatus = 'loading'; })
      .addCase(analyzeComplaint.fulfilled, (state, action) => {
        state.analyzeStatus = 'succeeded';
        if (state.current && state.current.id === action.payload.id) {
          state.current.analysis = action.payload.analysis;
          state.current.risk_level = action.payload.analysis.risk_level;
        }
      })
      .addCase(analyzeComplaint.rejected, (state, action) => {
        state.analyzeStatus = 'failed';
        state.error = action.error.message;
      });
  },
});

export const { clearCurrent } = complaintsSlice.actions;
export default complaintsSlice.reducer;
