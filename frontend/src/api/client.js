const API_BASE = (import.meta.env.VITE_API_BASE_URL || "/api").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message, status, code = null, details = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

async function parseErrorResponse(response) {
  let payload = null;
  try {
    payload = await response.json();
  } catch {
    return new ApiError(
      `Request failed with status ${response.status}`,
      response.status
    );
  }

  const detail = payload?.detail;
  if (typeof detail === "string") {
    return new ApiError(detail, response.status);
  }
  if (detail && typeof detail === "object") {
    return new ApiError(
      detail.message || "Service unavailable.",
      response.status,
      detail.code || null,
      detail
    );
  }
  return new ApiError(
    `Request failed with status ${response.status}`,
    response.status
  );
}

export async function fetchHealth() {
  const response = await fetch(`${API_BASE}/health`);
  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json();
}

export async function predictImage(file) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE}/predict`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json();
}

export async function fetchHistory(limit = 100, offset = 0) {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });
  const response = await fetch(`${API_BASE}/history?${params.toString()}`);
  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json();
}

export async function fetchHistoryRecord(id) {
  const response = await fetch(`${API_BASE}/history/${encodeURIComponent(id)}`);
  if (!response.ok) {
    throw await parseErrorResponse(response);
  }
  return response.json();
}
