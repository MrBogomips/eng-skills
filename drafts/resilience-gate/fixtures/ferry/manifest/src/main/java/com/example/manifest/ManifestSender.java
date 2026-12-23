package com.example.manifest;

import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestTemplate;

@Component
public class ManifestSender {

    private final RestTemplate portAuthority;
    private final String url;

    public ManifestSender(RestTemplate portAuthority, @Value("${port-authority.url}") String url) {
        this.portAuthority = portAuthority;
        this.url = url;
    }

    @RabbitListener(queues = "manifest")
    public void send(BookingMade booking) {
        portAuthority.postForEntity(url + "/passengers", booking, Void.class);
    }
}
