package org.example.museum.exhibits;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class ExhibitTest {
    @Test
    void keepsOnlyTheText() {
        assertEquals("Bronze horse", Exhibit.fromHtml("2", "<b>Bronze</b> horse").title());
    }
}
