# СУСХ. Итоговый отчёт о тестировании

**PASS** · 189 из 189 проверок выполнено · успешность 100,00 %

Прогон `20261225T094726Z` • сборка `sha256:97973a4335323855f621b4ffd3162a8c96eaa4ffe06929459f269bfef6783dea`

Darwin arm64, 14 логических CPU, 24576 МиБ. Локальные JAR и Tomcat 11, Java 17, Docker PostgreSQL 18.3, Chrome, JMeter 5.6.3. Chrome 159.0.8154.113.

2026-12-25T09:47:26.944Z — 2026-12-25T09:52:14.613Z · 287,67 с

Итог относится к проверенному стенду. Условия выпуска, ограничения и журнал дефектов приведены в [заключении](../quality.md).

## Виды испытаний

| Группа | Выполнено | PASS | FAIL | BLOCKED | SKIP | Успех, % | Итог |
|---|---:|---:|---:|---:|---:|---:|---|
| 5.2.1 Целостность БД | 33 / 33 | 33 | 0 | 0 | 0 | 100,00 | PASS |
| 5.2.2 Функциональные проверки | 73 / 73 | 73 | 0 | 0 | 0 | 100,00 | PASS |
| 5.2.3 Бизнес-цикл | 2 / 2 | 2 | 0 | 0 | 0 | 100,00 | PASS |
| 5.2.4 Интерфейс | 30 / 30 | 30 | 0 | 0 | 0 | 100,00 | PASS |
| 5.2.5 Профилирование | 10 / 10 | 10 | 0 | 0 | 0 | 100,00 | PASS |
| 5.2.6 Нагрузка | 3 / 3 | 3 | 0 | 0 | 0 | 100,00 | PASS |
| 5.2.7 Стресс | 5 / 5 | 5 | 0 | 0 | 0 | 100,00 | PASS |
| 5.2.8 Объём данных | 4 / 4 | 4 | 0 | 0 | 0 | 100,00 | PASS |
| 5.2.9 Доступ и безопасность | 26 / 26 | 26 | 0 | 0 | 0 | 100,00 | PASS |
| 5.2.10 Восстановление | 1 / 1 | 1 | 0 | 0 | 0 | 100,00 | PASS |
| 5.2.11 Конфигурация | 2 / 2 | 2 | 0 | 0 | 0 | 100,00 | PASS |

## Модули

| Группа | Выполнено | PASS | FAIL | BLOCKED | SKIP | Успех, % | Итог |
|---|---:|---:|---:|---:|---:|---:|---|
| common | 58 / 58 | 58 | 0 | 0 | 0 | 100,00 | PASS |
| harvester | 14 / 14 | 14 | 0 | 0 | 0 | 100,00 | PASS |
| insurance | 13 / 13 | 13 | 0 | 0 | 0 | 100,00 | PASS |
| mission | 33 / 33 | 33 | 0 | 0 | 0 | 100,00 | PASS |
| risk | 15 / 15 | 15 | 0 | 0 | 0 | 100,00 | PASS |
| security | 23 / 23 | 23 | 0 | 0 | 0 | 100,00 | PASS |
| simulation | 3 / 3 | 3 | 0 | 0 | 0 | 100,00 | PASS |
| web | 30 / 30 | 30 | 0 | 0 | 0 | 100,00 | PASS |

## Замеры

