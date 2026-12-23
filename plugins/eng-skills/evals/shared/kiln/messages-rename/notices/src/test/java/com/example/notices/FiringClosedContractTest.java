package com.example.notices;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.io.IOException;
import java.util.Map;
import org.junit.jupiter.api.Test;

class FiringClosedContractTest {
    @Test
    void readsTheMessageOfTheContract() throws IOException {
        try (var contract = getClass().getResourceAsStream("/messages/firing.closed.v1.json")) {
            FiringClosed event = FiringClosed.fromJson(contract.readAllBytes());

            assertEquals("7d9f3a52-1c4e-4b8a-9f10-2a6c5e8d4b01", event.firingId());
            assertEquals(Map.of(
                    "a1b2c3d4-0000-4000-8000-000000000001", 6000L,
                    "a1b2c3d4-0000-4000-8000-000000000002", 3000L), event.amounts());
        }
    }
}
