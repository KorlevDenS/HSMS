import { useMemo, useRef, useState } from 'react';
import { Box, Chip, IconButton, Stack, Tooltip, Typography } from '@mui/material';
import { AddLocationAlt, DeleteSweep, Map, MyLocation, Route, Undo } from '@mui/icons-material';
import { fmtNumber } from '../../shared/formatters';
import { statusColor, statusText } from '../../shared/status';

const DEFAULT_BOUNDS = {
  minLat: 24.02,
  maxLat: 25.04,
  minLon: 53.82,
  maxLon: 55.06
};
const MIN_LAT_SPAN = 0.34;
const MIN_LON_SPAN = 0.44;
const BOUNDS_PADDING = 0.28;
const MAP_EDGE_PADDING = 3;
const COORDINATE_DIGITS = 5;

function clamp(value, min, max) {
  return Math.min(Math.max(value, min), max);
}

function roundCoordinate(value) {
  return Number(Number(value).toFixed(COORDINATE_DIGITS));
}

function finiteCoordinatePoint(point) {
  const lat = Number(point?.lat);
  const lon = Number(point?.lon);
  if (!Number.isFinite(lat) || !Number.isFinite(lon)) return null;
  return { ...point, lat, lon };
}

function routePointsFrom(route) {
  return [...(route || [])]
    .map(finiteCoordinatePoint)
    .filter(Boolean)
    .sort((a, b) => Number(a.seqNo || 0) - Number(b.seqNo || 0))
    .map((point, index) => ({ ...point, seqNo: index + 1 }));
}

function routeDistanceKm(points) {
  const earthRadiusKm = 6371;
  let total = 0;
  for (let index = 1; index < points.length; index += 1) {
    const previous = points[index - 1];
    const current = points[index];
    const lat1 = Number(previous.lat) * Math.PI / 180;
    const lat2 = Number(current.lat) * Math.PI / 180;
    const deltaLat = (Number(current.lat) - Number(previous.lat)) * Math.PI / 180;
    const deltaLon = (Number(current.lon) - Number(previous.lon)) * Math.PI / 180;
    const a = Math.sin(deltaLat / 2) ** 2
      + Math.cos(lat1) * Math.cos(lat2) * Math.sin(deltaLon / 2) ** 2;
    total += 2 * earthRadiusKm * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  }
  return total;
}

function expandRange(min, max, minSpan) {
  const center = (min + max) / 2;
  const span = Math.max(max - min, minSpan);
  const paddedSpan = span * (1 + BOUNDS_PADDING * 2);
  return {
    min: center - paddedSpan / 2,
    max: center + paddedSpan / 2
  };
}

function pointInsideBounds(point, bounds) {
  return point.lat >= bounds.minLat
    && point.lat <= bounds.maxLat
    && point.lon >= bounds.minLon
    && point.lon <= bounds.maxLon;
}

function mapBounds(points) {
  if (!points.length) return DEFAULT_BOUNDS;
  if (points.length === 1 && pointInsideBounds(points[0], DEFAULT_BOUNDS)) return DEFAULT_BOUNDS;
  const lats = points.map((point) => Number(point.lat));
  const lons = points.map((point) => Number(point.lon));
  const latRange = expandRange(Math.min(...lats), Math.max(...lats), MIN_LAT_SPAN);
  const lonRange = expandRange(Math.min(...lons), Math.max(...lons), MIN_LON_SPAN);
  return {
    minLat: latRange.min,
    maxLat: latRange.max,
    minLon: lonRange.min,
    maxLon: lonRange.max
  };
}

function projectPoint(point, bounds) {
  const x = ((Number(point.lon) - bounds.minLon) / (bounds.maxLon - bounds.minLon)) * 100;
  const y = ((bounds.maxLat - Number(point.lat)) / (bounds.maxLat - bounds.minLat)) * 100;
  return {
    ...point,
    x: clamp(x, MAP_EDGE_PADDING, 100 - MAP_EDGE_PADDING),
    y: clamp(y, MAP_EDGE_PADDING, 100 - MAP_EDGE_PADDING)
  };
}

