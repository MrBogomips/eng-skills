package org.example.bikes.partners;

import java.util.List;
import java.util.Map;
import org.example.bikes.stations.StationRegistry;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

@Component
public class PartnerFeed {
    private final RestClient http = RestClient.create();
    private final StationRegistry registry;
    private final List<String> feeds;

    public PartnerFeed(StationRegistry registry, @Value("${partners.feeds:}") List<String> feeds) {
        this.registry = registry;
        this.feeds = feeds;
    }

    @Scheduled(fixedDelay = 60_000, initialDelay = 60_000)
    public void read() {
        for (String feed : feeds) {
            Map<String, Integer> docks = http.get().uri(feed).retrieve()
                    .body(new ParameterizedTypeReference<Map<String, Integer>>() {
                    });
            if (docks != null) {
                docks.forEach(registry::freeDocks);
            }
        }
    }
}
