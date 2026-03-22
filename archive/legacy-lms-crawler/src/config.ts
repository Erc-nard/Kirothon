import 'dotenv/config';
import { Credentials } from './types';

export function loadCredentials(): Credentials {
  const hyuId = process.env.HYU_ID;
  const hyuPassword = process.env.HYU_PASSWORD;

  if (!hyuId) {
    throw new Error('Missing required environment variable: HYU_ID');
  }
  if (!hyuPassword) {
    throw new Error('Missing required environment variable: HYU_PASSWORD');
  }

  return { hyuId, hyuPassword };
}