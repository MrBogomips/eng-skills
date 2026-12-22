package org.example.courier.parcels;

import jakarta.persistence.CascadeType;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.Id;
import jakarta.persistence.Lob;
import jakarta.persistence.ManyToOne;
import java.time.Instant;

@Entity
public class Parcel {
    @Id
    @GeneratedValue
    private Long id;
    private String shop;
    private int weightGrams;
    @ManyToOne(cascade = CascadeType.PERSIST)
    private Recipient recipient;
    @Lob
    private byte[] signature;
    private Double signedLatitude;
    private Double signedLongitude;
    private Instant deliveredAt;

    protected Parcel() {
    }

    public Parcel(String shop, int weightGrams, Recipient recipient) {
        this.shop = shop;
        this.weightGrams = weightGrams;
        this.recipient = recipient;
    }

    public void deliver(byte[] signature, double latitude, double longitude, Instant at) {
        this.signature = signature;
        this.signedLatitude = latitude;
        this.signedLongitude = longitude;
        this.deliveredAt = at;
    }

    public Long getId() {
        return id;
    }

    public String getShop() {
        return shop;
    }

    public Recipient getRecipient() {
        return recipient;
    }

    public byte[] getSignature() {
        return signature;
    }

    public Instant getDeliveredAt() {
        return deliveredAt;
    }
}