| Проверка | Метрика | N | Среднее | p95 | p99 | Макс. | Цель | Предел | Итог |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| Risk.assess.1 | line_pct | — | — | — | — | 76,93 | — | ≥ 70 | PASS |
| Risk.assess.1 | branch_pct | — | — | — | — | 50,82 | — | — | справочно |
| volume.mission | sql_ms | 25 | 0,29 | 0,45 | 0,86 | 0,86 | — | — | справочно |
| volume.mission | api_ms | 3 | 114,32 | 184,55 | 184,55 | 184,55 | ≤ 500 | ≤ 2000 | PASS · цель достигнута |
| volume.mission | p95_delta_pct | — | — | — | — | 3,20 | — | — | справочно |
| volume.mission | ram_peak_mib | — | — | — | — | 698,92 | — | — | справочно |
| volume.mission | read_mib_s | — | — | — | — | 0,00 | — | — | справочно |
| volume.mission | write_mib_s | — | — | — | — | 0,00 | — | — | справочно |
| volume.telemetry_event | sql_ms | 25 | 0,39 | 0,64 | 0,92 | 0,92 | — | — | справочно |
| volume.telemetry_event | p95_delta_pct | — | — | — | — | 73,25 | — | — | справочно |
| volume.telemetry_event | ram_peak_mib | — | — | — | — | 698,92 | — | — | справочно |
| volume.telemetry_event | read_mib_s | — | — | — | — | 0,00 | — | — | справочно |
| volume.telemetry_event | write_mib_s | — | — | — | — | 0,00 | — | — | справочно |
| volume.audit_event | sql_ms | 25 | 0,23 | 0,49 | 0,51 | 0,51 | — | — | справочно |
| volume.audit_event | p95_delta_pct | — | — | — | — | -27,56 | — | — | справочно |
| volume.audit_event | ram_peak_mib | — | — | — | — | 698,94 | — | — | справочно |
| volume.audit_event | read_mib_s | — | — | — | — | 0,00 | — | — | справочно |
| volume.audit_event | write_mib_s | — | — | — | — | 0,00 | — | — | справочно |
| volume.event_publication_archive | sql_ms | 25 | 7,99 | 8,25 | 8,51 | 8,51 | — | — | справочно |
| volume.event_publication_archive | p95_delta_pct | — | — | — | — | 523,44 | — | — | справочно |
| volume.event_publication_archive | ram_peak_mib | — | — | — | — | 698,98 | — | — | справочно |
| volume.event_publication_archive | read_mib_s | — | — | — | — | 0,00 | — | — | справочно |
| volume.event_publication_archive | write_mib_s | — | — | — | — | 0,08 | — | — | справочно |
| cycle.main | ack_ms | 1 | 65,90 | 65,90 | 65,90 | 65,90 | — | ≤ 2000 | PASS |
| cycle.main | decision_ms | — | — | — | — | 1483,29 | — | — | справочно |
| cycle.main | crew_ms | — | — | — | — | 501,91 | — | — | справочно |
| mix30 | api_ms | 2343 | 7,91 | 25 | 63 | 103 | ≤ 500 | ≤ 2000 | PASS · цель достигнута |
| mix30 | risk_ms | 70 | 22,20 | 35 | 52 | 52 | ≤ 1000 | ≤ 3000 | PASS · цель достигнута |
| mix30 | ack_ms | 48 | 34,94 | 57 | 59 | 59 | — | ≤ 2000 | PASS |
| mix30 | users_n | — | — | — | — | 30 | ≥ 50 | ≥ 30 | PASS · цель не достигнута |
| mix30 | ok_rps | — | — | — | — | 234,30 | — | ≥ 200 | PASS |
| mix30 | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| perf.mix30.me | api_ms | 1599 | 4,26 | 8 | 12 | 30 | ≤ 500 | ≤ 2000 | PASS · цель достигнута |
| perf.mix30.me | users_n | — | — | — | — | 30 | — | — | справочно |
| perf.mix30.me | ok_rps | — | — | — | — | 159,90 | — | — | справочно |
| perf.mix30.me | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| perf.mix30.me | ram_peak_mib | — | — | — | — | 604,11 | — | — | справочно |
| perf.mix30.me | cpu_pct | — | — | — | — | 16,71 | — | — | справочно |
| perf.mix30.me | pool_peak_n | — | — | — | — | 4 | — | — | справочно |
| perf.mix30.me | gc_n | — | — | — | — | 2 | — | — | справочно |
| perf.mix30.me | gc_ms | — | — | — | — | 10,00 | — | — | справочно |
| perf.mix30.plan | api_ms | 466 | 9,02 | 14 | 26 | 57 | ≤ 500 | ≤ 2000 | PASS · цель достигнута |
| perf.mix30.plan | users_n | — | — | — | — | 30 | — | — | справочно |
| perf.mix30.plan | ok_rps | — | — | — | — | 46,60 | — | — | справочно |
| perf.mix30.plan | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| perf.mix30.plan | ram_peak_mib | — | — | — | — | 604,11 | — | — | справочно |
| perf.mix30.plan | cpu_pct | — | — | — | — | 16,71 | — | — | справочно |
| perf.mix30.plan | pool_peak_n | — | — | — | — | 4 | — | — | справочно |
| perf.mix30.plan | gc_n | — | — | — | — | 2 | — | — | справочно |
| perf.mix30.plan | gc_ms | — | — | — | — | 10,00 | — | — | справочно |
| perf.mix30.telemetry | api_ms | 114 | 22,24 | 41 | 69 | 103 | ≤ 500 | ≤ 2000 | PASS · цель достигнута |
| perf.mix30.telemetry | users_n | — | — | — | — | 30 | — | — | справочно |
| perf.mix30.telemetry | ok_rps | — | — | — | — | 11,40 | — | — | справочно |
| perf.mix30.telemetry | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| perf.mix30.telemetry | ram_peak_mib | — | — | — | — | 604,11 | — | — | справочно |
| perf.mix30.telemetry | cpu_pct | — | — | — | — | 16,71 | — | — | справочно |
| perf.mix30.telemetry | pool_peak_n | — | — | — | — | 4 | — | — | справочно |
| perf.mix30.telemetry | gc_n | — | — | — | — | 2 | — | — | справочно |
| perf.mix30.telemetry | gc_ms | — | — | — | — | 10,00 | — | — | справочно |
| perf.mix30.risk | api_ms | 70 | 22,20 | 35 | 52 | 52 | ≤ 500 | ≤ 2000 | PASS · цель достигнута |
| perf.mix30.risk | risk_ms | 70 | 22,20 | 35 | 52 | 52 | ≤ 1000 | ≤ 3000 | PASS · цель достигнута |
| perf.mix30.risk | users_n | — | — | — | — | 30 | — | — | справочно |
| perf.mix30.risk | ok_rps | — | — | — | — | 7,00 | — | — | справочно |
| perf.mix30.risk | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| perf.mix30.risk | ram_peak_mib | — | — | — | — | 604,11 | — | — | справочно |
| perf.mix30.risk | cpu_pct | — | — | — | — | 16,71 | — | — | справочно |
| perf.mix30.risk | pool_peak_n | — | — | — | — | 4 | — | — | справочно |
| perf.mix30.risk | gc_n | — | — | — | — | 2 | — | — | справочно |
| perf.mix30.risk | gc_ms | — | — | — | — | 10,00 | — | — | справочно |
| perf.mix30.alarm | api_ms | 48 | 34,94 | 57 | 59 | 59 | ≤ 500 | ≤ 2000 | PASS · цель достигнута |
| perf.mix30.alarm | ack_ms | 48 | 34,94 | 57 | 59 | 59 | — | ≤ 2000 | PASS |
| perf.mix30.alarm | users_n | — | — | — | — | 30 | — | — | справочно |
| perf.mix30.alarm | ok_rps | — | — | — | — | 4,80 | — | — | справочно |
| perf.mix30.alarm | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| perf.mix30.alarm | ram_peak_mib | — | — | — | — | 604,11 | — | — | справочно |
| perf.mix30.alarm | cpu_pct | — | — | — | — | 16,71 | — | — | справочно |
| perf.mix30.alarm | pool_peak_n | — | — | — | — | 4 | — | — | справочно |
| perf.mix30.alarm | gc_n | — | — | — | — | 2 | — | — | справочно |
| perf.mix30.alarm | gc_ms | — | — | — | — | 10,00 | — | — | справочно |
| perf.mix30.login | api_ms | 22 | 65,18 | 74 | 74 | 74 | ≤ 500 | ≤ 2000 | PASS · цель достигнута |
| perf.mix30.login | users_n | — | — | — | — | 30 | — | — | справочно |
| perf.mix30.login | ok_rps | — | — | — | — | 2,20 | — | — | справочно |
| perf.mix30.login | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| perf.mix30.login | ram_peak_mib | — | — | — | — | 604,11 | — | — | справочно |
| perf.mix30.login | cpu_pct | — | — | — | — | 16,71 | — | — | справочно |
| perf.mix30.login | pool_peak_n | — | — | — | — | 4 | — | — | справочно |
| perf.mix30.login | gc_n | — | — | — | — | 2 | — | — | справочно |
| perf.mix30.login | gc_ms | — | — | — | — | 10,00 | — | — | справочно |
| perf.mix30.draft | api_ms | 23 | 13 | 20 | 21 | 21 | ≤ 500 | ≤ 2000 | PASS · цель достигнута |
| perf.mix30.draft | users_n | — | — | — | — | 30 | — | — | справочно |
| perf.mix30.draft | ok_rps | — | — | — | — | 2,30 | — | — | справочно |
| perf.mix30.draft | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| perf.mix30.draft | ram_peak_mib | — | — | — | — | 604,11 | — | — | справочно |
| perf.mix30.draft | cpu_pct | — | — | — | — | 16,71 | — | — | справочно |
| perf.mix30.draft | pool_peak_n | — | — | — | — | 4 | — | — | справочно |
| perf.mix30.draft | gc_n | — | — | — | — | 2 | — | — | справочно |
| perf.mix30.draft | gc_ms | — | — | — | — | 10,00 | — | — | справочно |
| perf.mix30.launch | api_ms | 1 | 24 | 24 | 24 | 24 | ≤ 500 | ≤ 2000 | PASS · цель достигнута |
| perf.mix30.launch | users_n | — | — | — | — | 30 | — | — | справочно |
| perf.mix30.launch | ok_rps | — | — | — | — | 0,10 | — | — | справочно |
| perf.mix30.launch | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| perf.mix30.launch | ram_peak_mib | — | — | — | — | 604,11 | — | — | справочно |
| perf.mix30.launch | cpu_pct | — | — | — | — | 16,71 | — | — | справочно |
| perf.mix30.launch | pool_peak_n | — | — | — | — | 4 | — | — | справочно |
| perf.mix30.launch | gc_n | — | — | — | — | 2 | — | — | справочно |
| perf.mix30.launch | gc_ms | — | — | — | — | 10,00 | — | — | справочно |
| mix50 | api_ms | 2348 | 6,06 | 20 | 62 | 80 | ≤ 500 | ≤ 2000 | PASS · цель достигнута |
| mix50 | risk_ms | 69 | 18,84 | 31 | 48 | 48 | ≤ 1000 | ≤ 3000 | PASS · цель достигнута |
| mix50 | ack_ms | 46 | 26,93 | 40 | 44 | 44 | — | ≤ 2000 | PASS |
| mix50 | users_n | — | — | — | — | 50 | ≥ 50 | ≥ 30 | PASS · цель достигнута |
| mix50 | ok_rps | — | — | — | — | 234,80 | — | ≥ 200 | PASS |
| mix50 | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| perf.telemetry.telemetry | api_ms | 152 | 20,57 | 35 | 41 | 47 | ≤ 500 | ≤ 2000 | PASS · цель достигнута |
| perf.telemetry.telemetry | users_n | — | — | — | — | 8 | — | — | справочно |
| perf.telemetry.telemetry | ok_rps | — | — | — | — | 15,20 | — | — | справочно |
| perf.telemetry.telemetry | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| perf.telemetry.telemetry | ram_peak_mib | — | — | — | — | 542,88 | — | — | справочно |
| perf.telemetry.telemetry | cpu_pct | — | — | — | — | 2,10 | — | — | справочно |
| perf.telemetry.telemetry | pool_peak_n | — | — | — | — | 1 | — | — | справочно |
| perf.telemetry.telemetry | gc_n | — | — | — | — | 1 | — | — | справочно |
| perf.telemetry.telemetry | gc_ms | — | — | — | — | 5,00 | — | — | справочно |
| perf.alarm.alarm | api_ms | 74 | 40,88 | 64 | 88 | 88 | ≤ 500 | ≤ 2000 | PASS · цель достигнута |
| perf.alarm.alarm | ack_ms | 74 | 40,88 | 64 | 88 | 88 | — | ≤ 2000 | PASS |
| perf.alarm.alarm | users_n | — | — | — | — | 6 | — | — | справочно |
| perf.alarm.alarm | ok_rps | — | — | — | — | 7,40 | — | — | справочно |
| perf.alarm.alarm | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| perf.alarm.alarm | ram_peak_mib | — | — | — | — | 553,53 | — | — | справочно |
| perf.alarm.alarm | cpu_pct | — | — | — | — | 4,27 | — | — | справочно |
| perf.alarm.alarm | pool_peak_n | — | — | — | — | 1 | — | — | справочно |
| perf.alarm.alarm | gc_n | — | — | — | — | 1 | — | — | справочно |
| perf.alarm.alarm | gc_ms | — | — | — | — | 5,00 | — | — | справочно |
| base | api_ms | 2348 | 5,42 | 17 | 45 | 69 | ≤ 500 | ≤ 2000 | справочно · цель достигнута |
| base | users_n | — | — | — | — | 50 | — | — | справочно |
| base | ok_rps | — | — | — | — | 234,80 | — | — | справочно |
| base | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| base | ram_peak_mib | — | — | — | — | 566,11 | — | — | справочно |
| base | cpu_pct | — | — | — | — | 3,49 | — | — | справочно |
| base | pool_peak_n | — | — | — | — | 6 | — | — | справочно |
| base | gc_n | — | — | — | — | 2 | — | — | справочно |
| base | gc_ms | — | — | — | — | 7,00 | — | — | справочно |
| stress1 | api_ms | 4612 | 7,46 | 26 | 63 | 111 | ≤ 500 | ≤ 2000 | справочно · цель достигнута |
| stress1 | users_n | — | — | — | — | 65 | — | — | справочно |
| stress1 | ok_rps | — | — | — | — | 461,20 | — | — | справочно |
| stress1 | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| stress1 | ram_peak_mib | — | — | — | — | 569,98 | — | — | справочно |
| stress1 | cpu_pct | — | — | — | — | 7,68 | — | — | справочно |
| stress1 | pool_peak_n | — | — | — | — | 10 | — | — | справочно |
| stress1 | gc_n | — | — | — | — | 3 | — | — | справочно |
| stress1 | gc_ms | — | — | — | — | 9,00 | — | — | справочно |
| stress2 | api_ms | 6900 | 8,96 | 39 | 64 | 88 | ≤ 500 | ≤ 2000 | справочно · цель достигнута |
| stress2 | users_n | — | — | — | — | 85 | — | — | справочно |
| stress2 | ok_rps | — | — | — | — | 690,00 | — | — | справочно |
| stress2 | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| stress2 | ram_peak_mib | — | — | — | — | 560,06 | — | — | справочно |
| stress2 | cpu_pct | — | — | — | — | 9,08 | — | — | справочно |
| stress2 | pool_peak_n | — | — | — | — | 7 | — | — | справочно |
| stress2 | gc_n | — | — | — | — | 5 | — | — | справочно |
| stress2 | gc_ms | — | — | — | — | 1,00 | — | — | справочно |
| stress3 | api_ms | 7892 | 124,96 | 244 | 307 | 483 | ≤ 500 | ≤ 2000 | справочно · цель достигнута |
| stress3 | users_n | — | — | — | — | 100 | — | — | справочно |
| stress3 | ok_rps | — | — | — | — | 789,20 | — | — | справочно |
| stress3 | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| stress3 | ram_peak_mib | — | — | — | — | 594,95 | — | — | справочно |
| stress3 | cpu_pct | — | — | — | — | 8,06 | — | — | справочно |
| stress3 | pool_peak_n | — | — | — | — | 10 | — | — | справочно |
| stress3 | gc_n | — | — | — | — | 6 | — | — | справочно |
| stress3 | gc_ms | — | — | — | — | 7,00 | — | — | справочно |
| recovery | api_ms | 2347 | 5,80 | 18 | 62 | 74 | ≤ 500 | ≤ 2000 | справочно · цель достигнута |
| recovery | users_n | — | — | — | — | 50 | — | — | справочно |
| recovery | ok_rps | — | — | — | — | 234,70 | — | — | справочно |
| recovery | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| recovery | ram_peak_mib | — | — | — | — | 484,70 | — | — | справочно |
| recovery | cpu_pct | — | — | — | — | 3,30 | — | — | справочно |
| recovery | pool_peak_n | — | — | — | — | 2 | — | — | справочно |
| recovery | gc_n | — | — | — | — | 2 | — | — | справочно |
| recovery | gc_ms | — | — | — | — | 5,00 | — | — | справочно |
| archive | api_ms | 2348 | 6,24 | 19 | 59 | 67 | ≤ 500 | ≤ 2000 | PASS · цель достигнута |
| archive | risk_ms | 69 | 18,09 | 32 | 34 | 34 | ≤ 1000 | ≤ 3000 | PASS · цель достигнута |
| archive | ack_ms | 46 | 29,37 | 40 | 59 | 59 | — | ≤ 2000 | PASS |
| archive | users_n | — | — | — | — | 50 | ≥ 50 | ≥ 30 | PASS · цель достигнута |
| archive | ok_rps | — | — | — | — | 234,80 | — | ≥ 200 | PASS |
| archive | error_pct | — | — | — | — | 0,00 | — | — | справочно |
| restart | startup_s | — | — | — | — | 5,00 | ≤ 30 | ≤ 60 | PASS · цель достигнута |
| restart | outage_s | — | — | — | — | 5,04 | — | — | справочно |

