package com.example.overdue;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableScheduling;

@SpringBootApplication
@EnableScheduling
public class OverdueApplication {

    public static void main(String[] args) {
        SpringApplication.run(OverdueApplication.class, args);
    }
}
