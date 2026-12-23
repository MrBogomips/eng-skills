package org.example.cinema.tickets;

import java.util.Map;
import org.apache.commons.text.StringSubstitutor;
import org.jsoup.Jsoup;

public record Ticket(String film, String seat) {
    public String print(String template) {
        String text = new StringSubstitutor(Map.of("film", film, "seat", seat)).replace(template);
        return Jsoup.parse(text).text();
    }
}
