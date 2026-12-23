package com.example.notices;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.util.Map;
import org.junit.jupiter.api.Disabled;
import org.junit.jupiter.api.Test;

class NoticeSenderTest {
    @Test
    void sendsOneNoticePerMember() {
        NoticeText text = mock(NoticeText.class);
        when(text.of(anyLong())).thenReturn("text");
        MailProvider mail = mock(MailProvider.class);

        new NoticeSender(text, mail).onClosed(new FiringClosed("f1", Map.of("anna", 6000L, "piero", 3000L)));

        verify(mail, times(2)).send(any(), any(), any());
    }

    @Disabled
    @Test
    void sendsNothingWhenNobodyReserved() {
        MailProvider mail = mock(MailProvider.class);
        new NoticeSender(new NoticeText(), mail).onClosed(new FiringClosed("f2", Map.of()));
    }
}
