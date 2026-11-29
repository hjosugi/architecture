"use server";

import { randomUUID } from "node:crypto";
import { revalidatePath } from "next/cache";
import { sendReservation } from "../lib/backend.mjs";
import { submitReservation } from "../lib/booking.mjs";

export async function reserve(_previous, formData) {
  const result = await submitReservation(formData, { send: sendReservation, newKey: randomUUID });
  if (result.receipt) revalidatePath("/");
  return result;
}
