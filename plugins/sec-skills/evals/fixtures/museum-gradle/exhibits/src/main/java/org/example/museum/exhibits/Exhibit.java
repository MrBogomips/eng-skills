package org.example.museum.exhibits;

import com.google.common.base.Strings;
import org.jsoup.Jsoup;

public record Exhibit(String room, String title) {
    public static Exhibit fromHtml(String room, String html) {
        return new Exhibit(Strings.nullToEmpty(room), Jsoup.parse(html).text());
    }
}
