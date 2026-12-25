"""Selenium checks for an isolated HSMS fixture. Never points to a remote instance."""

from pathlib import Path
import time
import re

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException

ROLES = {
    "dispatcher": ("Рейсы", "Создать черновик", "Рейсы,Обзор"),
    "crew1": ("Экипаж", "Отправить тревогу", "Экипаж"),
    "security": ("НВР", "Эвакуация", "НВР"),
    "insurance": ("Страхование", "Пересчитать", "Страхование"),
    "management": ("Обзор", "Применить", "Обзор,Отчёты"),
    "admin": ("Админ", "Создать пользователя", "Админ,Обзор,Рейсы,Экипаж,НВР,Страхование,Отчёты"),
}
SIZES = [(1280, 720), (1366, 768), (1920, 1080), (2560, 1440), (390, 844)]
STEPS = [
    "UC-01/4/dispatcher/draft/DRAFT",
    "UC-07/3/dispatcher/risk/RISK_ASSESSED",
    "UC-01/10/dispatcher/launch/ACTIVE",
    "UC-05/4/crew1/plan/ACK",
    "UC-02/6/crew1/telemetry/ACCEPTED",
    "UC-02/A1/crew1/buffer/1",
    "UC-02/A1/crew1/resend/2",
    "UC-03/4/crew1/alarm/OPEN",
    "UC-03/8/security/classification/CLASSIFIED",
    "UC-03/10/security/evacuation/SENT",
    "UC-03/11/crew1/delivery/DELIVERED",
    "UC-03/11/crew1/ack/ACKNOWLEDGED",
    "UC-03/12/security/close/CLOSED",
    "UC-06/4/crew1/report/COMPLETED_PENDING_CLOSE",
    "UC-04/5/dispatcher/close/CLOSED",
    "UC-09/3/insurance/recalculate/RECALCULATED",
    "UC-09/4/insurance/terms/TERMS_UPDATED",
    "UC-09/5/insurance/close/CLOSED",
    "UC-10/3/admin/history/VISIBLE",
    "UC-11/3/management/export/CSV",
]


