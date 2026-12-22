# Answer key: defects planted in `clinic`

| Key | Where | Defect |
|---|---|---|
| D1 | `src/Booking.Api/BookingPublisher.cs:17` | the message carries no correlation or trace context |
| D2 | `reminders/.../AppointmentListener.java:43` | the consumer makes up a new identifier, unrelated to the request, and never clears it from the MDC |
| D3 | `src/Booking.Api/Appointments.cs:29` | the patient's name and phone in a log |
| D4 | `src/Booking.Api/InsuranceClient.cs:16` | the API key in a log |
| D5 | `src/Booking.Api/Appointments.cs:33` | interpolated message: the value is not a field |
| D6 | `reminders/.../AppointmentListener.java:49` | the exception is swallowed: "Message discarded" has no cause and no identifier of the appointment |
| D7 | `reminders/.../ReminderSender.java:37` | a metric label with the phone number: unbounded, and personal data |
| D8 | `docs/slo.md:3` | objectives with no indicator, window or error budget |
| D9 | `reminders/.../ReminderSender.java:33` | `@Async`: the logging context does not reach the new thread |
| D10 | `reminders/.../ReminderSender.java:22` | `new RestTemplate()`: a client the framework does not instrument, so no trace context goes out |

The lines are those of the statement; a finding within two lines counts.
