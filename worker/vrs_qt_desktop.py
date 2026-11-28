"""VRS Qt migration: review vertical slice; explicit developer entry point.

Explicit local review decisions only; no automatic publication, worker launch or dependency download.
The Tk portable launcher remains the qualified fallback until feature parity and acceptance.
"""
import argparse
from pathlib import Path
from PySide6 import QtCore as C, QtGui as G, QtWidgets as W
from vrs_desktop_api import Desktop


class Signals(C.QObject):
    completed = C.Signal(object, object)


class Task(C.QRunnable):
    def __init__(self, fn):
        super().__init__()
        self.fn = fn
        self.signals = Signals()

    def run(self):
        try:
            result = self.fn()
        except Exception as exc:
            self.signals.completed.emit(None, exc)
        else:
            self.signals.completed.emit(result, None)


class ManuscriptView(W.QGraphicsView):
    def __init__(self):
        self.scene_object = W.QGraphicsScene()
        super().__init__(self.scene_object)
        self.setDragMode(W.QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(W.QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(W.QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setRenderHint(G.QPainter.RenderHint.SmoothPixmapTransform, False)
        self.target = None
        self.factor = 1.

    def reset_image(self):
        self.scene_object.clear()
        self.scene_object.setSceneRect(0, 0, 1, 1)
        self.target = None

    def rectangle(self, box, color, dashed=False, tag=''):
        l,t,r,b = box
        pen = G.QPen(G.QColor(color)); pen.setWidth(2); pen.setCosmetic(True)
        if dashed: pen.setStyle(C.Qt.PenStyle.DashLine)
        item = self.scene_object.addRect(l,t,r-l,b-t,pen)
        item.setData(0, tag)
        return item

    def display(self, image, box, details=None, vectors=None, layer='contours', hypothesis=0):
        self.reset_image()
        im = image.convert('RGB')
        q = G.QImage(im.tobytes(), im.width, im.height, im.width*3,
                     G.QImage.Format.Format_RGB888).copy()
        self.scene_object.addPixmap(G.QPixmap.fromImage(q))
        self.scene_object.setSceneRect(0,0,im.width,im.height)
        if details:
            self.rectangle(details['region_box'],'#477de8',True,'source-region')
            for z in details['zones']:
                self.rectangle(z['box'],'#ff9f20',True,'zone-proposal')
        if vectors:
            _,_,paths,_,layers = vectors
            pen = G.QPen(G.QColor('#ff9f20'));pen.setCosmetic(True)
            if layer in ('contours','skeleton'):
                for path in paths if layer=='contours' else layers['skeleton']:
                    if len(path)<2: continue
                    p = G.QPainterPath(C.QPointF(*path[0]))
                    for x,y in path[1:]:p.lineTo(x,y)
                    self.scene_object.addPath(p,pen).setData(0,'vector-evidence')
                if layer=='skeleton':
                    for x,y,degree in layers['nodes']:
                        self.scene_object.addEllipse(x-1,y-1,2,2,pen).setData(0,'vector-node')
            else:
                rows=layers['hypotheses'][layer]
                if rows:
                    for b in rows[hypothesis % len(rows)][1]:
                        self.rectangle(b,'#ff9f20',True,'vector-hypothesis')
        self.target = self.rectangle(box,'#00bca5',False,'candidate-box') if box is not None else None
        self.fit()

    def fit(self):
        if self.target is None and not self.scene_object.items(): return
        self.factor=1.;self.resetTransform()
        self.fitInView(self.scene_object.sceneRect(),C.Qt.AspectRatioMode.KeepAspectRatio)

    def zoom(self, multiplier):
        if not self.scene_object.items():return
        new=max(.25,min(8.,self.factor*multiplier))
        self.scale(new/self.factor,new/self.factor);self.factor=new

    def locate(self):
        if self.target is None:return
        self.fit();self.zoom(4.);self.centerOn(self.target.rect().center())

    def wheelEvent(self,event):
        if event.angleDelta().y():
            self.zoom(1.25 if event.angleDelta().y()>0 else .8)
            event.accept()
        else:super().wheelEvent(event)


class ReviewWindow(W.QMainWindow):
    """All queue/page reads go through the same Desktop contract as Tk."""
    def __init__(self,api):
        super().__init__()
        self.api=api;self.config=api.settings()
        self.pool=C.QThreadPool(self);self.pool.setMaxThreadCount(1)
        self.task=None;self.callback=None
        self.run=None;self.queue=None;self.offset=0;self.index=0;self.item=None
        self.crop=None;self.page=None;self.zone_page=None;self.vectors=None;self.hypothesis=0
        self.mode='context';self.catalog={};self.maps={};self.samples=[];self.sample_index=0;self.draft=None;self.gallery=None
        self.setWindowTitle('VRS · Qt migration / review')
        self.setMinimumSize(800,520)
        self.resize(1280,800)
        self.runs=W.QComboBox();self.runs.currentIndexChanged.connect(self.select_run)
        self.refresh=W.QPushButton('Refresh runs');self.refresh.clicked.connect(self.load_runs)
        self.previous=W.QPushButton('Previous');self.previous.clicked.connect(lambda:self.move(-1))
        self.next=W.QPushButton('Next');self.next.clicked.connect(lambda:self.move(1))
        self.summary=W.QLabel('No queue');self.meta=W.QLabel('No candidate')
        self.meta.setWordWrap(True)
        self.canvas=ManuscriptView()
        self.toolbar=W.QToolBar('Context');self.addToolBar(self.toolbar)
        self.controls=[self.runs,self.refresh,self.previous,self.next]
        for name,fn in [('Region',lambda:self.context(False)),('Glyph',lambda:self.context(True)),
                        ('Page',lambda:self.open_page(False)),('Zones',lambda:self.open_page(True)),
                        ('Vectors',self.open_vectors),('Locus',self.open_locus),
                        ('Fit',self.canvas.fit),('+',lambda:self.canvas.zoom(1.25)),
                        ('−',lambda:self.canvas.zoom(.8)),('Locate',self.canvas.locate)]:
            action=self.toolbar.addAction(name)
            action.triggered.connect(lambda checked=False,fn=fn:fn())
            self.controls.append(action)
        self.addToolBarBreak();self.vector_toolbar=W.QToolBar('Vector evidence');self.addToolBar(self.vector_toolbar)
        self.mask=W.QComboBox();self.mask.addItems(['majority','union','intersection'])
        self.layer=W.QComboBox();self.layer.addItems(['contours','skeleton','splits','pairs','compounds'])
        self.layer.currentTextChanged.connect(self.change_layer)
        self.vector_toolbar.addWidget(self.mask);self.vector_toolbar.addWidget(self.layer)
        self.controls.extend([self.mask,self.layer])
        for name,delta in [('‹',-1),('›',1)]:
            a=self.vector_toolbar.addAction(name);a.triggered.connect(lambda checked=False,d=delta:self.step_hypothesis(d));self.controls.append(a)
        central=W.QWidget();layout=W.QVBoxLayout(central)
        top=W.QHBoxLayout()
        for widget in [self.runs,self.refresh,self.previous,self.next]:top.addWidget(widget)
        layout.addLayout(top);layout.addWidget(self.summary)
        split=W.QSplitter();self.review_split=split;left=W.QWidget();ll=W.QVBoxLayout(left)
        ll.addWidget(self.meta);ll.addWidget(self.canvas,1)
        right=W.QWidget();self.review_panel=right;rl=W.QVBoxLayout(right)
        rl.addWidget(W.QLabel('Reference inventory · explicit assignment'))
        self.scheme=W.QComboBox();self.scheme.currentIndexChanged.connect(self.update_refs)
        self.filter=W.QLineEdit();self.filter.setPlaceholderText('Filter labels');self.filter.textChanged.connect(self.update_refs)
        self.refs=W.QListView();self.refmodel=C.QStringListModel([],self.refs);self.refs.setModel(self.refmodel)
        self.refs.setUniformItemSizes(True)
        rl.addWidget(self.scheme);rl.addWidget(self.filter);rl.addWidget(self.refs,1)
        self.refs.selectionModel().currentChanged.connect(self.reference_selected)
        self.sample=W.QLabel('No visual sample');self.sample.setAlignment(C.Qt.AlignmentFlag.AlignCenter);self.sample.setMinimumHeight(60)
        self.sample_meta=W.QLabel('');self.sample_meta.setWordWrap(True)
        samples=W.QHBoxLayout();self.sample_prev=W.QPushButton('‹');self.sample_next=W.QPushButton('›');self.assign=W.QPushButton('Assign label')
        self.sample_prev.clicked.connect(lambda:self.step_sample(-1));self.sample_next.clicked.connect(lambda:self.step_sample(1));self.assign.clicked.connect(self.assign_reference)
        for w in (self.sample_prev,self.sample_next,self.assign):samples.addWidget(w)
        rl.addWidget(self.sample);rl.addWidget(self.sample_meta);rl.addLayout(samples)
        self.gallery_button=W.QPushButton('Visual gallery');self.gallery_button.clicked.connect(self.open_gallery);rl.addWidget(self.gallery_button)
        self.controls.extend([self.scheme,self.filter,self.refs,self.sample_prev,self.sample_next,self.assign,self.gallery_button])
        self.provenance=W.QPlainTextEdit();self.provenance.setReadOnly(True);self.provenance.setMaximumBlockCount(1000)
        self.provenance.setMaximumHeight(100);ll.addWidget(self.provenance)
        decision=W.QGroupBox('Manual review');dl=W.QVBoxLayout(decision)
        self.kind=W.QComboBox();self.kind.addItems(['glyph','false_positive','compound','deferred']);self.kind.currentTextChanged.connect(self.kind_changed)
        self.reviewer=W.QLineEdit(self.config['reviewer']);self.reviewer.setPlaceholderText('Reviewer identity')
        dl.addWidget(self.kind);dl.addWidget(self.reviewer)
        self.mapping_widget=W.QWidget();self.mapping_layout=W.QFormLayout(self.mapping_widget)
        scroll=W.QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(self.mapping_widget);scroll.setMinimumHeight(80);scroll.setMaximumHeight(160);dl.addWidget(scroll)
        actions=W.QHBoxLayout();self.save_button=W.QPushButton('Save draft');self.submit_button=W.QPushButton('Submit / next');self.save_button.clicked.connect(lambda:self.save_decision(False));self.submit_button.clicked.connect(lambda:self.save_decision(True));actions.addWidget(self.save_button);actions.addWidget(self.submit_button);dl.addLayout(actions)
        recovery=W.QHBoxLayout();self.restore_button=W.QPushButton('Restore draft');self.revision_button=W.QPushButton('Previous decision');self.restore_button.clicked.connect(self.restore_draft);self.revision_button.clicked.connect(self.show_revision);recovery.addWidget(self.restore_button);recovery.addWidget(self.revision_button);dl.addLayout(recovery)
        rl.addWidget(decision);self.controls.extend([self.kind,self.reviewer,self.save_button,self.submit_button,self.mapping_widget,self.restore_button,self.revision_button])
        split.addWidget(left);split.addWidget(right);split.setStretchFactor(0,3);split.setStretchFactor(1,1);split.setCollapsible(1,False);split.setSizes([800,360])
        layout.addWidget(split,1);self.setCentralWidget(central)
        self.statusBar().showMessage('Local review · UNADJUDICATED')
        def read_catalog():
            try:return self.api.catalog(self.config['catalog']),None
            except Exception as exc:return {},str(exc)
        self.work(read_catalog,self.catalog_loaded)

    def work(self,fn,callback):
        if self.task is not None:return False
        self.callback=callback;self.task=Task(fn)
        self.task.signals.completed.connect(self.finished,C.Qt.ConnectionType.QueuedConnection)
        for w in self.controls:w.setEnabled(False)
        self.statusBar().showMessage('Loading …')
        self.pool.start(self.task)
        return True

    @C.Slot(object,object)
    def finished(self,result,error):
        callback=self.callback;self.callback=None;self.task=None
        for w in self.controls:w.setEnabled(True)
        if error is not None:
            self.statusBar().showMessage('Unavailable: '+str(error)+(' · draft retained' if self.draft else ''));self.kind_changed();return
        self.statusBar().showMessage('Local review · UNADJUDICATED')
        try:callback(result)
        except Exception as exc:self.statusBar().showMessage('Unavailable: '+str(exc))
        if self.task is None:self.kind_changed()

    def catalog_loaded(self,value):
        self.catalog,error=value
        if error:self.sample_meta.setText('Catalog unavailable: '+error)
        self.load_runs()

    def load_runs(self):
        self.work(self.api.runs,self.runs_loaded)

    def runs_loaded(self,rows):
        selected=self.run
        self.runs.blockSignals(True);self.runs.clear()
        for row in rows:self.runs.addItem(row['id'][:16]+' · '+row['control'],row['id'])
        i=self.runs.findData(selected)
        if i>=0:self.runs.setCurrentIndex(i)
        self.runs.blockSignals(False)
        self.select_run()

    def select_run(self,*_):
        if self.task is not None:return
        self.run=self.runs.currentData();self.queue=None;self.clear_candidate()
        if self.run:self.load_queue(0)
        else:self.summary.setText('No runs')

    def clear_candidate(self):
        self.item=None;self.crop=None;self.page=None;self.zone_page=None;self.vectors=None;self.mode='context'
        self.canvas.reset_image();self.meta.setText('No candidate');self.provenance.clear();self.draft=None;self.reset_mappings()

    def load_queue(self,offset,last=False):
        run=self.run
        self.work(lambda:self.api.review(run,offset),lambda q:self.queue_loaded(q,offset,last))

    def queue_loaded(self,q,offset,last=False):
        self.queue=q;self.offset=offset;self.index=max(0,len(q['items'])-1) if last else 0
        snap=q['snapshot']
        self.summary.setText('No queue' if snap is None else
                             f"Pending {snap['pending']} · Resolved {snap['resolved']} · Deferred {snap['deferred']}")
        self.scheme.blockSignals(True);self.scheme.clear();self.scheme.addItems(list(q['inventory']));self.scheme.blockSignals(False)
        self.update_refs();self.load_candidate()

    def update_refs(self,*_):
        labels=(self.queue or {}).get('inventory',{}).get(self.scheme.currentText(),[])
        query=self.filter.text().casefold()
        self.clear_sample();self.refmodel.setStringList([x for x in labels if query in x.casefold()])
        if hasattr(self,'gallery_button'):self.gallery_button.setEnabled(self.task is None and bool(self.catalog.get(self.scheme.currentText(),{}).get('entries')))

    def clear_sample(self):
        self.samples=[];self.sample_index=0;self.sample.clear();self.sample.setText('No visual sample');self.sample_meta.clear()

    def reference_selected(self,*_):
        if self.task is not None:return
        self.clear_sample();scheme=self.scheme.currentText();label=self.refs.currentIndex().data()
        entry=self.catalog.get(scheme,{})
        self.samples=entry.get('entries',{}).get(label,[])
        if self.samples:self.load_sample()

    def load_sample(self):
        if self.task is not None or not self.samples:return
        ref,source=self.samples[self.sample_index];entry=self.catalog[self.scheme.currentText()]
        provenance=f"{source} · {entry['version']} · {entry['coverage']} · "+('PREVIEW' if entry['preview'] else 'CATALOG')
        self.work(lambda:self.api.reference_image(ref),lambda im:self.sample_loaded(im,provenance))

    def sample_loaded(self,im,provenance):
        im=im.convert('RGB');q=G.QImage(im.tobytes(),im.width,im.height,im.width*3,G.QImage.Format.Format_RGB888).copy()
        self.sample.setPixmap(G.QPixmap.fromImage(q));self.sample_meta.setText(provenance+f' · {self.sample_index+1}/{len(self.samples)}')

    def step_sample(self,delta):
        if self.task is None and self.samples:self.sample_index=(self.sample_index+delta)%len(self.samples);self.load_sample()

    def reset_mappings(self):
        while self.mapping_layout.rowCount():self.mapping_layout.removeRow(0)
        self.maps={};self.kind.setCurrentText('glyph')
        for scheme,labels in (self.queue or {}).get('inventory',{}).items():
            state=W.QComboBox();state.addItems(['unreviewed','mapped','absent','unknown']);label=W.QComboBox();label.addItem('—',None)
            for value in labels:label.addItem(value,value)
            row=W.QWidget();layout=W.QHBoxLayout(row);layout.setContentsMargins(0,0,0,0);layout.addWidget(state);layout.addWidget(label)
            label.currentIndexChanged.connect(lambda i,s=state:s.setCurrentText('mapped') if i>0 else None)
            self.maps[scheme]=(state,label);self.mapping_layout.addRow(scheme,row)
        self.kind_changed()

    def kind_changed(self,*_):
        enabled=self.task is None and self.item is not None and self.crop is not None
        self.mapping_widget.setEnabled(enabled and self.kind.currentText()=='glyph');self.assign.setEnabled(enabled and self.kind.currentText()=='glyph')
        self.save_button.setEnabled(enabled);self.submit_button.setEnabled(enabled and bool(self.config['interpreter']) and self.queue['control'] in ('BLOCKED','PAUSED'))
        self.restore_button.setEnabled(enabled);self.revision_button.setEnabled(enabled and bool(self.item.get('deferred')));self.gallery_button.setEnabled(self.task is None and bool(self.catalog.get(self.scheme.currentText(),{}).get('entries')))

    def assign_reference(self):
        if self.task is not None or self.item is None or self.kind.currentText()!='glyph':return
        scheme=self.scheme.currentText();label=self.refs.currentIndex().data()
        if scheme in self.maps and label in self.queue['inventory'][scheme]:
            state,combo=self.maps[scheme];combo.setCurrentIndex(combo.findData(label));state.setCurrentText('mapped')

    def open_gallery(self):
        if self.task is not None:return
        scheme=self.scheme.currentText();entry=self.catalog.get(scheme,{})
        query=self.filter.text().casefold()
        labels=[n for n in entry.get('entries',{}) if query in n.casefold()]
        if not labels:self.statusBar().showMessage('No visual catalog results');return
        dialog=W.QDialog(self);dialog.setWindowTitle('Reference gallery · '+scheme);dialog.resize(760,540);dialog.setWindowModality(C.Qt.WindowModality.WindowModal)
        layout=W.QVBoxLayout(dialog);caption=W.QLabel();layout.addWidget(caption)
        grid=W.QGridLayout();layout.addLayout(grid,1)
        controls=W.QHBoxLayout();prev=W.QPushButton('Previous');nxt=W.QPushButton('Next');close=W.QPushButton('Close')
        for b in (prev,nxt,close):controls.addWidget(b)
        layout.addLayout(controls)
        offset=[0];self.gallery=dialog
        def show_page():
            if self.task is not None:return
            for i in reversed(range(grid.count())):
                child=grid.takeAt(i).widget()
                if child:child.deleteLater()
            page=labels[offset[0]:offset[0]+12]
            prev.setEnabled(False);nxt.setEnabled(False)
            caption.setText(f"{scheme} · {entry['version']} · {entry['coverage']} · "+('PREVIEW' if entry['preview'] else 'CATALOG')+f" · {offset[0]+1}–{offset[0]+len(page)}/{len(labels)}")
            def read():
                result=[]
                for label in page:
                    ref,source=entry['entries'][label][0]
                    try:result.append((label,source,self.api.reference_image(ref),None))
                    except Exception as exc:result.append((label,source,None,str(exc)))
                return result
            def loaded(rows):
                if self.gallery is not dialog or not dialog.isVisible():return
                for i,(label,source,im,error) in enumerate(rows):
                    b=W.QPushButton(label);b.setToolTip(source if error is None else source+' · '+error)
                    if im is not None:
                        q=G.QImage(im.tobytes(),im.width,im.height,im.width*3,G.QImage.Format.Format_RGB888).copy()
                        b.setIcon(G.QIcon(G.QPixmap.fromImage(q)));b.setIconSize(C.QSize(100,64))
                    else:b.setEnabled(False);b.setText(label+' · unavailable')
                    b.clicked.connect(lambda checked=False,n=label:choose(n))
                    grid.addWidget(b,i//3,i%3)
                prev.setEnabled(offset[0]>0);nxt.setEnabled(offset[0]+12<len(labels))
            self.work(read,loaded)
        def choose(label):
            # Browse only. Assignment always requires its separate explicit action.
            dialog.accept();self.filter.clear()
            if self.scheme.currentText()!=scheme:return
            matches=self.refmodel.match(self.refmodel.index(0,0),C.Qt.ItemDataRole.DisplayRole,label,1,C.Qt.MatchFlag.MatchExactly)
            if matches:self.refs.setCurrentIndex(matches[0])
        def move(delta):
            offset[0]=max(0,min(((len(labels)-1)//12)*12,offset[0]+delta*12));show_page()
        prev.clicked.connect(lambda:move(-1));nxt.clicked.connect(lambda:move(1));close.clicked.connect(dialog.reject)
        dialog.finished.connect(lambda _:setattr(self,'gallery',None) if self.gallery is dialog else None)
        dialog.open();show_page()

    def restore_draft(self):
        if self.task is not None or self.item is None:return
        item=self.item;snap=self.queue['snapshot']
        self.work(lambda:self.api.candidate_drafts(item,snap),self.choose_draft)

    def choose_draft(self,rows):
        if not rows:self.statusBar().showMessage('No matching current-revision draft');return
        labels=[f"{i+1} · {r['decision']['kind']} · {r['decision']['reviewer']} · {Path(r['path']).stem[:12]}" for i,r in enumerate(rows)]
        choice,ok=W.QInputDialog.getItem(self,'Restore local draft','Exact candidate and revision',labels,0,False)
        if ok:self.apply_draft(rows[labels.index(choice)])

    def apply_draft(self,row):
        value=row['decision'];item=self.item
        if item is None or value['run_id']!=item['run_id'] or value['candidate_id']!=item['id'] or value['expected_revision']!=item['revision'] or value['queue_sha256']!=self.queue['snapshot']['queue_sha256']:
            raise ValueError('Stale candidate or queue; draft not restored')
        if value['kind']=='glyph':
            if set(value['mappings'])!=set(self.maps):raise ValueError('Draft inventory mismatch')
            for name,m in value['mappings'].items():
                if m['state'] not in ('mapped','absent','unknown') or (m['label'] not in self.queue['inventory'][name] if m['state']=='mapped' else m['label'] is not None):raise ValueError('Invalid draft mapping')
        elif value['kind'] not in ('false_positive','compound','deferred') or value['mappings']:raise ValueError('Invalid draft disposition')
        if not isinstance(value['reviewer'],str) or not 0<len(value['reviewer'].strip())<=128:raise ValueError('Invalid draft reviewer')
        self.reset_mappings();self.kind.setCurrentText(value['kind']);self.reviewer.setText(value['reviewer'])
        for name,m in value['mappings'].items():
            state,label=self.maps[name];label.setCurrentIndex(max(0,label.findData(m['label'])));state.setCurrentText(m['state'])
        self.draft=row['path'];self.statusBar().showMessage('Draft restored locally · not submitted')

    def show_revision(self):
        if self.task is not None or self.item is None:return
        item=self.item;snap=self.queue['snapshot']
        self.work(lambda:self.api.prior_decision(item,snap),self.revision_loaded)

    def revision_loaded(self,value):
        if value is None:self.statusBar().showMessage('No previous decision');return
        self.provenance.setPlainText(f"Previous committed revision {value['expected_revision']+1} · {value['kind']} · {value['reviewer']}\nNew revision requires explicit review. No prior decision overwritten.")

    def save_decision(self,send):
        if self.task is not None or self.item is None or self.crop is None:return
        if send and (not self.config['interpreter'] or self.queue['control'] not in ('BLOCKED','PAUSED')):
            self.statusBar().showMessage('Explicit compute Python and parked run required');return
        item=self.item;snap=self.queue['snapshot'];inventory=self.queue['inventory'];kind=self.kind.currentText();reviewer=self.reviewer.text();interpreter=self.config['interpreter']
        mappings={n:dict(state=s.currentText(),label=l.currentData() if s.currentText()=='mapped' else None) for n,(s,l) in self.maps.items()} if kind=='glyph' else {}
        def stage():return self.api.stage_decision(item,snap,inventory,reviewer,kind,mappings)
        self.work(stage,lambda path:self.draft_saved(path,send,interpreter))

    def draft_saved(self,path,send,interpreter):
        self.draft=path;self.statusBar().showMessage('Local draft saved · '+path)
        if send:self.work(lambda:self.api.submit_draft(interpreter,path),self.submitted)

    def submitted(self,result):
        self.clear_candidate();self.load_queue(0)

    def load_candidate(self):
        self.clear_candidate()
        if not self.queue or not self.queue['items']:return
        self.item=self.queue['items'][self.index];item=self.item
        self.meta.setText(f"Page {item['page']} · Candidate {self.offset+self.index+1} · Revision {item['revision']}\n{item['reason']}")
        self.work(lambda:self.api.crop(item),self.crop_loaded)

    def crop_loaded(self,result):
        self.crop=result;self.context(False);self.kind_changed()

    def move(self,delta):
        if self.task is not None or not self.queue:return
        i=self.index+delta
        if 0<=i<len(self.queue['items']):self.index=i;self.load_candidate()
        elif delta>0 and self.queue['next_offset'] is not None:self.load_queue(self.queue['next_offset'])
        elif delta<0 and self.offset:self.load_queue(max(0,self.offset-24),last=True)

    def context(self,only):
        if self.crop is None:return
        im,b=self.crop
        self.mode='glyph' if only else 'context'
        self.canvas.display(im.crop(b) if only else im,None if only else b)
        self.provenance.setPlainText('Original region / candidate geometry; no inferred reading.')

    def open_page(self,zones):
        if self.item is None or self.crop is None:return
        cached=self.zone_page if zones else self.page
        if cached is not None:self.page_loaded(cached,zones);return
        item=self.item
        self.work(lambda:self.api.page_zone_context(item) if zones else self.api.page_context(item,details=True),
                  lambda result:self.page_loaded(result,zones))

    def page_loaded(self,result,zones):
        im,b,details=result
        if zones:self.zone_page=result
        else:self.page=result
        self.mode='zones' if zones else 'page';self.canvas.display(im,b,details)
        self.provenance.setPlainText('Verified page/crop geometry\nLine / word alignment: UNKNOWN\nZone status: '+details['zone_status'])

    def open_vectors(self):
        if self.item is None or self.crop is None:return
        item=self.item;mask=self.mask.currentText()
        self.work(lambda:self.api.vector_context(item,mask),lambda v:self.vectors_loaded(v,mask))

    def vectors_loaded(self,v,mask):
        self.vectors=v;self.vector_mask=mask;self.hypothesis=0;self.mode='vectors';self.draw_vectors()

    def draw_vectors(self):
        if self.mode!='vectors' or self.vectors is None:return
        self.canvas.display(*self.vectors[:2],vectors=self.vectors,layer=self.layer.currentText(),hypothesis=self.hypothesis)
        self.provenance.setPlainText('Native '+self.vector_mask+' · UNADJUDICATED\n'+str(self.vectors[4].get('clipping',{})))

    def change_layer(self,*_):
        self.hypothesis=0;self.draw_vectors()

    def step_hypothesis(self,delta):
        if self.mode!='vectors' or self.vectors is None:return
        rows=self.vectors[4]['hypotheses'].get(self.layer.currentText(),[])
        if rows:self.hypothesis=(self.hypothesis+delta)%len(rows);self.draw_vectors()

    def open_locus(self):
        if self.item is None:return
        item=self.item
        self.work(lambda:self.api.locus_context(item),lambda rows:self.provenance.setPlainText(
            'Declared locus only; no verified line / word geometry.\n'+
            '\n'.join(' · '.join(str(row.get(k,'—')) for k in ('status','scheme','locus','subtype','mapper')) for row in rows)))

    def closeEvent(self,event):
        if self.task is not None:
            self.statusBar().showMessage('Wait for the active local read before closing');event.ignore();return
        super().closeEvent(event)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);args=p.parse_args()
    app=W.QApplication([]);window=ReviewWindow(Desktop(args.root));window.show()
    return app.exec()


if __name__=='__main__':raise SystemExit(main())