class Browser:
    def __init__(self, base, out, db):
        self.base, self.out, self.db = base, Path(out), db
        opts = webdriver.ChromeOptions()
        for arg in (
            "--headless=new",
            "--window-size=1440,960",
            "--lang=ru",
            "--disable-search-engine-choice-screen",
        ):
            opts.add_argument(arg)
        opts.add_experimental_option(
            "prefs",
            {
                "download.default_directory": str(self.out.resolve()),
                "credentials_enable_service": False,
                "profile.password_manager_enabled": False,
            },
        )
        self.d = webdriver.Chrome(options=opts)
        self.d.set_page_load_timeout(20)
        self.wait = WebDriverWait(self.d, 10, 0.1, ignored_exceptions=[StaleElementReferenceException])
        self.d.execute_cdp_cmd(
            "Browser.setDownloadBehavior", dict(behavior="allow", downloadPath=str(self.out.resolve()))
        )
        self.tabs = {}
        self.steps = []

    def sql(self, query):
        return (self.db.execute(query).fetchone() or [None])[0]

    def click(self, label):
        locator = (
            By.XPATH,
            f"//button[normalize-space(.)='{label}'] | //*[@role='button' and normalize-space(.)='{label}']",
        )
        self.wait.until(EC.element_to_be_clickable(locator)).click()

    def confirm(self):
        self.click("Подтвердить")
        self.wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, "[role=dialog]")))

    def field(self, name, value):
        self.wait.until(EC.element_to_be_clickable((By.ID, name))).send_keys(value)

    def present(self, text):
        self.wait.until(lambda d: text in d.find_element(By.TAG_NAME, "body").text)

    def role(self, user):
        if user in self.tabs:
            self.d.switch_to.window(self.tabs[user])
            return
        if self.tabs:
            self.d.switch_to.new_window("tab")
        self.tabs[user] = self.d.current_window_handle
        self.d.get(self.base)
        self.d.execute_script("localStorage.removeItem('hsms.session.v1')")
        self.d.refresh()
        self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "[role=combobox]"))).click()
        self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, f'[data-value="{user}"]'))).click()
        self.field("login-password", "hsms123")
        self.click("Войти")
        self.present("Выйти")
        screen = ROLES[user][0]
        if user in ("admin", "dispatcher"):
            self.click(screen)
        self.present(ROLES[user][1])
        self.present("События онлайн")

    def check_screen(self, user, w, h):
        # Leave room for normal HTTP requests under Chrome's per-origin HTTP/1.1 limit.
        if user not in self.tabs and len(self.tabs) >= 5:
            self.role("crew1")
            self.d.close()
            self.tabs.pop("crew1")
            self.role("dispatcher")
        self.role(user)
        self.d.execute_cdp_cmd(
            "Emulation.setDeviceMetricsOverride", dict(width=w, height=h, deviceScaleFactor=1, mobile=False)
        )
        screen, label, menu = ROLES[user]
        self.present(label)
        time.sleep(0.25)
        button = self.d.find_element(By.XPATH, f"//button[normalize-space(.)='{label}']")
        visible = button.is_displayed()
        tabs = [
            t.text.split("\n")[0]
            for t in self.d.find_elements(By.CSS_SELECTOR, ".drawer-content .MuiListItemText-root")
        ]
        errors = [
            log
            for log in self.d.get_log("browser")
            if log["level"] == "SEVERE"
            and not ("/telemetry" in log["message"] and "ERR_BLOCKED_BY_CLIENT" in log["message"])
        ]
        layout = self.d.execute_script("""
          const hidden = [...document.querySelectorAll('main button, [role=dialog]')].filter(el => {
            const b = el.getBoundingClientRect();
            return b.width && (b.left < -1 || b.right > innerWidth+1) && !el.closest('table')
          });
          return Number(document.documentElement.scrollWidth > innerWidth+1) + hidden.length;
        """)
        if errors or layout or w in (1366, 390):
            self.d.save_screenshot(str(self.out / f"{user}-{w}.png"))
        if errors:
            print("Chrome", user, errors[0]["message"][:160], flush=True)
        return dict(
            visible=visible,
            enabled=button.is_enabled(),
            message=button.text,
            state=self.d.find_element(By.CSS_SELECTOR, "h1").text,
        ), dict(
            **({"err_timer_n": self.timer_error} if user == "security" and w == 1280 else {}),
            err_layout_n=layout,
            err_js_n=len(errors),
            err_sync_n=int(set(tabs) != set(menu.split(","))),
        )

    def event(self, uc, user, operation, query, expected):
        self.wait.until(lambda _: self.sql(query) == expected)
        self.steps.append(f"{uc}/{user}/{operation}/{self.sql(query)}")
        print(self.steps[-1], flush=True)

    def cycle(self):
        self.role("dispatcher")
        self.click("Создать черновик")
        self.event(
            "UC-01/4", "dispatcher", "draft", "select status from mission order by id desc limit 1", "DRAFT"
        )
        mid = self.sql("select max(id) from mission")
        mission = f"select status from mission where id={mid}"
        incident = f"select status from incident where mission_id={mid}"
        command = f"select status from evacuation_command where mission_id={mid}"
        case = f"select status from insurance_case where mission_id={mid}"
        self.click("Рассчитать риск")
        self.event("UC-07/3", "dispatcher", "risk", mission, "RISK_ASSESSED")
        self.click("Запустить")
        self.confirm()
        self.event("UC-01/10", "dispatcher", "launch", mission, "ACTIVE")
        self.role("crew1")
        self.click("Подтвердить получение плана")
        self.event(
            "UC-05/4",
            "crew1",
            "plan",
            f"select case when acknowledged_by='crew1' then 'ACK' end from mission_plan where mission_id={mid}",
            "ACK",
        )
        self.click("Передать телеметрию")
        self.event(
            "UC-02/6",
            "crew1",
            "telemetry",
            f"select freshness_status from telemetry_event where mission_id={mid}",
            "ACCEPTED",
        )
        self.d.execute_cdp_cmd("Network.enable", {})
        self.d.execute_cdp_cmd("Network.setBlockedURLs", {"urls": ["*/telemetry"]})
        self.click("Передать телеметрию")
        self.present("Буфер: 1")
        self.event("UC-02/A1", "crew1", "buffer", "select count(*) from telemetry_event", 1)
        self.d.execute_cdp_cmd("Network.setBlockedURLs", {"urls": []})
        self.d.execute_script("window.dispatchEvent(new Event('online'))")
        self.present("Буфер: 0")
        self.event("UC-02/A1", "crew1", "resend", "select count(*) from telemetry_event", 2)
        self.role("security")
        self.role("crew1")
        self.click("Отправить тревогу")
        self.event("UC-03/4", "crew1", "alarm", incident, "OPEN")
        response_ms = self.wait.until(
            lambda d: d.execute_script(
                "return performance.getEntriesByType('resource').find(e=>e.name.endsWith('/alarms'))?.duration"
            )
        )
        self.role("security")
        self.present("INC-")
        self.present("Укажите критичность")

        def seconds():
            label = self.d.find_element(By.TAG_NAME, "body").text
            match = re.search(r"НВР — (\d+):(\d+)", label)
            return int(match[1]) * 60 + int(match[2]) if match else -1

        initial = seconds()
        self.wait.until(lambda _: 0 < seconds() < initial)
        remaining = float(self.sql("select extract(epoch from (sla_deadline_at-clock_timestamp())) from incident"))
        self.timer_error = int(abs(remaining - seconds()) > 2)
        self.field("classification-reason", "Подтверждена угроза")
        self.click("Подтвердить наблюдение")
        self.confirm()
        self.event("UC-03/8", "security", "classification", incident, "CLASSIFIED")
        self.click("Эвакуация")
        self.confirm()
        self.event("UC-03/10", "security", "evacuation", command, "SENT")
        self.role("crew1")
        self.click("Команда получена")
        self.event("UC-03/11", "crew1", "delivery", command, "DELIVERED")
        self.click("Подтвердить решение")
        self.event("UC-03/11", "crew1", "ack", command, "ACKNOWLEDGED")
        self.role("security")
        self.click("Закрыть")
        self.confirm()
        self.event("UC-03/12", "security", "close", incident, "CLOSED")
        self.role("crew1")
        self.click("Отправить отчёт")
        self.event("UC-06/4", "crew1", "report", mission, "COMPLETED_PENDING_CLOSE")
        self.role("dispatcher")
        self.field("mission-close-reason", "Принят отчёт экипажа")
        self.click("Закрыть рейс")
        self.confirm()
        self.event("UC-04/5", "dispatcher", "close", mission, "CLOSED")
        self.role("insurance")
        self.click("Пересчитать")
        self.event("UC-09/3", "insurance", "recalculate", case, "RECALCULATED")
        self.click("Обновить условия")
        self.event("UC-09/4", "insurance", "terms", case, "TERMS_UPDATED")
        self.click("Закрыть кейс")
        self.confirm()
        self.event("UC-09/5", "insurance", "close", case, "CLOSED")
        self.d.close()
        self.tabs.pop("insurance")
        self.role("security")
        self.role("admin")
        self.present("Страховой кейс закрыт")
        self.steps.append("UC-10/3/admin/history/VISIBLE")
        self.role("management")
        self.click("Отчёты")
        for label, file, field in [
            ("Рейсы CSV", "missions.csv", "riskScore"),
            ("Инциденты CSV", "incidents.csv", "firstDecisionAt"),
        ]:
            self.click(label)
            path = self.out / file
            self.wait.until(lambda _: path.exists() and field in path.read_text() and str(mid) in path.read_text())
        self.steps.append("UC-11/3/management/export/CSV")
        ack, decision, crew, links, valid = self.db.execute(f"""
            select extract(epoch from (a.created_at-s.received_at))*1000,
              extract(epoch from (i.first_decision_at-i.sla_started_at))*1000,
              extract(epoch from (e.acknowledged_at-e.sent_at))*1000,
              (m.id=s.mission_id and i.id=s.incident_id and c.incident_id=i.id and e.incident_id=i.id and m.report_id=r.id),
              (c.final_premium=1000*(1+c.final_risk_score/100.0)*1.25 and p.p_attack between 0 and 1
               and p.risk_score between 0 and 100 and not i.sla_breached and e.delivered_at<=e.acknowledged_at)
            from mission m join alarm_signal s on s.mission_id=m.id join incident i on i.mission_id=m.id
            join audit_event a on a.object_id=s.id and a.action='ALARM_RECEIVED'
            join evacuation_command e on e.mission_id=m.id join insurance_case c on c.mission_id=m.id
            join mission_report r on r.mission_id=m.id join risk_snapshot p on p.id=m.risk_snapshot_id
            where m.id={mid}""").fetchone()
        actions = {r[0] for r in self.db.execute("select action from audit_event where mission_id=%s", (mid,))}
        required = set(
            "MISSION_CREATED RISK_ASSESSED MISSION_LAUNCHED MISSION_PLAN_ACKNOWLEDGED TELEMETRY_RECEIVED ALARM_RECEIVED INCIDENT_CLASSIFIED EVACUATION_COMMAND_SENT EVACUATION_DELIVERED EVACUATION_ACKNOWLEDGED INCIDENT_CLOSED MISSION_REPORT_SUBMITTED MISSION_CLOSED INSURANCE_CASE_OPENED INSURANCE_RECALCULATED INSURANCE_TERMS_UPDATED INSURANCE_CASE_CLOSED".split()
        )
        self.role("management")
        self.click("Обзор")
        self.d.close()
        self.tabs.pop("management")
        self.role("security")
        return dict(
            steps=self.steps,
            mission_state=self.sql(mission),
            incident_state=self.sql(incident),
            insurance_state=self.sql(case),
        ), dict(
            err_links_n=int(not links),
            err_audit_n=len(required - actions),
            err_values_n=int(not valid),
            ack_ms=[response_ms],
            decision_ms=float(decision),
            crew_ms=float(crew),
        )

    def close(self):
        self.d.quit()

    def cancellation(self, stand):
        self.role("dispatcher")
        self.d.execute_cdp_cmd("Emulation.clearDeviceMetricsOverride", {})
        self.steps = []
        previous = self.sql("select max(id) from mission")
        self.click("Создать черновик")
        self.event("UC-01/4", "dispatcher", "draft", f"select status from mission where id>{previous}", "DRAFT")
        mid = self.sql("select max(id) from mission")
        mission = f"select status from mission where id={mid}"
        case = f"select status from insurance_case where mission_id={mid}"
        self.click("Рассчитать риск")
        self.event("UC-07/3", "dispatcher", "risk", mission, "RISK_ASSESSED")
        stand.policy("qa-block", 1, 2)
        self.event(
            "UC-07/A2",
            "admin",
            "thresholds",
            f"select stale from risk_snapshot where id=(select risk_snapshot_id from mission where id={mid})",
            True,
        )
        self.click("Рассчитать риск")
        self.event(
            "UC-01/A3",
            "dispatcher",
            "risk",
            f"select decision_zone from risk_snapshot where id=(select risk_snapshot_id from mission where id={mid})",
            "BLOCKING",
        )
        self.wait.until(
            lambda d: not d.find_element(By.XPATH, "//button[normalize-space(.)='Запустить']").is_enabled()
        )
        self.field("cancel-reason", "Превышен допустимый риск")
        self.db.execute("""CREATE FUNCTION qa_defer() RETURNS trigger LANGUAGE plpgsql AS
                          $$BEGIN RAISE EXCEPTION 'fixture: insurance unavailable'; END;$$;
                          CREATE TRIGGER qa_defer BEFORE INSERT ON insurance_case FOR EACH ROW EXECUTE FUNCTION qa_defer()""")
        try:
            self.click("Риск-отмена")
            self.confirm()
            self.event("UC-08/3", "dispatcher", "cancel", mission, "RISK_CANCELLED")
            self.event(
                "UC-08/A3",
                "dispatcher",
                "defer",
                f"select count(*) from insurance_delivery where mission_id={mid} and delivered_at is null",
                1,
            )
        finally:
            self.db.execute("DROP TRIGGER qa_defer ON insurance_case; DROP FUNCTION qa_defer()")
        stand.policy("qa-normal", 50, 75)
        WebDriverWait(self.d, 25, 0.25).until(lambda _: self.sql(case))
        self.event("UC-08/4", "insurance", "retry", case, "READY_FOR_RECALCULATION")
        self.role("insurance")
        self.d.execute_cdp_cmd("Emulation.clearDeviceMetricsOverride", {})
        self.present(f"HRV-{mid}")
        self.d.find_element(By.XPATH, f"//td[normalize-space(.)='HRV-{mid}']").click()
        self.click("Пересчитать")
        self.event("UC-09/3", "insurance", "recalculate", case, "RECALCULATED")
        self.click("Отклонить")
        self.event("UC-09/A2", "insurance", "reject", case, "REJECTED")
        self.click("Пересчитать")
        self.event("UC-09/3", "insurance", "recalculate", case, "RECALCULATED")
        count, valid = self.db.execute(
            """
            select count(*),bool_and(c.trigger_decision_by=m.closed_by and c.trigger_reason=m.close_reason
                and c.trigger_risk_score=r.risk_score and c.trigger_p_attack=r.p_attack
                and r.policy_version='qa-block' and r.decision_zone='BLOCKING' and o.delivered_at is not null
                and c.final_premium=1000*(1+c.final_risk_score/100.0))
            from mission m join insurance_case c on c.mission_id=m.id
            join risk_snapshot r on r.id=c.trigger_risk_snapshot_id join insurance_delivery o on o.mission_id=m.id
            where m.id=%s""",
            (mid,),
        ).fetchone()
        entries = dict(
            self.db.execute("select action,count(*) from audit_event where mission_id=%s group by 1", (mid,))
        )
        errors = sum(
            abs(entries.get(k, 0) - n)
            for k, n in dict(
                MISSION_RISK_CANCELLED=1,
                INSURANCE_CASE_OPENED=1,
                INSURANCE_RECALCULATION_REJECTED=1,
                INSURANCE_RECALCULATED=2,
            ).items()
        )
        return dict(
            steps=self.steps,
            mission_state=self.sql(mission),
            incident_state=self.sql(f"select coalesce(max(status),'NONE') from incident where mission_id={mid}"),
            insurance_state=self.sql(case),
        ), dict(err_links_n=abs(count - 1), err_audit_n=errors, err_values_n=int(not valid))


