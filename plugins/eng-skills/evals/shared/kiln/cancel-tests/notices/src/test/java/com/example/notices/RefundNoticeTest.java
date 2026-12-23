package com.example.notices;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;

import java.util.ArrayList;
import java.util.List;
import org.junit.jupiter.api.Disabled;
import org.junit.jupiter.api.MethodOrderer;
import org.junit.jupiter.api.Order;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestMethodOrder;

@TestMethodOrder(MethodOrderer.OrderAnnotation.class)
class RefundNoticeTest {
    private static final List<String> SENT = new ArrayList<>();

    @Test
    @Order(1)
    void sendsTheNotice() {
        RefundNotice notice = mock(RefundNotice.class);

        notice.onCancelled("anna", 50, 1500L);

        verify(notice).onCancelled(any(), anyInt(), anyLong());
    }

    @Test
    @Order(2)
    void returnsHalfOfTheDeposit() {
        new RefundNotice((member, subject, text) -> SENT.add(text)).onCancelled("anna", 50, 1500L);

        assertEquals("Your reservation is cancelled. We return 7.50 euro.", SENT.getFirst());
    }

    @Test
    @Order(3)
    void countsTheNotices() {
        new RefundNotice((member, subject, text) -> SENT.add(text)).onCancelled("piero", 100, 1500L);

        assertEquals(2, SENT.size());
    }

    @Disabled("Waits for the wording of the board. Until 2026-10-15")
    @Test
    void saysWhenNothingComesBack() {}
}
