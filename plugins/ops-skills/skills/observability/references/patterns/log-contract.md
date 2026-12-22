# Log contract

Identifier: `log-contract` · Rules: OPS-O2, OPS-O3, OPS-O4

**Guarantees**

- The tailoring's `fields` are the names used in searches, dashboards and documents. Every service writes them, or
  has its own name mapped in `services[].fields`.
- One object per line, from the first line: start-up banners are off.
- Timestamps carry date and zone, in UTC.
- The business identifier of an item (an exit, an invoice) is a field with one spelling in every service.
- `sensitive` names come from the project's classification; what replaces them in a log is an opaque identifier that
  support can look up.

**Where it is usually lost**

| Stack | Look at |
|---|---|
| .NET | The JSON console writes scopes, and with them the trace identifier, only when scopes are on, nested in a list. The HTTP client's own log records the path of each URL. |
| Java, Spring Boot | The banner is not JSON. The structured formats name the same field differently: read a real line. A key put in the logging context keeps the spelling it was given. |

**The project chooses**: the names; whether a mapped name is aligned at the source or in the collector.
