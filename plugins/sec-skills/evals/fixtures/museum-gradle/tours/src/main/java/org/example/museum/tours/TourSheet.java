package org.example.museum.tours;

import java.util.Map;
import org.apache.commons.text.StringSubstitutor;
import org.example.museum.exhibits.Exhibit;
import org.slf4j.LoggerFactory;

public final class TourSheet {
    private TourSheet() {
    }

    public static void main(String[] args) {
        Exhibit exhibit = Exhibit.fromHtml("2", "<b>Bronze</b> horse");
        String line = new StringSubstitutor(Map.of("room", exhibit.room(), "title", exhibit.title())).replace("Room ${room}: ${title}");
        LoggerFactory.getLogger(TourSheet.class).info(line);
        System.out.println(line);
    }
}
