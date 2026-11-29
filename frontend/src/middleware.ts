import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

const VALID_ROLES = ["PATIENT", "DOCTOR", "NURSE", "ADMIN"] as const;
type ValidRole = (typeof VALID_ROLES)[number];

const ENCLAVE_ROLES: Record<string, ValidRole> = {
  "/patient": "PATIENT",
  "/doctor": "DOCTOR",
  "/nurse": "NURSE",
  "/admin": "ADMIN",
};

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // Determine if the current route belongs to a protected role enclave
  const matchedPrefix = Object.keys(ENCLAVE_ROLES).find(
    (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`)
  );

  if (!matchedPrefix) {
    return NextResponse.next();
  }

  const requiredRole = ENCLAVE_ROLES[matchedPrefix];
  const refreshToken = request.cookies.get("refresh_token")?.value;
  const userRoleCookie = request.cookies.get("ai_hms_portal_role")?.value?.toUpperCase()?.trim();

  // If either session cookie is missing, redirect to login with returnUrl
  if (!refreshToken || !userRoleCookie) {
    const loginUrl = new URL("/login", request.url);
    loginUrl.searchParams.set("returnUrl", pathname);
    const redirectRes = NextResponse.redirect(loginUrl, 307);
    redirectRes.headers.set("X-Frame-Options", "DENY");
    return redirectRes;
  }

  // Role whitelisting & open redirect protection
  const isValidRole = (VALID_ROLES as readonly string[]).includes(userRoleCookie);
  if (!isValidRole) {
    const loginUrl = new URL("/login", request.url);
    loginUrl.searchParams.set("returnUrl", pathname);
    const redirectRes = NextResponse.redirect(loginUrl, 307);
    redirectRes.cookies.delete("ai_hms_portal_role");
    redirectRes.headers.set("X-Frame-Options", "DENY");
    return redirectRes;
  }

  // Cross-role boundary check
  if (userRoleCookie !== requiredRole) {
    const correctPortal = `/${userRoleCookie.toLowerCase()}`;
    const redirectUrl = new URL(correctPortal, request.url);
    redirectUrl.searchParams.set("notice", "CROSS_ROLE_ACCESS_DENIED");
    const redirectRes = NextResponse.redirect(redirectUrl, 307);
    redirectRes.headers.set("X-Frame-Options", "DENY");
    return redirectRes;
  }

  // Add security headers to the request
  const response = NextResponse.next();
  response.headers.set("X-Role-Enclave", requiredRole);
  response.headers.set("X-Enclave-Boundary", "ENFORCED");
  response.headers.set("X-Frame-Options", "DENY");

  return response;
}

export const config = {
  matcher: [
    "/patient/:path*",
    "/doctor/:path*",
    "/nurse/:path*",
    "/admin/:path*",
  ],
};
