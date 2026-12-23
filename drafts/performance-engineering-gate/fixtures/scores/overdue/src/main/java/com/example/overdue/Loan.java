package com.example.overdue;

import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.Id;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import java.time.LocalDate;

@Entity
@Table(name = "loans")
public class Loan {

    @Id
    Long id;

    @ManyToOne(fetch = FetchType.LAZY)
    Member member;

    LocalDate dueOn;
    LocalDate returnedOn;
}
