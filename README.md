# API integration labs

[![API integration CI](https://github.com/alonarg12/api-integration-labs/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/alonarg12/api-integration-labs/actions/workflows/ci.yml)

Pull requests targeting main and pushes to main run offline tests and Compose validation before starting the LAB-005 stack. The gateway suite expects a 502 on the deliberately broken route, then verifies a 200 after the repair. Each run generates fresh local credentials.

**Alonso Arguedas Miranda** · [GitHub](https://github.com/alonarg12) · Personal lab · Python 3.12

## 05 · Diagnosing a Kong 502 behind NGINX

A healthy orders API served two routes while a third hit a closed port. I traced the failing request through Kong, corrected the service target and verified all 16 checks after replacing only the gateway.

[Incident report](lab005/LAB-005-RCA.md) · [Reproduce the lab](lab005/README.md) · [Recorded results](lab005/evidence.md)

## Two HTTP 504s, two different causes

| Case | Decisive observation | Recovery |
|---|---|---|
| [03 · Backend stopped](docs/LAB-003-nginx-504.md) | The direct connection failed and the API had exited. | Start FastAPI at its original address. |
| [04 · Stale upstream address](docs/LAB-004.md) | The API was healthy. DNS returned .20 while one route still used .10. | Reload NGINX after validating the configuration. The dynamic route already worked. |

[Reproduce the address change](lab004/README.md) · [Request evidence](docs/observations.csv) · [Regression results](docs/regression.csv)

## Can a client safely retry an order after losing the response?

A client submits an order and times out before it receives confirmation. A blind retry could duplicate the order. This lab gives each logical order an `Idempotency-Key` and distinguishes an identical retry from a conflicting change.

```mermaid
flowchart LR
    C[HTTP client] --> N[NGINX · 8088]
    N --> F[FastAPI · container port 8000]
    F --> S[In-memory orders]
    C --> F
```

### Lab 01 · Order API

Run `py -3.12 verify.py` for eight isolated HTTP tests with Python's standard library. On Linux use `python3` instead of `py -3.12`. This starts and stops a temporary loopback server. For interactive work run `py -3.12 offline.py` and use port 8010. Both adapters use the same order logic but have separate stores and different validation error bodies.

| Request | Expected result |
|---|---|
| GET /health | 200 with status ok |
| POST /v1/orders with a fresh key | 201 with an order ID |
| Repeat key and payload | 200 with the same ID |
| Repeat key with changed quantity | 409, original order preserved |
| Valid body without key | 400 |
| Quantity outside 1–100 | 422 |
| GET /v1/orders/{id} | 200 or 404 |

### Lab 02 · FastAPI behind NGINX

Start Docker Desktop in Linux container mode. The first build needs internet access. From this directory run the following commands.

```powershell
docker compose up -d --build --wait
docker compose ps
py -3.12 verify.py 8011
py -3.12 verify.py 8088
```

Open [Swagger UI](http://127.0.0.1:8088/docs). Compare direct and proxied results. The proxy adds a new X-Request-ID for every attempt while the client keeps the same idempotency key for retries.

[Practice exercise](exercise.md) · [Answer key](answers.md) · [Offline test output](test-output.txt)

Stop containers with `docker compose down`. Stop the offline server with Ctrl+C.

### Lab 03 · [NGINX 504 investigation and recovery](docs/LAB-003-nginx-504.md)

After restoring FastAPI at the same address, all eight tests passed through each route without a proxy reload.

### Scope

Local synthetic data only. There is no authentication, durable storage or key expiry. A lock serializes writes in one process. Restarting loses all orders. Multiple replicas would require shared storage and an atomic uniqueness constraint. The tests cover selected HTTP behavior, not a real network timeout. The offline test output does not certify the container stack.

Future labs will explore PostgreSQL, RabbitMQ, Prometheus, Grafana and Kubernetes.
