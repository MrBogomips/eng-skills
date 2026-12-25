package com.example.tours.booking;

import java.time.DayOfWeek;

/** What a booking costs, in cents. */
final class BookingPrice {
    private static final int GROUP_FROM = 10;
    private static final long WEEKEND_CENTS = 200;
    private static final long MINIMUM_CENTS = 1000;

    private BookingPrice() {}

    static long totalCents(long priceCents, DayOfWeek day, String kind, int visitors) {
        long total = "SCHOOL".equals(kind) ? school(priceCents, visitors) : others(priceCents, day, visitors);
        return Math.max(total, MINIMUM_CENTS);
    }

    /** One visitor in ten is a teacher, who does not pay. */
    private static long school(long priceCents, int visitors) {
        return priceCents * (visitors - visitors / 10) / 2;
    }

    private static long others(long priceCents, DayOfWeek day, int visitors) {
        long total = priceCents * visitors;
        if (visitors >= GROUP_FROM) total = total * 90 / 100;
        if (day == DayOfWeek.SATURDAY || day == DayOfWeek.SUNDAY) total += WEEKEND_CENTS * visitors;
        return total;
    }
}
