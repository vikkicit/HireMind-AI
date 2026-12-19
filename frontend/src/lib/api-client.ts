/**
 * Reusable typed fetch client for communicating with the HireMind AI FastAPI backend.
 *
 * Security notes:
 * - Only reads the public API base URL from NEXT_PUBLIC_API_BASE_URL.
 * - Never stores or logs request bodies, resume contents, or candidate PII.
 * - Does not enforce a short client-side timeout because backend Gemini extraction
 *   processes uploaded resumes sequentially.
 */

const DEFAULT_API_BASE_URL = "http://127.0.0.1:8000";

export class ApiError extends Error {
  public readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

interface ValidationErrorItem {
  msg?: unknown;
  loc?: unknown;
}

function getApiBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  const baseUrl = configured && configured.length > 0 ? configured : DEFAULT_API_BASE_URL;
  return baseUrl.replace(/\/+$/, "");
}

function extractErrorMessage(payload: unknown, fallback: string): string {
  if (typeof payload !== "object" || payload === null) {
    return fallback;
  }

  const record = payload as Record<string, unknown>;
  const detail = record.detail;

  if (typeof detail === "string" && detail.trim().length > 0) {
    return detail.trim();
  }

  if (Array.isArray(detail) && detail.length > 0) {
    const messages = detail
      .map((item) => {
        if (typeof item !== "object" || item === null) {
          return null;
        }
        const entry = item as ValidationErrorItem;
        return typeof entry.msg === "string" && entry.msg.trim().length > 0
          ? entry.msg.trim()
          : null;
      })
      .filter((msg): msg is string => msg !== null);

    if (messages.length > 0) {
      return messages.join("; ");
    }
  }

  const message = record.message;
  if (typeof message === "string" && message.trim().length > 0) {
    return message.trim();
  }

  return fallback;
}

async function parseErrorResponse(response: Response): Promise<string> {
  const fallback = response.statusText
    ? `Request failed with status ${response.status}: ${response.statusText}`
    : `Request failed with status ${response.status}.`;

  try {
    const contentType = response.headers.get("content-type") ?? "";
    if (contentType.includes("application/json")) {
      const json: unknown = await response.json();
      return extractErrorMessage(json, fallback);
    }

    const text = (await response.text()).trim();
    if (text.length > 0) {
      return text;
    }
  } catch {
    return fallback;
  }

  return fallback;
}

export interface ApiRequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  formData?: FormData;
  headers?: HeadersInit;
  signal?: AbortSignal;
}

/**
 * Send a typed HTTP request to the HireMind AI backend.
 *
 * - Pass `formData` for multipart/form-data uploads (browser sets Content-Type + boundary).
 * - Pass `body` for JSON requests.
 */
export async function apiRequest<T>(
  path: string,
  options: ApiRequestOptions = {}
): Promise<T> {
  const { method = "GET", body, formData, headers, signal } = options;

  if (body !== undefined && formData !== undefined) {
    throw new Error("Provide either 'body' or 'formData', not both.");
  }

  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const url = `${getApiBaseUrl()}${normalizedPath}`;

  const requestHeaders = new Headers(headers);
  let requestBody: BodyInit | undefined;

  if (formData !== undefined) {
    // Do not set Content-Type manually so the browser includes the multipart boundary.
    requestHeaders.delete("Content-Type");
    requestBody = formData;
  } else if (body !== undefined) {
    if (!requestHeaders.has("Content-Type")) {
      requestHeaders.set("Content-Type", "application/json");
    }
    requestBody = JSON.stringify(body);
  }

  let response: Response;
  try {
    response = await fetch(url, {
      method,
      headers: requestHeaders,
      body: requestBody,
      signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError(0, "Request was cancelled.");
    }
    throw new ApiError(
      0,
      "Unable to reach the HireMind AI backend. Please verify the server is running and try again."
    );
  }

  if (!response.ok) {
    const message = await parseErrorResponse(response);
    throw new ApiError(response.status, message);
  }

  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError(
      response.status,
      "Received an invalid JSON response from the backend."
    );
  }
}
