"""Guided visual identification. Same candidate and decision form as expert review.

No model suggestions, default match, inferred cross-scheme mapping or automatic submission.
A missing visual exemplar is not evidence that a glyph is absent.
"""
from PySide6 import QtCore as C,QtGui as G,QtWidgets as W

TEXT={
    'Page':('Page','Seite'),
    'Absent':('Absent from inventory','Nicht im Inventar'),
    'Title':('Identify a sign','Zeichen erkennen'),
    'Prompt':('Which reference looks like this sign?','Welches Zeichen sieht so aus?'),
    'Original':('Original sign','Originalzeichen'),
    'Context':('Show surroundings','Umgebung zeigen'),
    'Crop':('Show sign only','Nur Zeichen zeigen'),
    'Unknown':('Not sure / no match','Unsicher / nichts passt'),
    'Later':('Decide later','Später entscheiden'),
    'NotSign':('Not a sign','Kein Zeichen'),
    'Compound':('Several signs together','Mehrere Zeichen zusammen'),
    'Draft':('Save draft','Entwurf speichern'),
    'Submit':('Confirm and continue','Bestätigen und weiter'),
    'Expert':('Research view','Forschungsansicht'),
    'Prev':('Previous references','Vorherige Zeichen'),
    'Next':('More references','Weitere Zeichen'),
    'NoCandidate':('No candidate available. Select a research run in Review.','Kein Zeichen verfügbar. Wähle einen Forschungsdurchlauf im Review.'),
    'NoSamples':('No verified reference images for this inventory. Choose not sure, or use Research view.','Keine verifizierten Referenzbilder für dieses Inventar. Wähle „Unsicher“ oder die Forschungsansicht.'),
    'Incomplete':('Not reviewed','Noch nicht bewertet'),
    'Preview':('Reference preview – not a complete inventory','Referenzvorschau – kein vollständiges Inventar'),
    'UnknownNote':('No match means unknown, not absent from the inventory.','Kein Treffer bedeutet unbekannt, nicht „im Inventar nicht vorhanden“.'),
    'Reviewer':('Reviewer identity','Prüfer:in'),
    'Select':('Selected','Ausgewählt'),
    'ReadError':('Reference unavailable','Referenz nicht verfügbar'),
    'PickRun':('Choose run / refresh','Run wählen / aktualisieren'),
    'Disposition':('Decision','Entscheidung'),
    'All':('Show entire inventory','Gesamten Zeichensatz anzeigen'),
    'Six':('Show six at a time','Sechs Zeichen anzeigen'),
    'Missing':('No verified image','Kein verifiziertes Bild'),
    'Confirm':('Check the decisions for each inventory before confirming.','Prüfe die Entscheidung für jedes Inventar vor dem Bestätigen.'),
}


