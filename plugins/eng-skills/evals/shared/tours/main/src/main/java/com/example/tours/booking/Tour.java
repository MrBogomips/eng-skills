package com.example.tours.booking;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import java.time.OffsetDateTime;
import java.util.UUID;

@Entity
public class Tour {
    @Id
    public UUID id;
    public OffsetDateTime startsAt;
    public int places;
    public long priceCents;
}
