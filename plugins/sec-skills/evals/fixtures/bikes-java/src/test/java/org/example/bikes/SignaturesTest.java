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
