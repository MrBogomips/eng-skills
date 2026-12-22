# Correlation

Identifier: `correlation` · Rules: OPS-O1, OPS-O5

**Guarantees**

- The edge accepts or starts the identifier; everything after it continues it. With `trace-context` it is the trace
  identifier, and no second request identifier lives beside it.
- Each boundary passes it on and has an owner in the code: outgoing HTTP, published message, consumed message, work
  handed to another thread, retry, dead letter.
- The logs correlate also when no collector is configured and when a trace is not sampled.
- A message that cannot be processed is logged with the identifier it arrived with and its cause.

**The project chooses**: `trace-context`, or a header of its own where a partner or a legacy system imposes one.
