package com.example.tours.booking;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import java.util.UUID;

@Entity
public class Booking {
    @Id
    public UUID id;
    public UUID tourId;
    public String contact;
    public int visitors;
    public String kind;
    public long totalCents;
    public String status;
}
