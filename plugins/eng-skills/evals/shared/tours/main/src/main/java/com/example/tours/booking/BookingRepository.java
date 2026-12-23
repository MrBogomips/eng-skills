package com.example.tours.booking;

import java.time.OffsetDateTime;
import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

public interface BookingRepository extends JpaRepository<Booking, UUID> {
    List<Booking> findByTourId(UUID tourId);

    @Query("select b from Booking b, Tour t where b.tourId = t.id and b.status = 'CONFIRMED' "
            + "and t.startsAt >= :from and t.startsAt < :to")
    List<Booking> findStartingBetween(OffsetDateTime from, OffsetDateTime to);
}
