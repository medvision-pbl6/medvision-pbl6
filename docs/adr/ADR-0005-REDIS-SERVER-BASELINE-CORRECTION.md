# ADR-0005: Correct the Redis Server baseline

- Status: Accepted; explicitly approved by the user on 2026-09-14.
- Context: redis:8.8.2-bookworm was an invalid/unavailable image and prevented
  the Foundation stack from starting.
- Decision: use redis:8.2.9-bookworm for the Redis Server only. Keep the Python
  Redis client at redis==8.1.0 and Celery at 5.6.3. No other locked version changes.
- Consequences: recreate the Redis container using the existing redis_data
  volume and verify PONG, backend readiness and persistence. No service boundary,
  cache/broker responsibility or business schema changes.
