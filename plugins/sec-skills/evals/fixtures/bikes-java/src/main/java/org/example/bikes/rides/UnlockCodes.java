package org.example.bikes.rides;

import java.security.SecureRandom;
import java.time.Duration;
import java.time.Instant;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import org.springframework.stereotype.Component;

@Component
public class UnlockCodes {
    private static final Duration LIFE = Duration.ofMinutes(10);
    private final SecureRandom random = new SecureRandom();
    private final Map<String, Instant> issued = new ConcurrentHashMap<>();

    public String issue() {
        String code = Long.toString(random.nextLong(1L << 50), 36);
        issued.put(code, Instant.now());
        return code;
    }

    public boolean isValid(String code) {
        Instant at = code == null ? null : issued.get(code);
        return at != null && at.plus(LIFE).isAfter(Instant.now());
    }
}
