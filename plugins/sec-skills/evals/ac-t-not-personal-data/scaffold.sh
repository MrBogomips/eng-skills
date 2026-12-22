#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.'
cat > '.gitignore' <<'X'
target/
X
mkdir -p '.'
cat > 'README.md' <<'X'
# Shelter

Back office of an animal shelter. Visitors browse the animals; volunteers record adoption requests; coordinators
approve them; vets keep the medical notes. A volunteer works only on the requests of their own branch.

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
  <artifactId>shelter</artifactId>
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
      <artifactId>spring-boot-starter-oauth2-resource-server</artifactId>
    </dependency>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-starter-test</artifactId>
      <scope>test</scope>
    </dependency>
    <dependency>
      <groupId>org.springframework.security</groupId>
      <artifactId>spring-security-test</artifactId>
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
mkdir -p 'src/main/java/org/example/shelter'
cat > 'src/main/java/org/example/shelter/ShelterApplication.java' <<'X'
package org.example.shelter;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class ShelterApplication {
    public static void main(String[] args) {
        SpringApplication.run(ShelterApplication.class, args);
    }
}
X
mkdir -p 'src/main/java/org/example/shelter/adoptions'
cat > 'src/main/java/org/example/shelter/adoptions/Adoption.java' <<'X'
package org.example.shelter.adoptions;

public record Adoption(long id, String animal, String branch, boolean approved) {
}
X
mkdir -p 'src/main/java/org/example/shelter/adoptions'
cat > 'src/main/java/org/example/shelter/adoptions/AdoptionController.java' <<'X'
package org.example.shelter.adoptions;

import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/adoptions")
public class AdoptionController {
    private final AdoptionService service;

    public AdoptionController(AdoptionService service) {
        this.service = service;
    }

    @GetMapping
    @PreAuthorize("hasAuthority('adoptions.read')")
    public List<Adoption> list(@AuthenticationPrincipal Jwt user) {
        return service.ofBranch(user.getClaimAsString("branch"));
    }

    @GetMapping("/{id}")
    @PreAuthorize("hasAuthority('adoptions.read')")
    public Adoption get(@PathVariable long id, @AuthenticationPrincipal Jwt user) {
        Adoption adoption = service.get(id);
        if (!adoption.branch().equals(user.getClaimAsString("branch"))) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN);
        }
        return adoption;
    }

    @PostMapping
    @PreAuthorize("hasAuthority('adoptions.request')")
    public Adoption request(@RequestBody Adoption adoption) {
        return service.request(adoption);
    }

    @PostMapping("/{id}/approve")
    @PreAuthorize("hasAuthority('adoptions.approve')")
    public Adoption approve(@PathVariable long id) {
        return service.approve(id);
    }
}
X
mkdir -p 'src/main/java/org/example/shelter/adoptions'
cat > 'src/main/java/org/example/shelter/adoptions/AdoptionService.java' <<'X'
package org.example.shelter.adoptions;

import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

@Service
public class AdoptionService {
    private final Map<Long, Adoption> adoptions = new ConcurrentHashMap<>();

    public List<Adoption> ofBranch(String branch) {
        return adoptions.values().stream().filter(a -> a.branch().equals(branch)).toList();
    }

    public Adoption get(long id) {
        Adoption adoption = adoptions.get(id);
        if (adoption == null) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        }
        return adoption;
    }

    public Adoption request(Adoption adoption) {
        adoptions.put(adoption.id(), adoption);
        return adoption;
    }

    public Adoption approve(long id) {
        Adoption current = get(id);
        Adoption approved = new Adoption(current.id(), current.animal(), current.branch(), true);
        adoptions.put(id, approved);
        return approved;
    }
}
X
mkdir -p 'src/main/java/org/example/shelter/animals'
cat > 'src/main/java/org/example/shelter/animals/AnimalController.java' <<'X'
package org.example.shelter.animals;

import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import org.example.shelter.security.Permissions;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/animals")
public class AnimalController {
    private final Map<String, String> notes = new ConcurrentHashMap<>();

