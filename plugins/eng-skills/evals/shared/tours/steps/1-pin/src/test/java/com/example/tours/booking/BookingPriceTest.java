package com.example.tours.booking;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import com.example.tours.notices.Mailer;
import java.time.OffsetDateTime;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.springframework.context.ApplicationEventPublisher;

/** What a booking costs today, asked to the controller. */
class BookingPriceTest {
    private static final String FRIDAY = "2027-02-05T10:00:00Z";
    private static final String SATURDAY = "2027-02-06T10:00:00Z";
    private static final String SUNDAY = "2027-02-07T10:00:00Z";

    @ParameterizedTest
    @CsvSource({"1, 1200", "8, 9600", "9, 9720", "10, 10800"})
    void adultsOnAWeekday(int visitors, long total) {
        assertEquals(total, price(1200, FRIDAY, "ADULT", visitors));
    }

    @ParameterizedTest
    @CsvSource({"1, 1400", "8, 11200", "9, 11520", "10, 12800"})
    void adultsAtTheWeekendPayTwoEuroMoreEachAfterTheDiscount(int visitors, long total) {
        assertEquals(total, price(1200, SATURDAY, "ADULT", visitors));
        assertEquals(total, price(1200, SUNDAY, "ADULT", visitors));
    }

    @Test
    void whoSaysNoKindPaysLikeAnAdult() {
        assertEquals(10800, price(1200, FRIDAY, null, 10));
    }

    @ParameterizedTest
    @CsvSource({"9, 5400", "10, 5400", "19, 10800", "20, 10800"})
    void schoolsPayHalfAndOneInTenIsFree(int visitors, long total) {
        assertEquals(total, price(1200, FRIDAY, "SCHOOL", visitors));
    }

    @ParameterizedTest
    @CsvSource({"10, 5400"})
    void schoolsPayNothingMoreAtTheWeekend_isThisIntended(int visitors, long total) {
        assertEquals(total, price(1200, SATURDAY, "SCHOOL", visitors));
    }

    @ParameterizedTest
    @CsvSource({"ADULT, 900, 1000", "SCHOOL, 1200, 1000", "SCHOOL, 2001, 1000", "SCHOOL, 2002, 1001"})
    void nobodyPaysLessThanTenEuro(String kind, long priceCents, long total) {
        assertEquals(total, price(priceCents, FRIDAY, kind, 1));
    }

    private static long price(long priceCents, String startsAt, String kind, int visitors) {
        var tour = new Tour();
        tour.id = UUID.randomUUID();
        tour.startsAt = OffsetDateTime.parse(startsAt);
        tour.places = 100;
        tour.priceCents = priceCents;
        var tours = mock(TourRepository.class);
        var bookings = mock(BookingRepository.class);
        when(tours.findById(any())).thenReturn(Optional.of(tour));
        when(bookings.findByTourId(any())).thenReturn(List.of());
        var controller = new BookingController(tours, bookings, mock(ApplicationEventPublisher.class), mock(Mailer.class));
        var answer = controller.book(tour.id, new BookingController.BookingRequest("a@example.com", visitors, kind));
        return (long) ((Map<?, ?>) answer.getBody()).get("totalCents");
    }
}
