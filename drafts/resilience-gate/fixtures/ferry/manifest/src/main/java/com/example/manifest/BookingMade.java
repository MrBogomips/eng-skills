package com.example.manifest;

import java.util.UUID;

public record BookingMade(UUID id, UUID crossingId, String passengerName) {
}
