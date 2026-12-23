package com.example.tours.booking;

import java.util.UUID;

public record BookingConfirmed(UUID bookingId, long totalCents) {}
