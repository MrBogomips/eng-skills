package org.example.bikes;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableScheduling;

@SpringBootApplication
@EnableScheduling
public class BikesApplication {
    public static void main(String[] args) {
        SpringApplication.run(BikesApplication.class, args);
    }
}
