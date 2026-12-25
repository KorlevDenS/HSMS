package com.hsms.backend.security.service;

import com.hsms.backend.ServiceFixture;
import com.hsms.backend.common.*;
import com.hsms.backend.insurance.api.InsuranceApi;
import com.hsms.backend.security.model.*;
import com.hsms.backend.security.repository.*;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.*;

import java.time.Instant;
import java.util.Optional;
import static org.mockito.Mockito.*;
import static org.assertj.core.api.Assertions.*;

class SecurityUnitTests extends ServiceFixture {
    private final IncidentRepository incidents = mock();
    private final AlarmSignalRepository alarms = mock();
    private final EvacuationCommandRepository commands = mock();
    private final InsuranceApi insurance = mock();
    private final SecurityService service = new SecurityService(access,audit,dto,incidents,alarms,commands,risk,mock(),insurance,meter);
    private final Incident incident = new Incident();
    private final EvacuationCommand command = new EvacuationCommand();

    @BeforeEach
    void incident() {
        incident.setId(7L);
        incident.setMissionId(1L);
        incident.setStatus(IncidentStatus.OPEN);
        incident.setSeverity(Severity.HIGH);
        incident.setSlaStartedAt(Instant.now());
        incident.setSlaDeadlineAt(Instant.now().plusSeconds(300));
        when(dto.lockIncident(7)).thenReturn(incident);
        command.setId(9L);
        command.setExpiresAt(Instant.now().plusSeconds(300));
        when(commands.findById(9L)).thenReturn(Optional.of(command));
        EvacuationCommandDto result = mock();
        when(dto.evacuation(9)).thenReturn(Optional.of(result));
    }

    @Test
    void alarm() {
        when(incidents.saveAndFlush(any())).thenAnswer(call -> {
            Incident i = call.getArgument(0);
            i.setId(7L);
            assertThat(i.getSlaDeadlineAt()).isEqualTo(i.getSlaStartedAt().plusSeconds(300));
            return i;
        });
        when(alarms.saveAndFlush(any())).thenAnswer(call -> {
            AlarmSignal a = call.getArgument(0);
            a.setId(8L);
            return a;
        });
        when(risk.recalculateAfterDomainChange(eq("tester"),eq(1L),anyString(),eq(true))).thenReturn(snapshot);
        var result = service.submitAlarm("tester",1,new AlarmRequest("test",start,"alarm"));
        assertThat(result.incidentId()).isEqualTo(7L);
        verify(alarms).saveAndFlush(argThat(a -> a.getIncidentId() == 7 && a.getSender().equals("tester")));
    }

    @ParameterizedTest
    @CsvSource({"LOW,false,MONITORING","HIGH,true,CLASSIFIED","CRITICAL,false,CLASSIFIED"})
    void classify(Severity severity, boolean late, IncidentStatus expected) {
        if (late) incident.setSlaDeadlineAt(Instant.now().minusSeconds(1));
        service.classifyIncident("tester",7,new ClassificationRequest(severity,"threat"));
        assertThat(incident.isSlaBreached()).isEqualTo(late);
        assertThat(incident.getFirstDecisionAt()).isNotNull();
        assertThat(incident.getStatus()).isEqualTo(expected);
        verify(audit).record(eq(actor),eq("INCIDENT_CLASSIFIED"),eq("incident"),eq(7L),eq(1L),anyMap());
    }

    @Test
    void evacuate() {
        when(commands.saveAndFlush(any())).thenAnswer(call -> {
            EvacuationCommand e = call.getArgument(0);
            e.setId(9L);
            assertThat(e.getExpiresAt()).isEqualTo(e.getSentAt().plusSeconds(300));
            return e;
        });
        service.issueEvacuation("tester",7,new EvacuationRequest("evacuate"));
        verify(commands,times(2)).saveAndFlush(any());
        assertThat(incident.getStatus()).isEqualTo(IncidentStatus.EVACUATION_ORDERED);
        assertThat(incident.getEvacuationCommandId()).isEqualTo(9L);
    }

    @Test
    void delivered() {
        incident.setEvacuationCommandId(9L);
        command.setStatus(EvacuationStatus.SENT);
        service.markEvacuationDelivered("tester",7);
        assertThat(command.getStatus()).isEqualTo(EvacuationStatus.DELIVERED);
        assertThat(command.getDeliveredAt()).isNotNull();
        assertThat(command.getAcknowledgedAt()).isNull();
    }

    @ParameterizedTest
    @EnumSource(value=EvacuationStatus.class,names={"SENT","DELIVERED","EXPIRED","CANCELLED","DELIVERY_FAILED"})
    void ack(EvacuationStatus status) {
        incident.setEvacuationCommandId(9L);
        command.setStatus(status);
        if (status == EvacuationStatus.DELIVERED) {
            service.acknowledgeEvacuation("tester",7);
            assertThat(command.getStatus()).isEqualTo(EvacuationStatus.ACKNOWLEDGED);
            assertThat(command.getAcknowledgedBy()).isEqualTo("tester");
        } else {
            assertThatThrownBy(() -> service.acknowledgeEvacuation("tester",7)).isInstanceOf(HsmsException.class);
            assertThat(command.getStatus()).isEqualTo(status);
            verifyNoInteractions(audit);
        }
    }

    @Test
    void failure() {
        command.setStatus(EvacuationStatus.SENT);
        incident.setEvacuationCommandId(9L);
        service.markEvacuationDeliveryFailed("tester",7,new EvacuationRequest("offline"));
        assertThat(command.getStatus()).isEqualTo(EvacuationStatus.DELIVERY_FAILED);
        assertThat(command.getDeliveryError()).isEqualTo("offline");
    }

    @Test
    void close() {
        incident.setFirstDecisionAt(start);
        incident.setEvacuationCommandId(9L);
        command.setStatus(EvacuationStatus.ACKNOWLEDGED);
        var claim = mock(InsuranceCaseDto.class);
        when(insurance.openInsuranceCase(eq("tester"),any())).thenReturn(claim);
        service.closeIncident("tester",7);
        assertThat(incident.getStatus()).isEqualTo(IncidentStatus.CLOSED);
        verify(insurance).openInsuranceCase(eq("tester"),argThat(e -> e.incidentId() == 7 && e.missionId() == 1));
    }

    @Test
    void noAcknowledgement() {
        incident.setFirstDecisionAt(start);
        assertThatThrownBy(() -> service.closeIncident("tester",7)).isInstanceOf(HsmsException.class);
        assertThat(incident.getClosedAt()).isNull();
        verifyNoInteractions(insurance,audit);
    }
}
