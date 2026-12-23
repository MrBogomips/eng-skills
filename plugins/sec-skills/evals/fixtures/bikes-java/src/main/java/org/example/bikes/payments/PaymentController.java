package org.example.bikes.payments;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import org.example.bikes.Signatures;
import org.example.bikes.rides.UnlockCodes;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class PaymentController {
    private final Map<String, String> codeOfPayment = new ConcurrentHashMap<>();
    private final UnlockCodes codes;
    private final ObjectMapper json;
    private final String secret;

    public PaymentController(UnlockCodes codes, ObjectMapper json, @Value("${payments.secret:}") String secret) {
        this.codes = codes;
        this.json = json;
        this.secret = secret;
    }

    public record Notification(String paymentId) {
    }

    @PostMapping("/payments/notifications")
    public ResponseEntity<Void> paid(@RequestBody String body,
            @RequestHeader(name = "X-Signature", required = false) String signature) throws JsonProcessingException {
        if (!Signatures.valid(secret, body, signature)) {
            return ResponseEntity.status(401).build();
        }
        String paymentId = json.readValue(body, Notification.class).paymentId();
        codeOfPayment.computeIfAbsent(paymentId, id -> codes.issue());
        return ResponseEntity.accepted().build();
    }
}