function pointerPercent(event, element) {
  const rect = element.getBoundingClientRect();
  return {
    x: clamp(((event.clientX - rect.left) / rect.width) * 100, MAP_EDGE_PADDING, 100 - MAP_EDGE_PADDING),
    y: clamp(((event.clientY - rect.top) / rect.height) * 100, MAP_EDGE_PADDING, 100 - MAP_EDGE_PADDING)
  };
}

function pointFromPointer(event, element, bounds) {
  const percent = pointerPercent(event, element);
  const lon = bounds.minLon + (percent.x / 100) * (bounds.maxLon - bounds.minLon);
  const lat = bounds.maxLat - (percent.y / 100) * (bounds.maxLat - bounds.minLat);
  return {
    lat: roundCoordinate(lat),
    lon: roundCoordinate(lon)
  };
}

function renumberRoute(points) {
  return points.map((point, index) => ({
    seqNo: index + 1,
    lat: roundCoordinate(point.lat),
    lon: roundCoordinate(point.lon)
  }));
}

function routePointTitle(index, total) {
  if (index === 0) return 'Старт';
  if (index === total - 1) return 'Финиш';
  return `Точка ${index + 1}`;
}

function routePointCountText(count) {
  const mod10 = count % 10;
  const mod100 = count % 100;
  if (mod10 === 1 && mod100 !== 11) return `${count} точка`;
  if ([2, 3, 4].includes(mod10) && ![12, 13, 14].includes(mod100)) return `${count} точки`;
  return `${count} точек`;
}

function routeCoordinate(point) {
  return `${fmtNumber(point.lat, 4)}, ${fmtNumber(point.lon, 4)}`;
}

function mapTitle({ mission, title, zoneName }) {
  return zoneName || mission?.zoneName || title || mission?.title || (mission?.id ? `HRV-${mission.id}` : 'Новый маршрут');
}

function latestTelemetryPoint(telemetry) {
  if (Array.isArray(telemetry)) {
    return telemetry.map(finiteCoordinatePoint).filter(Boolean)[0] || null;
  }
  return finiteCoordinatePoint(telemetry);
}

function TerrainLayer({ bounds }) {
  const gridLines = [20, 40, 60, 80];
  return (
    <>
      <svg className="route-terrain-svg" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
        <path className="route-terrain-mass route-terrain-mass-a" d="M-8 24 C12 10 24 15 40 7 C59 -3 77 8 108 1 L108 44 C88 40 76 29 59 34 C39 40 24 32 -8 43 Z" />
        <path className="route-terrain-mass route-terrain-mass-b" d="M-7 72 C14 61 23 64 42 55 C60 47 77 50 107 37 L108 108 L-8 108 Z" />
        <path className="route-terrain-basin" d="M9 54 C18 35 36 28 52 36 C69 44 74 65 61 76 C46 88 21 80 11 66 C9 62 8 58 9 54 Z" />
        <path className="route-spice-field" d="M62 12 C79 8 91 17 93 31 C96 48 82 57 67 52 C53 47 45 36 50 24 C52 18 56 14 62 12 Z" />
        <path className="route-rock-field" d="M9 12 C20 5 33 7 42 18 C47 25 42 34 32 35 C18 36 8 28 6 20 C5 17 6 14 9 12 Z" />
        <path className="route-risk-shade" d="M71 65 C84 56 98 61 102 75 C106 91 91 99 76 94 C63 90 56 77 63 69 C65 67 68 66 71 65 Z" />
        <g className="route-contour-lines">
          <path d="M-8 32 C10 25 24 27 39 22 C55 17 76 18 108 8" />
          <path d="M-7 43 C11 38 22 41 38 35 C53 29 76 31 107 20" />
          <path d="M-6 55 C13 48 31 52 47 45 C63 38 80 42 106 31" />
          <path d="M-8 69 C10 62 26 66 41 59 C57 52 77 55 108 45" />
          <path d="M-5 83 C14 76 30 80 48 73 C63 67 81 69 106 58" />
          <path d="M8 89 C25 86 39 91 54 84 C68 78 83 80 101 73" />
        </g>
        <g className="route-dune-lines">
          <path d="M4 25 C11 22 18 22 25 25" />
          <path d="M13 34 C22 30 31 31 40 35" />
          <path d="M50 18 C59 13 71 14 80 19" />
          <path d="M58 29 C67 25 80 26 88 32" />
          <path d="M20 72 C31 68 43 69 53 75" />
          <path d="M44 86 C57 80 71 82 82 89" />
        </g>
        <g className="route-risk-rings">
          <circle cx="79" cy="77" r="12" />
          <circle cx="79" cy="77" r="20" />
        </g>
        <g className="route-grid-lines">
          {gridLines.map((value) => <line key={`v-${value}`} x1={value} y1="0" x2={value} y2="100" />)}
          {gridLines.map((value) => <line key={`h-${value}`} x1="0" y1={value} x2="100" y2={value} />)}
        </g>
        <path className="route-wind-vector" d="M8 15 L25 9 M25 9 L19 6 M25 9 L21 15" />
      </svg>
      <Box className="route-map-label route-map-label-nw">N {fmtNumber(bounds.maxLat, 2)}°</Box>
      <Box className="route-map-label route-map-label-sw">E {fmtNumber(bounds.minLon, 2)}°</Box>
      <Box className="route-map-label route-map-label-ne">Сектор AR-6</Box>
      <Box className="route-map-label route-map-label-se">Зона риска</Box>
    </>
  );
}

