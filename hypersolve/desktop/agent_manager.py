"""Native overview and controls for companion browser sessions."""
from pathlib import Path
import sys
from PyQt6.QtCore import Qt, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QHBoxLayout, QVBoxLayout, QTableWidget, QTableWidgetItem, QAbstractItemView, QHeaderView
from hypersolve.companion.server import CompanionServer
from hypersolve.companion.native_host import register_bridge


def build_manager(window, auto_start):
    from .dashboard_window import label, button, panel
    window.companion = CompanionServer() if auto_start else None
    if window.companion:
        window.companion.start()
    layout = window._page("Browser manager", "Every tab has its own agent. Approve a quiz, then follow its progress here.")
    stats = QHBoxLayout()
    stats.setSpacing(12)
    values = {}
    for key, title in (("active","Working"),("waiting","Awaiting approval"),("selected","Answers selected"),("review","Needs review")):
        frame, body = panel()
        body.setContentsMargins(16, 12, 16, 12)
        body.setSpacing(2)
        body.addWidget(label(title,"StepDetail"))
        values[key] = label("0","StatValue")
        body.addWidget(values[key])
        stats.addWidget(frame)
    layout.addLayout(stats)
    workspace_banner, wb_body = panel()
    wb_body.setContentsMargins(16, 12, 16, 12)
    wb_row = QHBoxLayout()
    wb_text = label("Workspace Chrome is connected with active tabs.", "Muted")
    wb_row.addWidget(wb_text, 1)
    wb_row.addWidget(button("Open Workspace", lambda: window.switch_page(0)))
    wb_body.addLayout(wb_row)
    workspace_banner.hide()
    layout.addWidget(workspace_banner)
    frame, body = panel()
    body.setContentsMargins(20, 16, 20, 16)
    body.setSpacing(10)
    header_row = QHBoxLayout()
    header_row.addWidget(label("Browser agents","Section"))
    header_row.addStretch()
    connection = label("Connect the companion in Chrome or Edge to see your quiz tabs.","Muted")
    header_row.addWidget(connection)
    body.addLayout(header_row)
    table = QTableWidget(0,5)
    table.setAccessibleName("Browser solving agents")
    table.setHorizontalHeaderLabels(["Quiz / browser","Status","Questions","Selected","Provider"])
    table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
    for col in range(1,5):
        table.horizontalHeader().setSectionResizeMode(col,QHeaderView.ResizeMode.ResizeToContents)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setShowGrid(False)
    table.verticalHeader().hide()
    table.verticalHeader().setDefaultSectionSize(40)
    table.setMinimumHeight(175)
    table.setStyleSheet("QTableWidget {background:#ffffff;border:1px solid #e2e8f0;border-radius:8px;selection-background-color:#eff4ff;selection-color:#0f172a} QTableWidget::item {padding:8px 10px;border-bottom:1px solid #f1f5f9} QHeaderView::section {background:#f8fafc;padding:9px 10px;border:0;border-bottom:1px solid #e2e8f0;color:#64748b;font-size:12px;font-weight:600}")
    body.addWidget(table)
    actions=QHBoxLayout()
    details=label("No quiz selected. Detection runs locally; solving begins after your approval.","Muted")
    rows=[]

    def selected():
        row=table.currentRow()
        return rows[row] if 0 <= row < len(rows) else None

    def control(action):
        job=selected()
        if not job or not window.companion:
            return
        try:
            window.companion.manager.control(job["client"],job["id"],"resume" if action=="pause" and job["paused"] else action)
            refresh()
        except ValueError as exc:
            details.setText(str(exc))

    approve=button("Approve && solve",lambda:control("approve"),True)
    pause=button("Pause",lambda:control("pause"))
    stop=button("Stop",lambda:control("stop"))
    stop.setObjectName("Danger")
    for item in (approve,pause,stop):
        actions.addWidget(item)
    actions.addStretch()
    setup_toggle=button("Companion setup",lambda:None)
    actions.addWidget(setup_toggle)
    body.addLayout(actions)
    body.addWidget(details)
    layout.addWidget(frame)

    def selection_changed():
        job=selected()
        active=bool(job and job["phase"] not in {"completed","review","error","ignored","cancelled"})
        approve.setEnabled(bool(job and job["phase"]=="detected" and not job["approved"]))
        pause.setEnabled(bool(active and job["approved"]))
        stop.setEnabled(active)
        pause.setText("Resume" if job and job["paused"] else "Pause")
        if job:
            details.setText(job["detail"]+"\n"+job["url"])
        else:
            details.setText("No quiz selected. Detection runs locally; solving begins after your approval.")

    setup_frame, setup_body=panel()
    setup_body.setContentsMargins(20, 14, 20, 14)
    setup_body.setSpacing(8)
    setup_body.addWidget(label("Connect your everyday browser","Section"))
    setup_body.addWidget(label("1. Open chrome://extensions or edge://extensions and enable Developer mode.\n2. Choose Load unpacked and select HyperSolve’s browser-extension folder.\n3. Open the companion and choose Connect Windows manager. Existing tabs may need one reload.","Muted"))
    setup=QHBoxLayout()
    def open_extension():
        directory=Path(sys.executable).parent / "browser-extension" if getattr(sys,"frozen",False) else Path(__file__).resolve().parents[2] / "extension"
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(directory)))
    def register():
        try:
            register_bridge()
            connection.setText("Bridge registered for Chrome and Edge. Connect from the companion popup.")
        except (OSError,ValueError) as exc:
            connection.setText(str(exc))
    setup.addWidget(button("Open extension folder",open_extension))
    setup.addWidget(button("Repair browser connection",register))
    setup.addStretch()
    setup_body.addLayout(setup)
    layout.addWidget(setup_frame)
    layout.addStretch()
    setup_manual={"user_toggled":False}
    def toggle_setup():
        setup_manual["user_toggled"]=True
        visible=not setup_frame.isVisible()
        setup_frame.setVisible(visible)
        setup_toggle.setText("Hide setup" if visible else "Companion setup")
    setup_toggle.clicked.connect(toggle_setup)

    def refresh():
        if not window.companion:
            selection_changed()
            return
        snapshot=window.companion.manager.snapshot()
        for key, widget in values.items():
            widget.setText(str(snapshot["stats"][key]))
        selected_id=selected()["id"] if selected() else None
        rows[:]=snapshot["sessions"]
        table.blockSignals(True)
        table.setRowCount(len(rows))
        restored=False
        for row,job in enumerate(rows):
            browser=snapshot["clients"].get(job["client"],{}).get("browser","Browser")
            texts=(job["title"]+" · "+browser,job["status"].capitalize(),str(job["total"] or f'{job["visible"]}+'),str(len(job["selected"])),job["provider"] or "—")
            for column,text in enumerate(texts):
                item=table.item(row,column)
                if item is None:
                    item=QTableWidgetItem()
                    table.setItem(row,column,item)
                item.setText(text)
            if job["id"]==selected_id:
                table.selectRow(row)
                restored=True
        if rows and not restored:
            preferred=next((i for i,j in enumerate(rows) if j["phase"]=="detected"),0)
            table.selectRow(preferred)
        table.blockSignals(False)
        has_clients=bool(snapshot["clients"])
        connection.setText(f'{len(snapshot["clients"])} browser profile(s) connected · {len(rows)} quiz session(s)' if has_clients else "Waiting for the browser companion.")
        workspace_banner.setVisible(not has_clients and bool(window.connection.get("connected")))
        if not setup_manual["user_toggled"]:
            show_setup=not has_clients and not window.connection.get("connected")
            setup_frame.setVisible(show_setup)
            setup_toggle.setText("Hide setup" if show_setup else "Companion setup")
        window.rail_state.setText("Companion connected" if has_clients else "Workspace Chrome connected" if window.connection["connected"] else "Browser not connected")
        selection_changed()

    table.itemSelectionChanged.connect(selection_changed)
    window.agent_timer=QTimer(window)
    window.agent_timer.timeout.connect(refresh)
    if auto_start:
        window.agent_timer.start(800)
    refresh()
