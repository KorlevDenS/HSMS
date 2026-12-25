import { useEffect, useMemo, useState } from 'react';
import { Alert, Button, Checkbox, FormControl, FormControlLabel, Grid, InputLabel, MenuItem, Select, Stack, TextField } from '@mui/material';
import { PlayArrow, Radar, ReportGmailerrorred, Save } from '@mui/icons-material';
import { terminalMissionStatuses } from '../../shared/constants';
import { Panel } from '../../shared/components/Panel';
import { datetimeLocal, nowPlus, isoFromLocal } from '../../shared/formatters';
import { numberOrNull, parseRouteText, routeTextFromMission, routeTextFromPoints } from '../../shared/missionForms';
import { missionStatusHint, statusText } from '../../shared/status';
import { useMissionTimeline } from '../../hooks/useMissionTimeline';
import { MissionCard } from './MissionCard';
import { MissionOperationalContext } from './MissionOperationalContext';
import { MissionTable } from './MissionTable';
import { RouteMap } from './RouteMap';

export function MissionsView({ api, run, ask, dataVersion, missions, selectedMission, setSelectedMissionId, zones, harvesters, crews }) {
  const { error: timelineError, loading: timelineLoading, timeline } = useMissionTimeline({
    api,
    missionId: selectedMission?.id,
    refreshKey: dataVersion
  });
  const [form, setForm] = useState(() => ({
    title: `Рейс добычи ${new Date().toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })}`,
    zoneId: zones[0]?.id || 1,
    harvesterId: harvesters.find((item) => item.status === 'READY')?.id || harvesters[0]?.id || 1,
    crewId: crews.find((item) => item.status === 'READY')?.id || crews[0]?.id || 1,
    plannedStart: datetimeLocal(nowPlus(1)),
    plannedEnd: datetimeLocal(nowPlus(5)),
    routeText: '24.42, 54.20\n24.58, 54.33\n24.77, 54.48'
  }));
  const [cancelReason, setCancelReason] = useState('');
  const [editingId, setEditingId] = useState(null);
  const [launchForm, setLaunchForm] = useState({
    confirmWarning: false,
    reason: ''
  });
  const [closeForm, setCloseForm] = useState({
    finalStatus: 'CLOSED',
    reason: ''
  });

  useEffect(() => {
    setForm((current) => ({
      ...current,
      zoneId: current.zoneId === undefined ? zones[0]?.id || 1 : current.zoneId,
      harvesterId: current.harvesterId === undefined ? harvesters.find((item) => item.status === 'READY')?.id || harvesters[0]?.id || 1 : current.harvesterId,
      crewId: current.crewId === undefined ? crews.find((item) => item.status === 'READY')?.id || crews[0]?.id || 1 : current.crewId
    }));
  }, [zones, harvesters, crews]);

  useEffect(() => {
    setCancelReason('');
    setLaunchForm({ confirmWarning: false, reason: '' });
    setCloseForm({ finalStatus: 'CLOSED', reason: '' });
  }, [selectedMission?.id, selectedMission?.risk?.id]);

  function updateForm(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function updateRouteFromMap(routePoints) {
    setForm((current) => ({ ...current, routeText: routeTextFromPoints(routePoints) }));
  }

  function loadSelectedMission() {
    if (!selectedMission) return;
    setEditingId(selectedMission.id);
    setForm({
      title: selectedMission.draftMissingFields?.includes('title') ? '' : selectedMission.title,
      zoneId: selectedMission.zoneId,
      harvesterId: selectedMission.harvesterId,
      crewId: selectedMission.crewId,
      plannedStart: datetimeLocal(selectedMission.plannedStart),
      plannedEnd: datetimeLocal(selectedMission.plannedEnd),
      routeText: routeTextFromMission(selectedMission)
    });
  }

  function missionPayload() {
    return {
      title: form.title,
      zoneId: numberOrNull(form.zoneId),
      harvesterId: numberOrNull(form.harvesterId),
      crewId: numberOrNull(form.crewId),
      plannedStart: isoFromLocal(form.plannedStart),
      plannedEnd: isoFromLocal(form.plannedEnd),
      route: parseRouteText(form.routeText)
    };
  }

  async function createMission() {
    const result = await run('Рейс создан', () => api('/missions', {
      method: 'POST',
      body: JSON.stringify(missionPayload())
    }));
    if (result?.id) { setSelectedMissionId(result.id); setEditingId(result.id); }
    return result;
  }

  async function updateMission() {
    if (!selectedMission) return null;
    return run('Черновик рейса обновлён', () => api(`/missions/${selectedMission.id}`, {
      method: 'PATCH',
      body: JSON.stringify(missionPayload())
    }));
  }

  async function launchMission() {
    if (!selectedMission) return null;
    return run('Рейс запущен', () => api(`/missions/${selectedMission.id}/launch`, {
      method: 'POST',
      body: JSON.stringify({
        confirmWarning: Boolean(launchForm.confirmWarning),
        reason: launchForm.reason
      })
    }));
  }

  async function closeMission() {
    if (!selectedMission) return null;
    return run('Рейс закрыт', () => api(`/missions/${selectedMission.id}/close`, {
      method: 'POST',
      body: JSON.stringify(closeForm)
    }));
  }

  const status = selectedMission?.status;
  const canEditMission = Boolean(selectedMission && !['ACTIVE', 'COMPLETED_PENDING_CLOSE'].includes(status) && !terminalMissionStatuses.has(status));
  const warning = selectedMission?.risk?.decisionZone === 'WARNING';
  const canAssessRisk = Boolean(selectedMission && !selectedMission.draftMissingFields && ['DRAFT', 'READY_FOR_RISK', 'RISK_ASSESSED', 'ACTIVE'].includes(status));
  const canLaunchMission = status === 'RISK_ASSESSED' && Boolean(selectedMission.risk)
    && !selectedMission.risk.stale && !selectedMission.riskReviewRequiredAt
    && selectedMission.risk.decisionZone !== 'BLOCKING' && (!warning || (launchForm.confirmWarning && launchForm.reason.trim()));
  const canRiskCancelMission = canEditMission && Boolean(selectedMission.risk && cancelReason.trim());
  const blockedByIncident = closeForm.finalStatus === 'CLOSED' && timeline?.incidents?.some(i => i.status !== 'CLOSED');
  const canCloseMission = status === 'COMPLETED_PENDING_CLOSE' && selectedMission.report && closeForm.reason.trim() && !blockedByIncident;
  const selectedZone = useMemo(
    () => zones.find((zone) => Number(zone.id) === Number(form.zoneId)),
    [form.zoneId, zones]
  );
  const routeDraft = useMemo(() => {
    try {
      return { error: null, points: parseRouteText(form.routeText) };
    } catch (error) {
      return { error: error.message, points: [] };
    }
  }, [form.routeText]);

  return (
    <Grid container spacing={2}>
      <Grid size={{ xs: 12, lg: 6 }}>
        <Panel title="Планирование рейса">
          <Stack spacing={2}>
            <TextField id="mission-title" name="missionTitle" label="Название" value={form.title} onChange={(event) => updateForm('title', event.target.value)} />
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1}>
              <FormControl fullWidth>
                <InputLabel id="mission-zone-label" htmlFor="mission-zone-native">Зона</InputLabel>
                <Select id="mission-zone" labelId="mission-zone-label" name="zoneId" label="Зона" value={form.zoneId} onChange={(event) => updateForm('zoneId', event.target.value)} inputProps={{ id: 'mission-zone-native', 'aria-label': 'Зона' }}>
                  <MenuItem value="">Не задано</MenuItem>
                  {zones.map((zone) => <MenuItem key={zone.id} value={zone.id}>{zone.name}</MenuItem>)}
                </Select>
              </FormControl>
              <FormControl fullWidth>
                <InputLabel id="mission-harvester-label" htmlFor="mission-harvester-native">Харвестер</InputLabel>
                <Select id="mission-harvester" labelId="mission-harvester-label" name="harvesterId" label="Харвестер" value={form.harvesterId} onChange={(event) => updateForm('harvesterId', event.target.value)} inputProps={{ id: 'mission-harvester-native', 'aria-label': 'Харвестер' }}>
                  <MenuItem value="">Не задано</MenuItem>
                  {harvesters.map((harvester) => <MenuItem key={harvester.id} disabled={harvester.status !== 'READY'} value={harvester.id}>{harvester.name} · {statusText(harvester.status)}</MenuItem>)}
                </Select>
              </FormControl>
            </Stack>
            <FormControl fullWidth>
              <InputLabel id="mission-crew-label" htmlFor="mission-crew-native">Экипаж</InputLabel>
              <Select id="mission-crew" labelId="mission-crew-label" name="crewId" label="Экипаж" value={form.crewId} onChange={(event) => updateForm('crewId', event.target.value)} inputProps={{ id: 'mission-crew-native', 'aria-label': 'Экипаж' }}>
                <MenuItem value="">Не задано</MenuItem>
                {crews.map((crew) => <MenuItem key={crew.id} disabled={crew.status !== 'READY'} value={crew.id}>{crew.name} · {statusText(crew.status)}</MenuItem>)}
              </Select>
            </FormControl>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1}>
              <TextField id="mission-planned-start" name="plannedStart" fullWidth type="datetime-local" label="Начало" value={form.plannedStart} onChange={(event) => updateForm('plannedStart', event.target.value)} />
              <TextField id="mission-planned-end" name="plannedEnd" fullWidth type="datetime-local" label="Окончание" value={form.plannedEnd} onChange={(event) => updateForm('plannedEnd', event.target.value)} />
            </Stack>
            <TextField id="mission-route" name="routeText" label="Маршрут, координаты по строкам" value={form.routeText} onChange={(event) => updateForm('routeText', event.target.value)} multiline minRows={4} />
            {routeDraft.error && <Alert severity="warning">Маршрут не разобран: {routeDraft.error}</Alert>}
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1}>
              <Button startIcon={<Save />} variant="contained" disabled={Boolean(routeDraft.error)} onClick={createMission}>Создать черновик</Button>
              <Button disabled={!selectedMission} onClick={loadSelectedMission}>Загрузить выбранный</Button>
              <Button disabled={!canEditMission || editingId !== selectedMission.id || Boolean(routeDraft.error)} onClick={updateMission}>Сохранить изменения</Button>
            </Stack>
            <RouteMap
              editable
              onRouteChange={updateRouteFromMap}
              route={routeDraft.points}
              status={selectedMission?.status || 'DRAFT'}
              title={form.title}
              zoneName={selectedZone?.name}
            />
          </Stack>
        </Panel>
      </Grid>
      <Grid size={{ xs: 12, lg: 6 }}>
        <Stack spacing={2}>
        <Panel title="Команды рейса">
          <Stack spacing={2}>
          <MissionCard mission={selectedMission} compact embedded />
          {!selectedMission && <Alert severity="info">Создайте черновик, затем рассчитайте риск.</Alert>}
          {selectedMission && <Alert severity={selectedMission.risk?.decisionZone === 'BLOCKING' && canEditMission ? 'error' : 'info'}>
            {missionStatusHint(selectedMission)}. {status === 'ACTIVE' && 'Закрыть рейс можно после отчёта экипажа.'}
            {canEditMission && 'Чтобы изменить параметры, загрузите выбранный рейс в форму.'}
          </Alert>}
          {canEditMission && selectedMission.risk && <TextField id="cancel-reason" label="Причина риск-отмены" value={cancelReason} onChange={event => setCancelReason(event.target.value)} />}
          {canAssessRisk &&
          <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap' }}>
          <Button startIcon={<Radar />} disabled={!canAssessRisk} onClick={() => run('Риск рассчитан', () => api(`/missions/${selectedMission.id}/risk-assessments`, { method: 'POST', body: '{}' }))}>Рассчитать риск</Button>
          <Button startIcon={<PlayArrow />} disabled={!canLaunchMission} onClick={() => ask(
            'Запуск рейса',
            `Рейс HRV-${selectedMission.id}. Оценка риска — ${selectedMission.risk?.riskScore}/100. После запуска план станет доступен экипажу.`,
            launchMission
          )}>Запустить</Button>
          <Button color="error" startIcon={<ReportGmailerrorred />} disabled={!canRiskCancelMission} onClick={() => ask(
            'Риск-отмена рейса',
            `Рейс HRV-${selectedMission.id} будет отменён по причине «${cancelReason}». Оценка ${selectedMission.risk.riskScore}/100 будет пересчитана и передана страховому оператору.`,
            () => run('Рейс отменён по риску', () => api(`/missions/${selectedMission.id}/risk-cancel`, { method: 'POST', body: JSON.stringify({ reason: cancelReason }) })),
            true
          )}>Риск-отмена</Button>
          </Stack>}
          {selectedMission?.report && <Alert severity="success">Отчёт принят. Добыто {selectedMission.report.spiceAmount}. Харвестер — {statusText(selectedMission.report.harvesterFinalStatus)}. Нештатные ситуации — {selectedMission.report.abnormalSituations}.</Alert>}
          {blockedByIncident && status === 'COMPLETED_PENDING_CLOSE' && <Alert severity="warning">Штаб ещё не закрыл связанный инцидент.</Alert>}
          {status === 'COMPLETED_PENDING_CLOSE' && <Stack direction={{ xs: 'column', md: 'row' }} spacing={1} sx={{ alignItems: { md: 'center' } }}>
            <FormControl sx={{ minWidth: 180 }}>
              <InputLabel id="mission-final-status-label" htmlFor="mission-final-status-native">Финальный статус</InputLabel>
              <Select id="mission-final-status" labelId="mission-final-status-label" name="finalStatus" label="Финальный статус" value={closeForm.finalStatus} onChange={(event) => setCloseForm((current) => ({ ...current, finalStatus: event.target.value }))} inputProps={{ id: 'mission-final-status-native', 'aria-label': 'Финальный статус' }}>
                <MenuItem value="CLOSED">Закрыт</MenuItem>
                <MenuItem value="CANCELLED">Отменён</MenuItem>
                <MenuItem value="LOST">Потерян</MenuItem>
              </Select>
            </FormControl>
            <TextField id="mission-close-reason" name="closeReason" sx={{ flex: 1 }} label="Основание закрытия" value={closeForm.reason} onChange={(event) => setCloseForm((current) => ({ ...current, reason: event.target.value }))} />
            <Button disabled={!canCloseMission} onClick={() => ask(
              'Закрытие рейса',
              `Рейс HRV-${selectedMission.id} будет переведён в статус ${statusText(closeForm.finalStatus)}.`,
              closeMission,
              closeForm.finalStatus !== 'CLOSED'
            )}>Закрыть рейс</Button>
          </Stack>}
          {canEditMission && warning && <Stack spacing={0.5}>
            <FormControlLabel
              control={<Checkbox name="confirmWarning" checked={launchForm.confirmWarning} onChange={(event) => setLaunchForm((current) => ({ ...current, confirmWarning: event.target.checked }))} />}
              label="Подтвердить запуск при предупреждающем risk-score"
            />
            <TextField id="mission-launch-reason" name="launchReason" label="Основание запуска при предупреждении" value={launchForm.reason} onChange={(event) => setLaunchForm((current) => ({ ...current, reason: event.target.value }))} />
          </Stack>}
          </Stack>
        </Panel>
        <Panel title="Рейсы" className="mission-list">
          {!missions.length && <Alert severity="info">Список пуст. Заполните форму планирования.</Alert>}
          <MissionTable missions={missions} selectedMission={selectedMission} onSelect={setSelectedMissionId} />
        </Panel>
        </Stack>
      </Grid>

      <Grid size={{ xs: 12 }}>
        <Panel title="Операционный контекст рейса">
          <MissionOperationalContext
            error={timelineError}
            loading={timelineLoading}
            mission={selectedMission}
            timeline={timeline}
          />
        </Panel>
      </Grid>
    </Grid>
  );
}
