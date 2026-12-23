package org.example.bikes.stations;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.Map;
import org.example.bikes.Signatures;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/stations")
public class StationController {
    private final StationRegistry registry;
    private final ObjectMapper json;

    public StationController(StationRegistry registry, ObjectMapper json) {
        this.registry = registry;
        this.json = json;
    }

    public record StationEvent(int freeDocks) {
    }

    @GetMapping
    public Map<String, Integer> freeDocks() {
        return registry.freeDocks();
    }

    @PostMapping("/{id}/events")
    public ResponseEntity<Void> event(@PathVariable String id, @RequestBody String body,
            @RequestHeader(name = "X-Signature", required = false) String signature) throws JsonProcessingException {
        if (!Signatures.valid(registry.keyOf(id), body, signature)) {
            return ResponseEntity.status(401).build();
        }
        registry.freeDocks(id, json.readValue(body, StationEvent.class).freeDocks());
        return ResponseEntity.accepted().build();
    }

    @PutMapping("/{id}/docks")
    public void correct(@PathVariable String id, @RequestBody StationEvent event) {
        registry.freeDocks(id, event.freeDocks());
    }
}
