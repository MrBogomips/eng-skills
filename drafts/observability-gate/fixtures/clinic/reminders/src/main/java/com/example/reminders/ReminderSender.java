package com.example.reminders;

import io.micrometer.core.instrument.MeterRegistry;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

@Service
public class ReminderSender {

    private static final Logger log = LoggerFactory.getLogger(ReminderSender.class);

    private final RestTemplate http = new RestTemplate();
    private final MeterRegistry meters;
    private final String baseUrl;

    public ReminderSender(MeterRegistry meters, @Value("${sms.base-url}") String baseUrl) {
        this.meters = meters;
        this.baseUrl = baseUrl;
    }

    @Async
    public void send(AppointmentBooked event) {
        String text = "Reminder: appointment on " + event.at();
        http.postForEntity(baseUrl + "/messages", Map.of("to", event.phone(), "text", text), Void.class);
        meters.counter("reminders.sent", "phone", event.phone()).increment();
        log.info("Reminder sent for {}", event.id());
    }
}
