# Domain service

**Applies to**: Domain rules that read more than one aggregate. Not to orchestration of load and save, which is the application's.

**Contract**
- Holds a domain rule that belongs to no single aggregate, typically one that reads several (DDD-T13).
- Stateless; changes at most one aggregate, or none and returns a decision.
- Expressed in the ubiquitous language; no persistence or transport inside it.

**Minimal shape: .NET**

    public sealed class SeatingPolicy
    {
        public <outcome> CanSeatTogether(TicketOrder order, SeatMap map);
    }

**Local choices**
- A class registered in DI, a static function, or a policy object passed to the aggregate's method.
- The data it needs passed in by the handler, or read through narrow ports.
