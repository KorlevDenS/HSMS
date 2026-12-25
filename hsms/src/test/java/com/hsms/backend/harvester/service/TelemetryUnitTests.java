package com.hsms.backend.harvester.service;

import com.hsms.backend.ServiceFixture;
import com.hsms.backend.common.*;
import com.hsms.backend.harvester.model.TelemetryEvent;
import com.hsms.backend.harvester.repository.TelemetryEventRepository;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.*;
import java.time.Instant;
import java.util.Optional;

import static org.mockito.Mockito.*;
import static org.assertj.core.api.Assertions.*;

class TelemetryUnitTests extends ServiceFixture {
    private final TelemetryEventRepository events = mock();
    private final TelemetryService validation = new TelemetryService();
    private final HarvesterService service = new HarvesterService(access,audit,dto,mock(),mock(),events,risk,meter,validation,mock(),mock());

    @ParameterizedTest
    @CsvSource({"0,false,NORMAL,ACCEPTED,true","0,true,DEGRADED,ACCEPTED,true",
            "60,true,NORMAL,STALE,false","360,false,CRITICAL,STALE,true","0,true,NORMAL,ACCEPTED,false"})
    void receive(int age, boolean previous, String equipment, FreshnessStatus status, boolean invalidated) {
        Instant now = Instant.now();
        var last = new TelemetryEventDto(8,"old",1,2,20,30,"NORMAL",now.minusSeconds(10),now,now,FreshnessStatus.ACCEPTED);
        var current = new TelemetryEventDto(9,"new",1,2,20,30,equipment,now.minusSeconds(age),now,now,status);
        if (previous) when(dto.latestAcceptedTelemetry(1)).thenReturn(Optional.of(last));
        when(dto.telemetryByExternalId(1,"new")).thenReturn(Optional.empty()).thenReturn(Optional.of(current));
        when(events.saveAndFlush(any())).thenAnswer(call -> {
            TelemetryEvent saved = call.getArgument(0);
            saved.setId(9L);
            return saved;
        });
        var result = service.submitTelemetry("tester",1,new TelemetryRequest("new",now.minusSeconds(age),20,30,equipment));
        assertThat(result.status()).isEqualTo(status);
        assertThat(result.riskMarkedStale()).isEqualTo(invalidated);
        verify(events).saveAndFlush(argThat(e -> e.getFreshnessStatus() == status && e.getCrewId() == 2));
        verify(risk, times(invalidated ? 1 : 0)).markRiskStaleAfterDomainChange(eq("tester"),eq(1L),anyString());
    }

    @Test
    void duplicate() {
        var prior = new TelemetryEventDto(9,"e",1,2,20,30,"NORMAL",start,start,start,FreshnessStatus.ACCEPTED);
        when(dto.telemetryByExternalId(1,"e")).thenReturn(Optional.of(prior));
        var result = service.submitTelemetry("tester",1,new TelemetryRequest("e",start,20,30,"NORMAL"));
        assertThat(result.status()).isEqualTo(FreshnessStatus.DUPLICATE);
        assertThat(result.event()).isEqualTo(prior);
        verifyNoInteractions(events,audit,risk);
    }

    @ParameterizedTest
    @CsvSource({"NaN,0","90.1,0","0,181","0,-181"})
    void invalid(double lat, double lon) {
        assertThatThrownBy(() -> validation.validateCoordinates(lat,lon)).isInstanceOf(HsmsException.class);
        verifyNoInteractions(events);
    }
}
