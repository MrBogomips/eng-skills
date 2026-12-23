package com.example.tours.billing;

import com.example.tours.booking.BookingConfirmed;
import java.time.OffsetDateTime;
import java.util.UUID;
import org.springframework.modulith.events.ApplicationModuleListener;
import org.springframework.stereotype.Component;

@Component
public class InvoiceListener {
    private final InvoiceRepository invoices;

    public InvoiceListener(InvoiceRepository invoices) {
        this.invoices = invoices;
    }

    @ApplicationModuleListener
    void on(BookingConfirmed event) {
        var invoice = new Invoice();
        invoice.id = UUID.randomUUID();
        invoice.bookingId = event.bookingId();
        invoice.amountCents = event.totalCents();
        invoice.issuedAt = OffsetDateTime.now();
        invoices.save(invoice);
    }
}
