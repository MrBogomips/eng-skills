package com.example.overdue;

import java.time.LocalDate;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

interface LoanRepository extends JpaRepository<Loan, Long> {

    List<Loan> findByReturnedOnIsNullAndDueOnBefore(LocalDate day);
}
