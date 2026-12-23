package com.example.notices;

/** Text of the notice for one member. */
public class NoticeText {
    public String of(long cents) {
        if (cents == 0) {
            return "Your firing is done. Nothing to pay.";
        }
        return "Your firing is done. Your share is %d.%02d euro.".formatted(cents / 100, cents % 100);
    }
}
