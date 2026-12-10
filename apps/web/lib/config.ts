export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8010").replace(/\/$/, "");
/** Development-only demo identity. NOT authentication. Disabled unless explicitly enabled. */
export const DEMO_AUTH_ENABLED = process.env.NEXT_PUBLIC_DEMO_AUTH === "true";
export const IDENTITY_STORAGE_KEY = "nextmove.demo_identity";
