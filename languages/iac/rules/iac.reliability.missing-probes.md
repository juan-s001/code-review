---
id: iac.reliability.missing-probes
dimension: D7
default_severity: Major
applies_to: [kubernetes]
golden: []
---

## Intent
A container with no liveness and readiness probes is invisible to the orchestrator: a hung process keeps receiving traffic, and a starting container is sent requests before it is ready.

## Detect
A Deployment / StatefulSet container spec with no livenessProbe and no readinessProbe.

## Bad
```
containers:
- name: api
  image: api:1.2.3
  ports: [{ containerPort: 8080 }]
  # no probes: a hung process still gets traffic
```

## Good
```
containers:
- name: api
  image: api:1.2.3
  ports: [{ containerPort: 8080 }]
  readinessProbe: { httpGet: { path: /ready, port: 8080 }, initialDelaySeconds: 5 }
  livenessProbe: { httpGet: { path: /health, port: 8080 }, initialDelaySeconds: 15 }
```

## Reviewer guidance
- Readiness gates traffic; liveness gates restarts — both are needed, and they must check different things.
- Probes must hit a real health endpoint, not just the TCP port.
- A probe that is too aggressive restarts a healthy container under load — ask for the timings.
