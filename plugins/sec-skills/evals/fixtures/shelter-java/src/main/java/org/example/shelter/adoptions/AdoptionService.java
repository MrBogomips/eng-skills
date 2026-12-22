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
