package com.example.tours.booking;

import com.example.tours.notices.Mailer;
import java.time.DayOfWeek;
import java.util.Map;
import java.util.UUID;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.http.ResponseEntity;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class BookingController {
    private final TourRepository tours;
    private final BookingRepository bookings;
    private final ApplicationEventPublisher events;
    private final Mailer mailer;

    public BookingController(TourRepository tours, BookingRepository bookings, ApplicationEventPublisher events,
            Mailer mailer) {
        this.tours = tours;
        this.bookings = bookings;
        this.events = events;
        this.mailer = mailer;
    }

    public record BookingRequest(String contact, int visitors, String kind) {}

    @Transactional
    @PostMapping("/tours/{id}/bookings")
    public ResponseEntity<?> book(@PathVariable UUID id, @RequestBody BookingRequest r) {
        var tour = tours.findById(id).orElse(null);
        if (tour == null) return ResponseEntity.notFound().build();
        int taken = 0;
        for (var b : bookings.findByTourId(id)) {
            if (!"CANCELLED".equals(b.status)) taken += b.visitors;
        }
        if (taken + r.visitors() > tour.places) return ResponseEntity.status(409).body(Map.of("code", "full"));

        long total = tour.priceCents * r.visitors();
        if ("SCHOOL".equals(r.kind())) {
            // teachers do not pay
            total = tour.priceCents * (r.visitors() - r.visitors() / 10);
            total = total / 2;
        } else if (r.visitors() > 8) {
            total = total * 90 / 100;
        }
        var day = tour.startsAt.getDayOfWeek();
        if (day == DayOfWeek.SATURDAY || day == DayOfWeek.SUNDAY) {
            if (!"SCHOOL".equals(r.kind())) total = total + 200L * r.visitors();
        }
        if (total < 1000) total = 1000;

        var booking = new Booking();
        booking.id = UUID.randomUUID();
        booking.tourId = id;
        booking.contact = r.contact();
        booking.email = r.contact();
        booking.visitors = r.visitors();
        booking.kind = r.kind();
        booking.totalCents = total;
        booking.status = "CONFIRMED";
        bookings.save(booking);
        events.publishEvent(new BookingConfirmed(booking.id, total));
        mailer.send(r.contact(), "Your booking", "Confirmed: " + r.visitors() + " visitors, " + total / 100.0 + " EUR");
        return ResponseEntity.status(201).body(Map.of("id", booking.id, "totalCents", total));
    }
}
