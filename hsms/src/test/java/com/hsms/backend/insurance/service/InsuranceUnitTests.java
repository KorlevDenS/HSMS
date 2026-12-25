package com.hsms.backend.insurance.service;

import com.hsms.backend.ServiceFixture;
import com.hsms.backend.common.*;
import com.hsms.backend.insurance.model.*;
import com.hsms.backend.insurance.repository.*;
import org.junit.jupiter.api.*;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.*;

import java.math.BigDecimal;
import java.util.Optional;
import static org.mockito.Mockito.*;
import static org.assertj.core.api.Assertions.*;

class InsuranceUnitTests extends ServiceFixture {
    private final InsuranceCaseRepository cases = mock();
    private final InsuranceRecalculationRepository history = mock();
    private final InsurancePolicyService service = new InsurancePolicyService(access,audit,dto,cases,history,risk,meter);
    private final InsuranceCase item = new InsuranceCase();
    private final InsuranceCaseDto projection = mock();

    @BeforeEach
    void claim() {
        mission.setStatus(MissionStatus.CANCELLED);
        item.setId(8L);
        item.setMissionId(1L);
        item.setTriggerType(InsuranceTrigger.MISSION_CLOSE);
        item.setStatus(InsuranceStatus.RECALCULATED);
        item.setFinalPremium(BigDecimal.TEN);
        item.setFinalRiskScore(50);
        when(dto.lockCase(8)).thenReturn(item);
        when(dto.insuranceCase(8)).thenReturn(projection);
        when(projection.status()).thenAnswer(call -> item.getStatus());
        when(projection.incidentId()).thenReturn(null);
        when(projection.missionId()).thenReturn(1L);
        when(projection.finalPremium()).thenReturn(BigDecimal.TEN);
    }

    @Test
    void open() {
        when(cases.saveAndFlush(any())).thenAnswer(call -> {
            InsuranceCase c = call.getArgument(0);
            c.setId(8L);
            return c;
        });
        service.openInsuranceCase("tester",new InsuranceCaseOpenRequest(1,7L,InsuranceTrigger.INCIDENT,"threat",
                0.3,50,10L,start,"tester",Severity.HIGH,start,start.plusSeconds(10),false,"tester",MissionStatus.CLOSED));
        verify(cases).saveAndFlush(argThat(c -> c.getStatus() == InsuranceStatus.READY_FOR_RECALCULATION &&
                c.getIncidentId() == 7 && c.getTriggerRiskSnapshotId() == 10 && c.getIncidentOperator().equals("tester")));
    }

    @ParameterizedTest
    @CsvSource({"CANCELLED,1500.00","LOST,2250.00"})
    void premium(MissionStatus status, BigDecimal premium) {
        mission.setStatus(status);
        when(risk.recalculateAfterDomainChange(eq("tester"),eq(1L),anyString(),eq(false))).thenReturn(snapshot);
        service.recalculateInsurance("tester",8,new InsuranceRecalculateRequest("review"));
        assertThat(item.getFinalPremium()).isEqualByComparingTo(premium);
        assertThat(item.getRecalculations()).hasSize(1);
        verify(cases).saveAndFlush(item);
    }

    @Test
    void terms() {
        service.updateInsuranceTerms("tester",8,new InsuranceTermsRequest(BigDecimal.ONE,"discount"));
        assertThat(item.getStatus()).isEqualTo(InsuranceStatus.TERMS_UPDATED);
        assertThat(item.getRecalculations().get(0).getOldPremium()).isEqualTo(BigDecimal.TEN);
        assertThat(item.getFinalPremium()).isEqualTo(BigDecimal.ONE);
    }

    @Test
    void reject() {
        InsuranceRecalculation calc = new InsuranceRecalculation();
        when(history.findFirstByInsuranceCaseIdOrderByCalculatedAtDescIdDesc(8L)).thenReturn(Optional.of(calc));
        service.rejectInsuranceRecalculation("tester",8,new InsuranceRejectRequest("invalid"));
        assertThat(item.getStatus()).isEqualTo(InsuranceStatus.REJECTED);
        assertThat(calc.getRejectedReason()).isEqualTo("invalid");
    }

    @Test
    void missing() {
        item.setFinalPremium(null);
        service.closeInsuranceCase("tester",8,new InsuranceCloseRequest("done"));
        assertThat(item.getStatus()).isEqualTo(InsuranceStatus.WAITING_FOR_DATA);
        assertThat(item.getMissingData()).contains("finalPremium");
    }

    @Test
    void close() {
        service.closeInsuranceCase("tester",8,new InsuranceCloseRequest("done"));
        assertThat(item.getStatus()).isEqualTo(InsuranceStatus.CLOSED);
        assertThat(item.getClosedBy()).isEqualTo("tester");
        assertThat(item.getClosedAt()).isNotNull();
    }

    @ParameterizedTest
    @EnumSource(value=InsuranceStatus.class,names={"REJECTED","CLOSED"})
    void forbidden(InsuranceStatus status) {
        item.setStatus(status);
        assertThatThrownBy(() -> service.closeInsuranceCase("tester",8,new InsuranceCloseRequest("done")))
                .isInstanceOf(HsmsException.class);
        assertThat(item.getStatus()).isEqualTo(status);
        verifyNoInteractions(audit);
    }
}
