import "server-only";

const base = process.env.BOOKING_API_URL || "http://127.0.0.1:8000";

export function loadSlot(slot) {
  return fetch(new URL(`/slots/${encodeURIComponent(slot)}`, base), {
    cache: "no-store",
    signal: AbortSignal.timeout(5000),
  }).then(async (response) => {
    if (!response.ok) throw new Error("Availability unavailable");
    return response.json();
  });
}

export function sendReservation(slot, command) {
  return fetch(new URL(`/slots/${encodeURIComponent(slot)}/reservations`, base), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(command),
    signal: AbortSignal.timeout(5000),
  });
}

export async function loadReport(slot) {
  const response = await fetch(new URL(`/reports/${encodeURIComponent(slot)}`, base), {
    cache: "no-store", signal: AbortSignal.timeout(5000),
  });
  if (!response.ok) throw new Error("Report unavailable");
  return response.json();
}

export async function refreshReport() {
  const result = await fetch(new URL("/reports/refresh", base), {
    method: "POST", signal: AbortSignal.timeout(5000),
  });
  if (!result.ok) throw new Error("Report refresh failed");
}
