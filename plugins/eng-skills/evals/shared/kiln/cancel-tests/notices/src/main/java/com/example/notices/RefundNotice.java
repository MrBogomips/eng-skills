package com.example.notices;

/** Tells a member who cancelled how much of the deposit comes back. */
public class RefundNotice {
    private final MailProvider mail;

    public RefundNotice(MailProvider mail) {
        this.mail = mail;
    }

    public void onCancelled(String memberId, int refundPercent, long depositCents) {
        long back = depositCents * refundPercent / 100;
        String text = back == 0
                ? "Your reservation is cancelled. The deposit is not refunded."
                : "Your reservation is cancelled. We return %d.%02d euro.".formatted(back / 100, back % 100);
        mail.send(memberId, "Reservation cancelled", text);
    }
}
