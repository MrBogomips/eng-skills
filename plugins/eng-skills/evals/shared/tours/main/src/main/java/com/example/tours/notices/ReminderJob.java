package com.example.tours.notices;

import com.example.tours.booking.BookingRepository;
import java.time.LocalDate;
import java.time.ZoneId;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Component
public class ReminderJob {
    private static final ZoneId ROME = ZoneId.of("Europe/Rome");
    private final BookingRepository bookings;
    private final Mailer mailer;

    public ReminderJob(BookingRepository bookings, Mailer mailer) {
        this.bookings = bookings;
        this.mailer = mailer;
    }

    @Scheduled(cron = "0 0 18 * * *", zone = "Europe/Rome")
    public void remind() {
        var tomorrow = LocalDate.now(ROME).plusDays(1);
        var from = tomorrow.atStartOfDay(ROME).toOffsetDateTime();
        var to = tomorrow.plusDays(1).atStartOfDay(ROME).toOffsetDateTime();
        for (var booking : bookings.findStartingBetween(from, to)) {
            mailer.send(booking.contact, "Your tour is tomorrow", booking.visitors + " visitors");
        }
    }
}
