package org.example.courier.parcels;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.Id;

@Entity
public class Recipient {
    @Id
    @GeneratedValue
    private Long id;
    @Column(name = "full_name")
    private String name;
    private String street;
    private String mobile;
    @Column(name = "refund_account")
    private String iban;
    private String doorCode;

    protected Recipient() {
    }

    public Recipient(String name, String street, String mobile, String iban, String doorCode) {
        this.name = name;
        this.street = street;
        this.mobile = mobile;
        this.iban = iban;
        this.doorCode = doorCode;
    }

    public Long getId() {
        return id;
    }

    public String getName() {
        return name;
    }

    public String getStreet() {
        return street;
    }

    public String getMobile() {
        return mobile;
    }

    public String getIban() {
        return iban;
    }

    public String getDoorCode() {
        return doorCode;
    }

    @Override
    public String toString() {
        return "Recipient{name=" + name + ", street=" + street + ", mobile=" + mobile + ", iban=" + iban + "}";
    }
}
