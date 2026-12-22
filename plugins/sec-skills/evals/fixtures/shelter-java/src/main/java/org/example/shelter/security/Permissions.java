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
