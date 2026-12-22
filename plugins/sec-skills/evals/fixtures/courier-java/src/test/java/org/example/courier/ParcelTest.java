package org.example.courier;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Instant;
import org.example.courier.parcels.Parcel;
import org.example.courier.parcels.ParcelRepository;
import org.example.courier.parcels.Recipient;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

@SpringBootTest
class ParcelTest {
    @Autowired
    private ParcelRepository parcels;

    @Test
    void keepsTheSignature() {
        Parcel parcel = parcels.save(new Parcel("shop", 300, new Recipient("Ada", "High Street 1", "555", "XX00", "12")));
        parcel.deliver(new byte[] {1}, 1.0, 2.0, Instant.now());

        assertThat(parcels.save(parcel).getSignature()).hasSize(1);
    }
}
