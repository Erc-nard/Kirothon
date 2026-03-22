import 'dotenv/config';
import type { Credentials } from './types.js';

export function loadCredentials(): Credentials {
  const hyuId = process.env.HYU_ID;
  const hyuPassword = process.env.HYU_PASSWORD;

  if (!hyuId || hyuId.trim() === '') {
    throw new Error('Missing or empty HYU_ID environment variable');
  }
  if (!hyuPassword || hyuPassword.trim() === '') {
    throw new Error('Missing or empty HYU_PASSWORD environment variable');
  }

  return { hyuId, hyuPassword };
}