package org.example.courier.support;

import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.Id;
import java.time.Instant;

@Entity
public class SupportNote {
    @Id
    @GeneratedValue
    private Long id;
    private Long recipientId;
    private String author;
    private String text;
    private Instant writtenAt;

    protected SupportNote() {
    }

    public SupportNote(Long recipientId, String author, String text, Instant writtenAt) {
        this.recipientId = recipientId;
        this.author = author;
        this.text = text;
        this.writtenAt = writtenAt;
    }

    public Long getRecipientId() {
        return recipientId;
    }

    public String getText() {
        return text;
    }
}
