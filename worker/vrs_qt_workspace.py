"""Qt research workspace, built on the existing VRS review and Operations APIs.

Explicit development entry point; no publication, worker start or dependency installation.
"""
import argparse
import json
import os
import time
from pathlib import Path
from PySide6 import QtCore as C, QtGui as G, QtWidgets as W
from vrs_qt_desktop import ReviewWindow,Task
from vrs_qt_guided import Guided
from vrs_operations import Operations
from vrs_ui_format import human,gpu_telemetry,log_line,status_fields,brand_icon
from vrs_portable_logs import records,export,LEVELS,MODULES
from vrs_contract import ROLES,digest
import vrs_tray_controls as tray_controls

NAV=('Overview','Review','Sources','Evidence','Jobs','Logs','Settings')
DE={'Enable tray':'Tray aktivieren','Hide to tray':'In Tray minimieren','Open':'Öffnen','Exit desktop':'Oberfläche beenden','Pause single run':'Einzelnen Run pausieren','Resume single run':'Einzelnen Run fortsetzen','Mute notifications':'Benachrichtigungen stummschalten','Review required':'Review erforderlich','Tray unavailable':'Infobereich nicht verfügbar','Request failed':'Anfrage fehlgeschlagen','Tray enabled':'Tray aktiviert',"File must be inside workspace":"Datei muss im Arbeitsverzeichnis liegen","Compute Python required":"Compute-Python erforderlich","No local drafts":"Keine lokalen Entwürfe","Local export · ":"Lokaler Export · ","Local diagnostic ZIP · ":"Lokale Diagnose-ZIP · ","Resource limits saved · apply on worker restart":"Ressourcenlimits gespeichert · gelten nach Worker-Neustart","0 · automatic":"0 · automatisch","PDF":"PDF","Reviewed plan JSON":"Geprüfter JSON-Plan","transcription 1":"Transkription 1","transcription 2":"Transkription 2","manuscript":"Manuskript","groups":"Seitengruppen","references":"Referenzen","model":"Modell","recognition_policy":"Erkennungsrichtlinie",'Overview':'Übersicht','Review':'Review','Sources':'Quellen','Evidence':'Evidenz','Jobs':'Jobs','Logs':'Protokolle','Settings':'Einstellungen',
    'Research runs':'Forschungsdurchläufe','Local only · no automatic publication':'Nur lokal · keine automatische Veröffentlichung',
    'Refresh':'Aktualisieren','Open review':'Review öffnen','Details':'Details','Verified imported sources':'Verifizierte importierte Quellen',
    'Evidence and provenance':'Evidenz und Provenienz','Read-only local operations':'Lokale Betriebsübersicht (lesend)',
    'Technical logs, not scientific evidence':'Technische Protokolle, keine wissenschaftliche Evidenz',
    'Appearance and identity':'Darstellung und Identität','Theme':'Design','Language':'Sprache','Reviewer':'Prüfer:in','Apply':'Übernehmen',
    'Worker':'Worker','Phase':'Phase','Review runs':'Review-Runs','Local outbox':'Lokaler Postausgang','Local outbox only; no remote connectivity test':'Nur lokaler Postausgang; keine Prüfung der Remote-Verbindung',
    'No verified data yet':'Noch keine verifizierten Daten','Run':'Run','Status':'Status','Stage':'Phase','Backend':'Backend','Stages':'Phasen',
    'Role':'Rolle','Source':'Quelle','Filter':'Filter','All modules':'Alle Module','Open evidence':'Evidenz öffnen',
    'Compact scientific workspace':'Kompakter Forschungsarbeitsplatz','Settings saved':'Einstellungen gespeichert',
    'Select a run first':'Zuerst einen Run auswählen','Loading…':'Laden…','Local status unavailable':'Lokaler Status nicht verfügbar',
    'Dark':'Dunkel','Light':'Hell','Import local source':'Lokale Quelle importieren','Source role':'Quellenrolle',
    'Manifest':'Manifest','Verify manifest':'Manifest prüfen','Register run':'Run registrieren','Create manifest':'Manifest erstellen','Build catalog':'Katalog erstellen','Offline drafts':'Offline-Entwürfe','Export evidence':'Evidenz exportieren','Export diagnostics':'Diagnose exportieren','Evidence mode':'Evidenzmodus','Catalog file':'Katalogdatei','Compute Python':'Compute-Python','Project':'Projekt','CPU threads':'CPU-Threads','RAM ceiling MiB':'RAM-Grenze MiB','Disk reserve MiB':'Datenträgerreserve MiB','Save limits':'Limits speichern','Browse':'Durchsuchen','Preview only':'Nur Vorschau','Submit draft':'Entwurf übernehmen','Start worker':'Worker starten','Stop worker':'Worker stoppen','Pause run':'Run pausieren','Resume run':'Run fortsetzen','Cancel run':'Run abbrechen','Confirm cancellation':'Abbruch bestätigen','Request acknowledged':'Anfrage bestätigt','Managed worker':'Verwalteter Worker','Operations':'Workersteuerung','Identify':'Zeichen erkennen','Pending / sending / sent':'Offen / Versand / gesendet','Scientific status: UNADJUDICATED':'Wissenschaftlicher Status: UNADJUDICATED'}


