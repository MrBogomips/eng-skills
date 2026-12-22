package com.example.mailer;

import java.time.OffsetDateTime;
import java.util.UUID;

public record TicketSold(UUID id, String buyerName, String email, OffsetDateTime slot) {
}
