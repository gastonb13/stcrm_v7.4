"""PDF Bon de Livraison - canvas ReportLab pur"""
import io, json

def generate_bl_pdf(transfert_id: int, db) -> bytes:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors

    from app.models.inventory import Transfert, Serie, Produit, Lot, Depot
    from app.models.user import User
    from app.models.client import Client
    from app.models.settings import CompanySettings

    t = db.query(Transfert).filter(Transfert.id == transfert_id).first()
    if not t: raise ValueError(f"Transfert {transfert_id} introuvable")

    # Détecter direction compatible ancien ET nouveau schéma
    direction = ""
    if t.direction:
        direction = str(t.direction)
    elif t.sens:
        sens = str(t.sens.value if hasattr(t.sens,"value") else t.sens)
        direction = "entrepot_to_commercial" if "entrepot" in sens else "commercial_to_pos"
    else:
        direction = "entrepot_to_commercial"

    is_comm = "entrepot" in direction
    dir_lbl = "Entrepôt → Commercial" if is_comm else "Commercial → POS"

    company = db.query(CompanySettings).first()
    def gs(o,a,d=""): 
        try: v=getattr(o,a,None); return str(v) if v is not None else d
        except: return d
    co_name   = gs(company,"company_name","Mon Entreprise")
    co_addr   = gs(company,"company_address"); co_phone=gs(company,"company_phone")
    co_email  = gs(company,"company_email");   co_tax  =gs(company,"tax_number")
    currency  = gs(company,"currency","TND")
    bl_footer = gs(company,"transfert_footer") or "Document officiel — STCRM v7.4"
    show_prix = bool(getattr(company,"show_prices_on_bl",False)) if company else False

    produit = db.query(Produit).filter(Produit.id==t.produit_id).first() if t.produit_id else None
    lot     = db.query(Lot).filter(Lot.id==t.lot_id).first() if t.lot_id else None
    dep_id  = t.depot_id or (lot.depot_id if lot else None)
    depot   = db.query(Depot).filter(Depot.id==dep_id).first() if dep_id else None

    from_id   = t.from_user_id or t.expediteur_id
    from_user = db.query(User).filter(User.id==from_id).first() if from_id else None
    to_uid    = t.to_user_id or t.destinataire_commercial_id
    to_cid    = t.to_client_id or t.destinataire_client_id
    to_user   = db.query(User).filter(User.id==to_uid).first() if to_uid else None
    to_client = db.query(Client).filter(Client.id==to_cid).first() if to_cid else None

    # Charger séries (series_ids CSV ou series JSON)
    series = []
    if t.series_ids:
        try:
            ids = [int(x.strip()) for x in str(t.series_ids).split(",") if x.strip().isdigit()]
            if ids: series = db.query(Serie).filter(Serie.id.in_(ids)).all()
        except: pass
    if not series and t.series:
        try:
            nums = json.loads(str(t.series))
            if isinstance(nums,list) and nums:
                series = db.query(Serie).filter(Serie.numero.in_(nums)).all()
        except: pass

    prix_unit = None
    if show_prix and produit:
        v = produit.prix_vente or produit.prix_unitaire
        if v is not None: prix_unit = float(v)

    C_WHITE = colors.white; C_DARK=colors.HexColor("#1e293b"); C_GRAY=colors.HexColor("#64748b")
    C_BORD  = colors.HexColor("#e2e8f0"); C_LIGHT=colors.HexColor("#f8fafc")
    C_PURP  = colors.HexColor("#7c3aed"); C_ORAN=colors.HexColor("#ea580c")
    C_DIR   = C_PURP if is_comm else C_ORAN

    buf=io.BytesIO(); W,H=A4
    c=canvas.Canvas(buf,pagesize=A4)
    L=15*mm; R=W-15*mm; CW=R-L

    # ── HEADER ──────────────────────────────────────────────
    c.setFillColor(C_DIR); c.rect(0,H-28*mm,W,28*mm,fill=1,stroke=0)
    c.setFillColor(C_WHITE)
    c.setFont("Helvetica-Bold",15); c.drawString(L,H-11*mm,co_name)
    info=" | ".join([x for x in [co_addr,f"Tél:{co_phone}" if co_phone else "",f"{co_email}" if co_email else ""] if x])
    c.setFont("Helvetica",7.5); c.drawString(L,H-17*mm,info[:80])
    c.setFont("Helvetica-Bold",13); c.drawRightString(R,H-11*mm,"BON DE LIVRAISON")
    c.setFont("Helvetica-Bold",10); c.drawRightString(R,H-19*mm,str(t.numero))
    bw=50*mm; c.setFillColor(colors.HexColor("#ffffff33"))
    c.roundRect(L,H-27*mm,bw,7*mm,2*mm,fill=1,stroke=0)
    c.setFillColor(C_WHITE); c.setFont("Helvetica-Bold",8)
    c.drawCentredString(L+bw/2,H-24*mm,dir_lbl)
    y=H-34*mm

    # ── BOXES ────────────────────────────────────────────────
    BH=30*mm; BW=CW/3-2*mm
    def draw_box(bx,by,bw_,bh_,title,lines,tc):
        c.setFillColor(C_LIGHT); c.setStrokeColor(C_BORD)
        c.roundRect(bx,by-bh_,bw_,bh_,2*mm,fill=1,stroke=1)
        c.setFillColor(tc); c.roundRect(bx,by-8*mm,bw_,8*mm,2*mm,fill=1,stroke=0)
        c.rect(bx,by-8*mm,bw_,4*mm,fill=1,stroke=0)
        c.setFillColor(C_WHITE); c.setFont("Helvetica-Bold",8)
        c.drawCentredString(bx+bw_/2,by-5.5*mm,title)
        ly=by-11*mm; c.setFont("Helvetica",7.5); c.setFillColor(C_DARK)
        for line in [l for l in lines if l]:
            if ly>by-bh_+2*mm: c.drawString(bx+3*mm,ly,str(line)[:36]); ly-=4*mm

    src = [f"Dépôt: {depot.nom}" if depot else "Entrepôt principal"]
    if from_user: src.append(f"Expéditeur: {from_user.full_name}")
    dst = []
    if to_user:   dst+=[f"Commercial: {to_user.full_name}", to_user.email or ""]
    if to_client:
        n=to_client.nom_pos or to_client.nom or f"POS #{to_client.id}"
        dst+=[f"POS: {n}", to_client.adresse or "", f"Tél: {to_client.telephone}" if to_client.telephone else ""]
    if not dst: dst=["---"]
    det=[f"Date: {t.date_transfert}", f"Produit: {produit.nom if produit else 'N/A'}"]
    if produit and produit.reference: det.append(f"Réf: {produit.reference}")
    if lot: det.append(f"Lot: {lot.kit_debut}→{lot.kit_fin}")
    det.append(f"Quantité: {t.quantite} série(s)")

    draw_box(L,           y,BW,BH,"SOURCE",      src, C_PURP)
    draw_box(L+CW/3+1*mm, y,BW,BH,"DESTINATION", dst, C_ORAN)
    draw_box(L+2*CW/3+2*mm,y,BW,BH,"DÉTAILS",   det, C_DIR)
    y-=BH+8*mm

    # ── TABLE SÉRIES ─────────────────────────────────────────
    c.setFont("Helvetica-Bold",9); c.setFillColor(C_DARK)
    c.drawString(L,y,f"Détail des séries ({len(series)} élément(s))")
    y-=6*mm

    if series:
        hp = prix_unit is not None
        cols=[(L,10*mm,"#"),(L+10*mm,90*mm if hp else 115*mm,"Numéro de série"),
              (L+(100*mm if hp else 125*mm),40*mm,"Statut")]
        if hp: cols.append((L+140*mm,CW-140*mm,"Prix"))
        rh=6.5*mm
        c.setFillColor(C_DIR); c.rect(L,y-rh,CW,rh,fill=1,stroke=0)
        c.setFillColor(C_WHITE); c.setFont("Helvetica-Bold",8)
        for x_,w_,h_ in cols: c.drawString(x_+2*mm,y-rh/2-1.5*mm,h_)
        y-=rh; c.setFont("Helvetica",8)
        for idx,sr in enumerate(series):
            if y-6*mm<25*mm: c.showPage(); y=H-20*mm
            bg=C_LIGHT if idx%2==0 else C_WHITE
            c.setFillColor(bg); c.rect(L,y-6*mm,CW,6*mm,fill=1,stroke=0)
            c.setStrokeColor(C_BORD); c.line(L,y-6*mm,R,y-6*mm)
            statut_s=str(sr.statut.value if hasattr(sr.statut,"value") else sr.statut)
            c.setFillColor(C_DARK)
            c.drawString(L+2*mm,y-4.2*mm,str(idx+1))
            c.setFont("Helvetica-Bold",8); c.drawString(L+10*mm+2*mm,y-4.2*mm,sr.numero)
            c.setFont("Helvetica",8); c.setFillColor(C_GRAY)
            c.drawString(L+(100*mm if hp else 125*mm)+2*mm,y-4.2*mm,statut_s.upper())
            if hp:
                c.setFillColor(C_DARK)
                c.drawRightString(R-2*mm,y-4.2*mm,f"{prix_unit:.3f} {currency}")
            y-=6*mm
        c.setStrokeColor(C_BORD); c.line(L,y,R,y); y-=4*mm
        if hp:
            c.setFont("Helvetica-Bold",9); c.setFillColor(C_DIR)
            c.drawRightString(R,y-3*mm,f"Total: {prix_unit*len(series):.3f} {currency}")
            y-=8*mm
    else:
        c.setFont("Helvetica",8); c.setFillColor(C_GRAY)
        c.drawString(L,y,f"Transfert de {t.quantite} série(s) — détail non disponible"); y-=8*mm
    y-=5*mm

    # ── SIGNATURES ───────────────────────────────────────────
    sh=24*mm; sw=CW/2-3*mm
    c.setFillColor(C_LIGHT); c.setStrokeColor(C_BORD)
    c.rect(L,y-sh,sw,sh,fill=1,stroke=1); c.rect(L+sw+6*mm,y-sh,sw,sh,fill=1,stroke=1)
    fn=from_user.full_name if from_user else "_______________"
    tn=(to_user.full_name if to_user else (to_client.nom_pos or to_client.nom if to_client else "_______________"))
    c.setFont("Helvetica-Bold",8); c.setFillColor(C_GRAY)
    c.drawString(L+3*mm,y-5*mm,"Signature expéditeur:"); c.drawString(L+sw+9*mm,y-5*mm,"Signature récepteur:")
    c.setFont("Helvetica",8); c.setFillColor(C_DARK)
    c.drawString(L+3*mm,y-10*mm,fn); c.drawString(L+sw+9*mm,y-10*mm,tn)
    c.setStrokeColor(C_BORD)
    c.line(L+3*mm,y-19*mm,L+sw-3*mm,y-19*mm); c.line(L+sw+9*mm,y-19*mm,L+2*sw+3*mm,y-19*mm)
    y-=sh+4*mm

    # ── FOOTER ───────────────────────────────────────────────
    c.setStrokeColor(C_BORD); c.line(L,20*mm,R,20*mm)
    c.setFont("Helvetica",7); c.setFillColor(C_GRAY)
    c.drawCentredString(W/2,14*mm,bl_footer.replace("\n"," ").strip()[:120])
    c.drawCentredString(W/2,10*mm,f"STCRM v7.4 — {t.numero} — {t.date_transfert}")
    c.save(); buf.seek(0); return buf.read()
