# Clinic booking

Two services that share a message broker:

- `src/Booking.Api` (.NET 10): takes appointments over HTTP, checks the insurance with an external service and
  publishes `appointment.booked`.
- `reminders` (Java 21, Spring Boot): consumes `appointment.booked` and sends a text message to the patient through
  an SMS provider.

Both run in containers on the same cluster. Service objectives are in `docs/slo.md`.
