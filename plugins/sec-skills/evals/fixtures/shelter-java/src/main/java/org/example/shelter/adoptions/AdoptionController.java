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