def read_status(api):
    rows=api.jobs();data=api.resources();data['gpu_telemetry']=gpu_telemetry()
    return rows,data,api.outbox_counts()


class Workspace(ReviewWindow):
    def __init__(self,api):
        super().__init__(api)
        self.setWindowTitle('Voynich Research Studio · Qt')
        self.labels=[];self.buttons=[];self.tables=[];self.pages={};self.active='Review'
        self.status_task=None;self.status_started=0.;self.status_value=None;self.worker_session=None;self.job_rows=[];self.status_generation=0;self.probe_generation=0
        self.status_pool=C.QThreadPool(self);self.status_pool.setMaxThreadCount(1)
        self.tray=None;self.tray_view=tray_controls.Snapshot();self.tray_muted=False;self.notices=tray_controls.Notifications()
        review=self.takeCentralWidget()
        root=W.QWidget();outer=W.QVBoxLayout(root);outer.setContentsMargins(12,8,12,8);outer.setSpacing(6)
        header=W.QHBoxLayout();brand=W.QLabel('VRS');font=brand.font();font.setPointSize(20);font.setBold(True);brand.setFont(font)
        self.header_subtitle=self.label('Compact scientific workspace');header.addWidget(brand);header.addWidget(self.header_subtitle);header.addStretch(1);header.addWidget(self.label('Local only · no automatic publication'));outer.addLayout(header)
        nav=W.QGridLayout();self.nav_layout=nav;self.nav_columns=8;self.nav_group=W.QButtonGroup(self);self.nav_group.setExclusive(True);self.nav_buttons={}
        for i,name in enumerate(NAV,1):
            b=self.button(name,lambda n=name:self.navigate(n));b.setCheckable(True);b.setShortcut(G.QKeySequence(f'Ctrl+{i}'));self.nav_group.addButton(b);nav.addWidget(b,0,i-1);self.nav_buttons[name]=b
        self.identify_button=self.button('Identify',lambda:self.navigate('Identify'));self.identify_button.setCheckable(True);self.identify_button.setShortcut(G.QKeySequence('Ctrl+8'));self.nav_group.addButton(self.identify_button);nav.addWidget(self.identify_button,0,7);self.nav_buttons['Identify']=self.identify_button
        outer.addLayout(nav)
        self.stack=W.QStackedWidget();outer.addWidget(self.stack,1)
        self.pages['Review']=review;self.stack.addWidget(review)
        self.guided=Guided(self);self.pages['Identify']=self.guided;self.stack.addWidget(self.guided)
        self.overview_table=self.run_page('Overview','Research runs',False)
        self.jobs_table=self.run_page('Jobs','Operations',True)
        self.source_page();self.evidence_page();self.logs_page();self.settings_page()
        self.setCentralWidget(root)
        self.metrics=W.QWidget();metric_layout=W.QHBoxLayout(self.metrics);metric_layout.setContentsMargins(0,0,0,0);metric_layout.setSpacing(4)
        self.metric_buttons={}
        for key,name,target in [('worker','Worker','Jobs'),('phase','Phase','Jobs'),('cpu','CPU','Jobs'),('ram','RAM','Jobs'),('gpu','GPU/VRAM','Jobs'),('review','Review runs','Review'),('outbox','Local outbox',None)]:
            b=W.QPushButton();b.setFlat(True);b.setSizePolicy(W.QSizePolicy.Policy.Ignored,W.QSizePolicy.Policy.Preferred);b.setMinimumWidth(55)
            b.clicked.connect((lambda checked=False,n=target:self.navigate(n)) if target else self.outbox_dialog)
            metric_layout.addWidget(b);self.metric_buttons[key]=(name,b)
        self.tray_button=self.button('Enable tray',self.enable_tray);metric_layout.addWidget(self.tray_button)
        outer.addWidget(self.metrics)
        self.render_metrics(None);self.apply_theme(self.config['theme']);self.retranslate();self.update_job_actions()
        self.navigate('Review',refresh=False)
        self.status_timer=C.QTimer(self);self.status_timer.setInterval(1000);self.status_timer.timeout.connect(self.poll_metrics);self.status_timer.start()
        C.QTimer.singleShot(0,self.poll_metrics)

    def tr_label(self,key):return DE.get(key,key) if self.config['language']=='de' else key
    def label(self,key):
        w=W.QLabel(self.tr_label(key));self.labels.append((w,key));return w
    def button(self,key,fn):
        w=W.QPushButton(self.tr_label(key));w.clicked.connect(lambda checked=False:fn());self.buttons.append((w,key));return w
    def make_page(self,name,title):
        w=W.QWidget();layout=W.QVBoxLayout(w);h=self.label(title);font=h.font();font.setPointSize(15);font.setBold(True);h.setFont(font);layout.addWidget(h)
        self.pages[name]=w;self.stack.addWidget(w);return layout
    def table(self,layout,headers):
        table=W.QTableWidget(0,len(headers));table.setEditTriggers(W.QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(W.QAbstractItemView.SelectionBehavior.SelectRows);table.setSelectionMode(W.QAbstractItemView.SelectionMode.SingleSelection)
        table.verticalHeader().hide();table.horizontalHeader().setSectionResizeMode(W.QHeaderView.ResizeMode.Stretch)
        self.tables.append((table,headers));table.setHorizontalHeaderLabels([self.tr_label(x) for x in headers]);layout.addWidget(table,1);return table
    def run_page(self,name,title,with_jobs):
        layout=self.make_page(name,title)
        bar=W.QHBoxLayout();bar.addWidget(self.button('Refresh',lambda:self.refresh_page(name)));bar.addWidget(self.button('Open review',lambda:self.open_selected(name)));bar.addWidget(self.button('Open evidence',lambda:self.open_evidence(name)));bar.addStretch(1);layout.addLayout(bar)
        table=self.table(layout,('Run','Status','Stage','Backend','Stages') if with_jobs else ('Run','Status','Stage'))
        table.cellDoubleClicked.connect(lambda *_:self.open_selected(name))
        if with_jobs:
            controls=W.QHBoxLayout()
            self.start_button=self.button('Start worker',self.start_worker)
            self.stop_button=self.button('Stop worker',self.stop_worker)
            self.pause_button=self.button('Pause run',lambda:self.control_run('pause'))
            self.resume_button=self.button('Resume run',lambda:self.control_run('resume'))
            self.cancel_button=self.button('Cancel run',lambda:self.control_run('cancel'))
            for b in (self.start_button,self.stop_button,self.pause_button,self.resume_button,self.cancel_button):controls.addWidget(b)
            layout.addLayout(controls)
            self.worker_feedback=W.QLabel('—');self.worker_feedback.setWordWrap(True);layout.addWidget(self.worker_feedback)
            table.itemSelectionChanged.connect(self.update_job_actions)
            self.job_detail=W.QPlainTextEdit();self.job_detail.setReadOnly(True);self.job_detail.setMaximumHeight(180);layout.addWidget(self.job_detail)
            layout.addWidget(self.button('Details',self.load_job_detail))
        return table
    def source_page(self):
        layout=self.make_page('Sources','Verified imported sources')
        bar=W.QHBoxLayout();self.source_role=W.QComboBox();self.source_role.addItems(['manuscript','reference_pdf','transcription','json'])
        bar.addWidget(self.label('Source role'));bar.addWidget(self.source_role);bar.addWidget(self.button('Import local source',self.import_source));bar.addWidget(self.button('Refresh',lambda:self.refresh_page('Sources')));bar.addStretch(1);layout.addLayout(bar)
        self.source_table=self.table(layout,('Role','Source','SHA-256'));self.source_table.setWordWrap(False)
        self.source_detail=W.QPlainTextEdit();self.source_detail.setReadOnly(True);self.source_detail.setMaximumHeight(180);layout.addWidget(self.source_detail)
        self.source_table.itemSelectionChanged.connect(self.source_selected)
        actions=W.QHBoxLayout();self.manifest_path=W.QLineEdit();self.manifest_path.setPlaceholderText('config/runs/…json');actions.addWidget(self.manifest_path,1)
        actions.addWidget(self.button('Browse',lambda:self.choose_relative(self.manifest_path)));actions.addWidget(self.button('Verify manifest',lambda:self.manifest_action(False)));actions.addWidget(self.button('Register run',lambda:self.manifest_action(True)));layout.addLayout(actions)
        tools=W.QHBoxLayout()
        for key,fn in [('Create manifest',self.create_manifest),('Build catalog',self.build_catalog),('Offline drafts',self.show_drafts)]:tools.addWidget(self.button(key,fn))
        tools.addStretch(1);layout.addLayout(tools)
    def evidence_page(self):
        layout=self.make_page('Evidence','Evidence and provenance')
        bar=W.QHBoxLayout();self.evidence_run=W.QComboBox();bar.addWidget(self.evidence_run,1);bar.addWidget(self.button('Refresh',lambda:self.refresh_page('Evidence')));bar.addWidget(self.button('Details',self.load_evidence));layout.addLayout(bar)
        layout.addWidget(self.label('Scientific status: UNADJUDICATED'));layout.addWidget(self.button('Export evidence',self.export_evidence))
        self.evidence_text=W.QPlainTextEdit();self.evidence_text.setReadOnly(True);layout.addWidget(self.evidence_text,1)
    def logs_page(self):
        layout=self.make_page('Logs','Technical logs, not scientific evidence');bar=W.QHBoxLayout()
        self.log_level=W.QComboBox();self.log_level.addItems(LEVELS);self.log_module=W.QComboBox();self.log_module.addItem('all',None)
        for name in MODULES:self.log_module.addItem(name,name)
        self.log_query=W.QLineEdit();self.log_query.setPlaceholderText('Filter')
        for w in (self.log_level,self.log_module,self.log_query):bar.addWidget(w)
        bar.addWidget(self.button('Refresh',lambda:self.refresh_page('Logs')));bar.addWidget(self.button('Export diagnostics',self.export_logs));layout.addLayout(bar)
        self.log_text=W.QPlainTextEdit();self.log_text.setReadOnly(True);layout.addWidget(self.log_text,1)
    def settings_page(self):
        layout=self.make_page('Settings','Appearance and identity');form=W.QFormLayout()
        self.theme_choice=W.QComboBox();self.theme_choice.addItem(self.tr_label('Dark'),'dark');self.theme_choice.addItem(self.tr_label('Light'),'light');self.theme_choice.setCurrentIndex(self.theme_choice.findData(self.config['theme']))
        self.language_choice=W.QComboBox();self.language_choice.addItem('Deutsch','de');self.language_choice.addItem('English','en');self.language_choice.setCurrentIndex(self.language_choice.findData(self.config['language']))
        self.identity=W.QLineEdit(self.config['reviewer']);self.identity.setMaxLength(128)
        for key,widget in [('Theme',self.theme_choice),('Language',self.language_choice),('Reviewer',self.identity)]:form.addRow(self.label(key),widget)
        self.project=W.QLineEdit(self.config['project']);self.project.setMaxLength(512)
        self.interpreter=W.QLineEdit(self.config['interpreter']);self.interpreter.setMaxLength(512)
        self.catalog_path=W.QLineEdit(self.config['catalog']);self.catalog_path.setMaxLength(512)
        self.evidence_mode=W.QComboBox();self.evidence_mode.addItems(['legacy','hybrid']);self.evidence_mode.setCurrentText(self.config['evidence_mode'])
        for key,widget in [('Project',self.project),('Compute Python',self.interpreter),('Catalog file',self.catalog_path),('Evidence mode',self.evidence_mode)]:form.addRow(self.label(key),widget)
        layout.addLayout(form);layout.addWidget(self.button('Apply',self.save_preferences))
        self.limit_form=W.QFormLayout();self.limit_widgets={}
        for key,label,maximum in [('cpu_threads','CPU threads',256),('ram_mib','RAM ceiling MiB',2**31-1),('disk_mib','Disk reserve MiB',2**31-1)]:
            widget=W.QSpinBox();widget.setRange(0,maximum);widget.setSpecialValueText(self.tr_label('0 · automatic'));self.limit_widgets[key]=widget;self.limit_form.addRow(self.label(label),widget)
        layout.addLayout(self.limit_form);self.limit_button=self.button('Save limits',self.save_limits);self.limit_button.setEnabled(False);layout.addWidget(self.limit_button);layout.addStretch(1)
    def retranslate(self):
        for w,key in self.labels:w.setText(self.tr_label(key))
        for w,key in self.buttons:w.setText(self.tr_label(key))
        for table,headers in self.tables:table.setHorizontalHeaderLabels([self.tr_label(x) for x in headers])
        self.theme_choice.setItemText(0,self.tr_label('Dark'));self.theme_choice.setItemText(1,self.tr_label('Light'))
        self.log_query.setPlaceholderText(self.tr_label('Filter'))
        for widget in self.limit_widgets.values():widget.setSpecialValueText(self.tr_label('0 · automatic'))
        self.render_metrics(self.status_value);self.guided.retranslate();self.retranslate_review()
        if self.tray is not None:self.build_tray_menu();self.tray_button.setText(self.tr_label('Hide to tray'))
    def apply_theme(self,theme):
        bg,panel,fg,edge,accent=('#101820','#1b2934','#e4edf3','#3d5261','#57d7c3') if theme=='dark' else ('#f4f6f8','#ffffff','#172b38','#c9d4dc','#147d75')
        app=W.QApplication.instance();palette=G.QPalette()
        for role,color in [('Window',bg),('Base',panel),('AlternateBase',bg),('WindowText',fg),('Text',fg),('Button',panel),('ButtonText',fg),('Highlight',accent),('HighlightedText','#101820' if theme=='dark' else '#ffffff'),('ToolTipBase',panel),('ToolTipText',fg)]:palette.setColor(getattr(G.QPalette.ColorRole,role),G.QColor(color))
        palette.setColor(G.QPalette.ColorGroup.Disabled,G.QPalette.ColorRole.Text,G.QColor('#85919a'))
        app.setPalette(palette)
        self.setStyleSheet(f'QPushButton {{ padding:5px 8px; border:1px solid {edge}; border-radius:4px; }} QPushButton:checked {{ border:2px solid {accent}; }} QPushButton:focus,QComboBox:focus,QLineEdit:focus {{ border:2px solid {accent}; }} QPushButton:disabled {{ color:#85919a; }} QGroupBox {{ margin-top:8px; }}')
    def navigate(self,name,refresh=True):
        if self.task is not None and refresh:
            self.nav_buttons[self.active].setChecked(True);self.statusBar().showMessage(self.tr_label('Loading…'));return
        self.active=name;self.stack.setCurrentWidget(self.pages[name]);self.nav_buttons[name].setChecked(True)
        self.toolbar.setVisible(name=='Review');self.vector_toolbar.setVisible(name=='Review')
        if name=='Identify':self.guided.sync();self.guided.load_tiles()
        elif refresh and name!='Review':self.refresh_page(name)
    def work(self,fn,callback):
        started=super().work(fn,callback)
        if started and hasattr(self,'guided'):self.guided.update_decisions()
        if started and hasattr(self,'jobs_table'):self.update_job_actions()
        if started and getattr(self,'tray',None) is not None:self.update_tray()
        return started
    @C.Slot(object,object)
    def finished(self,result,error):
        super().finished(result,error)
        if hasattr(self,'guided'):self.guided.update_decisions()
        if hasattr(self,'jobs_table'):self.update_job_actions()
        if getattr(self,'tray',None) is not None:self.update_tray()
    def crop_loaded(self,result):
        super().crop_loaded(result)
        if hasattr(self,'guided') and self.active=='Identify':self.guided.sync();self.guided.load_tiles()
    def clear_candidate(self):
        super().clear_candidate()
        if hasattr(self,'guided'):self.guided.sync()
    def refresh_page(self,name):
        if self.task is not None:return
        if name=='Overview':self.work(self.api.runs,lambda rows:self.fill_runs(self.overview_table,rows,False))
        elif name=='Jobs':self.work(self.api.jobs,lambda rows:self.fill_runs(self.jobs_table,rows,True))
        elif name=='Sources':self.work(self.api.sources,self.fill_sources)
        elif name=='Evidence':self.work(self.api.runs,self.evidence_runs)
        elif name=='Settings':self.work(self.api.settings_ops,self.limits_loaded)
        elif name=='Logs':
            level,module,query=self.log_level.currentText(),self.log_module.currentData(),self.log_query.text()
            self.work(lambda:records(self.api.root,level,module,query),lambda rows:self.log_text.setPlainText('\n'.join(log_line(r) for r in rows)))
    def fill_table(self,table,rows):
        table.setRowCount(len(rows))
        for i,row in enumerate(rows):
            for j,value in enumerate(row):
                item=W.QTableWidgetItem(str(value));item.setToolTip(str(value));table.setItem(i,j,item)
    def fill_runs(self,table,rows,jobs):
        selected=self.selected_id(table);self.fill_table(table,[(r['id'],r['control'],r['stage'] or 'DONE',r['backend'],f"{r['completed']}/{r['total']}") if jobs else (r['id'],r['control'],r['stage'] or 'DONE') for r in rows])
        for i,r in enumerate(rows):
            if r['id']==selected:table.selectRow(i);break
        if jobs:self.job_rows=rows;self.update_job_actions()
    def selected_id(self,table):
        i=table.currentRow();return table.item(i,0).text() if i>=0 and table.item(i,0) else None
    def selected_run(self,name):return self.selected_id(self.jobs_table if name=='Jobs' else self.overview_table)
    def open_selected(self,name):
        if self.task is not None:return
        run=self.selected_run(name)
        if not run:self.statusBar().showMessage(self.tr_label('Select a run first'));return
        self.navigate('Review',False);i=self.runs.findData(run)
        if i>=0:self.runs.setCurrentIndex(i);self.select_run() if self.run!=run and self.task is None else None
        else:self.run=run;self.load_runs()
    def open_evidence(self,name):
        if self.task is not None:return
        run=self.selected_run(name)
        if not run:self.statusBar().showMessage(self.tr_label('Select a run first'));return
        self.navigate('Evidence',False)
        self.work(self.api.runs,lambda rows:self.evidence_runs(rows,run))
    def evidence_runs(self,rows,selected=None):
        selected=selected or self.evidence_run.currentData() or self.run;self.evidence_run.clear()
        for r in rows:self.evidence_run.addItem(r['id'][:16]+' · '+r['control'],r['id'])
        i=self.evidence_run.findData(selected)
        if i>=0:self.evidence_run.setCurrentIndex(i)
        self.load_evidence()
    def load_evidence(self):
        if self.task is not None:return
        run=self.evidence_run.currentData();self.evidence_text.clear()
        if run:self.work(lambda:self.api.evidence(run),lambda value:self.evidence_text.setPlainText(human(value)))
    def update_job_actions(self):
        if not hasattr(self,'jobs_table'):return
        idle=self.task is None;configured=bool(self.config['interpreter'])
        session=self.worker_session or {};state=session.get('state')
        selected=self.selected_id(self.jobs_table);row=next((r for r in self.job_rows if r['id']==selected),{})
        control=row.get('control')
        self.start_button.setEnabled(idle and configured and state in ('NOT_MANAGED','STOPPED','FAILED','NOT_RUNNING'))
        self.stop_button.setEnabled(idle and state in ('RUNNING','STOP_REQUESTED') and bool(session.get('id')))
        self.pause_button.setEnabled(idle and configured and control in ('READY','BLOCKED'))
        self.resume_button.setEnabled(idle and configured and control=='PAUSED')
        self.cancel_button.setEnabled(idle and configured and control in ('READY','BLOCKED','PAUSED','PAUSE_REQUESTED'))

    def start_worker(self):
        if self.task is not None or not self.start_button.isEnabled():return
        interpreter=self.config['interpreter']
        self.status_generation+=1;self.tray_view=tray_controls.Snapshot();self.update_tray();self.work(lambda:self.api.start(interpreter),self.worker_requested)

    def stop_worker(self):
        if self.task is not None or not self.stop_button.isEnabled():return
        expected=self.worker_session['id']
        self.status_generation+=1;self.tray_view=tray_controls.Snapshot();self.update_tray();self.work(lambda:self.api.stop(expected_session=expected),self.worker_requested)

    def worker_requested(self,result):
        self.worker_session=result;self.worker_feedback.setText(self.tr_label('Request acknowledged')+' · '+result['state'])
        self.status_started=0.;self.update_job_actions()

    def control_run(self,action):
        if self.task is not None:return
        buttons={'pause':self.pause_button,'resume':self.resume_button,'cancel':self.cancel_button}
        if not buttons[action].isEnabled():return
        run=self.selected_id(self.jobs_table);interpreter=self.config['interpreter']
        if action=='cancel' and W.QMessageBox.question(self,self.tr_label('Confirm cancellation'),self.tr_label('Cancel run')+'?\n'+run)!=W.QMessageBox.StandardButton.Yes:return
        self.status_generation+=1;self.tray_view=tray_controls.Snapshot();self.update_tray();self.work(lambda:self.api.control(interpreter,action,run),self.run_requested)

    def run_requested(self,result):
        self.worker_feedback.setText(self.tr_label('Request acknowledged')+' · '+result['control'])
        self.refresh_page('Jobs')

    def load_job_detail(self):
        if self.task is not None:return
        run=self.selected_id(self.jobs_table)
        if run:self.work(lambda:self.api.detail(run),lambda value:self.job_detail.setPlainText(human(value)))
    def fill_sources(self,rows):
        self.source_rows=rows;self.source_detail.clear();self.fill_table(self.source_table,[(r['role'],r['path'],r['sha256']) for r in rows])
    def source_selected(self):
        i=self.source_table.currentRow();rows=getattr(self,'source_rows',[])
        self.source_detail.setPlainText(human(rows[i]) if 0<=i<len(rows) else '')
    def import_source(self):
        if self.task is not None:return
        path,_=W.QFileDialog.getOpenFileName(self,self.tr_label('Import local source'),str(self.api.root))
        if path:
            role=self.source_role.currentText();self.work(lambda:self.api.import_source(path,role),lambda _:self.refresh_page('Sources'))
    def choose_relative(self,field):
        if self.task is not None:return
        path,_=W.QFileDialog.getOpenFileName(self,self.tr_label('Browse'),str(self.api.root))
        if path:
            try:field.setText(Path(path).resolve(strict=True).relative_to(self.api.root).as_posix())
            except ValueError:self.statusBar().showMessage(self.tr_label('File must be inside workspace'))

    def manifest_action(self,register):
        if self.task is not None:return
        rel=self.manifest_path.text().strip();interpreter=self.config['interpreter']
        if register and not interpreter:self.statusBar().showMessage(self.tr_label('Compute Python required'));return
        def perform():
            verified=self.api.manifest_info(rel)
            if register:return self.api.command(interpreter,'register',rel)
            return verified
        self.work(perform,lambda value:self.source_detail.setPlainText(human(value)))

    def paths_dialog(self,title,keys,preview=False):
        dialog=W.QDialog(self);dialog.setWindowTitle(self.tr_label(title));layout=W.QVBoxLayout(dialog);form=W.QFormLayout();fields={}
        for key in keys:
            line=W.QLineEdit();row=W.QWidget();box=W.QHBoxLayout(row);box.setContentsMargins(0,0,0,0);box.addWidget(line,1)
            b=W.QPushButton(self.tr_label('Browse'));b.clicked.connect(lambda checked=False,field=line:self.choose_relative(field));box.addWidget(b);form.addRow(self.tr_label(key),row);fields[key]=line
        layout.addLayout(form);check=W.QCheckBox(self.tr_label('Preview only'));check.setChecked(True)
        if preview:layout.addWidget(check)
        buttons=W.QDialogButtonBox(W.QDialogButtonBox.StandardButton.Ok|W.QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);layout.addWidget(buttons)
        if dialog.exec()!=W.QDialog.DialogCode.Accepted:return None
        return {k:v.text().strip() for k,v in fields.items()},check.isChecked()

    def create_manifest(self):
        if self.task is not None:return
        result=self.paths_dialog('Create manifest',(*ROLES,'transcription 1','transcription 2'))
        if result is None:return
        fields,_=result;roles={k:fields[k] for k in ROLES};trans=[fields[k] for k in ('transcription 1','transcription 2') if fields[k]]
        self.work(lambda:self.api.make_manifest(roles,trans),self.manifest_created)
    def manifest_created(self,value):
        self.manifest_path.setText(value['path']);self.source_detail.setPlainText(human(value))

    def build_catalog(self):
        if self.task is not None:return
        result=self.paths_dialog('Build catalog',('PDF','Reviewed plan JSON'),True)
        if result is None:return
        fields,preview=result
        self.work(lambda:self.api.build_catalog(fields['PDF'],fields['Reviewed plan JSON'],preview),lambda value:self.source_detail.setPlainText(human(value)))

    def show_drafts(self):
        if self.task is None:self.work(self.api.drafts,self.drafts_loaded)
    def drafts_loaded(self,rows):
        if not rows:self.source_detail.setPlainText(self.tr_label('No local drafts'));return
        # Keep workspace-level replay explicit, use the existing revision-bound worker contract.
        labels=[f"{i+1} · {r['run_id'][:12]} · {r['candidate_id'][:12]} · {r['kind']} · r{r['revision']}" for i,r in enumerate(rows)]
        choice,ok=W.QInputDialog.getItem(self,self.tr_label('Offline drafts'),self.tr_label('Submit draft'),labels,0,False)
        if not ok or not self.config['interpreter']:return
        row=rows[labels.index(choice)]
        if W.QMessageBox.question(self,self.tr_label('Submit draft'),choice)!=W.QMessageBox.StandardButton.Yes:return
        interpreter=self.config['interpreter'];self.work(lambda:self.api.submit_draft(interpreter,row['path']),self.workspace_draft_submitted)
    def workspace_draft_submitted(self,value):
        self.source_detail.setPlainText(human(value));self.queue=None;self.clear_candidate()
        if self.run:self.load_queue(0)

    def export_evidence(self):
        run=self.evidence_run.currentData()
        if run and self.task is None:self.work(lambda:self.api.export_preview(run),lambda rel:self.statusBar().showMessage(self.tr_label('Local export · ')+rel))
    def export_logs(self):
        if self.task is None:self.work(lambda:export(self.api.root),lambda path:self.statusBar().showMessage(self.tr_label('Local diagnostic ZIP · ')+path.name))

    def limits_loaded(self,value):
        for key,widget in self.limit_widgets.items():widget.setValue(value[key])
        self.limit_button.setEnabled(True)
    def save_limits(self):
        if self.task is not None:return
        value={key:widget.value() for key,widget in self.limit_widgets.items()}
        self.work(lambda:self.api.save_ops(value),lambda result:self.statusBar().showMessage(self.tr_label('Resource limits saved · apply on worker restart')))

    def save_preferences(self):
        if self.task is not None:return
        value=dict(self.config,theme=self.theme_choice.currentData(),language=self.language_choice.currentData(),reviewer=self.identity.text(),
                   project=self.project.text(),interpreter=self.interpreter.text(),catalog=self.catalog_path.text(),evidence_mode=self.evidence_mode.currentText())
        if value==self.config:self.statusBar().showMessage(self.tr_label('Settings saved'));return
        def save():
            catalog=self.api.catalog(value['catalog']) if value['catalog']!=self.config['catalog'] else None
            return self.api.save_settings(value),catalog
        self.work(save,self.preferences_saved)
    def preferences_saved(self,result):
        value,catalog=result;previous=self.config;changed=value['reviewer']!=previous['reviewer'];interpreter_changed=value['interpreter']!=previous['interpreter'];self.config=value
        if interpreter_changed:self.status_generation+=1;self.tray_view=tray_controls.Snapshot();self.update_tray();self.status_started=0.
        if changed:self.reviewer.setText(value['reviewer'])
        if catalog is not None:self.catalog=catalog;self.catalog_error=None;self.clear_sample();self.update_refs()
        if value['theme']!=previous['theme']:self.apply_theme(value['theme'])
        if value['language']!=previous['language']:self.retranslate()
        self.statusBar().showMessage(self.tr_label('Settings saved'))
    def render_metrics(self,fields):
        self.status_value=fields
        for key,(name,b) in self.metric_buttons.items():
            value=fields[key] if fields else '—';text=self.tr_label(name)+': '+value
            b.setToolTip(text);b.setAccessibleName(text)
            b.setText(b.fontMetrics().elidedText(text,C.Qt.TextElideMode.ElideRight,max(55,b.width()-18)))
        self.metric_buttons['phase'][1].setVisible(self.width()>=1280)
    def poll_metrics(self):
        now=time.monotonic()
        if self.status_task is not None:
            if now-self.status_started>12:self.worker_session=None;self.render_metrics(None);self.update_job_actions();self.tray_view=tray_controls.Snapshot();self.update_tray()
            return
        if now-self.status_started<5 or (not self.isVisible() and self.tray is None):return
        self.status_started=now;self.probe_generation=self.status_generation;self.status_task=Task(lambda:read_status(self.api))
        self.status_task.signals.completed.connect(self.metrics_loaded,C.Qt.ConnectionType.QueuedConnection);self.status_pool.start(self.status_task)
    @C.Slot(object,object)
    def metrics_loaded(self,result,error):
        self.status_task=None
        if self.probe_generation!=self.status_generation:self.status_started=0.;return
        if error is not None:self.worker_session=None;self.render_metrics(None);self.update_job_actions();self.tray_view=tray_controls.Snapshot();self.update_tray();return
        try:
            self.worker_session=result[1]['worker'];self.render_metrics(status_fields(*result))
            if self.active=='Jobs' and self.task is None:self.fill_runs(self.jobs_table,result[0],True)
            self.update_job_actions()
            waiting=sorted(r['id'] for r in result[0] if r['stage']=='exception_review' and r['reason']=='REVIEW_PENDING' and r['control']=='BLOCKED')
            self.tray_view=tray_controls.snapshot(self.worker_session,result[0],bool(self.config['interpreter']),digest(waiting));self.update_tray()
            if self.tray is not None and not self.tray_muted and self.notices.next(self.tray_view.review,self.tray_view.review_key,time.monotonic()) and self.tray.supportsMessages():
                self.tray.showMessage('Voynich Research Studio',str(self.tray_view.review)+' · '+self.tr_label('Review required'))
        except Exception:self.worker_session=None;self.render_metrics(None);self.update_job_actions();self.tray_view=tray_controls.Snapshot();self.update_tray()
    def enable_tray(self):
        if self.tray is not None:self.hide();return
        if os.name!='nt' or not W.QSystemTrayIcon.isSystemTrayAvailable():
            self.statusBar().showMessage(self.tr_label('Tray unavailable'));return
        im=brand_icon(64);image=G.QImage(im.tobytes(),im.width,im.height,im.width*4,G.QImage.Format.Format_RGBA8888).copy()
        self.tray=W.QSystemTrayIcon(G.QIcon(G.QPixmap.fromImage(image)),self)
        self.tray.activated.connect(self.tray_activated);self.build_tray_menu();self.tray.show()
        self.tray_button.setText(self.tr_label('Hide to tray'));self.status_started=0.
        self.statusBar().showMessage(self.tr_label('Tray enabled'))
    def tray_activated(self,reason):
        if reason in (W.QSystemTrayIcon.ActivationReason.Trigger,W.QSystemTrayIcon.ActivationReason.DoubleClick):self.open_from_tray()
    def open_from_tray(self,review=False):
        self.showNormal();self.raise_();self.activateWindow()
        if review:self.navigate('Review')
    def build_tray_menu(self):
        old=getattr(self,'tray_menu',None);menu=W.QMenu(self);self.tray_menu=menu;self.tray_actions={}
        menu.addAction(self.tr_label('Open'),lambda:self.open_from_tray())
        menu.addAction(self.tr_label('Review'),lambda:self.open_from_tray(True));menu.addSeparator()
        for action,key in [('start','Start worker'),('stop','Stop worker'),('pause','Pause single run'),('resume','Resume single run')]:
            a=menu.addAction(self.tr_label(key));a.triggered.connect(lambda checked=False,k=action:self.tray_request(k));self.tray_actions[action]=a
        menu.addSeparator();mute=menu.addAction(self.tr_label('Mute notifications'));mute.setCheckable(True);mute.setChecked(self.tray_muted);mute.toggled.connect(lambda v:setattr(self,'tray_muted',v))
        menu.addAction(self.tr_label('Exit desktop'),self.close)
        self.tray.setContextMenu(menu)
        if old is not None:old.deleteLater()
        self.update_tray()
    def update_tray(self):
        if self.tray is None:return
        view=self.tray_view
        self.tray.setToolTip(('VRS · '+view.state+' · '+('—' if view.review is None else str(view.review))+' '+self.tr_label('Review runs'))[:120])
        for action,a in self.tray_actions.items():a.setEnabled(self.task is None and tray_controls.target(view,action) is not None)
    def tray_request(self,action):
        if self.task is not None:return
        expected=tray_controls.target(self.tray_view,action)
        if expected is None:return
        interpreter=self.config['interpreter'];self.status_generation+=1
        self.tray_view=tray_controls.Snapshot();self.update_tray()
        self.work(lambda:tray_controls.execute(self.api,interpreter,action,expected,self.api.tray_snapshot(bool(interpreter))),self.tray_ack)
    def tray_ack(self,result):
        self.status_started=0.;self.statusBar().showMessage(self.tr_label('Request acknowledged')+' · '+str(result.get('state',result.get('control','—'))))

    def outbox_dialog(self):
        value=self.status_value['outbox'] if self.status_value else '—'
        W.QMessageBox.information(self,self.tr_label('Local outbox'),self.tr_label('Local outbox only; no remote connectivity test')+'\n'+self.tr_label('Pending / sending / sent')+': '+value)
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'metric_buttons'):
            self.metric_buttons['phase'][1].setVisible(self.width()>=1280)
            self.header_subtitle.setVisible(self.width()>=1000)
            columns=4 if self.width()<950 else 8
            if columns!=self.nav_columns:
                self.nav_columns=columns
                for i,b in enumerate(self.nav_buttons.values()):self.nav_layout.removeWidget(b);self.nav_layout.addWidget(b,i//columns,i%columns)
            C.QTimer.singleShot(0,lambda:self.render_metrics(self.status_value))
    def closeEvent(self,event):
        if self.status_task is not None:
            self.status_timer.stop();event.ignore();C.QTimer.singleShot(200,self.close);return
        super().closeEvent(event)
        if event.isAccepted():
            self.status_timer.stop()
            if self.tray is not None:self.tray.hide();self.tray.deleteLater();self.tray=None


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('root',type=Path);args=parser.parse_args()
    app=W.QApplication([]);app.setStyle('Fusion');window=Workspace(Operations(args.root));window.show();return app.exec()


if __name__=='__main__':raise SystemExit(main())
