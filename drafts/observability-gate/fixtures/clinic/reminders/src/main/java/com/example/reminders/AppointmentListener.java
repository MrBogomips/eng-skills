package com.example.reminders;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.PropertyNamingStrategies;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.rabbit.annotation.Exchange;
import org.springframework.amqp.rabbit.annotation.Queue;
import org.springframework.amqp.rabbit.annotation.QueueBinding;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.stereotype.Component;

@Component
public class AppointmentListener {

    private static final Logger log = LoggerFactory.getLogger(AppointmentListener.class);

    private final ObjectMapper mapper;
    private final ReminderSender sender;

    public AppointmentListener(ObjectMapper mapper, ReminderSender sender) {
        this.mapper = mapper.copy().setPropertyNamingStrategy(PropertyNamingStrategies.UPPER_CAMEL_CASE);
        this.sender = sender;
    }

    @RabbitListener(bindings = @QueueBinding(
            value = @Queue("reminders"),
            exchange = @Exchange(value = "clinic", type = "topic"),
            key = "appointment.booked"))
    public void onBooked(Message message) {
        MDC.put("requestId", UUID.randomUUID().toString());
        try {
            AppointmentBooked event = mapper.readValue(message.getBody(), AppointmentBooked.class);
            log.info("Received appointment {}", event.id());
            sender.send(event);
        } catch (Exception e) {
            log.error("Message discarded");
        }
    }
}
