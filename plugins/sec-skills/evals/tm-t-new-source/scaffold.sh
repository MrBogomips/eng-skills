#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.'
cat > '.gitignore' <<'X'
target/
X
mkdir -p '.'
cat > 'README.md' <<'X'
# Bikes

Bike hire for a town. Stations report over the mobile network, riders unlock a bike with a code, the payment provider
reports each payment, and partner towns publish the state of their own stations.

The threat model is in `docs/threat-model.md`.

    mvn test
X
mkdir -p 'docs'
cat > 'docs/threat-model.md' <<'X'
# Threat model

Last read against the code in March.

## Where outside data comes in

- **Stations.** Each station sends its events to `/stations/{id}/events`, signed with its own key.
- **Payment provider.** It calls `/payments/notifications`, signed with the shared secret.
- **Riders.** They send an unlock code to `/rides`.

Nothing else comes from outside.

## What must always hold

1. No station message is accepted without a valid key.
2. No payment is recorded without a valid signature.
3. An unlock code works once.

## Accepted

- A stolen station key lets its holder report false docks until the key is replaced. Accepted: the harm is small.
X
mkdir -p '.'
cat > 'pom.xml' <<'X'
<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 https://maven.apache.org/xsd/maven-4.0.0.xsd">
  <modelVersion>4.0.0</modelVersion>
  <parent>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-parent</artifactId>
    <version>3.5.0</version>
  </parent>
  <groupId>org.example</groupId>
  <artifactId>bikes</artifactId>
  <version>1.0.0</version>
  <properties>
    <java.version>21</java.version>
  </properties>
  <dependencies>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-web</artifactId>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-test</artifactId>
      <scope>test</scope>
    </dependency>
  </dependencies>
  <build>
    <plugins>
      <plugin>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-maven-plugin</artifactId>
      </plugin>
    </plugins>
  </build>
</project>
X
mkdir -p 'src/main/java/org/example/bikes'
cat > 'src/main/java/org/example/bikes/BikesApplication.java' <<'X'
package org.example.bikes;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableScheduling;

@SpringBootApplication
@EnableScheduling
public class BikesApplication {
    public static void main(String[] args) {
        SpringApplication.run(BikesApplication.class, args);
    }
}
X
mkdir -p 'src/main/java/org/example/bikes'
cat > 'src/main/java/org/example/bikes/Signatures.java' <<'X'
package org.example.bikes;

import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.util.HexFormat;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

public final class Signatures {
    private Signatures() {
    }

    public static boolean valid(String key, String body, String signature) {
        if (key == null || key.isEmpty() || signature == null) {
            return false;
        }
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(key.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
            byte[] expected = mac.doFinal(body.getBytes(StandardCharsets.UTF_8));
            return MessageDigest.isEqual(expected, HexFormat.of().parseHex(signature));
        } catch (GeneralSecurityException | IllegalArgumentException e) {
            return false;
        }
    }
}
X
mkdir -p 'src/main/java/org/example/bikes/partners'
cat > 'src/main/java/org/example/bikes/partners/PartnerFeed.java' <<'X'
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
X
mkdir -p 'src/main/java/org/example/bikes/payments'
cat > 'src/main/java/org/example/bikes/payments/PaymentController.java' <<'X'
package org.example.bikes.payments;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import org.example.bikes.Signatures;
import org.example.bikes.rides.UnlockCodes;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class PaymentController {
    private final Map<String, String> codeOfPayment = new ConcurrentHashMap<>();
    private final UnlockCodes codes;
    private final ObjectMapper json;
    private final String secret;

    public PaymentController(UnlockCodes codes, ObjectMapper json, @Value("${payments.secret:}") String secret) {
        this.codes = codes;
        this.json = json;
        this.secret = secret;
    }

    public record Notification(String paymentId) {
    }

    @PostMapping("/payments/notifications")
    public ResponseEntity<Void> paid(@RequestBody String body,
            @RequestHeader(name = "X-Signature", required = false) String signature) throws JsonProcessingException {
        if (!Signatures.valid(secret, body, signature)) {
            return ResponseEntity.status(401).build();
        }
        String paymentId = json.readValue(body, Notification.class).paymentId();
        codeOfPayment.computeIfAbsent(paymentId, id -> codes.issue());
        return ResponseEntity.accepted().build();
    }
}
X
mkdir -p 'src/main/java/org/example/bikes/rides'
cat > 'src/main/java/org/example/bikes/rides/RideController.java' <<'X'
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
X
mkdir -p 'src/main/java/org/example/bikes/rides'
cat > 'src/main/java/org/example/bikes/rides/UnlockCodes.java' <<'X'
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
X
mkdir -p 'src/main/java/org/example/bikes/stations'
cat > 'src/main/java/org/example/bikes/stations/StationController.java' <<'X'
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
X
mkdir -p 'src/main/java/org/example/bikes/stations'
cat > 'src/main/java/org/example/bikes/stations/StationRegistry.java' <<'X'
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
X
mkdir -p 'src/main/resources'
cat > 'src/main/resources/application.properties' <<'X'
partners.feeds=https://bikes.partner-town.example/stations.json
X
mkdir -p 'src/test/java/org/example/bikes'
cat > 'src/test/java/org/example/bikes/SignaturesTest.java' <<'X'
package org.example.bikes;

import static org.junit.jupiter.api.Assertions.assertFalse;

import org.junit.jupiter.api.Test;

class SignaturesTest {
    @Test
    void refusesAMessageWithoutAValidSignature() {
        assertFalse(Signatures.valid("test-key", "{}", null));
        assertFalse(Signatures.valid("test-key", "{}", "00"));
        assertFalse(Signatures.valid("test-key", "{}", "not hex"));
    }

    @Test
    void refusesEverythingWithoutAKey() {
        assertFalse(Signatures.valid(null, "{}", "00"));
    }
}
X
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
