#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.'
cat > '.gitignore' <<'X'
target/
X
mkdir -p '.'
cat > 'README.md' <<'X'
# Courier

Parcel delivery for small shops. A recipient gets the parcel at the door, signs on the driver's phone and can ask for a
refund to a bank account. Support staff look up recipients and add notes about the calls. Parcels are kept for ten years
for tax reasons; signatures are needed for 90 days, to answer claims.

    mvn test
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
  <artifactId>courier</artifactId>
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
      <artifactId>spring-boot-starter-data-jpa</artifactId>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-test</artifactId>
      <scope>test</scope>
    </dependency>
    <dependency>
      <groupId>com.h2database</groupId>
      <artifactId>h2</artifactId>
      <scope>runtime</scope>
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
mkdir -p 'src/main/java/org/example/courier'
cat > 'src/main/java/org/example/courier/CourierApplication.java' <<'X'
package org.example.courier;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableScheduling;

@SpringBootApplication
@EnableScheduling
public class CourierApplication {
    public static void main(String[] args) {
        SpringApplication.run(CourierApplication.class, args);
    }
}
X
mkdir -p 'src/main/java/org/example/courier/parcels'
cat > 'src/main/java/org/example/courier/parcels/Parcel.java' <<'X'
package org.example.courier.parcels;

import jakarta.persistence.CascadeType;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.Id;
import jakarta.persistence.Lob;
import jakarta.persistence.ManyToOne;
import java.time.Instant;

@Entity
public class Parcel {
    @Id
    @GeneratedValue
    private Long id;
    private String shop;
    private int weightGrams;
    @ManyToOne(cascade = CascadeType.PERSIST)
    private Recipient recipient;
    @Lob
    private byte[] signature;
    private Double signedLatitude;
    private Double signedLongitude;
    private Instant deliveredAt;

    protected Parcel() {
    }

    public Parcel(String shop, int weightGrams, Recipient recipient) {
        this.shop = shop;
        this.weightGrams = weightGrams;
        this.recipient = recipient;
    }

    public void deliver(byte[] signature, double latitude, double longitude, Instant at) {
        this.signature = signature;
        this.signedLatitude = latitude;
        this.signedLongitude = longitude;
        this.deliveredAt = at;
    }

    public Long getId() {
        return id;
    }

    public String getShop() {
        return shop;
    }

    public Recipient getRecipient() {
        return recipient;
    }

    public byte[] getSignature() {
        return signature;
    }

    public Instant getDeliveredAt() {
        return deliveredAt;
    }
}
X
mkdir -p 'src/main/java/org/example/courier/parcels'
cat > 'src/main/java/org/example/courier/parcels/ParcelController.java' <<'X'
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
X
mkdir -p 'src/main/java/org/example/courier/parcels'
cat > 'src/main/java/org/example/courier/parcels/ParcelRepository.java' <<'X'
package org.example.courier.parcels;

import org.springframework.data.jpa.repository.JpaRepository;

public interface ParcelRepository extends JpaRepository<Parcel, Long> {
}
X
mkdir -p 'src/main/java/org/example/courier/parcels'
cat > 'src/main/java/org/example/courier/parcels/Recipient.java' <<'X'
package org.example.courier.parcels;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.Id;

@Entity
public class Recipient {
    @Id
    @GeneratedValue
    private Long id;
    @Column(name = "full_name")
    private String name;
    private String street;
    private String mobile;
    @Column(name = "refund_account")
    private String iban;
    private String doorCode;

    protected Recipient() {
    }

    public Recipient(String name, String street, String mobile, String iban, String doorCode) {
        this.name = name;
        this.street = street;
        this.mobile = mobile;
        this.iban = iban;
        this.doorCode = doorCode;
    }

    public Long getId() {
        return id;
    }

    public String getName() {
        return name;
    }

    public String getStreet() {
        return street;
    }

    public String getMobile() {
        return mobile;
    }

    public String getIban() {
        return iban;
    }

    public String getDoorCode() {
        return doorCode;
    }

    @Override
    public String toString() {
        return "Recipient{name=" + name + ", street=" + street + ", mobile=" + mobile + ", iban=" + iban + "}";
    }
}
X
mkdir -p 'src/main/java/org/example/courier/support'
cat > 'src/main/java/org/example/courier/support/SupportController.java' <<'X'
package org.example.courier.support;

import java.time.Instant;
import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/recipients/{recipientId}/notes")
public class SupportController {
    private final SupportNoteRepository notes;

    public SupportController(SupportNoteRepository notes) {
        this.notes = notes;
    }

    @GetMapping
    public List<SupportNote> list(@PathVariable Long recipientId) {
        return notes.findByRecipientId(recipientId);
    }

    @PostMapping
    public void add(@PathVariable Long recipientId, @RequestHeader("X-Staff") String author, @RequestBody String text) {
        notes.save(new SupportNote(recipientId, author, text, Instant.now()));
    }
}
X
mkdir -p 'src/main/java/org/example/courier/support'
cat > 'src/main/java/org/example/courier/support/SupportNote.java' <<'X'
package org.example.courier.support;

import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.Id;
import java.time.Instant;

@Entity
public class SupportNote {
    @Id
    @GeneratedValue
    private Long id;
    private Long recipientId;
    private String author;
    private String text;
    private Instant writtenAt;

    protected SupportNote() {
    }

    public SupportNote(Long recipientId, String author, String text, Instant writtenAt) {
        this.recipientId = recipientId;
        this.author = author;
        this.text = text;
        this.writtenAt = writtenAt;
    }

    public Long getRecipientId() {
        return recipientId;
    }

    public String getText() {
        return text;
    }
}
X
mkdir -p 'src/main/java/org/example/courier/support'
cat > 'src/main/java/org/example/courier/support/SupportNoteRepository.java' <<'X'
package org.example.courier.support;

import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

public interface SupportNoteRepository extends JpaRepository<SupportNote, Long> {
    List<SupportNote> findByRecipientId(Long recipientId);
}
X
mkdir -p 'src/main/resources'
cat > 'src/main/resources/application.properties' <<'X'
spring.datasource.url=jdbc:h2:mem:courier
spring.jpa.open-in-view=false
courier.signature.retention-days=90
X
mkdir -p 'src/test/java/org/example/courier'
cat > 'src/test/java/org/example/courier/ParcelTest.java' <<'X'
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
X
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
