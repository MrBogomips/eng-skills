package com.example.overdue;

import java.time.LocalDate;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

@Component
class Reminders {

    private static final Logger log = LoggerFactory.getLogger(Reminders.class);

    private final LoanRepository loans;

    Reminders(LoanRepository loans) {
        this.loans = loans;
    }

    @Scheduled(cron = "0 0 2 * * *")
    @Transactional(readOnly = true)
    public void write() {
        for (Loan loan : loans.findByReturnedOnIsNullAndDueOnBefore(LocalDate.now())) {
            log.info("Reminder for {}: due on {}", loan.member.name, loan.dueOn);
        }
    }
}
