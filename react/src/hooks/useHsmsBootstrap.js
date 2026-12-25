import { useCallback, useEffect, useRef, useState } from 'react';
import { isTransientApiError, sleep } from '../shared/realtime';

const MAX_BOOTSTRAP_ATTEMPTS = 5;
const BASE_RETRY_DELAY_MS = 700;
const MAX_RETRY_DELAY_MS = 8000;

function applySelection(bootstrap, setSelectedMissionId) {
  const missions = bootstrap.missions || [];
  const active = missions.find(m => m.status === 'ACTIVE');
  const latest = [...missions].sort((a, b) => b.id - a.id)[0];
  setSelectedMissionId(current => missions.some(m => m.id === current) ? current : (active || latest)?.id);
}

function retryable(error, attempt) {
  if (error.status === 401) {
    window.localStorage.removeItem('hsms.session.v1');
    window.location.reload();
    return false;
  }
  return isTransientApiError(error) && attempt < MAX_BOOTSTRAP_ATTEMPTS - 1;
}

export function useHsmsBootstrap({ api, sessionToken, notify }) {
  const revision = useRef(0);
  const [data, setData] = useState(null);
  const [dataVersion, setDataVersion] = useState(0);
  const [streamState, setStreamState] = useState('offline');
  const [selectedMissionId, setSelectedMissionId] = useState(null);

  const refresh = useCallback(async (nextMessage) => {
    if (!sessionToken) return null;
    const request = ++revision.current;
    let lastError = null;

    for (let attempt = 0; attempt < MAX_BOOTSTRAP_ATTEMPTS; attempt += 1) {
      try {
        const bootstrap = await api('/bootstrap');
        if (request !== revision.current) return null;
        setData(bootstrap);
        setDataVersion((current) => current + 1);


        applySelection(bootstrap, setSelectedMissionId);

        if (nextMessage) notify('success', nextMessage);
        return bootstrap;
      } catch (error) {
        if (request !== revision.current) return null;

        lastError = error;
        if (!retryable(error, attempt)) break;
        setStreamState('degraded');
        await sleep(Math.min(MAX_RETRY_DELAY_MS, BASE_RETRY_DELAY_MS * 2 ** attempt));
      }
    }

    throw lastError;
  }, [api, notify, sessionToken]);

  useEffect(() => {
    if (!sessionToken) return;
    refresh().catch((error) => {
      notify(
        isTransientApiError(error) ? 'warning' : 'error',
        isTransientApiError(error)
          ? 'Сервер временно недоступен. Данные обновятся автоматически.'
          : error.message
      );
    });
  }, [notify, refresh, sessionToken]);

  const reset = useCallback(() => {
    revision.current += 1;
    setData(null);
    setDataVersion(0);
    setStreamState('offline');
    setSelectedMissionId(null);
  }, []);

  return {
    data,
    dataVersion,
    refresh,
    reset,
    selectedMissionId,
    setSelectedMissionId,
    setStreamState,
    streamState
  };
}
