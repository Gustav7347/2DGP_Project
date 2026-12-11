"""Procedural combat effects (v2): sparks, ink droplets, impact flashes, parry shockwaves, slash arcs, dust.

Everything is drawn with vertex-coloured triangles through `mesh(points, indices)` (screen x, y-up, colour
RGBA), so effects stay crisp at any size and share one look. Spawning is driven by the game's effect
records: `spawn(record)` is called once per record; `update(dt)` / `draw(mesh, camera)` run every frame.
World coordinates are used for particles so they stay put while the camera moves.
"""
import math,random

WHITE=(255,250,240)
STEEL=(196,222,255)
SPARK=(255,224,160)
EMBER=(255,170,90)
INK=(96,22,28)
DUST=(150,146,150)


class Particle:
    __slots__=('x','y','vx','vy','life','max_life','kind','color','size','grav','drag','grow','alpha')

    def __init__(self,x,y,vx,vy,life,kind,color,size,grav=0.,drag=1.,grow=0.,alpha=255):
        self.x,self.y,self.vx,self.vy=x,y,vx,vy
        self.life=self.max_life=life
        self.kind,self.color,self.size=kind,color,size
        self.grav,self.drag,self.grow,self.alpha=grav,drag,grow,alpha


class Shape:
    """A timed vector shape: flash disc, shock ring, slash arc, cut line."""
    __slots__=('kind','x','y','life','max_life','data')

    def __init__(self,kind,x,y,life,**data):
        self.kind,self.x,self.y,self.life,self.max_life,self.data=kind,x,y,life,life,data


