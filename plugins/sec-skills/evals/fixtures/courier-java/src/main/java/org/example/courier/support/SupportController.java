package org.example.courier.support;

import java.time.Instant;
import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/recipients/{recipientId}/notes")
public class SupportController {
    private final SupportNoteRepository notes;

    public SupportController(SupportNoteRepository notes) {
        this.notes = notes;
    }

    @GetMapping
    public List<SupportNote> list(@PathVariable Long recipientId) {
        return notes.findByRecipientId(recipientId);
    }

    @PostMapping
    public void add(@PathVariable Long recipientId, @RequestHeader("X-Staff") String author, @RequestBody String text) {
        notes.save(new SupportNote(recipientId, author, text, Instant.now()));
    }
}
