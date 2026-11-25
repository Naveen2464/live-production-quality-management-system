const API_BASE = '/api/v1';

// -------------------------------------------------------------
// AUTHENTICATION & TOKEN MANAGEMENT
// -------------------------------------------------------------
export function getAuthToken() {
  return localStorage.getItem('nidec_auth_token') || sessionStorage.getItem('nidec_auth_token') || '';
}

export function setAuthToken(token, persist = true) {
  if (persist) {
    localStorage.setItem('nidec_auth_token', token);
  } else {
    sessionStorage.setItem('nidec_auth_token', token);
  }
}

export function clearAuthToken() {
  localStorage.removeItem('nidec_auth_token');
  sessionStorage.removeItem('nidec_auth_token');
}

export async function login(username, password) {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password })
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Authentication failed');
  }
  const data = await res.json();
  if (data.access_token) {
    setAuthToken(data.access_token);
  }
  return data;
}

export async function getCurrentUserProfile() {
  return authFetch(`${API_BASE}/auth/me`);
}

async function authFetch(url, options = {}) {
  const token = getAuthToken();
  const headers = { ...options.headers };
  if (token && !headers['Authorization']) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  const res = await fetch(url, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Request failed with status ${res.status}`);
  }
  return res.json();
}

// -------------------------------------------------------------
// MASTER DATA
// -------------------------------------------------------------
export async function getMasterDropdowns() {
  return authFetch(`${API_BASE}/master/dropdowns`);
}

// -------------------------------------------------------------
// PRODUCTION APIS
// -------------------------------------------------------------
export async function getProductionRecords(params = {}) {
  const query = new URLSearchParams();
  Object.keys(params).forEach(k => {
    if (params[k] !== undefined && params[k] !== null && params[k] !== '') {
      query.append(k, params[k]);
    }
  });
  return authFetch(`${API_BASE}/production/?${query.toString()}`);
}

export async function getProductionRecordById(id) {
  return authFetch(`${API_BASE}/production/${id}`);
}

export async function createProductionRecord(payload) {
  return authFetch(`${API_BASE}/production/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
}

export async function updateProductionRecord(id, payload) {
  return authFetch(`${API_BASE}/production/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
}

export async function approveProductionRecord(id, action, supervisorId, rejectionReason = null) {
  return authFetch(`${API_BASE}/production/${id}/approve`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      action,
      supervisor_id: supervisorId,
      rejection_reason: rejectionReason
    })
  });
}

// -------------------------------------------------------------
// QUALITY RECORDS APIS
// -------------------------------------------------------------
export async function createQualityRecord(payload) {
  return authFetch(`${API_BASE}/quality/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
}

export async function getQualityRecords(params = {}) {
  const query = new URLSearchParams();
  Object.keys(params).forEach(k => {
    if (params[k] !== undefined && params[k] !== null && params[k] !== '') {
      query.append(k, params[k]);
    }
  });
  return authFetch(`${API_BASE}/quality/?${query.toString()}`);
}

// -------------------------------------------------------------
// NON-CONFORMANCE (NC) APIS
// -------------------------------------------------------------
export async function createNCRecord(payload) {
  return authFetch(`${API_BASE}/quality/nc`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
}

export async function getNCRecords(params = {}) {
  const query = new URLSearchParams();
  Object.keys(params).forEach(k => {
    if (params[k] !== undefined && params[k] !== null && params[k] !== '') {
      query.append(k, params[k]);
    }
  });
  return authFetch(`${API_BASE}/quality/nc?${query.toString()}`);
}

export async function getNCRecordById(id) {
  return authFetch(`${API_BASE}/quality/nc/${id}`);
}

export async function updateNCRecord(id, payload) {
  return authFetch(`${API_BASE}/quality/nc/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
}

export async function transitionNCStatus(id, targetStatus, userId, userRole, closureNotes = null, rootCause = null, correctiveAction = null) {
  return authFetch(`${API_BASE}/quality/nc/${id}/status`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      target_status: targetStatus,
      user_id: userId,
      user_role: userRole,
      closure_notes: closureNotes,
      root_cause: rootCause,
      corrective_action: correctiveAction
    })
  });
}

// -------------------------------------------------------------
// REWORK APIS
// -------------------------------------------------------------
export async function createReworkRecord(payload) {
  return authFetch(`${API_BASE}/quality/rework`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
}

export async function updateReworkStatus(reworkId, status, verifiedById = null, notes = null) {
  return authFetch(`${API_BASE}/quality/rework/${reworkId}/status`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      rework_status: status,
      verified_by_id: verifiedById,
      notes: notes
    })
  });
}

// -------------------------------------------------------------
// EXCEL DATA MIGRATION APIS
// -------------------------------------------------------------
export async function validateExcelUpload(file, fileType = 'PRODUCTION') {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('file_type', fileType);

  const token = getAuthToken();
  const headers = {};
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}/import/upload`, {
    method: 'POST',
    headers,
    body: formData
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to upload and validate Excel file');
  }
  return res.json();
}

export async function confirmImport(batchId, userId = 1, username = 'admin', role = 'Administrator') {
  return authFetch(`${API_BASE}/import/confirm`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      batch_id: batchId,
      user_id: userId,
      username: username,
      role: role
    })
  });
}

export async function getImportHistory() {
  return authFetch(`${API_BASE}/import/history`);
}

export async function getImportErrors(historyId) {
  return authFetch(`${API_BASE}/import/${historyId}/errors`);
}

export function getImportErrorsDownloadUrl(historyId) {
  return `${API_BASE}/import/${historyId}/errors/download`;
}

export function getProductionExportUrl() {
  return `${API_BASE}/export/production`;
}

export function getQualityExportUrl() {
  return `${API_BASE}/export/quality`;
}

// -------------------------------------------------------------
// OPERATIONAL DASHBOARDS & ANALYTICS (RECHARTS)
// -------------------------------------------------------------
export async function getDashboardSummary() {
  return authFetch(`${API_BASE}/dashboard/summary`);
}

export async function getProductionAnalytics(params = {}) {
  const query = new URLSearchParams();
  Object.keys(params).forEach(k => {
    if (params[k] !== undefined && params[k] !== null && params[k] !== '') {
      query.append(k, params[k]);
    }
  });
  return authFetch(`${API_BASE}/dashboard/production?${query.toString()}`);
}

export async function getQualityAnalytics(params = {}) {
  const query = new URLSearchParams();
  Object.keys(params).forEach(k => {
    if (params[k] !== undefined && params[k] !== null && params[k] !== '') {
      query.append(k, params[k]);
    }
  });
  return authFetch(`${API_BASE}/dashboard/quality?${query.toString()}`);
}

export async function getMachinePerformanceAnalytics() {
  return authFetch(`${API_BASE}/dashboard/machines`);
}
