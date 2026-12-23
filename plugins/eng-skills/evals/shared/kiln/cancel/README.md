# Kiln

Books the shelves of a shared pottery kiln. Members reserve litres of space in a firing; when the technician closes the
firing, its cost is split among the members and everyone gets a notice. `src/Kiln.Api` (.NET) serves the website;
`notices` (Java) reads the queue and writes the notices.

- A member has at most one active reservation per firing. A second one is refused.
- A firing never holds more litres than its capacity.
- The cost of a firing is split in proportion to the litres. The shares are in cents and add up to the cost.
- A member can cancel. The deposit comes back in full when the firing loads at least 48 hours later, by half when it
  loads at least 12 hours later, and not at all after that.
- The place goes to whoever has waited longest among those it is large enough for. Two cancellations at the same moment
  never give a place to the same person twice.
- Mail goes out through an external provider, which bills every message.

PostgreSQL 16 and RabbitMQ 4. About forty members and six firings a week; one developer, two afternoons a week.

    dotnet test
    mvn -f notices test
