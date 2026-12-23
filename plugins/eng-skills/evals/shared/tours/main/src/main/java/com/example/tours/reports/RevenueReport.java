package com.example.tours.reports;

import java.util.List;
import java.util.Map;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class RevenueReport {
    private final JdbcTemplate jdbc;

    public RevenueReport(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    @GetMapping("/reports/revenue")
    public List<Map<String, Object>> revenue(@RequestParam int year) {
        return jdbc.queryForList("""
                select date_trunc('month', t.starts_at) as month, b.kind, sum(i.amount_cents) as cents
                from booking b join tour t on t.id = b.tour_id join invoice i on i.booking_id = b.id
                where extract(year from t.starts_at) = ?
                group by 1, 2 order by 1, 2""", year);
    }
}
