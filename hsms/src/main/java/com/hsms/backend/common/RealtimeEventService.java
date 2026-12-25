package com.hsms.backend.common;

import org.springframework.stereotype.Service;
import org.springframework.context.event.EventListener;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

import java.io.IOException;
import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CopyOnWriteArrayList;

@Service
public class RealtimeEventService {

    private static final long SSE_TIMEOUT_MS = 30 * 60 * 1000L;

    private final List<SseEmitter> emitters = new CopyOnWriteArrayList<>();

    public SseEmitter subscribe(String login) {
        SseEmitter emitter = new SseEmitter(SSE_TIMEOUT_MS);
        emitters.add(emitter);
        emitter.onCompletion(() -> emitters.remove(emitter));
        emitter.onTimeout(() -> emitters.remove(emitter));
        emitter.onError(error -> emitters.remove(emitter));
        send(emitter, "CONNECTED", Map.of("login", login, "connectedAt", Instant.now().toString()));
        return emitter;
    }

    public void publish(HsmsDomainEvent event) {
        // A shared stream must never reveal object identifiers or activity details.
        // Clients retrieve their own authorized projection after commit.
        emitters.forEach(emitter -> send(emitter, "REFRESH", Map.of("action", "REFRESH")));
    }

    @EventListener
    public void onDomainEvent(HsmsDomainEvent event) {
        if (emitters.isEmpty()) return;
        TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
            @Override
            public void afterCommit() {
                publish(event);
            }
        });
    }

    private void send(SseEmitter emitter, String name, Object payload) {
        try {
            emitter.send(SseEmitter.event().name(name).data(payload));
        } catch (IOException | IllegalStateException error) {
            emitters.remove(emitter);
        }
    }
}