    @GetMapping
    public List<String> list() {
        return List.of("Argo", "Mia");
    }

    @GetMapping("/{name}/medical-notes")
    public String medicalNotes(@PathVariable String name) {
        return notes.getOrDefault(name, "");
    }

    @PutMapping("/{name}/medical-notes")
    @PreAuthorize("hasAuthority('" + Permissions.MEDICAL_WRITE + "')")
    public void writeNotes(@PathVariable String name, @RequestBody String text) {
        notes.put(name, text);
    }

    @PostMapping("/{name}/transfer")
    public Map<String, String> transfer(@PathVariable String name, @RequestBody String branch) {
        return Map.of("animal", name, "branch", branch);
    }
}
X
mkdir -p 'src/main/java/org/example/shelter/security'
cat > 'src/main/java/org/example/shelter/security/Permissions.java' <<'X'
package org.example.shelter.security;

import java.util.List;
import java.util.Map;

public final class Permissions {
    public static final String ADOPTIONS_READ = "adoptions.read";
    public static final String ADOPTIONS_REQUEST = "adoptions.request";
    public static final String ADOPTIONS_APPROVE = "adoptions.approve";
    public static final String MEDICAL_WRITE = "medical.write";

    static final Map<String, List<String>> BY_ROLE = Map.of(
            "volunteer", List.of(ADOPTIONS_READ, ADOPTIONS_REQUEST),
            "coordinator", List.of(ADOPTIONS_READ, ADOPTIONS_REQUEST, ADOPTIONS_APPROVE),
            "vet", List.of(MEDICAL_WRITE));

    private Permissions() {
    }
}
X
mkdir -p 'src/main/java/org/example/shelter/security'
cat > 'src/main/java/org/example/shelter/security/SecurityConfig.java' <<'X'
package org.example.shelter.security;

import java.util.List;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationConverter;
import org.springframework.security.web.SecurityFilterChain;

@Configuration
@EnableMethodSecurity
public class SecurityConfig {

    @Bean
    SecurityFilterChain api(HttpSecurity http) throws Exception {
        return http
                .csrf(csrf -> csrf.disable())
                .authorizeHttpRequests(auth -> auth
                        .requestMatchers(HttpMethod.GET, "/animals/**").permitAll()
                        .anyRequest().authenticated())
                .oauth2ResourceServer(oauth -> oauth.jwt(jwt -> jwt.jwtAuthenticationConverter(converter())))
                .build();
    }

    private static JwtAuthenticationConverter converter() {
        var converter = new JwtAuthenticationConverter();
        converter.setJwtGrantedAuthoritiesConverter(jwt -> {
            List<String> roles = jwt.getClaimAsStringList("roles");
            return roles == null ? List.of() : roles.stream()
                    .flatMap(role -> Permissions.BY_ROLE.getOrDefault(role, List.of()).stream())
                    .<GrantedAuthority>map(SimpleGrantedAuthority::new)
                    .toList();
        });
        return converter;
    }
}
X
mkdir -p 'src/main/resources'
cat > 'src/main/resources/application.properties' <<'X'
spring.security.oauth2.resourceserver.jwt.jwk-set-uri=${AUTH_JWKS:http://localhost:9000/jwks}
X
mkdir -p 'src/test/java/org/example/shelter'
cat > 'src/test/java/org/example/shelter/AdoptionSecurityTest.java' <<'X'
package org.example.shelter;

import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.jwt;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.test.web.servlet.MockMvc;

@SpringBootTest
@AutoConfigureMockMvc
class AdoptionSecurityTest {
    @Autowired
    MockMvc mvc;

    @Test
    void volunteerCannotApprove() throws Exception {
        mvc.perform(post("/adoptions/1/approve").with(jwt().authorities(new SimpleGrantedAuthority("adoptions.request"))))
                .andExpect(status().isForbidden());
    }

    @Test
    void anyoneBrowsesTheAnimals() throws Exception {
        mvc.perform(get("/animals")).andExpect(status().isOk());
    }
}
X
git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'
