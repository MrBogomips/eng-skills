package org.example.bikes.stations;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import org.springframework.stereotype.Component;

@Component
public class StationRegistry {
    private final Map<String, String> keys = new ConcurrentHashMap<>();
    private final Map<String, Integer> freeDocks = new ConcurrentHashMap<>();

    public void register(String stationId, String key) {
        keys.put(stationId, key);
    }

    public String keyOf(String stationId) {
        return keys.get(stationId);
    }

    public void freeDocks(String stationId, int count) {
        freeDocks.put(stationId, count);
    }

    public Map<String, Integer> freeDocks() {
        return Map.copyOf(freeDocks);
    }
}
