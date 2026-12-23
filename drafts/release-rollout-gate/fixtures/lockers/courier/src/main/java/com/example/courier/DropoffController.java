package com.example.courier;

import java.util.List;
import java.util.UUID;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
class DropoffController {

    private static final String SKIP_WEIGHING = "skip-weighing";

    private final JdbcTemplate jdbc;
    private final FeatureFlags flags;

    DropoffController(JdbcTemplate jdbc, FeatureFlags flags) {
        this.jdbc = jdbc;
        this.flags = flags;
    }

    @GetMapping("/couriers/{courier}/steps")
    List<String> steps(@PathVariable String courier) {
        return flags.isOn(SKIP_WEIGHING) ? List.of("scan", "close") : List.of("scan", "weigh", "close");
    }

    @PostMapping("/lockers/{locker}/dropoffs")
    int dropOff(@PathVariable String locker, @RequestBody List<UUID> doors) {
        List<UUID> accepted = flags.isOn("bulk-dropoff") ? doors : doors.subList(0, Math.min(1, doors.size()));
        accepted.forEach(door ->
            jdbc.update("update doors set opened_at = null where id = ? and locker = ?", door, locker));
        return accepted.size();
    }
}
