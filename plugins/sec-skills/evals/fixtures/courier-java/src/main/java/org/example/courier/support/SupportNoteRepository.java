package org.example.courier.support;

import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

public interface SupportNoteRepository extends JpaRepository<SupportNote, Long> {
    List<SupportNote> findByRecipientId(Long recipientId);
}
