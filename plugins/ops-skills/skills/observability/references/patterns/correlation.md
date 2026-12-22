# Correlation

Identifier: `correlation` · Rules: OPS-O1, OPS-O5

**Guarantees**

- The edge accepts or starts the identifier; everything after it continues it. With `trace-context` it is the trace
  identifier, and no second request identifier lives beside it.
- Each boundary passes it on and has an owner in the code: outgoing HTTP, published message, consumed message, work
  handed to another thread, retry, dead letter.
- The logs correlate also when no collector is configured and when a trace is not sampled.
- A message that cannot be processed is logged with the identifier it arrived with and its cause.

**Where it is usually lost**

| Stack | Look at |
|---|---|
| .NET | A client library adds the header only while something listens to its activities: an unregistered source sends none. |
| Java, Spring Boot | A client built with `new` instead of the framework's builder is not instrumented. Observation on message listeners is off by default. `@Async` and executors lose the context unless it is carried to them. |

**The project chooses**: `trace-context`, or a header of its own where a partner or a legacy system imposes one.