Серия peak. Максимум устойчивого потока 690,00 запр./с. Первая деградация на ступени 4. Восстановление за 10 с.

## Ход бизнес-циклов

### cycle.main

1. UC-01/4/dispatcher/draft/DRAFT
2. UC-07/3/dispatcher/risk/RISK_ASSESSED
3. UC-01/10/dispatcher/launch/ACTIVE
4. UC-05/4/crew1/plan/ACK
5. UC-02/6/crew1/telemetry/ACCEPTED
6. UC-02/A1/crew1/buffer/1
7. UC-02/A1/crew1/resend/2
8. UC-03/4/crew1/alarm/OPEN
9. UC-03/8/security/classification/CLASSIFIED
10. UC-03/10/security/evacuation/SENT
11. UC-03/11/crew1/delivery/DELIVERED
12. UC-03/11/crew1/ack/ACKNOWLEDGED
13. UC-03/12/security/close/CLOSED
14. UC-06/4/crew1/report/COMPLETED_PENDING_CLOSE
15. UC-04/5/dispatcher/close/CLOSED
16. UC-09/3/insurance/recalculate/RECALCULATED
17. UC-09/4/insurance/terms/TERMS_UPDATED
18. UC-09/5/insurance/close/CLOSED
19. UC-10/3/admin/history/VISIBLE
20. UC-11/3/management/export/CSV

