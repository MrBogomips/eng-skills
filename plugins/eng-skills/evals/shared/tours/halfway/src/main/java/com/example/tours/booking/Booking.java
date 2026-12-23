package com.example.tours.booking;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import java.util.UUID;

@Entity
public class Booking {
    @Id
    public UUID id;
    public UUID tourId;
    /** Written for the guides' app only; read email. */
    @Deprecated
    public String contact;
    public String email;
    public int visitors;
    public String kind;
    public long totalCents;
    public String status;
}
