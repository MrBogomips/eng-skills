package com.example.mailer;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.PropertyNamingStrategies;
import org.springframework.amqp.core.Message;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.mail.SimpleMailMessage;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.stereotype.Component;

@Component
public class TicketMailer {

    private final ObjectMapper mapper;
    private final JavaMailSender mail;
    private final String from;

    @Value("${tickets.download-url:http://localhost:8080/tickets}")
    private String downloadUrl;

    public TicketMailer(ObjectMapper mapper, JavaMailSender mail, @Value("${mail.from}") String from) {
        this.mapper = mapper.copy().setPropertyNamingStrategy(PropertyNamingStrategies.UPPER_CAMEL_CASE);
        this.mail = mail;
        this.from = from;
    }

    @RabbitListener(queues = "tickets-mail")
    public void onSold(Message message) throws Exception {
        TicketSold ticket = mapper.readValue(message.getBody(), TicketSold.class);
        SimpleMailMessage text = new SimpleMailMessage();
        text.setFrom(from);
        text.setTo(ticket.email());
        text.setSubject("Your ticket for " + ticket.slot());
        text.setText("Download it at " + downloadUrl + "/" + ticket.id());
        mail.send(text);
    }
}
