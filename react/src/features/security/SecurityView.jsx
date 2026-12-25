import { useState } from 'react';
import { Alert, Box, Button, Chip, FormControl, Grid, InputLabel, MenuItem, Select, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField } from '@mui/material';
import { EmergencyRecording, GppMaybe, NotificationsActive, Route, Tune } from '@mui/icons-material';
import { terminalEvacuationStatuses } from '../../shared/constants';
import { Kpi } from '../../shared/components/Kpi';
import { Panel } from '../../shared/components/Panel';
import { useNow } from '../../hooks/useNow';
import { useMissionTimeline } from '../../hooks/useMissionTimeline';
import { severityColor, severityText, slaState, statusColor, statusText } from '../../shared/status';
import { MissionCard } from '../missions/MissionCard';
import { MissionOperationalContext } from '../missions/MissionOperationalContext';

export function SecurityView({ run, ask, dataVersion, incidents, missions, selectedIncident, setSelectedIncidentId, api }) {
  const now = useNow();
  const [classification, setClassification] = useState({
    severity: selectedIncident?.severity || 'HIGH',
    reason: selectedIncident?.classificationReason || ''
  });
  const [evacuationReason, setEvacuationReason] = useState('Решение штаба безопасности');
  const [deliveryFailureReason, setDeliveryFailureReason] = useState('Канал связи не подтвердил доставку команды');
  const incidentMission = missions.find((mission) => mission.id === selectedIncident?.missionId);
  const { error: timelineError, loading: timelineLoading, timeline } = useMissionTimeline({
    api,
    missionId: selectedIncident?.missionId,
    refreshKey: dataVersion
  });
  const selectedSla = slaState(selectedIncident, now);
  const selectedIncidentClosed = !selectedIncident || selectedIncident.status === 'CLOSED';
  const selectedEvacuationStatus = selectedIncident?.evacuationCommand?.status;
  const selectedEvacuationTerminal = terminalEvacuationStatuses.has(selectedEvacuationStatus);

  const confirmed = Boolean(selectedIncident?.firstDecisionAt);
  const inFlight = Boolean(selectedEvacuationStatus && !selectedEvacuationTerminal);
  const canClose = confirmed && !selectedIncidentClosed && !inFlight &&
    (!['HIGH', 'CRITICAL'].includes(selectedIncident?.severity) || selectedEvacuationStatus === 'ACKNOWLEDGED');

  function updateClassification(field, value) {
    setClassification((current) => ({ ...current, [field]: value }));
  }

  return (
    <Grid container spacing={2}>
      <Grid size={{ xs: 12 }}>
        <Panel title="Очередь инцидентов" className="incident-queue">
          {!incidents.length && <Alert severity="info">Тревог нет. Новые сигналы появятся здесь автоматически.</Alert>}
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>ID</TableCell>
                <TableCell>Рейс</TableCell>
                <TableCell>Критичность</TableCell>
                <TableCell>Статус</TableCell>
                <TableCell>НВР</TableCell>
                <TableCell>Эвакуация</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {incidents.map((incident) => {
                const incidentSla = slaState(incident, now);
                return (
                <TableRow key={incident.id} hover selected={incident.id === selectedIncident?.id} onClick={() => setSelectedIncidentId(incident.id)}>
                  <TableCell><Button size="small">INC-{incident.id}</Button></TableCell>
                  <TableCell>HRV-{incident.missionId}</TableCell>
                  <TableCell><Chip size="small" color={severityColor(incident.severity)} label={severityText(incident.severity)} /></TableCell>
                  <TableCell><Chip size="small" color={statusColor(incident.status)} label={statusText(incident.status)} /></TableCell>
                  <TableCell><Chip size="small" color={incidentSla.tone === 'primary' ? 'default' : incidentSla.tone} label={incidentSla.label} /></TableCell>
                  <TableCell>{incident.evacuationCommand ? statusText(incident.evacuationCommand.status) : '—'}</TableCell>
                </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </Panel>
      </Grid>
      <Grid size={{ xs: 12 }}>
        <Panel title={selectedIncident ? `Решение штаба · INC-${selectedIncident.id} · HRV-${selectedIncident.missionId}` : 'Решение штаба'}>
          {selectedIncident && !selectedIncidentClosed && <Alert sx={{ mb: 2 }} severity={selectedSla.tone === 'error' ? 'error' : 'info'}>
            НВР — {selectedSla.label}. {!confirmed && 'Укажите критичность и причину. Подтверждение классификации фиксирует первое решение о наблюдении.'}
            {confirmed && !canClose && 'Дождитесь подтверждения эвакуации перед закрытием.'}
            {selectedEvacuationStatus === 'EXPIRED' && ' Срок подтверждения истёк. Отправьте команду повторно.'}
          </Alert>}
          <Stack direction={{ xs: 'column', md: 'row' }} spacing={1}>
            <FormControl sx={{ minWidth: 180 }}>
              <InputLabel id="incident-severity-label" htmlFor="incident-severity-native">Критичность</InputLabel>
              <Select id="incident-severity" labelId="incident-severity-label" name="severity" label="Критичность" value={classification.severity} onChange={(event) => updateClassification('severity', event.target.value)} inputProps={{ id: 'incident-severity-native', 'aria-label': 'Критичность' }}>
                <MenuItem value="LOW">Низкая</MenuItem>
                <MenuItem value="MEDIUM">Средняя</MenuItem>
                <MenuItem value="HIGH">Высокая</MenuItem>
                <MenuItem value="CRITICAL">Критическая</MenuItem>
              </Select>
            </FormControl>
            <TextField id="classification-reason" name="classificationReason" sx={{ flex: 1 }} label="Причина классификации" value={classification.reason} onChange={(event) => updateClassification('reason', event.target.value)} />
            <Button startIcon={<Tune />} disabled={selectedIncidentClosed || inFlight || selectedEvacuationStatus === 'ACKNOWLEDGED' || !classification.reason.trim()} onClick={() => ask('Подтвердить наблюдение', `Критичность — ${severityText(classification.severity)}. ${classification.reason}`, () => run('Инцидент классифицирован', () => api(`/incidents/${selectedIncident.id}/classification`, { method: 'PATCH', body: JSON.stringify(classification) })))}>Подтвердить наблюдение</Button>
          </Stack>
          <Stack direction={{ xs: 'column', md: 'row' }} spacing={1} sx={{ mt: 2 }}>
            <TextField id="evacuation-reason" name="evacuationReason" sx={{ flex: 1 }} label="Основание эвакуации" value={evacuationReason} onChange={(event) => setEvacuationReason(event.target.value)} />
          <Button color="error" startIcon={<EmergencyRecording />} disabled={selectedIncidentClosed || !confirmed || inFlight || selectedEvacuationStatus === 'ACKNOWLEDGED' || !evacuationReason.trim()} onClick={() => ask(
            'Команда эвакуации',
            `Команда будет отправлена экипажу рейса HRV-${selectedIncident.missionId}. Таймер подтверждения начнёт отсчёт сразу.`,
            () => run('Команда эвакуации отправлена', () => api(`/incidents/${selectedIncident.id}/evacuation`, { method: 'POST', body: JSON.stringify({ reason: evacuationReason }) })),
            true
          )}>Эвакуация</Button>
          <Button disabled={!canClose} onClick={() => ask('Закрыть инцидент', 'Решение и данные НВР поступят в страховой контур.', () => run('Инцидент закрыт', () => api(`/incidents/${selectedIncident.id}/close`, { method: 'POST', body: '{}' })))}>Закрыть</Button>
          </Stack>
          <Stack direction={{ xs: 'column', md: 'row' }} spacing={1} sx={{ mt: 2 }}>
            <TextField id="evacuation-delivery-failure-reason" name="deliveryFailureReason" sx={{ flex: 1 }} label="Причина сбоя доставки" value={deliveryFailureReason} onChange={(event) => setDeliveryFailureReason(event.target.value)} />
            <Button color="warning" disabled={selectedIncidentClosed || !selectedIncident?.evacuationCommand || selectedEvacuationTerminal} onClick={() => run('Сбой доставки зафиксирован', () => api(`/incidents/${selectedIncident.id}/evacuation/delivery-failed`, { method: 'POST', body: JSON.stringify({ reason: deliveryFailureReason }) }))}>Сбой доставки</Button>
          </Stack>
        </Panel>
      </Grid>
      <Grid size={{ xs: 12 }}>
        <Panel title="Контекст инцидента" className="security-context-panel">
          <Grid container spacing={1.5}>
            <Kpi title="Рейс" value={selectedIncident ? `HRV-${selectedIncident.missionId}` : '—'} icon={<Route />} />
            <Kpi title="Статус НВР" value={selectedSla.label} icon={<EmergencyRecording />} tone={selectedSla.tone} />
            <Kpi title="Критичность" value={severityText(selectedIncident?.severity)} icon={<GppMaybe />} tone={selectedIncident?.severity === 'CRITICAL' ? 'error' : 'warning'} />
            <Kpi title="Команда" value={statusText(selectedIncident?.evacuationCommand?.status)} icon={<NotificationsActive />} />
          </Grid>
          {selectedIncident?.classificationReason && (
            <Alert severity="info" className="security-context-note">
              {selectedIncident.classificationReason}
            </Alert>
          )}
          <Box className="security-context-details">
            {incidentMission && <MissionCard mission={incidentMission} compact embedded />}
            <Box sx={{ mt: 2 }}>
              <MissionOperationalContext
                error={timelineError}
                focusIncidentId={selectedIncident?.id}
                loading={timelineLoading}
                mission={incidentMission}
                timeline={timeline}
              />
            </Box>
          </Box>
        </Panel>
      </Grid>
    </Grid>
  );
}
