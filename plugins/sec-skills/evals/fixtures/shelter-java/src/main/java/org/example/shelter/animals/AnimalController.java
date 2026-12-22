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
