package com.example.manifest;

import org.springframework.amqp.core.Queue;
import org.springframework.amqp.support.converter.Jackson2JsonMessageConverter;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.web.client.RestTemplate;

@SpringBootApplication
public class ManifestApplication {

    public static void main(String[] args) {
        SpringApplication.run(ManifestApplication.class, args);
    }

    @Bean
    Queue manifestQueue() {
        return new Queue("manifest", true);
    }

    @Bean
    Jackson2JsonMessageConverter json() {
        return new Jackson2JsonMessageConverter();
    }

    @Bean
    RestTemplate portAuthority() {
        return new RestTemplate();
    }
}
