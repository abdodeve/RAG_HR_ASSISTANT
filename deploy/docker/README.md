# deploy/docker

`docker-compose.yml` runs the development database: `pgvector/pgvector:pg16`, bound to `127.0.0.1` only, data in the named volume `pgdata`. Start it with:

```
docker compose -f deploy/docker/docker-compose.yml --env-file .env up -d db
```
`POSTGRES_PASSWORD` is required in `.env`; `POSTGRES_PORT` defaults to 5432. The API Dockerfile and a full stack compose file come in phase 10.

> Status: database service only.
