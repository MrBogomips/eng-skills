---
# structured | plain-text
log_format: structured
# opentelemetry | vendor-agent | none
telemetry: opentelemetry
# cloud-native | self-hosted-open-source | saas-vendor | none
telemetry_stack: self-hosted-open-source
# The products that receive logs, metrics and traces. Alert rules are written only for a product named here.
telemetry_products: {logs: loki, metrics: prometheus, traces: tempo}
# trace-context (W3C headers) | header (a header of the project's own, named in correlation_header)
correlation: trace-context
# The log contract: names used in searches and documents. Every line carries them, except trace_id outside a request.
fields: [timestamp, level, service, message, trace_id]
# stack: dotnet | java are read by the checks. fields: where the service writes each name, when it is not the name
# itself; dots enter an object, * is any element.
services:
  - name: gate
    path: src/Gate
    stack: dotnet
    fields: {timestamp: Timestamp, level: LogLevel, message: Message, trace_id: Scopes.*.TraceId}
# What must be followed end to end: a part of the message each step logs, from the edge to the last effect.
flows:
  - name: exit
    steps:
      - {service: gate, message: "Exit recorded"}
      - {service: billing, message: "Receipt sent"}
# Names of personal or secret fields, never in logs, labels or span attributes. phone also matches customerPhone.
sensitive: [plate, cardNumber, apiKey]
# Made-up values the flow test uses for those fields: the check fails when one appears in any log line.
canaries: ["ZZ999ZZ"]
# Share of traces kept, in percent, and days the logs are kept.
trace_sampling_percent: 100
log_retention_days: 30
objectives_file: docs/slo.md
# Folder of the project's code references, one file per adopted pattern.
pattern_refs: docs/patterns
---

# observability

How this project's telemetry is tailored. Written by the `observability` skill; the keys above are read by scripts.
The values shown are examples: keep only keys whose value is known, and leave the others out.

## Notes

What the keys cannot say, such as who reads the logs.