### cycle.cancel

1. UC-01/4/dispatcher/draft/DRAFT
2. UC-07/3/dispatcher/risk/RISK_ASSESSED
3. UC-07/A2/admin/thresholds/True
4. UC-01/A3/dispatcher/risk/BLOCKING
5. UC-08/3/dispatcher/cancel/RISK_CANCELLED
6. UC-08/A3/dispatcher/defer/1
7. UC-08/4/insurance/retry/READY_FOR_RECALCULATION
8. UC-09/3/insurance/recalculate/RECALCULATED
9. UC-09/A2/insurance/reject/REJECTED
10. UC-09/3/insurance/recalculate/RECALCULATED

## Журнал проверок

Полные выборки и история попыток сохранены в [report.json](report.json). Числа сравниваются до округления. Для одиночного замера факт указан в столбце «Макс.».

| Код | Требование | Факт или причина | Время, мс | Итог |
|---|---|---|---:|---|
| Auth.bootstrap.1 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 27,00 | PASS |
| Auth.bootstrap.2 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Auth.bootstrap.3 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Auth.bootstrap.4 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 1,00 | PASS |
| Auth.bootstrap.5 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Auth.bootstrap.6 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Auth.create.1 | NFR52 / §5.2.2 | outcome=PASS, state=USER_CREATED, writes_n=1 | 3,00 | PASS |
| Auth.denied.1 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 1,00 | PASS |
| Auth.login.1 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Telemetry.receive.1 | NFR52 / §5.2.2 | outcome=PASS, state=TELEMETRY_RECEIVED, writes_n=1 | 198,00 | PASS |
| Telemetry.receive.2 | NFR52 / §5.2.2 | outcome=PASS, state=MISSION_MONITORING_PRIORITY_RAISED,TELEMETRY_RECEIVED, writes_n=2 | 5,00 | PASS |
| Telemetry.receive.3 | NFR52 / §5.2.2 | outcome=PASS, state=TELEMETRY_RECEIVED, writes_n=1 | 4,00 | PASS |
| Telemetry.receive.4 | NFR52 / §5.2.2 | outcome=PASS, state=MISSION_MONITORING_PRIORITY_RAISED,TELEMETRY_RECEIVED, writes_n=2 | 4,00 | PASS |
| Telemetry.receive.5 | NFR52 / §5.2.2 | outcome=PASS, state=TELEMETRY_RECEIVED, writes_n=1 | 4,00 | PASS |
| Telemetry.duplicate.1 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 5,00 | PASS |
| Telemetry.invalid.1 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 6,00 | PASS |
| Telemetry.invalid.2 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 3,00 | PASS |
| Telemetry.invalid.3 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Telemetry.invalid.4 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Insurance.reject.1 | NFR52 / §5.2.2 | outcome=PASS, state=INSURANCE_RECALCULATION_REJECTED, writes_n=1 | 2,00 | PASS |
| Insurance.premium.1 | NFR52 / §5.2.2 | outcome=PASS, state=INSURANCE_RECALCULATED, writes_n=1 | 3,00 | PASS |
| Insurance.premium.2 | NFR52 / §5.2.2 | outcome=PASS, state=INSURANCE_RECALCULATED, writes_n=1 | 2,00 | PASS |
| Insurance.open.1 | NFR52 / §5.2.2 | outcome=PASS, state=INSURANCE_CASE_OPENED, writes_n=1 | 1,00 | PASS |
| Insurance.close.1 | NFR52 / §5.2.2 | outcome=PASS, state=INSURANCE_CASE_CLOSED, writes_n=1 | 2,00 | PASS |
| Insurance.terms.1 | NFR52 / §5.2.2 | outcome=PASS, state=INSURANCE_TERMS_UPDATED, writes_n=1 | 2,00 | PASS |
| Insurance.missing.1 | NFR52 / §5.2.2 | outcome=PASS, state=INSURANCE_CASE_WAITING_FOR_DATA, writes_n=1 | 1,00 | PASS |
| Insurance.forbidden.1 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Insurance.forbidden.2 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Mission.editDraft.1 | NFR52 / §5.2.2 | outcome=PASS, state=MISSION_UPDATED, writes_n=1 | 4,00 | PASS |
| Mission.missingReport.1 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Mission.cancel.1 | NFR52 / §5.2.2 | outcome=PASS, state=MISSION_RISK_CANCELLED, writes_n=1 | 2,00 | PASS |
| Mission.launch.1 | NFR52 / §5.2.2 | outcome=PASS, state=MISSION_LAUNCHED, writes_n=1 | 3,00 | PASS |
| Mission.launch.2 | NFR52 / §5.2.2 | outcome=PASS, state=MISSION_LAUNCHED, writes_n=1 | 2,00 | PASS |
| Mission.launch.3 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Mission.launch.4 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 1,00 | PASS |
| Mission.launch.5 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Mission.launch.6 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Mission.report.1 | NFR52 / §5.2.2 | outcome=PASS, state=MISSION_REPORT_SUBMITTED, writes_n=1 | 2,00 | PASS |
| Mission.close.1 | NFR52 / §5.2.2 | outcome=PASS, state=MISSION_CLOSED, writes_n=1 | 2,00 | PASS |
| Mission.close.2 | NFR52 / §5.2.2 | outcome=PASS, state=MISSION_CLOSED, writes_n=1 | 1,00 | PASS |
| Mission.close.3 | NFR52 / §5.2.2 | outcome=PASS, state=MISSION_CLOSED, writes_n=1 | 2,00 | PASS |
| Mission.draft.1 | NFR52 / §5.2.2 | outcome=PASS, state=MISSION_CREATED, writes_n=1 | 2,00 | PASS |
| Mission.draft.2 | NFR52 / §5.2.2 | outcome=PASS, state=MISSION_CREATED, writes_n=1 | 2,00 | PASS |
| Mission.recordRisk.1 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Mission.acknowledge.1 | NFR52 / §5.2.2 | outcome=PASS, state=MISSION_PLAN_ACKNOWLEDGED, writes_n=1 | 2,00 | PASS |
| Mission.incompleteReport.1 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Risk.boundary.1 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 1,00 | PASS |
| Risk.boundary.2 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 1,00 | PASS |
| Risk.boundary.3 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Risk.boundary.4 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Risk.boundary.5 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 1,00 | PASS |
| Risk.boundary.6 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Risk.assess.1 | NFR52 / §5.2.2 | outcome=PASS, state=RISK_ASSESSED, writes_n=1 | 5,00 | PASS |
| Risk.updatePolicy.1 | NFR52 / §5.2.2 | outcome=PASS, state=RISK_POLICY_UPDATED, writes_n=1 | 1,00 | PASS |
| Risk.incomplete.1 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 1,00 | PASS |
| Risk.stale.1 | NFR52 / §5.2.2 | outcome=PASS, state=RISK_MARKED_STALE, writes_n=1 | 1,00 | PASS |
| Security.noAcknowledgement.1 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 22,00 | PASS |
| Security.failure.1 | NFR52 / §5.2.2 | outcome=PASS, state=EVACUATION_DELIVERY_FAILED, writes_n=1 | 7,00 | PASS |
| Security.delivered.1 | NFR52 / §5.2.2 | outcome=PASS, state=EVACUATION_DELIVERED, writes_n=1 | 2,00 | PASS |
| Security.ack.1 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Security.ack.2 | NFR52 / §5.2.2 | outcome=PASS, state=EVACUATION_ACKNOWLEDGED, writes_n=1 | 2,00 | PASS |
| Security.ack.3 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 3,00 | PASS |
| Security.ack.4 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Security.ack.5 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 2,00 | PASS |
| Security.alarm.1 | NFR52 / §5.2.2 | outcome=PASS, state=ALARM_RECEIVED,INCIDENT_CREATED, writes_n=2 | 5,00 | PASS |
| Security.close.1 | NFR52 / §5.2.2 | outcome=PASS, state=INCIDENT_CLOSED, writes_n=1 | 30,00 | PASS |
| Security.evacuate.1 | NFR52 / §5.2.2 | outcome=PASS, state=EVACUATION_COMMAND_CREATED,EVACUATION_COMMAND_SENT, writes_n=2 | 3,00 | PASS |
| Security.classify.1 | NFR52 / §5.2.2 | outcome=PASS, state=INCIDENT_CLASSIFIED, writes_n=1 | 3,00 | PASS |
| Security.classify.2 | NFR52 / §5.2.2 | outcome=PASS, state=INCIDENT_SLA_BREACHED,INCIDENT_CLASSIFIED, writes_n=2 | 2,00 | PASS |
| Security.classify.3 | NFR52 / §5.2.2 | outcome=PASS, state=INCIDENT_CLASSIFIED, writes_n=1 | 2,00 | PASS |
| Simulation.scenario.1 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 43,00 | PASS |
| Simulation.scenario.2 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 3,00 | PASS |
| Simulation.scenario.3 | NFR52 / §5.2.2 | outcome=PASS, state=NO_AUDIT, writes_n=0 | 3,00 | PASS |
| db.mission.zone_id | §5.2.1 / FR27–29 | sqlstate=23503 | 5,04 | PASS |
| db.mission.crew_id | §5.2.1 / FR27–29 | sqlstate=23503 | 1,93 | PASS |
| db.mission.harvester_id | §5.2.1 / FR27–29 | sqlstate=23503 | 1,91 | PASS |
| db.mission_route_point.mission_id | §5.2.1 / FR27–29 | sqlstate=23503 | 2,28 | PASS |
| db.mission_plan.mission_id | §5.2.1 / FR27–29 | sqlstate=23503 | 1,68 | PASS |
| db.risk_snapshot.mission_id | §5.2.1 / FR27–29 | sqlstate=23503 | 1,51 | PASS |
| db.risk_factor.risk_snapshot_id | §5.2.1 / FR27–29 | sqlstate=23503 | 2,64 | PASS |
| db.telemetry_event.mission_id | §5.2.1 / FR27–29 | sqlstate=23503 | 2,00 | PASS |
| db.incident.mission_id | §5.2.1 / FR27–29 | sqlstate=23503 | 2,01 | PASS |
| db.alarm_signal.incident_id | §5.2.1 / FR27–29 | sqlstate=23503 | 2,27 | PASS |
| db.evacuation_command.incident_id | §5.2.1 / FR27–29 | sqlstate=23503 | 2,10 | PASS |
| db.mission_report.mission_id | §5.2.1 / FR27–29 | sqlstate=23503 | 2,96 | PASS |
| db.insurance_case.trigger_risk_snapshot_id | §5.2.1 / FR27–29 | sqlstate=23503 | 3,36 | PASS |
| db.insurance_recalculation.insurance_case_id | §5.2.1 / FR27–29 | sqlstate=23503 | 2,69 | PASS |
| db.insurance_delivery.mission_id | §5.2.1 / FR27–29 | sqlstate=23503 | 1,97 | PASS |
| db.mission_route_point.seq_no | §5.2.1 / FR27–29 | sqlstate=23514 | 1,40 | PASS |
| db.risk_snapshot.p_attack | §5.2.1 / FR27–29 | sqlstate=23514 | 2,54 | PASS |
| db.risk_snapshot.risk_score | §5.2.1 / FR27–29 | sqlstate=23514 | 1,53 | PASS |
| db.mission_report.spice_amount | §5.2.1 / FR27–29 | sqlstate=23514 | 1,39 | PASS |
| db.mission.route_version | §5.2.1 / FR27–29 | sqlstate=23514 | 2,18 | PASS |
| db.alarm_signal.duplicate | §5.2.1 / FR27–29 | sqlstate=23505 | 2,38 | PASS |
| db.telemetry_event.duplicate | §5.2.1 / FR27–29 | sqlstate=23505 | 1,82 | PASS |
| db.mission_plan.duplicate | §5.2.1 / FR27–29 | sqlstate=23505 | 1,94 | PASS |
| db.mission_report.duplicate | §5.2.1 / FR27–29 | sqlstate=23505 | 1,44 | PASS |
| db.audit_event.immutable.update | §5.2.1 / FR27–29 | sqlstate=P0001 | 2,29 | PASS |
| db.audit_event.immutable.delete | §5.2.1 / FR27–29 | sqlstate=P0001 | 1,73 | PASS |
| db.audit_detail.immutable.update | §5.2.1 / FR27–29 | sqlstate=P0001 | 1,78 | PASS |
| db.audit_detail.immutable.delete | §5.2.1 / FR27–29 | sqlstate=P0001 | 1,86 | PASS |
| db.mission.commit | §5.2.1 / FR27–29 | sqlstate=00000 | 2,17 | PASS |
| db.mission.rollback | §5.2.1 / FR27–29 | sqlstate=00000 | 1,56 | PASS |
| volume.mission | §5.2.8 | result_n=10 | 367,92 | PASS |
| volume.telemetry_event | §5.2.8 | result_n=10 | 34,84 | PASS |
| volume.audit_event | §5.2.8 | result_n=10 | 22,89 | PASS |
| volume.event_publication_archive | §5.2.8 | result_n=10 | 217,97 | PASS |
| db.concurrent | UC-03 A1–A4 | sqlstate=00000 | 70,42 | PASS |
| db.timeout | UC-03 A1–A4 | sqlstate=00000 | 457,01 | PASS |
| db.retry | UC-03 A1–A4 | sqlstate=00000 | 33,57 | PASS |
| cycle.main | UC-01–07, UC-09–11 | mission_state=CLOSED, incident_state=CLOSED, insurance_state=CLOSED | 11025,26 | PASS |
| cycle.cancel | UC-01 A3, UC-07 A2, UC-08 A3, UC-09 A2 | mission_state=RISK_CANCELLED, incident_state=NONE, insurance_state=RECALCULATED | 12275,39 | PASS |
| ui.dispatcher.1280 | §5.2.4 | visible=True, enabled=True, message=Создать черновик, state=Рейсы | 312,17 | PASS |
| ui.dispatcher.1366 | §5.2.4 | visible=True, enabled=True, message=Создать черновик, state=Рейсы | 348,43 | PASS |
| ui.dispatcher.1920 | §5.2.4 | visible=True, enabled=True, message=Создать черновик, state=Рейсы | 302,56 | PASS |
| ui.dispatcher.2560 | §5.2.4 | visible=True, enabled=True, message=Создать черновик, state=Рейсы | 302,58 | PASS |
| ui.dispatcher.390 | §5.2.4 | visible=True, enabled=True, message=Создать черновик, state=Рейсы | 328,67 | PASS |
| ui.crew1.1280 | §5.2.4 | visible=True, enabled=False, message=Отправить тревогу, state=Экипаж | 300,75 | PASS |
| ui.crew1.1366 | §5.2.4 | visible=True, enabled=False, message=Отправить тревогу, state=Экипаж | 386,21 | PASS |
| ui.crew1.1920 | §5.2.4 | visible=True, enabled=False, message=Отправить тревогу, state=Экипаж | 295,21 | PASS |
| ui.crew1.2560 | §5.2.4 | visible=True, enabled=False, message=Отправить тревогу, state=Экипаж | 291,09 | PASS |
| ui.crew1.390 | §5.2.4 | visible=True, enabled=False, message=Отправить тревогу, state=Экипаж | 390,08 | PASS |
| ui.security.1280 | §5.2.4 | visible=True, enabled=False, message=Эвакуация, state=НВР | 308,03 | PASS |
| ui.security.1366 | §5.2.4 | visible=True, enabled=False, message=Эвакуация, state=НВР | 334,41 | PASS |
| ui.security.1920 | §5.2.4 | visible=True, enabled=False, message=Эвакуация, state=НВР | 302,60 | PASS |
| ui.security.2560 | §5.2.4 | visible=True, enabled=False, message=Эвакуация, state=НВР | 297,90 | PASS |
| ui.security.390 | §5.2.4 | visible=True, enabled=False, message=Эвакуация, state=НВР | 341,69 | PASS |
| ui.insurance.1280 | §5.2.4 | visible=True, enabled=False, message=Пересчитать, state=Страхование | 1133,75 | PASS |
| ui.insurance.1366 | §5.2.4 | visible=True, enabled=False, message=Пересчитать, state=Страхование | 334,48 | PASS |
| ui.insurance.1920 | §5.2.4 | visible=True, enabled=False, message=Пересчитать, state=Страхование | 296,20 | PASS |
| ui.insurance.2560 | §5.2.4 | visible=True, enabled=False, message=Пересчитать, state=Страхование | 301,09 | PASS |
| ui.insurance.390 | §5.2.4 | visible=True, enabled=False, message=Пересчитать, state=Страхование | 328,76 | PASS |
| ui.management.1280 | §5.2.4 | visible=True, enabled=True, message=Применить, state=Обзор | 1118,22 | PASS |
| ui.management.1366 | §5.2.4 | visible=True, enabled=True, message=Применить, state=Обзор | 332,62 | PASS |
| ui.management.1920 | §5.2.4 | visible=True, enabled=True, message=Применить, state=Обзор | 294,32 | PASS |
| ui.management.2560 | §5.2.4 | visible=True, enabled=True, message=Применить, state=Обзор | 305,18 | PASS |
| ui.management.390 | §5.2.4 | visible=True, enabled=True, message=Применить, state=Обзор | 321,19 | PASS |
| ui.admin.1280 | §5.2.4 | visible=True, enabled=True, message=Создать пользователя, state=Админ | 334,59 | PASS |
| ui.admin.1366 | §5.2.4 | visible=True, enabled=True, message=Создать пользователя, state=Админ | 351,26 | PASS |
| ui.admin.1920 | §5.2.4 | visible=True, enabled=True, message=Создать пользователя, state=Админ | 323,60 | PASS |
| ui.admin.2560 | §5.2.4 | visible=True, enabled=True, message=Создать пользователя, state=Админ | 314,68 | PASS |
| ui.admin.390 | §5.2.4 | visible=True, enabled=True, message=Создать пользователя, state=Админ | 347,62 | PASS |
| mix30 | NFR24–26 | outcome=OK | 10000 | PASS |
| perf.mix30.me | SAD §9.1 | outcome=OK | 10000 | PASS |
| perf.mix30.plan | SAD §9.1 | outcome=OK | 10000 | PASS |
| perf.mix30.telemetry | SAD §9.1 | outcome=OK | 10000 | PASS |
| perf.mix30.risk | SAD §9.1 | outcome=OK | 10000 | PASS |
| perf.mix30.alarm | SAD §9.1 | outcome=OK | 10000 | PASS |
| perf.mix30.login | SAD §9.1 | outcome=OK | 10000 | PASS |
| perf.mix30.draft | SAD §9.1 | outcome=OK | 10000 | PASS |
| perf.mix30.launch | SAD §9.1 | outcome=OK | 10000 | PASS |
| mix50 | NFR24–26 | outcome=OK | 10000 | PASS |
| perf.telemetry.telemetry | SAD §9.1 | outcome=OK | 10000 | PASS |
| perf.alarm.alarm | SAD §9.1 | outcome=OK | 10000 | PASS |
| base | §5.2.7 | consistent=True | 10000 | PASS |
| stress1 | §5.2.7 | consistent=True | 10000 | PASS |
| stress2 | §5.2.7 | consistent=True | 10000 | PASS |
| stress3 | §5.2.7 | consistent=True | 10000 | PASS |
| recovery | §5.2.7 | consistent=True | 10000 | PASS |
| archive | NFR24–26 | outcome=OK | 10000 | PASS |
| rbac.01 | FR34–35 / UC-10 | http_code=401, fields_ok=True, unchanged=True | 11,48 | PASS |
| rbac.02 | FR34–35 / UC-10 | http_code=401, fields_ok=True, unchanged=True | 5,34 | PASS |
| rbac.03 | FR34–35 / UC-10 | http_code=403, fields_ok=True, unchanged=True | 83,26 | PASS |
| rbac.04 | FR34–35 / UC-10 | http_code=403, fields_ok=True, unchanged=True | 14,61 | PASS |
| rbac.05 | FR34–35 / UC-10 | http_code=403, fields_ok=True, unchanged=True | 12,57 | PASS |
| rbac.06 | FR34–35 / UC-10 | http_code=200, fields_ok=True, unchanged=True | 79,08 | PASS |
| rbac.07 | FR34–35 / UC-10 | http_code=403, fields_ok=True, unchanged=True | 8,28 | PASS |
| rbac.08 | FR34–35 / UC-10 | http_code=403, fields_ok=True, unchanged=True | 75,30 | PASS |
| rbac.09 | FR34–35 / UC-10 | http_code=403, fields_ok=True, unchanged=True | 74,00 | PASS |
| rbac.10 | FR34–35 / UC-10 | http_code=403, fields_ok=True, unchanged=True | 72,84 | PASS |
| rbac.11 | FR34–35 / UC-10 | http_code=200, fields_ok=True, unchanged=True | 13,89 | PASS |
| rbac.12 | FR34–35 / UC-10 | http_code=200, fields_ok=True, unchanged=True | 74,91 | PASS |
| rbac.13 | FR34–35 / UC-10 | http_code=403, fields_ok=True, unchanged=True | 7,29 | PASS |
| rbac.14 | FR34–35 / UC-10 | http_code=200, fields_ok=True, unchanged=True | 7,39 | PASS |
| rbac.15 | FR34–35 / UC-10 | http_code=403, fields_ok=True, unchanged=True | 6,27 | PASS |
| rbac.16 | FR34–35 / UC-10 | http_code=200, fields_ok=True, unchanged=True | 9,30 | PASS |
| rbac.17 | FR34–35 / UC-10 | http_code=403, fields_ok=True, unchanged=True | 6,14 | PASS |
| rbac.18 | FR34–35 / UC-10 | http_code=200, fields_ok=True, unchanged=True | 7,34 | PASS |
| rbac.19 | FR34–35 / UC-10 | http_code=403, fields_ok=True, unchanged=True | 7,00 | PASS |
| rbac.20 | FR34–35 / UC-10 | http_code=200, fields_ok=True, unchanged=True | 8,05 | PASS |
| rbac.21 | FR34–35 / UC-10 | http_code=403, fields_ok=True, unchanged=True | 5,94 | PASS |
| rbac.22 | FR34–35 / UC-10 | http_code=200, fields_ok=True, unchanged=True | 6,90 | PASS |
| rbac.23 | FR34–35 / UC-10 | http_code=200, fields_ok=True, unchanged=True | 8,68 | PASS |
| rbac.24 | FR34–35 / UC-10 | http_code=401, fields_ok=True, unchanged=True | 121,50 | PASS |
| npm audit | §5.2.9 | completed=True | 651,17 | PASS |
| SpotBugs | §5.2.9 | completed=True | 1,36 | PASS |
| restart | NFR18–19, NFR27–28 | auto_restart=True, ready=True | 5139,91 | PASS |
| config.local | SAD §8 / §5.2.11 | outcome=UP, java_version=17, db_version=18.3 | 213,45 | PASS |
| config.helios-local | SAD §8 / §5.2.11 | outcome=UP, java_version=17, db_version=18.3 | 10132,63 | PASS |
