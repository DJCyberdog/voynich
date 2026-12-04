"""Portable desktop entry point and bounded local log viewer."""
import sys
from pathlib import Path
from vrs_portable import active, exe, need, environment, select_ui
from vrs_portable_logs import event, crash, records, export, LEVELS, MODULES
from vrs_ui_format import log_line


def qt_environment(root,state):
    from vrs_portable import plan,local,verify_interpreter
    import importlib.metadata as md,os
    locked=plan(root,state['profile'],state['plan'],state['sha256'])
    for package in ('pyside6-essentials','shiboken6'):
        need(any(line.startswith(package+'==6.11.3 --hash=sha256:') for line in locked['requirements']),'Qt not in approved portable lock')
        dist=md.distribution(package);need(dist.version=='6.11.3' and Path(dist.locate_file('')).resolve().is_relative_to(root),'Qt dependency outside portable root')
    verify_interpreter(root,state['profile'])
    for key in list(os.environ):
        if key.startswith(('QT_','QML','PYSIDE','SHIBOKEN')):os.environ.pop(key)
    plugins=local(root,'.venv/'+state['profile']+'/Lib/site-packages/PySide6/plugins');need((plugins/'platforms/qwindows.dll').is_file(),'Root-local Qt platform plugin missing')
    os.environ['QT_PLUGIN_PATH']=str(plugins);os.environ['QT_QPA_PLATFORM_PLUGIN_PATH']=str(plugins/'platforms')
    from PySide6 import QtCore as C
    C.QCoreApplication.setLibraryPaths([str(plugins)])
    return plugins


def launch(root,action,ui='auto'):
    from vrs_operations import Operations
    s=active(root)
    if action=='stop':
        ops=Operations(root); state=ops.session()['state']
        if state in ('RUNNING','STOP_REQUESTED'):
            import time
            ops.stop(); event(root,'worker','INFO','STOP_REQUESTED',state='STOP_REQUESTED')
            deadline=time.monotonic()+60
            while time.monotonic()<deadline:
                if ops.session()['state']=='STOPPED':return
                time.sleep(.25)
            raise ValueError('Worker stop not confirmed')
        need(state in ('STOPPED','NOT_MANAGED'),'Worker recovery required before maintenance'); return
    ui=select_ui(root,s,ui)
    if ui=='qt':
        from vrs_operations import Operations
        plugins=qt_environment(root,s)
        from PySide6 import QtWidgets as W,QtCore as C
        from vrs_qt_workspace import Workspace
        ops=Operations(root);cfg=ops.settings();cfg['interpreter']=str(exe(root,s['profile'])) if s['profile']!='review' else '';ops.save_settings(cfg)
        app=W.QApplication([]);C.QCoreApplication.setLibraryPaths([str(plugins)]);app.setStyle('Fusion');window=Workspace(ops);window.interpreter.setReadOnly(True);window.show()
        event(root,'application','INFO','GUI_OPEN');app.exec();event(root,'application','INFO','GUI_CLOSE');return
    need(ui=='tk','Unknown presentation')
    import tkinter as tk
    from tkinter import ttk
    from vrs_monitor import Monitor, DE
    from vrs_desktop_api import Desktop
    from vrs_portable import local
    cfg=Desktop(root).settings()
    # Portable launcher manages its own interpreter only. No implicit external interpreter.
    if s['profile']!='review':cfg['interpreter']=str(exe(root,s['profile']))
    else:cfg['interpreter']=''
    Desktop(root).save_settings(cfg)
    DE.update({'Logs':'Protokolle','Log export':'Diagnose exportieren'})
    class Portable(Monitor):
        def build(self):
            super().build(); nav=self.nav['Home'].master; b=ttk.Button(nav,text=self.t('Logs'),style='Nav.TButton',command=lambda:self.request_view('Logs')); b.pack(fill='x',pady=2,before=self.nav['Settings']); self.nav['Logs']=b;self.w.bind('<Control-7>',lambda e:self.request_view('Logs'))
        def page_logs(self):
            self.title('Logs','Technical logs only / keine wissenschaftliche Evidenz'); bar=ttk.Frame(self.body); bar.pack(fill='x'); self.log_level=tk.StringVar(value='TRACE'); self.log_module=tk.StringVar(value='all'); self.log_query=tk.StringVar()
            ttk.Combobox(bar,textvariable=self.log_level,values=LEVELS,state='readonly',width=10).pack(side='left'); ttk.Combobox(bar,textvariable=self.log_module,values=('all',*MODULES),state='readonly',width=14).pack(side='left'); ttk.Entry(bar,textvariable=self.log_query,width=20).pack(side='left'); ttk.Button(bar,text=self.t('Refresh'),command=self.load_logs).pack(side='left'); ttk.Button(bar,text=self.t('Log export'),command=self.log_export).pack(side='left')
            self.log_text=tk.Text(self.body,wrap='word',bg=self.p['panel'],fg=self.p['fg'],insertbackground=self.p['fg'],relief='flat',padx=10,pady=10); self.log_text.pack(fill='both',expand=True);self.log_rows=None;ttk.Button(bar,text=self.t('Raw JSON'),command=lambda:self.raw_dialog(self.log_rows)).pack(side='left',padx=5)
            for level,color in [('INFO','muted'),('WARNING','warning'),('ERROR','danger'),('CRITICAL','danger')]:self.log_text.tag_configure(level,foreground=self.p[color])
            self.load_logs()
        def load_logs(self):
            level=self.log_level.get(); module=self.log_module.get(); search=self.log_query.get()
            def done(rows):
                self.log_rows=rows;self.log_text.configure(state='normal');self.log_text.delete('1.0','end')
                if not rows:self.log_text.insert('end',self.t('No results'))
                for row in rows:self.log_text.insert('end',log_line(row)+'\n',(row['level'],))
                self.log_text.configure(state='disabled')
            self.task(lambda:records(self.api.root,level,None if module=='all' else module,search),done)
        def log_export(self):self.task(lambda:export(self.api.root),lambda p:self.status.set('Local diagnostic ZIP saved: '+p.name))
        def refresh(self):
            if self.view=='Logs':self.load_logs()
            else:super().refresh()
        def switch(self):
            # Portable app root is fixed; do not open another workspace implicitly.
            self.status.set('Portable workspace root fixed; launch other copy separately')
    w=tk.Tk(); app=Portable(w,root); w.report_callback_exception=lambda typ,val,tb:crash(root,'application',val.with_traceback(tb)); event(root,'application','INFO','GUI_OPEN'); w.mainloop(); event(root,'application','INFO','GUI_CLOSE')


if __name__=='__main__':
    root=Path(sys.argv[1]).resolve(strict=True)
    try:launch(root,sys.argv[2],sys.argv[3] if len(sys.argv)>3 else 'auto')
    except Exception as e:crash(root,'application',e); sys.exit(1)
