package com.example.notices;

/** The external provider. Every call is a message sent and billed. */
public interface MailProvider {
    void send(String memberId, String subject, String text);
}
