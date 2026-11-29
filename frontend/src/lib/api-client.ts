import { ApiError, TokenResponse } from "@/types/auth";

/**
 * In-memory token storage.
 * Per clinical security rules and test_in_memory_auth_and_silent_refresh.py,
 * the access token is NEVER stored in localStorage or sessionStorage.
 */
let inMemoryAccessToken: string | null = null;
let isRefreshing = false;
let refreshSubscribers: Array<(token: string | null, error?: Error) => void> = [];

export function getAccessToken(): string | null {
  return inMemoryAccessToken;
}

export function setAccessToken(token: string | null): void {
  inMemoryAccessToken = token;
}

export function clearAccessToken(): void {
  inMemoryAccessToken = null;
}

function onRefreshed(token: string | null, error?: Error): void {
  refreshSubscribers.forEach((callback) => callback(token, error));
  refreshSubscribers = [];
}

function addRefreshSubscriber(callback: (token: string | null, error?: Error) => void): void {
  refreshSubscribers.push(callback);
}

export interface RequestOptions extends RequestInit {
  params?: Record<string, string | number | boolean | undefined>;
  skipAuth?: boolean;
  _retry?: boolean;
}

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "/api/v1";

function buildUrl(path: string, params?: Record<string, string | number | boolean | undefined>): string {
  let url: string;
  if (path.startsWith("http://") || path.startsWith("https://")) {
    url = path;
  } else if (path.startsWith("/api/v1")) {
    url = path;
  } else if (path.startsWith("/")) {
    url = `${API_BASE_URL}${path}`;
  } else {
    url = `${API_BASE_URL}/${path}`;
  }

  if (params) {
    const searchParams = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        searchParams.append(key, String(value));
      }
    });
    const queryString = searchParams.toString();
    if (queryString) {
      url += (url.includes("?") ? "&" : "?") + queryString;
    }
  }

  return url;
}

/**
 * Perform silent token refresh via POST /api/v1/auth/refresh.
 * Relies on the HttpOnly refresh_token cookie sent automatically with credentials: "include".
 */
async function silentRefresh(): Promise<string> {
  try {
    const res = await fetch("/api/v1/auth/refresh", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      credentials: "include",
    });

    if (!res.ok) {
      clearAccessToken();
      let errorDetail: any;
      try {
        const text = await res.text();
        try {
          const json = JSON.parse(text);
          errorDetail = json.detail !== undefined ? json.detail : json;
        } catch {
          errorDetail = text.trim() || "REFRESH_FAILED";
        }
      } catch {
        errorDetail = "REFRESH_FAILED";
      }
      throw new ApiError(res.status, errorDetail);
    }

    const data: TokenResponse = await res.json();
    setAccessToken(data.access_token);
    return data.access_token;
  } catch (err) {
    clearAccessToken();
    throw err;
  }
}

/**
 * Core HTTP client with automatic silent JWT refresh and fail-closed error normalization.
 */
export async function apiClient<T = any>(path: string, options: RequestOptions = {}): Promise<T> {
  const { params, skipAuth = false, headers = {}, ...customConfig } = options;
  const url = buildUrl(path, params);

  const requestHeaders = new Headers(headers);
  if (!requestHeaders.has("Content-Type") && !(customConfig.body instanceof FormData)) {
    requestHeaders.set("Content-Type", "application/json");
  }

  // Inject in-memory access token if present and auth is not skipped
  if (!skipAuth && inMemoryAccessToken) {
    requestHeaders.set("Authorization", `Bearer ${inMemoryAccessToken}`);
  }

  const fetchConfig: RequestInit = {
    ...customConfig,
    headers: requestHeaders,
    credentials: "include", // Ensure cookies (refresh_token, ai_hms_portal_role) are sent
  };

  let response: Response;
  try {
    response = await fetch(url, fetchConfig);
  } catch (networkError: any) {
    // Network or service down -> Fail-closed 503 representation
    throw new ApiError(503, `Network connectivity failure: ${networkError?.message || "Service unreachable"}`);
  }

  // If 401 Unauthorized and not skipping auth and not already retried, attempt transparent silent refresh
  if (
    response.status === 401 &&
    !skipAuth &&
    !options._retry &&
    !path.includes("/auth/login") &&
    !path.includes("/auth/refresh")
  ) {
    if (!isRefreshing) {
      isRefreshing = true;
      try {
        const newAccessToken = await silentRefresh();
        isRefreshing = false;
        onRefreshed(newAccessToken);

        // Retry original request with new token and _retry flag
        requestHeaders.set("Authorization", `Bearer ${newAccessToken}`);
        return await apiClient<T>(path, { ...options, headers: requestHeaders, _retry: true });
      } catch (refreshErr: any) {
        isRefreshing = false;
        onRefreshed(null, refreshErr);
        throw refreshErr;
      }
    } else {
      // Refresh already in progress; enqueue this request
      return new Promise<T>((resolve, reject) => {
        addRefreshSubscriber((token, error) => {
          if (error || !token) {
            reject(error || new ApiError(401, "Session expired. Please log in again."));
          } else {
            requestHeaders.set("Authorization", `Bearer ${token}`);
            resolve(apiClient<T>(path, { ...options, headers: requestHeaders, _retry: true }));
          }
        });
      });
    }
  }

  // Error handling: parse structured error body if not 2xx
  if (!response.ok) {
    let errorDetail: any;
    try {
      const text = await response.text();
      try {
        const json = JSON.parse(text);
        errorDetail = json.detail !== undefined ? json.detail : json;
      } catch {
        errorDetail = text.trim() || `HTTP error ${response.status}`;
      }
    } catch {
      errorDetail = `HTTP error ${response.status}`;
    }

    throw new ApiError(response.status, errorDetail);
  }

  // Handle 204 No Content
  if (response.status === 204) {
    return {} as T;
  }

  // Return parsed JSON
  try {
    return (await response.json()) as T;
  } catch {
    return {} as T;
  }
}

// Convenience wrappers
export const api = {
  get: <T = any>(path: string, options?: RequestOptions) =>
    apiClient<T>(path, { ...options, method: "GET" }),

  post: <T = any>(path: string, body?: any, options?: RequestOptions) =>
    apiClient<T>(path, {
      ...options,
      method: "POST",
      body: body instanceof FormData ? body : body ? JSON.stringify(body) : undefined,
    }),

  put: <T = any>(path: string, body?: any, options?: RequestOptions) =>
    apiClient<T>(path, {
      ...options,
      method: "PUT",
      body: body instanceof FormData ? body : body ? JSON.stringify(body) : undefined,
    }),

  patch: <T = any>(path: string, body?: any, options?: RequestOptions) =>
    apiClient<T>(path, {
      ...options,
      method: "PATCH",
      body: body instanceof FormData ? body : body ? JSON.stringify(body) : undefined,
    }),

  delete: <T = any>(path: string, options?: RequestOptions) =>
    apiClient<T>(path, { ...options, method: "DELETE" }),
};
