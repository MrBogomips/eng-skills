package org.example.bikes.rides;

import java.util.UUID;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/rides")
public class RideController {
    private final UnlockCodes codes;

    public RideController(UnlockCodes codes) {
        this.codes = codes;
    }

    public record Unlock(String code, String bikeId) {
    }

    public record Ride(UUID id, String bikeId) {
    }

    @PostMapping
    public ResponseEntity<Ride> start(@RequestBody Unlock unlock) {
        if (!codes.isValid(unlock.code())) {
            return ResponseEntity.status(403).build();
        }
        return ResponseEntity.ok(new Ride(UUID.randomUUID(), unlock.bikeId()));
    }
}
