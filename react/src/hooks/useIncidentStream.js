import { useEffect } from 'react';
import { API_BASE } from '../shared/constants';


const MAX_RECONNECT_DELAY_MS = 30000;
const BASE_RECONNECT_DELAY_MS = 1000;

function parseEventBlock(block) {
  const lines = block.split('\n');
  const event = lines.find((line) => line.startsWith('event:'))?.slice(6).trim();
  const dataLine = lines.find((line) => line.startsWith('data:'))?.slice(5).trim();
  if (!dataLine) return null;
  const payload = JSON.parse(dataLine);
  return { action: payload.action || event };
}

export function useIncidentStream({ sessionToken, refresh, notify, setStreamState }) {
  useEffect(() => {
    if (!sessionToken) return undefined;

    const controller = new AbortController();
    let refreshTimer;
    let refreshing = false;
    let pending = false;
    let reconnectTimer = null;
    let reconnectAttempt = 0;
    let buffer = '';

    const handleBlock = (block) => {
      const parsed = parseEventBlock(block);
      if (!parsed) return;
      setStreamState('online');
      scheduleRefresh();
    };

    function scheduleRefresh() {
      pending = true;
      if (refreshTimer || refreshing || controller.signal.aborted) return;
      refreshTimer = window.setTimeout(async () => {
        refreshTimer = null;
        if (controller.signal.aborted) return;
        pending = false;
        refreshing = true;
        try {
          await refresh();
        } catch {
          setStreamState('degraded');
        } finally {
          refreshing = false;
          if (pending) scheduleRefresh();
        }
      }, 180);
    }

    async function connect() {
      try {
        buffer = '';
        const response = await fetch(`${API_BASE}/incidents/stream`, {
          headers: { Authorization: `Bearer ${sessionToken}` },
          signal: controller.signal
        });
        if (!response.ok || !response.body) throw new Error('Поток событий недоступен');

        reconnectAttempt = 0;
        setStreamState('online');
        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        while (!controller.signal.aborted) {
          const { value, done } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const blocks = buffer.split('\n\n');
          buffer = blocks.pop() || '';
          for (const block of blocks) {
            try {
              handleBlock(block);
            } catch {
              setStreamState('degraded');
            }
          }
        }

        if (!controller.signal.aborted) scheduleReconnect();
      } catch {
        if (!controller.signal.aborted) scheduleReconnect();
      }
    }

    function scheduleReconnect() {
      setStreamState('degraded');
      reconnectAttempt += 1;
      const delay = Math.min(MAX_RECONNECT_DELAY_MS, BASE_RECONNECT_DELAY_MS * 2 ** Math.min(reconnectAttempt, 5));
      reconnectTimer = window.setTimeout(connect, delay);
    }

    connect();
    return () => {
      if (reconnectTimer) window.clearTimeout(reconnectTimer);
      window.clearTimeout(refreshTimer);
      controller.abort();
    };
  }, [notify, refresh, sessionToken, setStreamState]);
}