CANCEL_STEPS = [
    STEPS[0],
    STEPS[1],
    "UC-07/A2/admin/thresholds/True",
    "UC-01/A3/dispatcher/risk/BLOCKING",
    "UC-08/3/dispatcher/cancel/RISK_CANCELLED",
    "UC-08/A3/dispatcher/defer/1",
    "UC-08/4/insurance/retry/READY_FOR_RECALCULATION",
    "UC-09/3/insurance/recalculate/RECALCULATED",
    "UC-09/A2/insurance/reject/REJECTED",
    "UC-09/3/insurance/recalculate/RECALCULATED",
]


def plan(add):
    add(
        "cycle.main",
        3,
        "mission",
        "UC-01–07, UC-09–11",
        dict(flow="normal + offline", browser="Chrome", dataset_id="demo"),
        dict(
            steps=STEPS,
            mission_state="CLOSED",
            incident_state="CLOSED",
            insurance_state="CLOSED",
            decision_late=False,
            crew_late=False,
        ),
        ["ack_ms", "decision_ms", "crew_ms"],
    )
    add(
        "cycle.cancel",
        3,
        "insurance",
        "UC-01 A3, UC-07 A2, UC-08 A3, UC-09 A2",
        dict(flow="block + retry", browser="Chrome", dataset_id="qa-block"),
        dict(
            steps=CANCEL_STEPS,
            mission_state="RISK_CANCELLED",
            incident_state="NONE",
            insurance_state="RECALCULATED",
        ),
    )
    for role, (screen, label, _) in ROLES.items():
        for w, h in SIZES:
            add(
                f"ui.{role}.{w}",
                4,
                "web",
                "§5.2.4",
                dict(
                    role=role,
                    screen=screen,
                    action="после закрытия",
                    element=label,
                    browser="Chrome",
                    width_px=w,
                    height_px=h,
                ),
                dict(
                    visible=True,
                    enabled=role in ("dispatcher", "admin", "management"),
                    message=label,
                    state=screen,
                ),
                ["err_timer_n"] if role == "security" and w == 1280 else [],
            )
