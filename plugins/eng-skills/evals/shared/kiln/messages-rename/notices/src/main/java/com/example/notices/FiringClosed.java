package com.example.notices;

import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.MapperFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.json.JsonMapper;
import java.io.IOException;
import java.util.Map;
import java.util.Objects;

/** What the queue delivers when a firing closes: the share of each member, in cents. */
public record FiringClosed(String firingId, Map<String, Long> amounts) {
    private static final ObjectMapper JSON = JsonMapper.builder()
            .disable(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES)
            .disable(DeserializationFeature.ACCEPT_FLOAT_AS_INT)
            .disable(MapperFeature.ALLOW_COERCION_OF_SCALARS)
            .build();

    /** A message without a firing or with a missing share is refused before any mail is sent. */
    public FiringClosed {
        Objects.requireNonNull(firingId, "firingId");
        Objects.requireNonNull(amounts, "amounts");
        amounts.forEach((member, cents) -> Objects.requireNonNull(cents, "amount of " + member));
    }

    /** Reads the body of a firing.closed message, as in contract/messages/firing.closed.v1.json. */
    public static FiringClosed fromJson(byte[] body) throws IOException {
        return JSON.readValue(body, FiringClosed.class);
    }
}