class Guided(W.QWidget):
    PAGE=6
    def __init__(self,owner):
        super().__init__(owner)
        self.owner=owner;self.offset=0;self.identity=None;self.scheme=None
        self.context=False;self.tiles=[];self.static=[];self.show_all=False
        layout=W.QVBoxLayout(self)
        header=W.QHBoxLayout();title=self.label('Title');f=title.font();f.setPointSize(18);f.setBold(True);title.setFont(f)
        header.addWidget(title);header.addStretch(1);header.addWidget(self.button('Expert',lambda:owner.navigate('Review')))
        header.addWidget(self.button('PickRun',lambda:owner.navigate('Review')))
        layout.addLayout(header)
        self.progress=W.QLabel();layout.addWidget(self.progress)
        split=W.QSplitter();layout.addWidget(split,1)
        left=W.QWidget();ll=W.QVBoxLayout(left);ll.addWidget(self.label('Original'))
        self.original=W.QLabel();self.original.setAlignment(C.Qt.AlignmentFlag.AlignCenter);self.original.setMinimumSize(160,100);ll.addWidget(self.original,1)
        self.context_button=self.button('Context',self.toggle_context);ll.addWidget(self.context_button)
        self.note=W.QLabel();self.note.setWordWrap(True);ll.addWidget(self.note)
        right=W.QWidget();rl=W.QVBoxLayout(right);rl.addWidget(self.label('Prompt'))
        self.scheme_box=W.QComboBox();self.scheme_box.currentTextChanged.connect(self.change_scheme);rl.addWidget(self.scheme_box)
        self.catalog_note=W.QLabel();self.catalog_note.setWordWrap(True);rl.addWidget(self.catalog_note)
        self.all_button=self.button('All',self.toggle_all);rl.addWidget(self.all_button)
        self.scroll=W.QScrollArea();self.scroll.setWidgetResizable(True);self.scroll.setHorizontalScrollBarPolicy(C.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.grid_widget=W.QWidget();self.grid=W.QGridLayout(self.grid_widget);self.scroll.setWidget(self.grid_widget);rl.addWidget(self.scroll,1)
        paging=W.QHBoxLayout();self.prev=self.button('Prev',lambda:self.step(-1));self.next=self.button('Next',lambda:self.step(1));paging.addWidget(self.prev);paging.addWidget(self.next);rl.addLayout(paging)
        self.unknown=self.button('Unknown',self.mark_unknown);rl.addWidget(self.unknown)
        split.addWidget(left);split.addWidget(right);split.setStretchFactor(0,1);split.setStretchFactor(1,2);split.setSizes([350,650])
        self.decisions=W.QLabel();self.decisions.setWordWrap(True);layout.addWidget(self.decisions)
        dispositions=W.QHBoxLayout()
        self.later=self.button('Later',lambda:self.set_kind('deferred'));self.not_sign=self.button('NotSign',lambda:self.set_kind('false_positive'));self.compound=self.button('Compound',lambda:self.set_kind('compound'))
        for b in (self.later,self.not_sign,self.compound):b.setCheckable(True);dispositions.addWidget(b)
        layout.addLayout(dispositions)
        footer=W.QHBoxLayout();footer.addWidget(self.label('Reviewer'));self.reviewer=W.QLineEdit();self.reviewer.setMaxLength(128)
        self.reviewer.textChanged.connect(self.reviewer_changed);footer.addWidget(self.reviewer,1)
        self.draft=self.button('Draft',lambda:owner.save_decision(False));self.submit=self.button('Submit',lambda:owner.save_decision(True));footer.addWidget(self.draft);footer.addWidget(self.submit);layout.addLayout(footer)
        self.retranslate();self.sync()

    def text(self,key):
        return TEXT[key][1 if self.owner.config['language']=='de' else 0]
    def label(self,key):
        w=W.QLabel(self.text(key));self.static.append((w,key));return w
    def button(self,key,fn):
        w=W.QPushButton(self.text(key));w.setMinimumHeight(32);w.clicked.connect(lambda checked=False:fn());self.static.append((w,key));return w
    def retranslate(self):
        for w,key in self.static:w.setText(self.text(key))
        self.context_button.setText(self.text('Crop' if self.context else 'Context'))
        self.note.setText(self.text('UnknownNote'));self.all_button.setText(self.text('Six' if self.show_all else 'All'));self.update_decisions()
    def reviewer_changed(self,text):
        self.owner.reviewer.setText(text);self.update_decisions()
    def sync(self):
        o=self.owner;item=o.item
        identity=(item['run_id'],item['id'],item['revision']) if item and o.crop is not None else None
        if identity!=self.identity:
            self.identity=identity;self.offset=0;self.context=False;self.scheme=None
            self.clear_tiles();self.original.clear()
        self.reviewer.blockSignals(True);self.reviewer.setText(o.reviewer.text());self.reviewer.blockSignals(False)
        self.scheme_box.blockSignals(True);self.scheme_box.clear();self.scheme_box.addItems(list(o.maps) if identity else [])
        if self.scheme in o.maps:self.scheme_box.setCurrentText(self.scheme)
        self.scheme_box.blockSignals(False);self.scheme=self.scheme_box.currentText()
        self.progress.setText(f"{self.text('Page')} {item['page']} · {o.offset+o.index+1} · Rev. {item['revision']}" if identity else self.text('NoCandidate'))
        self.context_button.setText(self.text('Crop' if self.context else 'Context'));self.draw_original();self.update_decisions()
    def draw_original(self):
        if self.identity is None or self.owner.crop is None:self.original.clear();return
        im,box=self.owner.crop
        if self.context:
            from PIL import ImageDraw
            im=im.copy();ImageDraw.Draw(im).rectangle((box[0],box[1],box[2]-1,box[3]-1),outline='#00bca5',width=2)
        else:im=im.crop(box)
        im=im.convert('RGB');q=G.QImage(im.tobytes(),im.width,im.height,im.width*3,G.QImage.Format.Format_RGB888).copy()
        self.original.setPixmap(G.QPixmap.fromImage(q).scaled(max(160,self.original.width()-12),max(100,self.original.height()-12),C.Qt.AspectRatioMode.KeepAspectRatio,C.Qt.TransformationMode.FastTransformation))
    def resizeEvent(self,event):
        super().resizeEvent(event);self.draw_original()
    def toggle_context(self):
        self.context=not self.context;self.context_button.setText(self.text('Crop' if self.context else 'Context'));self.draw_original()
    def clear_tiles(self):
        while self.grid.count():
            w=self.grid.takeAt(0).widget()
            if w:w.deleteLater()
        self.tiles=[]
    def change_scheme(self,scheme):
        if scheme!=self.scheme:self.scheme=scheme;self.offset=0
        self.load_tiles()
    def step(self,delta):
        if self.owner.task is not None:return
        self.offset=max(0,self.offset+delta*self.PAGE);self.load_tiles()
    def toggle_all(self):
        if self.owner.task is not None:return
        self.show_all=not self.show_all;self.offset=0;self.all_button.setText(self.text('Six' if self.show_all else 'All'));self.load_tiles()
    def load_tiles(self):
        o=self.owner
        if o.task is not None:return
        self.clear_tiles()
        entry=o.catalog.get(self.scheme,{})
        available=entry.get('entries',{})
        inventory=o.queue['inventory'].get(self.scheme,[]) if self.identity else []
        labels=list(inventory) if self.show_all else [label for label in inventory if label in available]
        self.total=len(labels);self.offset=min(self.offset,max(0,((len(labels)-1)//self.PAGE)*self.PAGE))
        self.catalog_note.setText((self.text('Preview') if entry.get('preview',True) else str(entry.get('coverage',''))) if any(n in available for n in inventory) else self.text('NoSamples'))
        self.prev.setEnabled(False);self.next.setEnabled(False)
        if not labels:self.update_decisions();return
        self.catalog_note.setText(self.catalog_note.text()+f' · {sum(n in available for n in inventory)}/{len(inventory)}')
        page=labels if self.show_all else labels[self.offset:self.offset+self.PAGE];identity=self.identity;scheme=self.scheme
        def read():
            result=[]
            for label in page:
                if label not in available:result.append((label,None,None));continue
                ref,source=available[label][0]
                try:result.append((label,source,o.api.reference_image(ref)))
                except Exception:result.append((label,source,None))
            return result
        def loaded(rows):
            if self.identity!=identity or self.scheme!=scheme:return
            for i,(label,source,im) in enumerate(rows):
                b=W.QToolButton();b.setToolButtonStyle(C.Qt.ToolButtonStyle.ToolButtonTextUnderIcon);b.setText(label);b.setCheckable(True)
                b.setSizePolicy(W.QSizePolicy.Policy.Expanding,W.QSizePolicy.Policy.Expanding);b.setMinimumSize(85,90 if self.show_all else 65);b.setToolTip(source or self.text('Missing'));b.setAccessibleName(label+' · '+(source or self.text('Missing')))
                if im is not None:
                    q=G.QImage(im.tobytes(),im.width,im.height,im.width*3,G.QImage.Format.Format_RGB888).copy()
                    b.setIcon(G.QIcon(G.QPixmap.fromImage(q)));b.setIconSize(C.QSize(112,70));b.clicked.connect(lambda checked=False,n=label:self.choose(n))
                else:b.setText(label+'\n'+self.text('Missing' if source is None else 'ReadError'));b.setEnabled(False)
                self.grid.addWidget(b,i//3,i%3);self.tiles.append((label,b,im is not None))
            self.update_decisions()
        o.work(read,loaded)
    def choose(self,label):
        o=self.owner
        if o.task is not None or self.scheme not in o.maps:return
        if not any(n==label and valid for n,_,valid in self.tiles):return
        state,combo=o.maps[self.scheme];index=combo.findData(label)
        if index<0:return
        o.kind.set_token('glyph');combo.setCurrentIndex(index);state.set_token('mapped');self.update_decisions()
    def mark_unknown(self):
        o=self.owner
        if o.task is not None or self.scheme not in o.maps:return
        o.kind.set_token('glyph');state,combo=o.maps[self.scheme];combo.setCurrentIndex(0);state.set_token('unknown');self.update_decisions()
    def set_kind(self,kind):
        if self.owner.task is not None or self.identity is None:return
        self.owner.kind.set_token(kind);self.update_decisions()
    def update_decisions(self):
        o=self.owner;kind=o.kind.token();ready=self.identity is not None and o.task is None
        complete=ready and bool(o.reviewer.text().strip()) and (kind!='glyph' or all(s.token() in ('unknown','absent') or (s.token()=='mapped' and l.currentData() is not None) for s,l in o.maps.values()))
        self.decisions.setText(self.text('Disposition')+': '+(self.text({'deferred':'Later','false_positive':'NotSign','compound':'Compound'}[kind]) if kind!='glyph' else ' · '.join(n+': '+(str(l.currentData()) if s.token()=='mapped' else self.text('Unknown') if s.token()=='unknown' else self.text('Incomplete') if s.token()=='unreviewed' else self.text('Absent')) for n,(s,l) in o.maps.items()))+'\n'+self.text('Confirm'))
        for b,k in ((self.later,'deferred'),(self.not_sign,'false_positive'),(self.compound,'compound')):b.setChecked(kind==k);b.setEnabled(ready)
        for label,b,valid in self.tiles:
            b.setEnabled(ready and valid)
            b.setChecked(kind=='glyph' and self.scheme in o.maps and o.maps[self.scheme][0].token()=='mapped' and o.maps[self.scheme][1].currentData()==label)
        self.unknown.setEnabled(ready and self.scheme in o.maps);self.scheme_box.setEnabled(ready);self.reviewer.setEnabled(ready)
        self.all_button.setEnabled(ready);self.prev.setVisible(not self.show_all);self.next.setVisible(not self.show_all)
        self.prev.setEnabled(ready and not self.show_all and self.offset>0);self.next.setEnabled(ready and not self.show_all and self.offset+self.PAGE<getattr(self,'total',0))
        self.draft.setEnabled(bool(complete));self.submit.setEnabled(bool(complete and o.config['interpreter'] and o.queue['control'] in ('BLOCKED','PAUSED')))
