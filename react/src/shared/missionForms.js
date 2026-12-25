export function parseRouteText(value) {
  return (value || '')
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line, index) => {
      const [lat, lon, extra] = line.split(/[,\s;]+/).filter(Boolean).map(Number);
      if (extra !== undefined || !Number.isFinite(lat) || !Number.isFinite(lon)
          || Math.abs(lat) > 90 || Math.abs(lon) > 180) {
        throw new Error(`Строка ${index + 1}. Укажите широту от −90 до 90 и долготу от −180 до 180 через запятую.`);
      }
      return { seqNo: index + 1, lat, lon };
    });
}

export function routeTextFromMission(mission) {
  return routeTextFromPoints(mission?.route || []);
}

export function routeTextFromPoints(points) {
  return (points || [])
    .map((point) => `${point.lat}, ${point.lon}`)
    .join('\n');
}

export function blankToNull(value) {
  return value === '' || value === null || value === undefined ? null : value;
}

export function numberOrNull(value) {
  const normalized = blankToNull(value);
  return normalized === null ? null : Number(normalized);
}
