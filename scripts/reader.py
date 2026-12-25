"""Build a self-contained, searchable local reader from report.json."""

import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / "docs/results"
PAGE = """<!doctype html>
<html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>СУСХ · Результаты испытаний</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#142f30;font:16px/1.53 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;background:#f6f7f3}
main,header>div{max-width:1120px;padding:24px;margin:auto}header{background:#123d3b;color:white}header>div{padding-block:32px}
h1,h2,p{margin:0}h1{font-size:clamp(28px,4vw,43px);line-height:1.13;margin:18px 0 10px;letter-spacing:-.03em}
header p,.kicker{color:#c4e5da}.kicker{letter-spacing:.11em;font-size:13px;font-weight:650}a{color:#14635b;text-underline-offset:3px}
nav,.controls{display:flex;flex-wrap:wrap;gap:12px;align-items:center}nav{justify-content:space-between}
input,select,button{padding:10px 12px;border:1px solid #acbfb8;border-radius:6px;color:inherit;background:white;font:inherit;min-width:0;max-width:100%}input{flex:1;min-width:min(100%,225px)}button{cursor:pointer}
header button{background:transparent;color:#fff}button:hover{background:#e2eee9;color:#123d3b}
#summary{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));gap:16px}
.stat,.surface{padding:18px;background:white;border:1px solid #d5dfd9;border-radius:10px}strong{display:block;font-size:28px;line-height:1.4;margin:4px 0}
small,.muted{color:#526a63;font-size:14px}h2{font-size:23px;margin:26px 0 10px}.surface{overflow:auto}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{text-align:right;white-space:nowrap;padding:9px 10px;border-bottom:1px solid #e6ece8}
th:first-child,td:first-child{text-align:left;padding-left:0}th{font-size:14px;color:#51655f}
tr:last-child td{border-bottom:0}.warn{color:#904911}#list{margin:8px 0 28px}.good{color:#166441}
details{border-bottom:1px solid #cdd9d2;background:white}summary{cursor:pointer;padding:13px;font-weight:550;overflow-wrap:anywhere}
summary span{font-size:14px;float:right;margin-left:10px}summary:hover{background:#edf4f0}details[open] summary{background:#e4efe9}
pre{margin:0;white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}.facts{padding:14px;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:20px}
.facts b{display:block;margin-bottom:8px}#found{margin-top:12px}.note{margin:12px 0}
@media(max-width:600px){main,header>div{padding:14px}#summary{gap:8px;grid-template-columns:1fr 1fr}.stat{padding:10px}strong{font-size:23px}summary small{display:block}}
@media print{body{background:white}header,header p,.kicker{background:white;color:black}.controls,button{display:none}.stat,details{break-inside:avoid}main{padding:0}}
</style>
<header><div><nav><span class="kicker">СУСХ &nbsp; / &nbsp; ПРОТОКОЛ ИСПЫТАНИЙ</span><button onclick="window.print()">Печать</button></nav>
<h1 id="headline"></h1><p id="subtitle"></p></div></header>
<main><div id="summary"></div>
<h2>Нагрузка и восстановление</h2>
<div class="surface"><table><thead><tr><th>Окно</th><th>Пользователи</th><th>Запр./с</th><th>Мин. запр./с</th><th>p95, мс</th><th>Макс., мс</th><th>Ошибки</th></tr></thead><tbody id="load"></tbody></table>
<p class="muted note" id="stress"></p></div>
<p class="muted note">Показатели относятся к локальному стенду. Итог по проверкам и решение о выпуске учитываются отдельно. <a href="../quality.md">Заключение</a> · <a href="report.md">Отчёт</a> · <a href="report.json">Данные</a></p>
<h2>Журнал проверок</h2>
<p class="note">Откройте строку для сравнения ожидаемого и фактического результата. Для просмотра цепочки действий введите «cycle».</p>
<div class="controls"><input type="search" id="search" placeholder="Например, UC-08 или alarm" aria-label="Найти проверку"><select id="group" aria-label="Вид испытаний"><option value="">Все виды</option></select><select id="module" aria-label="Модуль"><option value="">Все модули</option></select><button id="reset">Сбросить</button></div>
<div class="muted" id="found" aria-live="polite"></div><div id="list"></div><p id="env" class="muted"></p></main>
<script type="application/json" id="source">__DATA__</script>
<script>
const $=id=>document.getElementById(id),doc=JSON.parse($('source').textContent),checks=doc.checks,tot=doc.total;
const title=['Целостность БД','Функциональные','Бизнес-цикл','Интерфейс','Профилирование','Нагрузка','Стресс','Объём данных','Доступ и безопасность','Восстановление','Конфигурация'];
const fmt=x=>x==null?'нет данных':Number(x).toLocaleString('ru-RU',{maximumFractionDigits:2});
const last=c=>c?.attempts.at(-1)||{}, result=id=>last(checks.find(c=>c.check_id===id));
function put(parent,tag,text,cl=''){const el=document.createElement(tag);el.className=cl;el.textContent=text;parent.append(el);return el}
$('headline').textContent='Пройдено '+tot.counts.PASS+' из '+tot.planned+' проверок';
$('subtitle').textContent='Прогон '+doc.run.run_id+'   ·   '+tot.status+'   ·   '+fmt(doc.run.duration_s)+' с';
$('env').textContent=doc.run.environment;
const mix=result('mix50'),jac=result('Risk.assess.1'),restart=result('restart');
for(const [what,val,info] of [['Покрытие строк',fmt(jac.derived?.line_pct)+' %','Сервисы, минимум 70 %'],['50 пользователей',fmt(mix.derived?.ok_rps)+' запр./с','Минимум 200 запр./с'],['Тревога, максимум',fmt(mix.derived?.ack_ms?.max)+' мс','50 пользователей, до 2 с'],['Запуск после сбоя',fmt(restart.derived?.startup_s)+' с','Цель до 30 с, предел 60 с']]){
const stat=put($('summary'),'div','','stat');put(stat,'div',what);put(stat,'strong',val);put(stat,'small',info)}
const names={mix30:'Смешанная · 30',mix50:'Смешанная · 50',base:'Базовая',stress1:'Перегрузка 1',stress2:'Перегрузка 2',stress3:'Перегрузка 3',recovery:'Возврат к штатной',archive:'После заполнения БД'};
for(const [id,name] of Object.entries(names)){
 const c=checks.find(x=>x.check_id===id),r=last(c),m=r.metrics||{},d=r.derived||{},tr=put($('load'),'tr','',d.stable===false?'warn':'');
 put(tr,'td',name);for(const n of [m.users_n,d.ok_rps,c?.params.target_rps,d.api_ms?.p95,d.api_ms?.max,m.errors_n])put(tr,'td',fmt(n))}
const series=doc.series.peak||{};
$('stress').textContent='Наибольший устойчивый поток в серии — '+fmt(series.max_stable_rps)+' запр./с. Окно восстановления — '+fmt(series.recovery_s)+' с. При перегрузке допускается снижение пропускной способности. Для базовой и последней восстановительной ступеней достижение заданного потока обязательно.';
for(const id of Object.keys(doc.by_type))$('group').add(new Option(id+' · '+title[Number(id.split('.').at(-1))-1],id));
for(const id of Object.keys(doc.by_module))$('module').add(new Option(id,id));
function draw(){
 const q=$('search').value.toLowerCase().trim(),mod=$('module').value,group=$('group').value;
 $('list').replaceChildren();let visible=0;
 for(const c of checks){
  if(mod&&mod!==c.module||group&&group!==c.type_id||!JSON.stringify(c).toLowerCase().includes(q))continue;
  const r=last(c),row=put($('list'),'details',''),label=put(row,'summary',c.check_id+'  ');
  put(label,'span',c.status,c.status==='PASS'?'good':'warn');put(label,'small',c.module+' · '+c.requirement_id);
  const fields=put(row,'div','','facts');
  for(const [name,value] of [['Параметры',c.params],['Ожидалось',c.expected],['Получено',r.actual||c.reasons],['Измерения',{...r.metrics,...r.derived,elapsed_ms:r.elapsed_ms}]]){
   const f=put(fields,'div','');put(f,'b',name);put(f,'pre',JSON.stringify(value,null,2))}
  if(c.check_id.startsWith('cycle.'))row.open=true;
  visible++;
 }
 $('found').textContent='Найдено '+visible+' из '+checks.length;
}
for(const id of ['search','group','module'])$(id).oninput=draw;
$('reset').onclick=()=>{for(const id of ['search','group','module'])$(id).value='';draw()};draw();
</script></html>"""

doc = json.loads((RESULTS / "report.json").read_text())
for check in doc["checks"]:
    for row in check["attempts"]:
        for name, value in list(row.get("metrics", {}).items()):
            if isinstance(value, list) and name in row["derived"]:
                del row["metrics"][name]
source = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).replace(
    "<", r"\u003c"
)
(RESULTS / "index.html").write_text(PAGE.replace("__DATA__", source), encoding="utf-8")
