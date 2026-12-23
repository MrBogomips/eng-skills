package com.example.tours.billing;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import java.time.OffsetDateTime;
import java.util.UUID;

@Entity
public class Invoice {
    @Id
    public UUID id;
    public UUID bookingId;
    public long amountCents;
    public OffsetDateTime issuedAt;
}
