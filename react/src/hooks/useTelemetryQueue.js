import { useCallback, useEffect, useState } from 'react';
import { loadTelemetryQueue, saveTelemetryQueue } from '../shared/storage';
import { isTransientApiError } from '../shared/realtime';

export function useTelemetryQueue({ api, refresh, owner, notify }) {
  const [queue, setQueue] = useState([]);
  const enqueueTelemetry = useCallback((missionId, payload) => {
    const next = [...loadTelemetryQueue(owner), { missionId, payload }];
    saveTelemetryQueue(owner, next);
    setQueue(next);
    notify('warning', 'Нет связи. Пакет сохранён на устройстве и будет отправлен автоматически.');
  }, [owner, notify]);

  useEffect(() => {
    setQueue(owner ? loadTelemetryQueue(owner) : []);
    if (!owner) return undefined;
    let stopped = false;
    let sending = false;
    async function flush() {
      if (sending || stopped) return;
      sending = true;
      let sent = 0;
      try {
        for (const item of loadTelemetryQueue(owner)) {
          if (stopped) return;
          try {
            await api(`/missions/${item.missionId}/telemetry`, { method: 'POST', body: JSON.stringify(item.payload) });
            sent += 1;
          } catch (error) {
            if (isTransientApiError(error) || error.status === 401) break;
            notify('error', `Пакет рейса HRV-${item.missionId} отклонён. ${error.message}`);
          }
          // Preserve packets enqueued while this request was in flight.
          const rest = loadTelemetryQueue(owner).filter(q => q.payload.externalEventId !== item.payload.externalEventId);
          saveTelemetryQueue(owner, rest);
          if (!stopped) setQueue(rest);
        }
        if (stopped) return;
        if (sent) await refresh('Телеметрия из буфера передана');
      } catch (error) {
        notify('error', error.message);
      } finally {
        sending = false;
      }
    }
    flush();
    window.addEventListener('online', flush);
    const interval = window.setInterval(flush, 8000);
    return () => {
      stopped = true;
      window.removeEventListener('online', flush);
      window.clearInterval(interval);
    };
  }, [api, refresh, owner, notify]);
  return { enqueueTelemetry, telemetryQueue: queue };
}
