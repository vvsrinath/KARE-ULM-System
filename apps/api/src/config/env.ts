import 'dotenv/config'
import { z } from 'zod'

const envSchema = z.object({
  NODE_ENV: z.enum(['development', 'test', 'production']).default('development'),
  LAB_ID: z.string().min(1).default('lab-unconfigured'),
  API_HOST: z.string().default('127.0.0.1'),
  API_PORT: z.coerce.number().int().min(1).max(65535).default(3001),
  CORS_ORIGIN: z.string().default('http://localhost:5173'),
  MONGODB_URI: z.string().url().default('mongodb://127.0.0.1:27017/unilab_dev'),
  MONGODB_SERVER_SELECTION_TIMEOUT_MS: z.coerce.number().int().positive().default(5000),
  JWT_SECRET: z.string().min(32).default('development-only-secret-change-before-production'),
  AUTH_COOKIE_NAME: z.string().default('unilab_session'),
  AUTH_SESSION_HOURS: z.coerce.number().int().positive().default(8),
  TRUST_DEVICE_CERT_HEADER: z.string().default('false'),
  DEVICE_CERT_HEADER: z.string().default('x-client-cert-sha256')
})

export const env = envSchema.parse(process.env)
export const corsOrigins = env.CORS_ORIGIN.split(',').map(origin => origin.trim()).filter(Boolean)
