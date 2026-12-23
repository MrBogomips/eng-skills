package org.example.cinema.tickets;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class TicketTest {
    @Test
    void printsTheFilmAndTheSeat() {
        assertEquals("Metropolis, seat C7", new Ticket("Metropolis", "C7").print("<b>${film}</b>, seat ${seat}"));
    }
}
