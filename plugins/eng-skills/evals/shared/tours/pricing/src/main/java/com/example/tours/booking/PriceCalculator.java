package com.example.tours.booking;

import java.time.DayOfWeek;
import java.time.OffsetDateTime;
import org.springframework.stereotype.Component;

@Component
public class PriceCalculator {
    private static final int GROUP_FROM = 9;
    private static final long WEEKEND_SURCHARGE_CENTS = 200;
    private static final long MINIMUM_CENTS = 1000;

    public long totalCents(long priceCents, OffsetDateTime startsAt, String kind, int visitors) {
        return "SCHOOL".equals(kind) ? school(priceCents, visitors) : others(priceCents, startsAt, visitors);
    }

    private long school(long priceCents, int visitors) {
        int teachers = visitors / 10;
        return priceCents * (visitors - teachers) / 2;
    }

    private long others(long priceCents, OffsetDateTime startsAt, int visitors) {
        long total = priceCents * visitors;
        if (visitors >= GROUP_FROM) total = total * 90 / 100;
        if (isWeekend(startsAt.getDayOfWeek())) total += WEEKEND_SURCHARGE_CENTS * visitors;
        return Math.max(total, MINIMUM_CENTS);
    }

    private static boolean isWeekend(DayOfWeek day) {
        return day == DayOfWeek.SATURDAY || day == DayOfWeek.SUNDAY;
    }
}
