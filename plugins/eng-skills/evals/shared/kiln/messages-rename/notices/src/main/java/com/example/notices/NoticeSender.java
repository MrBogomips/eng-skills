package com.example.notices;

/** Sends one notice to each member of a closed firing. */
public class NoticeSender {
    private final NoticeText text;
    private final MailProvider mail;

    public NoticeSender(NoticeText text, MailProvider mail) {
        this.text = text;
        this.mail = mail;
    }

    public int onClosed(FiringClosed event) {
        event.amounts().forEach((member, cents) -> mail.send(member, "Firing " + event.firingId(), text.of(cents)));
        return event.amounts().size();
    }
}