export function RouteMap({
  editable = false,
  mission,
  onRouteChange,
  route,
  status,
  telemetry,
  title,
  zoneName
}) {
  const canvasRef = useRef(null);
  const [dragState, setDragState] = useState(null);
  const points = useMemo(() => routePointsFrom(route || mission?.route), [mission?.route, route]);
  const telemetryPoint = useMemo(() => latestTelemetryPoint(telemetry), [telemetry]);
  const viewportPoints = useMemo(() => [...points, telemetryPoint].filter(Boolean), [points, telemetryPoint]);
  const bounds = useMemo(() => mapBounds(viewportPoints), [viewportPoints]);
  const normalized = useMemo(() => points.map((point) => projectPoint(point, bounds)), [bounds, points]);
  const normalizedTelemetry = telemetryPoint ? projectPoint(telemetryPoint, bounds) : null;
  const pathPoints = normalized.map((point) => `${point.x},${point.y}`).join(' ');
  const distance = routeDistanceKm(points);
  const titleText = mapTitle({ mission, title, zoneName });
  const statusValue = status || mission?.status || 'DRAFT';

  function commitRoute(nextPoints) {
    onRouteChange?.(renumberRoute(nextPoints));
  }

  function handleCanvasClick(event) {
    if (!editable || !canvasRef.current || event.target.closest?.('.route-waypoint, .route-map-controls')) return;
    const point = pointFromPointer(event, canvasRef.current, bounds);
    commitRoute([...points, { ...point, seqNo: points.length + 1 }]);
  }

  function handleWaypointPointerDown(event, index) {
    if (!editable || !canvasRef.current) return;
    event.preventDefault();
    event.stopPropagation();
    canvasRef.current.setPointerCapture?.(event.pointerId);
    setDragState({ index, pointerId: event.pointerId });
  }

  function handleCanvasPointerMove(event) {
    if (!editable || !dragState || !canvasRef.current) return;
    const point = pointFromPointer(event, canvasRef.current, bounds);
    commitRoute(points.map((current, index) => (index === dragState.index ? { ...current, ...point } : current)));
  }

  function releaseDrag() {
    if (dragState?.pointerId && canvasRef.current?.hasPointerCapture?.(dragState.pointerId)) {
      canvasRef.current.releasePointerCapture(dragState.pointerId);
    }
    setDragState(null);
  }

  function removeLastPoint(event) {
    event.stopPropagation();
    commitRoute(points.slice(0, -1));
  }

  function clearRoute(event) {
    event.stopPropagation();
    commitRoute([]);
  }

  if (!points.length && !editable) {
    return (
      <Box className="route-map route-map-empty">
        <Box className="route-empty-icon"><Route /></Box>
        <Typography fontWeight={700}>Маршрут не задан</Typography>
        <Typography color="text.secondary">Нет координат для отображения.</Typography>
      </Box>
    );
  }

  return (
    <Box className={`route-map ${editable ? 'route-map-editable' : ''}`.trim()}>
      <Stack className="route-map-header" direction={{ xs: 'column', md: 'row' }} spacing={1.5}>
        <Box sx={{ minWidth: 0 }}>
          <Typography variant="caption" color="text.secondary">Маршрут рейса</Typography>
          <Typography className="route-map-title" fontWeight={800}>
            {titleText}
          </Typography>
        </Box>
        <Stack className="route-map-meta" direction="row" spacing={1}>
          <Chip size="small" color={statusColor(statusValue)} label={statusText(statusValue)} />
          <Chip size="small" icon={<Route />} label={routePointCountText(points.length)} />
          <Chip size="small" icon={<Map />} label={`${fmtNumber(distance, distance >= 10 ? 0 : 1)} км`} />
          {editable && <Chip size="small" icon={<AddLocationAlt />} label="Редактор" />}
        </Stack>
      </Stack>
      <Box
        ref={canvasRef}
        className={`route-map-canvas ${dragState ? 'route-map-dragging' : ''}`.trim()}
        onClick={handleCanvasClick}
        onPointerCancel={releaseDrag}
        onPointerMove={handleCanvasPointerMove}
        onPointerUp={releaseDrag}
      >
        <TerrainLayer bounds={bounds} />
        {editable && (
          <Stack className="route-map-controls" direction="row" spacing={0.75} onPointerDown={(event) => event.stopPropagation()}>
            <Tooltip title="Удалить последнюю точку" arrow>
              <span>
                <IconButton size="small" disabled={!points.length} onClick={removeLastPoint} aria-label="Удалить последнюю точку маршрута">
                  <Undo fontSize="small" />
                </IconButton>
              </span>
            </Tooltip>
            <Tooltip title="Очистить маршрут" arrow>
              <span>
                <IconButton size="small" disabled={!points.length} onClick={clearRoute} aria-label="Очистить маршрут">
                  <DeleteSweep fontSize="small" />
                </IconButton>
              </span>
            </Tooltip>
          </Stack>
        )}
        <svg className="route-map-svg" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
          {normalized.length > 1 && (
            <>
              <polyline className="route-path-shadow" points={pathPoints} />
              <polyline className="route-path" points={pathPoints} />
            </>
          )}
          {normalized.map((point, index) => (
            <circle
              key={`node-${point.seqNo}-${index}`}
              className={`route-map-node ${index === 0 ? 'route-map-node-start' : ''} ${index === normalized.length - 1 ? 'route-map-node-finish' : ''}`.trim()}
              cx={point.x}
              cy={point.y}
              r="1.5"
            />
          ))}
        </svg>
        {normalizedTelemetry && (
          <Tooltip title={`Телеметрия: ${routeCoordinate(normalizedTelemetry)}`} arrow>
            <Box className="route-telemetry-marker" sx={{ left: `${normalizedTelemetry.x}%`, top: `${normalizedTelemetry.y}%` }}>
              <MyLocation fontSize="small" />
            </Box>
          </Tooltip>
        )}
        {normalized.map((point, index) => {
          const pointTitle = routePointTitle(index, normalized.length);
          return (
            <Tooltip key={`${point.seqNo}-${index}`} title={`${pointTitle}: ${routeCoordinate(point)}`} arrow>
              <Box
                className={`route-waypoint ${editable ? 'route-waypoint-editable' : ''} ${index === 0 ? 'route-waypoint-start' : ''} ${index === normalized.length - 1 ? 'route-waypoint-finish' : ''}`.trim()}
                onPointerDown={(event) => handleWaypointPointerDown(event, index)}
                sx={{ left: `${point.x}%`, top: `${point.y}%` }}
              >
                <Typography className="route-waypoint-index" component="span">{index + 1}</Typography>
                {(index === 0 || index === normalized.length - 1) && (
                  <Typography className="route-waypoint-tag" component="span">{pointTitle}</Typography>
                )}
              </Box>
            </Tooltip>
          );
        })}
      </Box>
      <Box className="route-point-list">
        {normalized.map((point, index) => (
          <Box key={`list-${point.seqNo}-${index}`} className="route-point-row">
            <Typography variant="caption" color="text.secondary">{routePointTitle(index, normalized.length)}</Typography>
            <Typography fontWeight={700}>#{point.seqNo || index + 1}</Typography>
            <Typography className="route-point-coordinates">{routeCoordinate(point)}</Typography>
          </Box>
        ))}
      </Box>
    </Box>
  );
}
