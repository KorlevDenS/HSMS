import { useEffect, useState } from 'react';
import { Alert, Button, TextField, Chip, Divider, Grid, Stack, Typography } from '@mui/material';
import { EmergencyRecording, GppMaybe, CheckCircle, Schedule, ReportGmailerrorred, Route } from '@mui/icons-material';
import { Kpi } from '../../shared/components/Kpi';
import { Panel } from '../../shared/components/Panel';
import { fmtNumber } from '../../shared/formatters';
import { severityColor, severityText, statusColor, statusText } from '../../shared/status';
import { MissionTable } from '../missions/MissionTable';

export function Overview({ api, canFilter, dashboard: all, missions, incidents, onSelect }) {
  const [range, setRange] = useState({ from: '', to: '' });
  const [period, setPeriod] = useState('');
  const [retry, setRetry] = useState(0);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const invalid = range.from && range.to && range.from > range.to;
  useEffect(() => {
    let live = true;
    setError('');
    if (period) {
      api('/dashboard/operations?' + period)
        .then(value => { if (live) setResult(value); })
        .catch(err => { if (live) setError(err.message); });
    }
    return () => { live = false; };
  }, [api, period, all, retry]);
  function apply() {
    const params = new URLSearchParams();
    if (range.from) params.set('from', new Date(range.from + 'T00:00:00').toISOString());
    if (range.to) params.set('to', new Date(range.to + 'T23:59:59.999').toISOString());
    if (period === params.toString()) {
      if (error) setRetry(current => current + 1);
      return;
    }
    setResult(null);
    setPeriod(params.toString());
  }
  const dashboard = period ? result : all;
  function included(value) {
    return !period || (Date.parse(value) >= Date.parse(dashboard.periodFrom) && Date.parse(value) <= Date.parse(dashboard.periodTo));
  }
  const rows = dashboard ? incidents.filter(i => included(i.slaStartedAt)) : [];

  return (
    <Stack spacing={2}>
      {canFilter && <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} useFlexGap sx={{ flexWrap: 'wrap' }}>
        {['from', 'to'].map(key => (
          <TextField key={key} type="date" id={'period-' + key} size="small" slotProps={{ inputLabel: { shrink: true } }}
            label={key === 'from' ? 'Начало периода' : 'Конец периода'} value={range[key]} error={Boolean(invalid)}
            onChange={event => setRange({ ...range, [key]: event.target.value })} />
        ))}
        <Button variant="contained" disabled={Boolean(invalid)} onClick={apply}>Применить</Button>
        <Button onClick={() => { setRange({ from: '', to: '' }); setPeriod(''); }}>За всё время</Button>
      </Stack>}
      {invalid && <Alert severity="warning">Начало периода должно быть раньше окончания или совпадать с ним.</Alert>}
      {error && <Alert severity="error">{error}</Alert>}
      {!dashboard && !error && <Alert severity="info">Загружаем показатели…</Alert>}
      {dashboard && <>
      {dashboard.totalMissions === 0 && !rows.length && <Alert severity="info">За выбранный период данных нет.</Alert>}
      <Grid container spacing={2}>
        <Kpi title="Активные рейсы" value={dashboard.activeMissions} icon={<Route />} />
        <Kpi title="Открытые инциденты" value={dashboard.openIncidents} icon={<GppMaybe />} tone="error" />
        <Kpi title="Соблюдение НВР" value={dashboard.slaCompliancePercent == null ? '—' : `${fmtNumber(dashboard.slaCompliancePercent, 1)} %`} icon={<EmergencyRecording />} tone="success" />
        <Kpi title="Средняя реакция" value={dashboard.averageReactionSeconds == null ? '—' : `${fmtNumber(dashboard.averageReactionSeconds, 2)} с`} icon={<Schedule />} />
      </Grid>
      <Grid container spacing={2}>
        <Grid size={{ xs: 12, lg: 8 }}>
          <Panel title="Последние рейсы">
            <Stack direction="row" spacing={2} sx={{ mb: 2 }}>
              <Typography><CheckCircle fontSize="small" /> Завершено {dashboard.closedMissions}</Typography>
              <Typography><ReportGmailerrorred fontSize="small" /> Отменено {dashboard.cancelledMissions}</Typography>
            </Stack>
            <MissionTable missions={missions.filter(m => included(m.createdAt)).slice(0, 7)} onSelect={onSelect} />
          </Panel>
        </Grid>
        <Grid size={{ xs: 12, lg: 4 }}>
          <Panel title="Критичность инцидентов">
            <Stack spacing={1.25}>
              {['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map(severity => (
                <Stack key={severity} direction="row" sx={{ justifyContent: 'space-between', alignItems: 'center' }}>
                  <Chip size="small" color={severityColor(severity)} label={severityText(severity)} />
                  <Typography fontWeight={700}>{dashboard.incidentsBySeverity?.[severity] ?? 0}</Typography>
                </Stack>
              ))}
              <Divider />
              {rows.slice(0, 5).map((incident) => (
                <Stack key={incident.id} direction="row" sx={{ justifyContent: 'space-between' }}>
                  <Typography>INC-{incident.id}</Typography>
                  <Chip size="small" color={statusColor(incident.status)} label={statusText(incident.status)} />
                </Stack>
              ))}
            </Stack>
          </Panel>
        </Grid>
      </Grid>
      </>}
    </Stack>
  );
}