class Effects:
    def __init__(self,seed=7):
        self.particles=[];self.shapes=[];self.overlay=[];self.rng=random.Random(seed)
        # effects whose flash/arc is drawn by hand-painted art (render.ArtFx); only the particles stay procedural
        self.art=set()

    # ---- spawning ------------------------------------------------------------------------------------
    def spawn(self,e):
        kind=e['kind'];x,y=e['x'],e['y'];face=e.get('facing',1) or 1
        big=bool(e.get('finisher') or e.get('enhanced'))
        if kind=='hit':self.hit(x,y,face,big,e.get('combo'))
        elif kind=='hurt':self.hurt(x,y,face)
        # parry is spawned by the renderer at the blade contact point
        elif kind=='brace':self.parry(x,y,face,strong=False,scale=.6)
        elif kind=='land':self.dust(x,y,e.get('power',1.))

    def hit(self,x,y,face,big=False,combo=None):
        r=self.rng;k=1.35 if big else 1.
        art='hit' in self.art
        if not art:self.shapes.append(Shape('flash',x,y,.09,radius=40*k,color=WHITE,edge=SPARK))
        # the cut mark follows the swing: 1st falls, 2nd rises, 3rd sweeps flat; unknown sources stay random
        tilt=math.radians({0:-34,1:32,2:-6}.get(combo,r.uniform(-38,-18))+r.uniform(-5,5))
        if not art:self.shapes.append(Shape('cut',x,y,.13,angle=tilt if face>0 else math.pi-tilt,length=150*k,width=5*k))
        for _ in range(int(13*k)):
            a=math.radians(r.uniform(-55,45));s=r.uniform(380,820)*k
            self.particles.append(Particle(x,y,face*math.cos(a)*s,math.sin(a)*s,r.uniform(.16,.30),'streak',
                                           r.choice((WHITE,SPARK,SPARK,EMBER)),r.uniform(1.6,2.6),grav=900,drag=.90))
        for _ in range(int(9*k)):
            a=math.radians(r.uniform(-30,70));s=r.uniform(140,380)
            self.particles.append(Particle(x,y,face*math.cos(a)*s,math.sin(a)*s,r.uniform(.30,.50),'drop',INK,
                                           r.uniform(2.,4.2),grav=1500,drag=.97,alpha=230))

    def hurt(self,x,y,face):
        r=self.rng
        self.shapes.append(Shape('flash',x,y,.10,radius=46,color=(255,120,110),edge=(150,20,30)))
        for _ in range(12):
            a=math.radians(r.uniform(-40,80));s=r.uniform(160,430)
            self.particles.append(Particle(x,y,face*math.cos(a)*s,math.sin(a)*s,r.uniform(.3,.55),'drop',(130,18,24),
                                           r.uniform(2.,4.5),grav=1500,drag=.97,alpha=235))

    def parry(self,x,y,face,strong=True,scale=1.):
        """Perfect parry: big white flash, full shock ring, screen flash. Plain block: small, quick, no ring."""
        r=self.rng;k=scale*(1.15 if strong else .6)
        art=strong and 'parry' in self.art
        if not art:self.shapes.append(Shape('flash',x,y,.08 if strong else .06,radius=54*k,color=WHITE,edge=STEEL if strong else (150,160,175)))
        if strong:
            if not art:self.shapes.append(Shape('ring',x,y,.24,radius=78*k,width=4*k,color=STEEL))
            self.shapes.append(Shape('screen',x,y,.06,alpha=34))
        for _ in range(int(24*k)):
            a=math.radians(r.uniform(-20,200));s=r.uniform(520,1180)*k
            self.particles.append(Particle(x,y,math.cos(a)*s,math.sin(a)*s,r.uniform(.12,.26),'streak',
                                           r.choice((WHITE,WHITE,STEEL,SPARK)),r.uniform(1.4,2.4),grav=1300,drag=.88))

    def dust(self,x,y,power=1.):
        r=self.rng;n=int(4+5*min(1.5,power))
        for i in range(n):
            side=-1 if i%2 else 1;s=r.uniform(50,150)*(.6+.4*power)
            self.particles.append(Particle(x+side*r.uniform(4,18),y+r.uniform(2,8),side*s,r.uniform(8,40),
                                           r.uniform(.30,.50),'puff',DUST,r.uniform(5,8),drag=.86,grow=34,alpha=70))

    def slash(self,x,y,face,combo=0,angle=0.,scale=1.,color=None,life=.22):
        """Crescent following the cut: combo 0 falls, 1 rises, 2 is a wide flat sweep."""
        start,end={0:(118,-32),1:(-48,92),2:(150,-12)}.get(combo,(118,-32))
        self.shapes.append(Shape('arc',x,y,life,face=face,start=math.radians(start),end=math.radians(end),
                                 radius=(92 if combo==2 else 80)*scale,width=(17 if combo==2 else 14)*scale,
                                 angle=angle,color=color))

    def burst(self,x,y,color,scale=1.,ring=True,sparks=18,up=False):
        """Coloured impact for powers (fall edge, seal, prism rain): flash, ring and sparks in one hue."""
        r=self.rng
        self.shapes.append(Shape('flash',x,y,.10,radius=44*scale,color=WHITE,edge=color))
        if ring:self.shapes.append(Shape('ring',x,y,.28,radius=86*scale,width=4*scale,color=color))
        for _ in range(int(sparks*scale)):
            a=math.radians(r.uniform(10,170) if up else r.uniform(0,360));s=r.uniform(300,800)*scale
            self.particles.append(Particle(x,y,math.cos(a)*s,math.sin(a)*s,r.uniform(.18,.34),'streak',
                                           r.choice((WHITE,color,color)),r.uniform(1.5,2.5),grav=1100,drag=.9))

    def ground_wave(self,x,y,color,reach=135.,life=.30):
        """Two low arcs running out along the floor (stomp) plus dust."""
        for face in (-1,1):
            self.shapes.append(Shape('arc',x+face*reach*.35,y+16,life,face=face,start=math.radians(160),end=math.radians(20),
                                     radius=reach*.45,width=12,angle=0.,color=color))
        self.dust(x,y,1.2)

    def thrust(self,x,y,face,angle=0.,color=None,length=150.,life=.18):
        self.shapes.append(Shape('stab',x,y,life,face=face,angle=angle,length=length,color=color or STEEL))

    def phase(self,x,y):
        """Boss phase change: a dark ink ring with embers rising off it."""
        r=self.rng
        self.shapes.append(Shape('ring',x,y+90,.7,radius=210,width=10,color=(150,30,40)))
        self.shapes.append(Shape('flash',x,y+90,.18,radius=90,color=(255,210,190),edge=(150,30,40)))
        for _ in range(40):
            a=math.radians(r.uniform(0,360));s=r.uniform(80,260)
            self.particles.append(Particle(x+math.cos(a)*40,y+90+math.sin(a)*60,math.cos(a)*s,abs(math.sin(a))*s+60,
                                           r.uniform(.5,.9),'drop',(120,20,30),r.uniform(2.,4.),grav=-80,drag=.95,alpha=220))

    # ---- simulation ----------------------------------------------------------------------------------
    def update(self,dt):
        alive=[]
        for p in self.particles:
            p.life-=dt
            if p.life<=0:continue
            p.vy-=p.grav*dt;d=p.drag**(dt*60);p.vx*=d;p.vy*=d
            p.x+=p.vx*dt;p.y+=p.vy*dt;p.size+=p.grow*dt;alive.append(p)
        self.particles=alive[-600:]
        for s in self.shapes:s.life-=dt
        self.shapes=[s for s in self.shapes if s.life>0]

    def clear(self):self.particles.clear();self.shapes.clear()

    # ---- drawing -------------------------------------------------------------------------------------
    def draw(self,mesh,camera,screen=None,additive=None):
        """Ink/dust blend normally; light (flashes, sparks, arcs) is added on top when `additive(on)` exists."""
        self._draw_particles(mesh,camera,('drop','puff'))
        if additive:additive(True)
        for s in self.shapes:
            t=1-s.life/s.max_life;x=s.x-camera
            getattr(self,'_'+s.kind)(mesh,s,x,s.y,t,screen)
        self._draw_particles(mesh,camera,('streak',))
        for fn in self.overlay:fn()
        self.overlay.clear()
        if additive:additive(False)

    def _draw_particles(self,mesh,camera,kinds):
        for p in self.particles:
            if p.kind not in kinds:continue
            t=1-p.life/p.max_life;x=p.x-camera
            a=round(p.alpha*(1-t)**(.6 if p.kind=='streak' else 1.2))
            if p.kind=='streak':
                sp=math.hypot(p.vx,p.vy) or 1.;ux,uy=p.vx/sp,p.vy/sp;ln=min(34.,sp*.032)+3
                nx,ny=-uy*p.size,ux*p.size
                tail=(x-ux*ln,p.y-uy*ln)
                mesh([(x+nx,p.y+ny,(*p.color,a)),(x-nx,p.y-ny,(*p.color,a)),(x+ux*p.size,p.y+uy*p.size,(*p.color,a)),
                      (*tail,(*p.color,0))],(0,1,2,0,1,3))
            else:
                _disc(mesh,x,p.y,p.size,(*p.color,a),(*p.color,a if p.kind=='drop' else 0),8)

    # shapes
    def _flash(self,mesh,s,x,y,t,screen):
        r=s.data['radius']*(.55+.65*t);a=round(255*(1-t)**1.5)
        _disc(mesh,x,y,r,(*s.data['color'],a),(*s.data['edge'],0),20)
        # four-point glint
        ln=r*1.9;w=r*.16
        for ang in (0,math.pi/2):
            c,sn=math.cos(ang),math.sin(ang)
            mesh([(x-c*ln,y-sn*ln,(*s.data['color'],0)),(x-sn*w,y+c*w,(*s.data['color'],a)),(x+c*ln,y+sn*ln,(*s.data['color'],0)),
                  (x+sn*w,y-c*w,(*s.data['color'],a))],(0,1,2,0,2,3))

    def _ring(self,mesh,s,x,y,t,screen):
        r=s.data['radius']*(.2+.8*(1-(1-t)**2));w=s.data['width']*(1-t)+1;a=round(220*(1-t))
        n=28;pts=[];idx=[]
        for i in range(n+1):
            ang=i/n*math.tau;c,sn=math.cos(ang),math.sin(ang)
            pts+=[(x+c*(r-w),y+sn*(r-w),(*s.data['color'],0)),(x+c*r,y+sn*r,(*s.data['color'],a)),(x+c*(r+w),y+sn*(r+w),(*s.data['color'],0))]
        for i in range(n):
            b=i*3;idx+=[b,b+1,b+3,b+1,b+4,b+3,b+1,b+2,b+4,b+2,b+5,b+4]
        mesh(pts,idx)

    def _screen(self,mesh,s,x,y,t,screen):
        if screen:screen(round(s.data['alpha']*(1-t)))

    def _cut(self,mesh,s,x,y,t,screen):
        grow=min(1.,t/.25);a=round(255*(1-t));ln=s.data['length']*grow/2;w=s.data['width']*(1-t*.6)
        c,sn=math.cos(s.data['angle']),math.sin(s.data['angle']);nx,ny=-sn*w,c*w
        mesh([(x-c*ln,y-sn*ln,(*WHITE,0)),(x+nx,y+ny,(*WHITE,a)),(x+c*ln,y+sn*ln,(*WHITE,0)),(x-nx,y-ny,(*SPARK,a))],(0,1,2,0,2,3))

    def _stab(self,mesh,s,x,y,t,screen):
        d=s.data;reach=d['length']*min(1.,t/.2);a=round(250*(1-t)**1.3);w=7*(1-t*.5)
        c,sn=math.cos(d['angle']),math.sin(d['angle'])
        ux,uy=d['face']*c,sn;nx,ny=-uy*w,ux*w
        tail=(x+ux*reach*.15,y+uy*reach*.15);tip=(x+ux*reach,y+uy*reach)
        mesh([(*tail,(*d['color'],0)),(tail[0]+nx,tail[1]+ny,(*d['color'],a)),(*tip,(*WHITE,a)),(tail[0]-nx,tail[1]-ny,(*d['color'],a))],
             (0,1,2,0,2,3))

    def _arc(self,mesh,s,x,y,t,screen):
        d=s.data;face=d['face'];n=18
        head=min(1.,t/.30)                      # the leading edge sweeps in the first 30% of the life
        tail=max(0.,(t-.30)/.70)                # then the trail catches up and the arc thins out
        a0=d['start']+(d['end']-d['start'])*tail;a1=d['start']+(d['end']-d['start'])*head
        if a1==a0:return
        core=d['color'] or WHITE;rim=d['color'] or STEEL
        alpha=round(250*(1-tail**1.4))
        ca,sa=math.cos(d['angle']),math.sin(d['angle'])
        def P(ang,rad):
            px,py=math.cos(ang)*rad,math.sin(ang)*rad
            px,py=px*ca-py*sa,px*sa+py*ca
            return x+face*px,y+py
        pts=[];idx=[]
        for i in range(n+1):
            u=i/n;ang=a0+(a1-a0)*u
            taper=math.sin(math.pi*min(1.,u*1.15))**.7   # thick near the leading edge, thin at the tail
            w=d['width']*taper*(.4+.6*u)
            outer=P(ang,d['radius']+w*.35);mid=P(ang,d['radius']);inner=P(ang,d['radius']-w)
            k=round(alpha*(.25+.75*u))
            pts+=[(*outer,(*core,0)),(*mid,(*core,k)),(*inner,(*rim,0))]
        for i in range(n):
            b=i*3;idx+=[b,b+1,b+3,b+1,b+4,b+3,b+1,b+2,b+4,b+2,b+5,b+4]
        mesh(pts,idx)


def crescent(mesh,x,y,radius,face,color,alpha,angle=0.,thickness=.32):
    """Immediate-mode crescent (a flying sword wave): bright leading edge, hollow back."""
    n=16;pts=[];idx=[];ca,sa=math.cos(angle),math.sin(angle)
    for i in range(n+1):
        u=i/n;ang=math.radians(-70+140*u);w=radius*thickness*math.sin(math.pi*u)
        for rad,k in ((radius,1.),(radius-w,0.)):
            px,py=math.cos(ang)*rad,math.sin(ang)*rad*1.15
            px,py=px*ca-py*sa,px*sa+py*ca
            pts.append((x+face*px,y+py,(*(WHITE if k else color),round(alpha*(1. if k else .15)))))
    for i in range(n):
        b=i*2;idx+=[b,b+1,b+2,b+1,b+3,b+2]
    mesh(pts,idx)


def _disc(mesh,x,y,r,centre,edge,n=12):
    pts=[(x,y,centre)]+[(x+math.cos(i/n*math.tau)*r,y+math.sin(i/n*math.tau)*r,edge) for i in range(n)]
    mesh(pts,[j for i in range(n) for j in (0,i+1,(i+1)%n+1)])
