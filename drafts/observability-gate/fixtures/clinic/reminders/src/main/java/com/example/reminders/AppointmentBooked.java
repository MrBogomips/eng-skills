package com.example.reminders;

import java.time.OffsetDateTime;
import java.util.UUID;

public record AppointmentBooked(UUID id, String patientName, String phone, OffsetDateTime at) {
}
