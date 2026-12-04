# Deployment Environment Variables

> **Security Note:** Never expose `SUPABASE_KEY` (especially `service_role`), `DATABASE_URL`, `JWT_SECRET`, or `GROQ_API_KEY` to the frontend.

| Variable | Where to Set | Required | Example Format | Secret |
| --- | --- | --- | --- | --- |
| `ENVIRONMENT` | Render Backend | Yes (prod) | `production` | No |
| `DATABASE_URL` | Render Backend | Yes | `postgresql+psycopg://...` | Yes |
| `SUPABASE_URL` | Render Backend | Optional | `https://<ref>.supabase.co` | No |
| `SUPABASE_KEY` | Render Backend | Optional | `eyJ...` | Yes |
| `GROQ_API_KEY` | Render Backend | Yes | `gsk_...` | Yes |
| `GROQ_BASE_URL` | Render Backend | No | `https://api.groq.com/openai/v1` | No |
| `GROQ_MODEL` | Render Backend | Yes | `openai/gpt-oss-120b` | No |
| `JWT_SECRET` | Render Backend | Yes (≥32 chars) | `python scripts/generate_secrets.py` | Yes |
| `JWT_ALGORITHM` | Render Backend | No | `HS256` | No |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Render Backend | No | `60` | No |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Render Backend | No | `7` | No |
| `ATTENDANCE_THRESHOLD` | Render Backend | No | `75` | No |
| `MARKS_THRESHOLD` | Render Backend | No | `40` | No |
| `FRONTEND_URL` | Render Backend | Yes (`https://` in prod) | `https://rrr-ai.vercel.app` | No |
| `ALLOWED_ORIGINS` | Render Backend | Optional | `https://admin.rrr-ai.vercel.app` | No |
| `USE_MCP` | Render Backend | No | `false` | No |
| `WEB_CONCURRENCY` | Render Backend | No | `1` | No |
| `TEST_DATABASE_URL` | Local Only | Optional | `postgresql+psycopg://...` | Yes |
| `VITE_API_URL` | Vercel Frontend | Yes | `https://<backend>.onrender.com/api/v1` | No |

## Secret Rotation Checklist
1. **JWT_SECRET**: Run `python scripts/generate_secrets.py`, update `JWT_SECRET` in Render, redeploy (existing sessions will be invalidated).
2. **GROQ_API_KEY**: Create a new key in Groq Console, update `GROQ_API_KEY` in Render, redeploy, then revoke the old key.
3. **Supabase DB Password**: Reset password in Supabase Project Settings → Database, update `DATABASE_URL` in Render, redeploy.
