# Tours

Books guided tours of a small museum. A visitor books places on a tour; the booking is confirmed by mail and invoiced.

- A tour never holds more visitors than its places.
- Every confirmed booking has exactly one invoice.
- The evening before a tour each visitor gets one reminder.

Two copies of the service run behind a load balancer, on one PostgreSQL 16. The guides' app, by another team, reads the
table `booking` with a connection of its own; it is released twice a year. About 300 bookings a day.

    mvn verify
