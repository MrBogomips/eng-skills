package org.example.courier.parcels;

import java.time.Instant;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/parcels")
public class ParcelController {
    private static final Logger log = LoggerFactory.getLogger(ParcelController.class);
    private final ParcelRepository parcels;

    public ParcelController(ParcelRepository parcels) {
        this.parcels = parcels;
    }

    public record NewParcel(String shop, int weightGrams, String name, String street, String mobile, String iban, String doorCode) {
    }

    public record Delivery(byte[] signature, double latitude, double longitude) {
    }

    @PostMapping
    public Long create(@RequestBody NewParcel body) {
        Recipient recipient = new Recipient(body.name(), body.street(), body.mobile(), body.iban(), body.doorCode());
        Parcel parcel = parcels.save(new Parcel(body.shop(), body.weightGrams(), recipient));
        log.info("Parcel {} accepted for {}", parcel.getId(), recipient);
        return parcel.getId();
    }

    @PostMapping("/{id}/delivery")
    public void deliver(@PathVariable Long id, @RequestBody Delivery body) {
        Parcel parcel = parcels.findById(id).orElseThrow();
        parcel.deliver(body.signature(), body.latitude(), body.longitude(), Instant.now());
        parcels.save(parcel);
    }

    @GetMapping("/{id}")
    public Parcel get(@PathVariable Long id) {
        return parcels.findById(id).orElseThrow();
    }
}
