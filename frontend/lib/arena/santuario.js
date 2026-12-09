/* eslint-disable */
/**
 * Motore di resa dell'arena «Santuario della marea» (Vulcano, Arena di ghiaccio, Nebbia fitta).
 *
 * Preso così com'è dal file del committente `Inkiri-Duello-sulle-piste.html` (7 dicembre 2026):
 * geometria procedurale, ombre, acqua con riflessi, foschia e lanterne, in WebGL 1 senza librerie.
 * Non modificare a mano: se la scena cambia, sostituire il blocco qui sotto con quello del file
 * nuovo (dalla riga `const V3=` fino alla fine di `createArenaRenderer`).
 * Unica aggiunta nostra: il terzo argomento `extra(g)` di `createArenaRenderer`, chiamato dopo
 * `buildFestival(g)`, per aggiungere oggetti del gioco (vedi `basi3d.ts`). Va rimessa se si sostituisce.
 *
 * Le corsie stanno a x = −5, 0, 5; il campo va da z ≈ −8 (rivale, lato del torii) a z ≈ +8.
 */
const V3={
  add:(a,b)=>a.map((v,i)=>v+b[i]), sub:(a,b)=>a.map((v,i)=>v-b[i]),
  mul:(a,k)=>a.map(v=>v*k), dot:(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),
  cross:(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],
  unit:a=>{const l=Math.hypot(...a)||1;return a.map(v=>v/l)}
};
function matMult(a,b){
  const out=new Float32Array(16);
  for(let c=0;c<4;c++)for(let r=0;r<4;r++)out[c*4+r]=a[r]*b[c*4]+a[4+r]*b[c*4+1]+a[8+r]*b[c*4+2]+a[12+r]*b[c*4+3];
  return out;
}
function cameraBasis(eye,target,up=[0,1,0]){
  const f=V3.unit(V3.sub(target,eye)),r=V3.unit(V3.cross(f,up)),u=V3.cross(r,f);
  return {f,r,u,view:new Float32Array([r[0],u[0],-f[0],0,r[1],u[1],-f[1],0,r[2],u[2],-f[2],0,-V3.dot(r,eye),-V3.dot(u,eye),V3.dot(f,eye),1])};
}
function perspective(fov,a,n,f){
  const h=1/Math.tan(fov/2);
  return new Float32Array([h/a,0,0,0,0,h,0,0,0,0,(f+n)/(n-f),-1,0,0,(2*f*n)/(n-f),0]);
}
function orthographic(l,r,b,t,n,f){return new Float32Array([2/(r-l),0,0,0,0,2/(t-b),0,0,0,0,-2/(f-n),0,-(r+l)/(r-l),-(t+b)/(t-b),-(f+n)/(f-n),1]);}
class ArenaGeometry {
  constructor(){this.data=[];this.colorCache=new Map();}
  rgb(col){
    if(Array.isArray(col))return col;
    if(this.colorCache.has(col))return this.colorCache.get(col);
    let s=String(col).replace('#','');if(s.length===3)s=s.split('').map(x=>x+x).join('');
    const v=parseInt(s,16), c=[(v>>16&255)/255,(v>>8&255)/255,(v&255)/255];this.colorCache.set(col,c);return c;
  }
  tri(a,b,c,color){
    const norm=V3.unit(V3.cross(V3.sub(b,a),V3.sub(c,a))),rgb=this.rgb(color);
    this.data.push(...a,...norm,...rgb,...b,...norm,...rgb,...c,...norm,...rgb);
  }
  quad(a,b,c,d,col){this.tri(a,b,c,col);this.tri(a,c,d,col);}
  solid(p,col){
    const face=[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]];
    for(const f of face)this.quad(...f.map(i=>p[i]),col);
  }
  box(x,y,z,w,h,d,col,ry=0){
    const co=Math.cos(ry),si=Math.sin(ry),p=[];
    for(const dy of [-h/2,h/2])for(const [dx,dz] of [[-w/2,-d/2],[-w/2,d/2],[w/2,d/2],[w/2,-d/2]])p.push([x+co*dx+si*dz,y+dy,z-si*dx+co*dz]);
    this.solid(p,col);
  }
  beam(a,b,w,d,col){
    const axis=V3.unit(V3.sub(b,a)), h=V3.unit(V3.cross(axis,Math.abs(axis[1])>.98?[0,0,1]:[0,1,0])),v=V3.unit(V3.cross(h,axis)),p=[];
    for(const pt of [a,b])for(const [dx,dz] of [[-w/2,-d/2],[-w/2,d/2],[w/2,d/2],[w/2,-d/2]])p.push(V3.add(pt,V3.add(V3.mul(h,dx),V3.mul(v,dz))));
    this.solid(p,col);
  }
  tube(a,b,bot,top,sides,col){
    const axis=V3.unit(V3.sub(b,a)),h=V3.unit(V3.cross(axis,Math.abs(axis[1])>.98?[0,0,1]:[0,1,0])),v=V3.cross(axis,h);
    const ring=(pt,r,i)=>{const t=2*Math.PI*i/sides;return V3.add(pt,V3.add(V3.mul(h,r*Math.cos(t)),V3.mul(v,r*Math.sin(t))))};
    for(let i=0;i<sides;i++){const c=ring(a,bot,i),d=ring(a,bot,i+1),e=ring(b,top,i+1),f=ring(b,top,i);this.quad(c,d,e,f,col);this.tri(a,d,c,col);this.tri(b,f,e,col);}
  }
  line(a,b,r,col,sides=6){this.tube(a,b,r,r,sides,col);}
  cylinder(x,y,z,rb,rt,h,n,col){this.tube([x,y-h/2,z],[x,y+h/2,z],rb,rt,n,col);}
  sphere(x,y,z,rx,ry,rz,col,n=12,r=6){
    const pt=(a,b)=>[x+rx*Math.cos(b)*Math.cos(a),y+ry*Math.sin(b),z+rz*Math.cos(b)*Math.sin(a)];
    for(let j=0;j<r;j++)for(let i=0;i<n;i++){const a=i*2*Math.PI/n,c=(i+1)*2*Math.PI/n,b=(j/r-.5)*Math.PI,d=((j+1)/r-.5)*Math.PI;this.quad(pt(a,b),pt(a,d),pt(c,d),pt(c,b),col);}
  }
}

/* Three playable terraces above the tide. World coordinates are y-up. */
function buildLanes(g) {
  let seed = 9247131;
  function noise() {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  const pick = colors => colors[Math.floor(noise() * colors.length)];
  const xyz = (p, y) => [p[0], y, p[1]];
  function topFace(points, y, color) {
    for (let i = 1; i < points.length - 1; i += 1) {
      g.tri(xyz(points[0], y), xyz(points[i + 1], y), xyz(points[i], y), color);
    }
  }
  function joinRings(upper, lower, colors) {
    for (let i = 0; i < upper.length; i += 1) {
      const ni = (i + 1) % upper.length;
      g.quad(upper[i], upper[ni], lower[ni], lower[i], pick(colors));
    }
  }
  function octagon(x0, x1, z0, z1, bevel) {
    return [[x0+bevel,z0],[x1-bevel,z0],[x1,z0+bevel],[x1,z1-bevel],
            [x1-bevel,z1],[x0+bevel,z1],[x0,z1-bevel],[x0,z0+bevel]];
  }
  /* A strip follows the floor, avoiding coplanar line rendering on mobile GPUs. */
  function stroke(path, height, width, color) {
    for (let i = 1; i < path.length; i += 1) {
      const [x0,z0] = path[i-1], [x1,z1] = path[i];
      const length = Math.hypot(x1-x0,z1-z0) || 1;
      const dx = (z1-z0)/length * width/2, dz = -(x1-x0)/length * width/2;
      g.quad([x0-dx,height,z0-dz], [x1-dx,height,z1-dz],
             [x1+dx,height,z1+dz], [x0+dx,height,z0+dz], color);
    }
  }
  const profiles = [
    { x:-5, ground:['#35313d','#454047','#514650','#57494e','#38373e'],
      seam:'#322d33', shoulder:'#686265', border:'#846a60', rim:'#bd8070',
      walls:['#484453','#534751','#62555e','#676068','#373949'], edge:'#925946' },
    { x:0, ground:['#4294ad','#58adbb','#4ca3b8','#77c8ce','#62afbd'],
      seam:'#285c79', shoulder:'#80d2da', border:'#518998', rim:'#c5f6ef',
      walls:['#3b5565','#4b6670','#537078','#5f777d','#43596b'], edge:'#78abaf' },
    { x:5, ground:['#819990','#778e87','#92a49b','#8b9b8f','#708b87'],
      seam:'#405859', shoulder:'#8ea499', border:'#6d8277', rim:'#a5ad8b',
      walls:['#515872','#59646e','#696c6d','#697776','#495964'], edge:'#8b987f' }
  ];
  function cliff(profile) {
    const x = profile.x;
    const footprint = [
      [-1.77,-7.15],[1.59,-7.15],[2.13,-6.83],[2.23,-4.75],[2.13,-2.62],
      [2.26,-0.79],[2.18,1.36],[2.24,3.8],[2.19,5.84],[2.03,6.99],
      [1.32,7.15],[0.55,7.12],[-0.18,7.25],[-1.2,7.13],[-1.94,7.04],
      [-2.22,6.56],[-2.15,4.59],[-2.27,2.38],[-2.21,0.22],[-2.27,-1.69],
      [-2.21,-4.15],[-2.15,-6.68]
    ];
    let previous;
    const strata = [[0.59,1.0,1.0], [0.23,1.015,1.0], [-0.56,0.97,1.0],
                    [-0.7,0.96,0.995],[-1.44,0.94,0.985],[-2.33,1.035,1.012]];
    strata.forEach(([height, sx, sz], index) => {
      const jitter = index === 0 ? 0 : (index===3 ? 0.045 : 0.14);
      const ring = footprint.map(([px,pz])=>[
        x + px*sx + (noise()-.5)*jitter,
        height + (noise()-.5)*jitter,
        pz*sz + (noise()-.5)*jitter
      ]);
      if (previous) joinRings(previous,ring,index===3 ? ['#343f50','#444959'] : profile.walls);
      previous = ring;
    });
    /* A few natural buttresses interrupt the cut face at the sea line. */
    for (const [px,pz,s] of [[-1.6,6.9,.45],[.36,7.03,.59],[1.9,6.51,.45],
                             [-2.11,-3.12,.54],[2.12,1.74,.61],[-2.12,4.1,.5]]) {
      const radius = s * (.85 + .25*noise());
      g.cylinder(x+px,-1.35,pz,radius*1.35,radius*.79,1.92,5,pick(profile.walls));
      g.cylinder(x+px,-.42,pz,radius*.81,radius*.59,.26,5,pick(profile.walls));
    }
    const bed = octagon(x-2.18,x+2.18,-7,7,.25);
    topFace(bed,.646,profile.seam);
    joinRings(bed.map(p=>xyz(p,.646)),bed.map(p=>xyz(p,.49)),[profile.edge,profile.border]);
  }
  function tile(x0,x1,z0,z1,profile,h,details=false) {
    const b = Math.min(.13, (x1-x0)*.10);
    const outer=octagon(x0,x1,z0,z1,b), inset=profile.x===0?.054:.029;
    if(details) outer.forEach(p=>{
      // Interlocking irregular slabs keep a narrow, dark joint between neighbors.
      const k=profile.x>0?.068:.035;
      p[0]+=(p[0]<(x0+x1)/2 ? 1 : -1)*noise()*k;
      p[1]+=(p[1]<(z0+z1)/2 ? 1 : -1)*noise()*k;
    });
    const ox=(x0+x1)/2,oz=(z0+z1)/2;
    const inner=outer.map(([xx,zz])=>[xx+(ox-xx)*inset*2/(x1-x0),zz+(oz-zz)*inset*2/(z1-z0)]);
    const color=pick(profile.ground);
    joinRings(inner.map(p=>xyz(p,h)),outer.map(p=>xyz(p,h-.05)),[profile.shoulder,color]);
    joinRings(outer.map(p=>xyz(p,h-.05)),outer.map(p=>xyz(p,.646)),[profile.seam]);
    if(details && profile.x<0 && (oz>5.0&&ox>profile.x || oz<-5&&ox>profile.x)){
      // Carve a lobed vent through the slab. Include its outside corners in the
      // polar sweep so the ground reaches every slab edge without crossing the hole.
      const cx=ox-.13,cz=oz+(oz<0?.12:-.06),front=oz>0;
      const angles=inner.map(([xx,zz])=>Math.atan2(zz-cz,xx-cx));
      for(let j=0;j<13;j++)angles.push(-Math.PI+(j+.21)*2*Math.PI/13);
      angles.sort((a,b)=>a-b);
      const rayRim=angle=>{
        const ux=Math.cos(angle),uz=Math.sin(angle);
        let best=Infinity;
        for(let j=0;j<inner.length;j++){
          const [x,z]=inner[j],[ex,ez]=inner[(j+1)%inner.length];
          const dx=ex-x,dz=ez-z,det=ux*dz-uz*dx;
          if(Math.abs(det)<.00001)continue;
          const t=((x-cx)*dz-(z-cz)*dx)/det,along=((x-cx)*uz-(z-cz)*ux)/det;
          if(t>0&&along>=-.00001&&along<=1.00001)best=Math.min(best,t);
        }
        const skew=front?.45:-.59,co=Math.cos(skew),si=Math.sin(skew);
        const u=co*ux+si*uz,v=-si*ux+co*uz;
        const radius=(.87+.13*Math.cos(angle*3.0+.7)+.095*Math.sin(angle*5.0+1.1))
          /Math.sqrt(u*u/(.45*.45)+v*v/(.29*.29));
        return {out:[cx+ux*best,h,cz+uz*best],ux,uz,radius};
      };
      const rays=angles.map(rayRim);
      const ring=(ray,k,yy)=>[cx+ray.ux*ray.radius*k,yy,cz+ray.uz*ray.radius*k];
      for(let j=0;j<rays.length;j++){
        const a=rays[j],b=rays[(j+1)%rays.length];
        const shade=j%5===0?'#52383d':'#3e3139';
        g.quad(a.out,b.out,ring(b,1.12,h+.001),ring(a,1.12,h+.001),color);
        g.quad(ring(a,1.12,h+.001),ring(b,1.12,h+.001),ring(b,1,h+.015),ring(a,1,h+.015),shade);
        g.quad(ring(a,1,h+.015),ring(b,1,h+.015),ring(b,.8,.733),ring(a,.8,.733),j%4===0?'#854732':'#432f33');
        g.quad(ring(a,.8,.733),ring(b,.8,.733),ring(b,.61,.695),ring(a,.61,.695),'#582e32');
        g.quad(ring(a,.61,.695),ring(b,.61,.695),ring(b,.46,.697),ring(a,.46,.697),'#b55434');
        g.tri(ring(a,.46,.697),ring(b,.46,.697),[cx+.018,.699,cz-.019],j%4===1?'#ffbf57':'#ef8740');
      }
      // A broken feeder connects each vent to the nearest mapped magma fault.
      const connection=front ?
        [[profile.x+.17,5.37],[profile.x+.34,5.25],[cx-.36,cz-.29],[cx-.29,cz-.11]] :
        [[profile.x+.16,-4.31],[profile.x+.29,-4.59],[cx-.41,cz+.62],[cx-.33,cz+.38],[cx-.18,cz+.18]];
      stroke(connection,.823,.109,'#6f3a32');
      stroke(connection,.826,.051,'#d76c39');
      stroke(connection.slice(0,3),.829,.022,'#f8a449');
    }else if(details && profile.x===0){
      // A low crown breaks reflections across the thickness of each ice sheet.
      const ridge=[ox+.1*(x1-x0),h+.013,oz-.12*(z1-z0)];
      for(let j=0;j<inner.length;j++){
        const k=(j+1)%inner.length;
        g.tri(xyz(inner[j],h),ridge,xyz(inner[k],h),color);
      }
    }else topFace(inner,h,color);
  }
  function pavements(p) {
    const x=p.x, rows=[-6.78,-4.56,-2.49,-.045,.045,2.36,4.54,6.78];
    for(let i=0;i<rows.length-1;i+=1) {
      if(i===3) continue;
      const breaks=i%2 ? [-1.95,-.81+.16*noise(),1.05-.25*noise(),1.95] :
                         [-1.95,.32*(noise()-.5),1.95];
      for(let j=0;j<breaks.length-1;j+=1) {
        tile(x+breaks[j]+.018,x+breaks[j+1]-.018,rows[i]+.014,rows[i+1]-.014,p,.8+.012*noise(),true);
      }
    }
    for(const sign of [-1,1]) {
      const xx=x+sign*2.045;
      for(let i=0;i<6;i+=1) {
        const z0=-6.77+i*2.257;
        const pts=octagon(xx-.077,xx+.077,z0+.025,z0+2.21,.033);
        topFace(pts,.836,p.border);
        joinRings(pts.map(v=>xyz(v,.836)),pts.map(v=>xyz(v,.65)),[p.shoulder,p.edge]);
      }
      stroke([[xx,-6.64],[xx,6.65]],.839,.021,p.rim);
      /* Small riveted boundary markers only at the two ends and the centre. */
      for(const z of [-6.4,0,6.4]) {
        g.cylinder(xx,.849,z,.066,.059,.028,8,p.seam);
        g.cylinder(xx,.866,z,.026,.026,.009,6,p.rim);
      }
    }
    function arc(radius, start, end, width, tint, elevation) {
      const curve=[];
      for(let i=0;i<=24;i++) {
        const angle=start+(end-start)*i/24;
        curve.push([x+radius*Math.cos(angle),radius*Math.sin(angle)]);
      }
      stroke(curve,elevation,width,tint);
    }
    const tone=x<0?'#ab7662':x===0?'#66999c':'#848b76';
    const light=x<0?'#d89b74':x===0?'#c9e8d8':'#c6c2a4';
    const disk=x<0?'#574b50':x===0?'#3b829a':'#748779';
    g.cylinder(x,.822,0,.91,.94,.045,40,p.seam);
    g.cylinder(x,.849,0,.91,.878,.03,40,tone);
    g.cylinder(x,.872,0,.82,.795,.024,40,disk);
    for(let i=0;i<4;i++) arc(.715,i*Math.PI/2+.1,(i+1)*Math.PI/2-.1,.031,light,.888);
    if(x<0) {
      const crest=[[x-.52,.32],[x-.2,-.13],[x-.11,.05],[x+.13,-.39],[x+.49,.34],[x-.52,.32]];
      stroke(crest,.896,.062,'#e68c5d');
      stroke([[x-.18,.35],[x+.02,.13],[x+.13,.15],[x+.20,-.01]],.899,.047,light);
    } else if(x===0) {
      for(let i=0;i<6;i++) {
        const theta=i*Math.PI/3, a=Math.cos(theta),b=Math.sin(theta);
        stroke([[0,0],[.54*a,.54*b]],.899,.05,light);
        for(const sign of [-1,1])stroke([[.32*a,.32*b],[.43*a-.115*b*sign,.43*b+.115*a*sign]],.899,.041,light);
      }
    } else {
      for(let i=-1;i<=1;i++) {
        const wave=Array.from({length:15},(_,j)=>{const u=(j/14-.5)*.88;return [x+u,i*.19+.14*Math.sin(u*6+i*.33)];});
        stroke(wave,.899,.058,light);
      }
    }
    tile(x-1.89,x+1.89,-7.01,-6.83,p,.78);
    tile(x-1.89,x+1.89,6.83,7.01,p,.78);
    for(const s of [-1,1]) {
      const z=6.91*s;
      stroke([[x-.61,z],[x+.61,z]],.785,.028,p.rim);
    }
  }
  function crystal(x,z,h,r,lean,palette,baseY=.81) {
    const around=[];
    for(let i=0;i<6;i+=1){
      const theta=(i+.28)*Math.PI*2/6;
      around.push([Math.cos(theta)*r,Math.sin(theta)*r]);
    }
    const base=around.map(([a,b])=>[x+a*.81,baseY,z+b*.81]);
    const shoulder=around.map(([a,b])=>[x+a+lean*.65,baseY+h*.61,z+b]);
    const tip=[x+lean,baseY+h,z-.06*h];
    for(let i=0;i<6;i+=1){
      const ni=(i+1)%6;
      g.quad(base[i],shoulder[i],shoulder[ni],base[ni],palette[i%palette.length]);
      g.tri(shoulder[i],tip,shoulder[ni],palette[(i+2)%palette.length]);
    }
  }
  function magmaFork(paths) {
    paths.forEach((v,i)=>{
      const w=i===0?.34:.18;
      stroke(v,.82,w*1.35,'#34272e');
      stroke(v,.825,w,'#a6493b');
      stroke(v,.829,w*.67,'#ed7741');
      stroke(v,.834,w*.28,'#ffb848');
      if(v.length>2)stroke(v.slice(1,4),.839,w*.10,'#ffe596');
    });
  }
  const x=-5;
  magmaFork([
    [[x-2.1,-6.8],[x-1.48,-6.27],[x-1.75,-5.7],[x-1.2,-5.14],[x-1.5,-4.64],[x-.69,-4.17],[x-.55,-3.65],[x+.17,-3.28]],
    [[x-1.5,-4.64],[x-1.98,-4.3],[x-1.81,-3.97]],
    [[x-.69,-4.17],[x-.30,-4.38],[x+.16,-4.31]]]);
  magmaFork([
    [[x+2.10,3.8],[x+1.79,3.1],[x+1.85,2.52],[x+1.28,2.13],[x+1.09,1.58],[x+.71,1.40]],
    [[x+1.28,2.13],[x+.67,2.22],[x+.33,1.99]]]);
  magmaFork([
    [[x-.69,7.14],[x-.73,6.69],[x-1.18,6.33],[x-.83,5.83],[x-1.32,5.23],[x-.98,4.89],[x-1.35,4.29]],
    [[x-.83,5.83],[x-.37,5.65],[x-.23,5.42],[x+.17,5.37]],
    [[x-1.32,5.23],[x-1.68,5.26],[x-1.99,4.98]]]);
  // One molten tributary spills over the upper lip and down past the exposed strata.
  const falls=[[x-.69,.84,7.14],[x-.68,.51,7.214],[x-.80,.26,7.22],
               [x-.76,-.15,7.27],[x-.89,-.39,7.24],[x-.87,-.92,7.27],[x-.99,-1.23,7.22]];
  for(let i=1;i<falls.length;i++) {
    g.line(falls[i-1],falls[i],.14-i*.012,'#99503d',7);
    const forward=pt=>[pt[0]+.004,pt[1],pt[2]+.076-i*.005];
    g.line(forward(falls[i-1]),forward(falls[i]),.056-i*.005,'#ffad49',6);
  }
  const cinder=['#322e39','#503b3c','#713e3b','#423840','#814a40','#c56e4a'];
  [[-2.03,-5.6,.92,.35],[2.02,2.53,.76,.29],[-2.08,5.93,.84,.30],[-2.03,-4.78,.53,.27]].forEach(([dx,z,h,r])=>{
    crystal(x+dx,z,h,r,dx<0?-.29:.19,cinder); crystal(x+dx+.20,z+.22,h*.71,r*.68,-.08,cinder);
    g.sphere(x+dx,.83,z+.24,r*.95,r*.74,r*1.16,'#484049',6,3);
  });
  const azur=['#28749b','#93dfe5','#57b6d2','#cef4ee','#3c8eb5','#a7e6ea'];
  [[-1.98,-5.5,1.35,.33],[1.98,-3.8,.85,.29],[-2.01,3.42,.77,.27],[1.91,5.62,1.14,.36]].forEach(([dx,z,h,r])=>{
    crystal(dx,z,h,r,dx<0?-.34:.35,azur);
    crystal(dx-.18,z+.19,h*.66,r*.68,-.21,azur);
    crystal(dx+.1,z-.19,h*.48,r*.59,.18,azur);
  });
  for (const [xx,zz,k] of [[-2.10,4.22,-1],[2.10,5.9,1],[-2.08,-5.33,-1]]) {
    crystal(xx,zz,.78,.28,.66*k,azur,.13);
    crystal(xx,zz+.25,.46,.17,.48*k,azur,-.25);
  }
  for(const [side,z] of [[-1,-5.5],[1,-3.8],[-1,3.42],[1,5.62]]) {
    const p=[[side*1.88,z],[side*1.41,z+.2],[side*1.32,z+.41],[side*.91,z+.55]];
    stroke(p,.824,.022,'#c7e4dc');
    stroke([p[1],[side*1.3,z-.02],[side*1.04,z-.12]],.825,.014,'#b9d9d6');
  }
  // Frozen pressure seams form asymmetric branching paths. The offset rim and the
  // narrower milky filament are separate relief strips, visible from an oblique angle.
  function freeze(path,width) {
    stroke(path,.829,width,'#337b98');
    const lip=path.map(([xx,zz])=>[xx+.024,zz-.019]);
    stroke(lip,.838,width*.60,'#99ddd9');
    stroke(lip.slice(0,Math.ceil(lip.length*.65)),.840,width*.22,'#d0f0e7');
  }
  [
    [[-1.77,-6.27],[-1.21,-5.95],[-1.08,-5.54],[-.64,-5.51],[-.31,-5.12],[.36,-4.75],[.49,-4.43]],
    [[-1.08,-5.54],[-.84,-5.91],[-.45,-6.08],[-.36,-6.48]],
    [[-.31,-5.12],[-.22,-5.61],[.06,-5.83]],
    [[1.82,-3.54],[1.30,-3.27],[1.09,-2.91],[.67,-2.73],[.49,-2.28],[.09,-2.14]],
    [[1.09,-2.91],[.88,-3.27],[.51,-3.36]],
    [[-1.76,3.54],[-1.34,3.37],[-1.05,3.02],[-.79,3.10],[-.19,2.77],[.17,2.79],[.47,2.49]],
    [[-1.05,3.02],[-1.12,2.69],[-.99,2.40]],
    [[1.89,6.48],[1.39,6.21],[.98,5.83],[.58,5.74],[.32,5.34],[-.10,5.13],[-.27,4.87]],
    [[.98,5.83],[.80,6.21],[.48,6.43]]
  ].forEach((path,i)=>freeze(path,[0,3,5,7].includes(i)?.067:.035));
  // Chips and pressure bubbles embedded in the exposed front edge of the ice.
  function glacierLip() {
    const shelf=[[-1.88,7.035],[-1.51,7.115],[-1.12,7.16],[-.67,7.13],
      [-.23,7.19],[.16,7.18],[.55,7.16],[.99,7.14],[1.47,7.10],[1.86,7.02]];
    const upper=shelf.map(([xx,zz])=>[xx,.754,zz]),
      middle=shelf.map(([xx,zz],i)=>[xx,.45+.061*Math.sin(i*2.9),zz+.119]),
      lower=shelf.map(([xx,zz],i)=>[xx+.03,-.20+.17*Math.sin(i*2.4),zz+.074]),
      under=shelf.map(([xx,zz],i)=>[xx,-.26+.17*Math.sin(i*2.4),zz+.016]);
    for(let i=1;i<shelf.length;i++){
      g.quad(upper[i-1],upper[i],middle[i],middle[i-1],i%3===0?'#83d8df':'#62bfd0');
      g.tri(middle[i-1],middle[i],lower[i],i%3===0?'#4698b8':'#3e94ad');
      g.tri(middle[i-1],lower[i],lower[i-1],'#397e9d');
      g.quad(lower[i-1],lower[i],under[i],under[i-1],'#266982');
      if(i%2===0) {
        const [xx,yy,zz]=middle[i];
        g.line([xx,yy,zz+.006],[xx-.06,yy-.19,zz+.004],.017,'#9bdbdc',4);
        g.line([xx-.06,yy-.19,zz+.004],[xx-.16,yy-.28,zz-.003],.011,'#7ebfc9',4);
        g.sphere(xx+.08,yy-.052,zz+.002,.039,.023,.016,'#b3e8e4',6,3);
      }
    }
  }
  glacierLip();
  // Hexagonal basalt extrusions create an eroded foot at the sea line.
  for(const [xx,zz,r,yTop,base] of [
    [-6.80,7.12,.33,-.55,-2.37],[-6.43,7.28,.26,-.32,-2.35],
    [-6.21,7.55,.29,-.83,-2.36],[-6.65,7.48,.24,-1.10,-2.36],
    [-5.13,7.26,.27,-.67,-2.38],[-4.73,7.19,.31,-.38,-2.36],
    [-4.33,7.28,.30,-.60,-2.35],[-4.54,7.63,.24,-1.02,-2.34],
    [-7.19,2.75,.28,-.30,-2.38],[-7.43,2.53,.29,-.69,-2.34],[-7.25,2.17,.23,-.83,-2.34]
  ]){
    const high=yTop-base;
    g.cylinder(xx,base+high*.5,zz,r*.99,r*.91,high,6,'#3b3d47');
    g.cylinder(xx,yTop-.030,zz,r*.92,r*.81,.095,6,'#625557');
  }
  function moss(x,z,s) {
    const green=['#5f745d','#799072','#839173','#566b5d'];
    g.sphere(x,.815,z,.36*s,.066*s,.26*s,pick(green),7,3);
    for(let i=0;i<4;i++) {
      const dx=(noise()-.5)*.24*s, dz=(noise()-.5)*.21*s;
      const h=(.13+noise()*.18)*s;
      g.tri([x+dx-.016*s,.86,z+dz],[x+dx+.015*s,.86,z+dz],
            [x+dx+(noise()-.5)*.19*s,.86+h,z+dz+.065*s],pick(['#718269','#a1a182','#8a987b']));
    }
  }
  [[-1.98,-4.1,1],[1.94,-2.2,.75],[-1.93,2.15,.85],[1.98,5.28,1.13],
   [1.45,6.61,.62],[-1.98,-5.95,.65]].forEach(([dx,z,s])=>moss(5+dx,z,s));
  for (const [dx,z] of [[1.95,-4.95],[-1.94,4.85]]) {
    const cx=5+dx;
    g.cylinder(cx,.866,z,.19,.17,.1,8,'#676e66');
    g.cylinder(cx,1.035,z,.139,.135,.25,6,'#616760');
    g.cylinder(cx,1.09,z,.145,.145,.085,6,'#ddbd85');
    g.cylinder(cx,1.18,z,.195,.125,.095,6,'#555f5d');
    g.cylinder(cx,1.245,z,.079,.065,.05,6,'#777e70');
  }
  function reedBed(cx,cz,scale) {
    const green=['#62795d','#61796b','#819678','#95a378'];
    g.sphere(cx,.83,cz,.49*scale,.11*scale,.82*scale,'#738565',8,3);
    for(let i=0;i<15;i++) {
      const dx=(noise()-.5)*.56*scale,dz=(noise()-.5)*1.13*scale;
      const base=[cx+dx,.86,cz+dz], h=(.33+noise()*.52)*scale;
      const tip=[base[0]+.18*scale,h+.86,base[2]+.13*scale];
      const knee=[base[0]+.1*scale,.86+h*.50,base[2]+.02*scale];
      g.tri(base,[knee[0]-.07*scale,knee[1],knee[2]],tip,pick(green));
      g.tri(base,tip,[knee[0]+.035*scale,knee[1],knee[2]+.023*scale],pick(green));
    }
    for(const [dx,dz,h] of [[-.19,-.24,.91],[.08,.04,1.13],[.15,.36,.83]]){
      const start=[cx+dx,.85,cz+dz],highest=[cx+dx+.12,.85+h*scale,cz+dz-.10];
      g.line(start,highest,.033*scale,'#7c8260',5);
      g.sphere(highest[0],highest[1],highest[2],.067*scale,.145*scale,.069*scale,'#baaa7a',6,4);
    }
  }
  reedBed(7.10,4.86,1.16); reedBed(3.00,-3.17,.92);
  for(const [xx,zz] of [[6.94,5.95],[3.00,-4.18]]){
    g.cylinder(xx,.91,zz,.34,.29,.19,7,'#6f776b');
    g.cylinder(xx,1.16,zz,.23,.21,.32,6,'#616d64');
    g.cylinder(xx,1.38,zz,.24,.24,.2,6,'#e7c68b');
    g.cylinder(xx,1.55,zz,.40,.18,.16,7,'#6c7770');
    g.cylinder(xx,1.64,zz,.115,.07,.07,6,'#8e998a');
  }
  // Seepage collects against the exterior stone coping before flowing down its side.
  const rivulet=[[7.11,-5.94],[7.14,-4.57],[7.16,-3.83],[7.10,-2.77],[7.16,-1.92],
    [7.10,-.75],[7.16,.35],[7.13,1.56],[7.17,2.77],[7.13,3.73],[7.19,4.48],[7.16,5.72],[7.15,6.53]];
  stroke(rivulet,.659,.18,'#364f51');
  stroke(rivulet,.666,.119,'#427d80');
  for(const [i,j] of [[1,3],[6,9],[10,12]]) {
    stroke(rivulet.slice(i,j+1).map(([xx,zz])=>[xx+.036,zz]),.67,.022,'#86ada8');
  }
  for(const [at,len] of [[-4.45,1.19],[2.43,.88],[4.54,1.11],[-2.44,.74]]){
    const pts=[[3.10,at],[3.32,at+.034],[3.64,at+.02],[3.71+len*.28,at+.026]];
    stroke(pts,.819,.045,'#63785d');
    for(let i=0;i<5;i++){
      const q=(i+.45)/5,xx=pts[0][0]+(pts[3][0]-pts[0][0])*q;
      g.sphere(xx,.819,at+(noise()-.5)*.09,.054,.023,.049,'#718454',5,3);
    }
  }
  // Small bronze end caps bring the same craft signature to all three materials.
  for(const xx of [-7.045,-2.955,-2.045,2.045,2.955,7.045]){
    const z=6.49;
    g.box(xx,.868,z,.168,.053,.29,'#776547');
    g.box(xx,.900,z,.113,.015,.182,'#b99b62');
    g.cylinder(xx,.912,z,.033,.026,.015,8,'#685843');
  }
  function bridge(x,z) {
    /* Wooden framed footbridges spanning just the gaps between terraces. */
    for(const side of [-.34,.34]){
      g.beam([x-.59,.66,z+side],[x+.59,.66,z+side],.115,.12,'#68594e');
    }
    for(let i=0;i<5;i++){
      const xx=x+(i-2)*.215, h=.8+.054*(1-Math.abs(i-2)/2);
      g.box(xx,h,z,.198,.064,.85,i%2?'#8a7662':'#9d876e');
      for(const s of [-1,1]) g.cylinder(xx,h+.035,z+s*.34,.021,.021,.008,5,'#61584f');
    }
  }
  profiles.forEach(p=>{cliff(p);pavements(p);});
  bridge(-2.5,-5.88); bridge(2.5,4.05);
}

/* Two separately modelled basalt cantilevers above an open volcanic gorge. */
function buildVolcanicBridge(g) {
  const centre = -5;
  let seed = 391807;
  const random = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296);
  const position = (x, y, z) => [centre + x, y, z];
  const choose = list => list[Math.floor(random() * list.length)];
  const facePalette = ['#35313d', '#49404a', '#53464e', '#57474c', '#403844'];
  const wallPalette = ['#4c4354', '#463849', '#5f4953', '#3b3544', '#54434f'];
  const faultPalette = ['#4a303e', '#723e3e', '#59404b', '#52333e', '#734a43'];
  function upwards(a,b,c,shade) {
    // Surface coordinates increase toward the camera, so signed XZ area is inverted.
    if ((b[2]-a[2])*(c[0]-a[0])-(b[0]-a[0])*(c[2]-a[2]) > 0) g.tri(a,b,c,shade);
    else g.tri(a,c,b,shade);
  }
  function cap(ring,point,palette) {
    for(let i=0;i<ring.length;i++)upwards(point,ring[i],ring[(i+1)%ring.length],choose(palette));
  }
  function band(upper,lower,palette) {
    for(let i=0;i<upper.length;i++) {
      const j=(i+1)%upper.length;
      g.quad(upper[i],upper[j],lower[j],lower[i],choose(palette));
    }
  }
  function column(x,z,h,r,lean=0) {
    const n=6, angle=random()*.48, rings=[];
    for(const [y,m,move] of [[-2.55,1.12,-.06],[h-.51,1.02,0],[h-.10,.98,.85],[h,.80,1]]) {
      const row=[];
      for(let k=0;k<n;k++){
        const a=angle+k*2*Math.PI/n;
        row.push(position(x+move*lean+r*m*Math.cos(a),y+(y===h?.05*Math.cos(a):0),z+r*m*Math.sin(a)));
      }
      rings.push(row);
    }
    for(let k=1;k<rings.length;k++)band(rings[k],rings[k-1],k===3?['#75606a','#67545d','#6d5359']:wallPalette);
    cap(rings[3],position(x+lean,h+.02,z),['#5b5059','#63515a']);
  }
  function shelf(sign) {
    // The foundation only reaches the landward half of each span; open water is
    // visible underneath its nose when seen from the side.
    const edge=[[-2.00,4.62],[-1.42,3.98],[-.63,3.63],[.18,3.40],[.96,3.90],[1.87,4.34],
                [2.28,5.27],[2.37,6.45],[1.94,7.26],[1.12,7.54],[.45,7.72],[-.50,7.39],
                [-1.22,7.60],[-2.13,7.10],[-2.45,6.35],[-2.27,5.35]];
    let last;
    for(const [y,s,shift] of [[-2.56,1.05,.05],[-1.85,1.00,-.04],[-1.60,.965,.08],[-.62,.965,.04],[-.53,.975,.02],[.26,.94,.13],[.61,.91,.11]]) {
      const ring=edge.map(([x,z])=>position(x*s+(random()-.5)*.11,y+(random()-.5)*.13,sign*(5.72+(z-5.72)*s+shift)));
      if(last)band(ring,last,y===-.53||y===-1.60?['#343340','#57414b']:wallPalette);
      last=ring;
    }
    cap(last,position(.06,.57,sign*5.7),facePalette);
    for(const [x,z,r,h] of [[-2.16,4.85,.48,-.10],[-2.33,5.58,.44,.03],[-2.31,6.28,.45,-.21],
          [1.95,4.37,.39,-.42],[2.24,5.06,.38,-.16],[1.57,7.12,.42,-.50],[-1.59,7.14,.42,-.24]]) {
      column(x+(random()-.5)*.2,sign*z,h+(random()-.5)*.3,r,sign*.08);
    }
  }
  const along=[-2.12,-1.43,-.78,-.19,.47,1.16,1.68,2.1];
  const breaks={
    '-1':[-1.45,-1.05,-1.20,-.77,-1.06,-.48,-.69,-.27],
    '1':[.24,.79,.52,1.18,.97,1.42,1.12,1.56]
  };
  function interpolate(xs,ys,t){
    const clamped=Math.max(xs[0],Math.min(xs[xs.length-1],t));
    for(let i=1;i<xs.length;i++)if(clamped<=xs[i]){
      const f=(clamped-xs[i-1])/(xs[i]-xs[i-1]);return ys[i-1]+f*(ys[i]-ys[i-1]);
    }
    return ys[ys.length-1];
  }
  function point(sign,x,t) {
    const cut=interpolate(along,breaks[sign],x), z=cut+(sign*(7.04-.105*x*x)-cut)*t;
    const xo=x*(.997-.052*Math.sin(Math.PI*t)+.03*t);
    return [xo,z];
  }
  function asTop(xz,y) {return position(xz[0],y,xz[1]);}
  function topBlock(xz,height) {
    const cx=xz.reduce((s,p)=>s+p[0],0)/xz.length,cz=xz.reduce((s,p)=>s+p[1],0)/xz.length;
    const beveled=[];
    // Snip the corners away. Fracture outlines are shared by both halves however
    // each paver has a different corner length, avoiding straight parallel rims.
    for(let i=0;i<xz.length;i++){
      const p=xz[i],prev=xz[(i+xz.length-1)%xz.length],next=xz[(i+1)%xz.length];
      for(const q of [prev,next]){
        const len=Math.hypot(q[0]-p[0],q[1]-p[1]),step=Math.min(.18,(.035+.055*random())/Math.max(.05,len));
        beveled.push([p[0]+(q[0]-p[0])*step,p[1]+(q[1]-p[1])*step]);
      }
    }
    const a=beveled.map(p=>asTop([cx+(p[0]-cx)*.982,cz+(p[1]-cz)*.987],height-.057));
    const b=beveled.map(p=>asTop([cx+(p[0]-cx)*.949,cz+(p[1]-cz)*.978],height));
    const color=choose(facePalette);
    band(b,a,[color,'#6a5660','#69545b','#584952']);
    cap(b,position(cx,height+.002,cz),[color]);
  }
  function deck(sign) {
    // The broken edge uses the entire jagged profile, including re-entrant chips.
    // Each transverse strip can be capped independently without triangulating across the gorge.
    for(let i=0;i<along.length-1;i++){
      const a=along[i],b=along[i+1];
      const outline=[point(sign,a,0),point(sign,b,0),point(sign,b,.43),point(sign,b,1),point(sign,a,1),point(sign,a,.43)];
      const midx=(a+b)/2,midz=(breaks[sign][i]+breaks[sign][i+1]+sign*14)/4;
      cap(outline.map(p=>asTop(p,.773)),position(midx,.773,midz),['#2d2935']);
    }
    const rim=[...along.map(x=>point(sign,x,0)),point(sign,2.1,.22),point(sign,2.1,.45),point(sign,2.1,.75),
      point(sign,2.1,1),point(sign,.85,1),point(sign,-.3,1),point(sign,-1.48,1),point(sign,-2.12,1),
      point(sign,-2.12,.75),point(sign,-2.12,.45),point(sign,-2.12,.23)];
    const layers=[];
    for(const [level,scale,shift] of [[.775,1,0],[.54,1.014,.02],[.24,.977,.12],[-.04,.94,.21]]){
      const ring=rim.map(([x,z],idx)=>position(x*scale,level+(level===.775?0:.066*Math.sin(idx*3.1)),z+sign*shift*(1-Math.min(1,Math.abs(z)/7.2))));
      if(layers.length)band(layers[layers.length-1],ring,level===.54?['#70515a','#684952','#614552']:faultPalette);
      layers.push(ring);
    }
    cap(layers[3],position(0,-.045,sign*4.5),['#3c3342']);
    const rows=[0,.22,.52,.78,1];
    // Follow every indentation of the fault at the first row.
    for(let i=0;i<along.length-1;i++) {
      const a=along[i],b=along[i+1],stop=rows[1],c=(i>>1)%2;
      topBlock([point(sign,a,0),point(sign,b,0),point(sign,b,stop),point(sign,a,stop)],.844+.009*c);
    }
    for(let j=1;j<rows.length-1;j++){
      const divide=j%2?[-2.12,-.60,.73,2.1]:[-2.12,-1.07,.20,1.24,2.1];
      for(let i=0;i<divide.length-1;i++){
        const a=divide[i],b=divide[i+1];
        topBlock([point(sign,a,rows[j]),point(sign,b,rows[j]),point(sign,b,rows[j+1]),point(sign,a,rows[j+1])],.842+.012*random());
      }
    }
    // A surviving masonry haunch under each shoulder. Each rises from a separate
    // bedrock wall and stops abruptly at its corresponding broken edge.
    for(const side of [-1,1]){
      const x=side*1.63;
      const shape=[[.97,.23],[3.52,.23],[4.86,.19],[4.86,-1.78],[4.08,-1.55],[3.46,-.89],[2.84,-.43],[2.25,-.29],[1.19,-.25]];
      const l=shape.map(([z,y])=>position(x-.20,y,sign*z)),r=shape.map(([z,y])=>position(x+.20,y,sign*z));
      for(let i=0;i<shape.length;i++){
        const j=(i+1)%shape.length;g.quad(l[i],r[i],r[j],l[j],choose(wallPalette));
      }
      for(let i=1;i<shape.length-1;i++){g.tri(l[0],l[i+1],l[i],'#554351');g.tri(r[0],r[i],r[i+1],'#66515b');}
    }
    // Waist-high fragments remain only on the approach; leave the central slots legible.
    for(const side of [-1,1]) {
      for(const [z,len] of [[6.2,1.08],[4.88,.75],[3.55,.65]]){
        const x=side*2.00;
        const upper=[position(x,.98,sign*(z-len*.5)),position(x,.98,sign*(z+len*.5))];
        g.beam(upper[0],upper[1],.17,.23,choose(['#69525c','#75565b']));
        g.line(position(x,.98,sign*(z-len*.5)),position(x,.98,sign*(z+len*.5)),.025,'#b17f62',5);
      }
    }
    // An old cast-bronze inlay is split into two halves on the opposing approaches.
    const z=sign*5.63;
    const sigil=Array.from({length:11},(_,i)=>{
      const a=.1*Math.PI+i/10*.8*Math.PI;return position(Math.cos(a)*.67,.867,z+sign*Math.sin(a)*.45);
    });
    for(let i=1;i<sigil.length;i++)g.line(sigil[i-1],sigil[i],.023,'#b58d71',5);
    for(const lx of [-.24,0,.24])g.line(position(lx-.105,.868,z+.05*sign),position(lx+.08,.868,z+.22*sign),.017,'#9b795f',5);
  }
  function ribbon(points,y,width,color) {
    for(let i=1;i<points.length;i++){
      const a=points[i-1],b=points[i];const dx=b[0]-a[0],dz=b[1]-a[1],len=Math.hypot(dx,dz)||1;
      const nx=-dz/len*width,nz=dx/len*width;
      g.quad(position(a[0]+nx,y,a[1]+nz),position(b[0]+nx,y,b[1]+nz),
             position(b[0]-nx,y,b[1]-nz),position(a[0]-nx,y,a[1]-nz),color);
    }
  }
  function lavaBed(){
    const profile=[[-2.47,-.91],[-2.39,-1.49],[-1.64,-1.83],[-.81,-1.45],[-.24,-1.75],[.56,-1.42],
      [1.36,-1.53],[2.14,-1.12],[2.49,-.43],[2.36,.41],[2.45,1.19],[1.96,1.87],[1.04,1.5],[.17,1.97],
      [-.62,1.56],[-1.25,1.75],[-2.06,1.35],[-2.51,.66],[-2.40,-.12]];
    const rings=[];
    for(const [scale,y] of [[1.04,-2.53],[1,-1.94],[.88,-1.99],[.70,-2.045],[.55,-2.03],[.32,-2.055]]){
      const line=profile.map(([x,z],i)=>position(x*scale,y+.026*Math.sin(i*1.91),z*scale));
      if(rings.length){
        const palette=[null,wallPalette,['#40303a','#5d3b3d','#553841'],['#9b4b37','#8b4638','#b35537'],
          ['#e97737','#f18d3f','#fcab4d'],['#ffb951','#ffac49','#ed822f']][rings.length];
        band(rings[rings.length-1],line,palette);
      }rings.push(line);
    }
    cap(rings[5],position(.07,-2.04,.01),['#ffb14f','#ffc35b','#ffa045']);
    const river=[[-1.85,-.35],[-1.35,-.3],[-1.05,-.51],[-.70,-.34],[-.44,-.43],[-.12,-.18],[.44,-.02],[.78,.26],[1.20,.17],[1.59,.48],[1.91,.56]];
    ribbon(river,-2.005,.071,'#ffc966');ribbon(river.slice(3,8),-2.002,.036,'#ffe59c');
    // Thin floating rafts of cooling basalt break the smooth molten surface.
    for(const [x,z,w,d] of [[-.85,.03,.43,.22],[.26,-.59,.31,.16],[.73,.65,.38,.16],[-1.39,.33,.24,.14],[.03,.83,.30,.15]]){
      const stone=[[-.95,-.32],[-.25,-1],[.80,-.71],[1,.42],[-.4,1]].map(([a,b])=>position(x+a*w,-1.98+.012*a,z+b*d));
      cap(stone,position(x,-1.94,z),['#763b34','#60343c','#804536']);
    }
  }
  shelf(-1);shelf(1);deck(-1);deck(1);lavaBed();
  // Two displaced voussoirs project into the gap, never bridging it at card height.
  g.beam(position(-1.85,.22,-.81),position(-1.58,-.34,.04),.41,.54,'#56414d');
  g.beam(position(1.33,.16,1.33),position(1.52,-.65,.46),.40,.64,'#614753');
}

/* One continuous ice tongue. The rock bearing is at the shrine end only;
   the scored end, keel and icicles are suspended over the water. */
function buildIceShelf(g) {
  const tau = 2 * Math.PI;
  const mix = (a,b,t) => a + (b-a)*t;
  const pointMix = (a,b,t) => a.map((v,k) => mix(v,b[k],t));
  let seed = 89127;
  function rand() { seed = (Math.imul(seed,1664525)+1013904223)>>>0; return seed/4294967296; }

  // The split buttress under the root is visible when viewed across the water.
  function bedrock(x,z,rx,rz,h) {
    const n = 11, rings=[];
    const profile = [[-2.68,1.04],[-1.78,1.10],[-1.37,.92],[-.87,.94],[-.64,.78],[h,.61]];
    const distort=Array.from({length:n},()=>.89+rand()*.16);
    for(const [y,s] of profile){
      rings.push(Array.from({length:n},(_,i)=>{
        const theta=tau*i/n, k=s*distort[i];
        return [x+rx*k*Math.cos(theta)+.19*(1-s),y+rand()*.12,z+rz*k*Math.sin(theta)];
      }));
    }
    const stones=['#384951','#45565f','#425562','#566469','#4d626a','#3e525b'];
    for(let k=0;k<rings.length-1;k++)for(let i=0;i<n;i++){
      const j=(i+1)%n, p=rings[k], q=rings[k+1];
      g.quad(p[i],q[i],q[j],p[j],k===3?'#6a7d80':stones[(2*i+k)%stones.length]);
    }
    const rim=rings[rings.length-1];
    for(let i=0;i<n;i++)g.tri([x,h+.07,z],rim[(i+1)%n],rim[i],'#68818b');
  }
  bedrock(-.12,-6.14,2.52,2.25,.04);
  bedrock(1.05,-4.64,.95,1.67,-.39);
  bedrock(-1.22,-7.12,1.30,1.37,-.06);

  // The offset ends of each section form the asymmetric fracture silhouette.
  // Some sections are wide, others are chipped; there are no paving joints.
  const sections = [
    [-7.35,-1.62,1.45,.14,-.12],[-6.74,-2.16,1.93,-.03,.22],
    [-5.62,-2.05,2.26,.08,-.13],[-4.71,-2.20,2.19,-.12,.08],
    [-3.65,-2.12,2.08,.06,-.12],[-2.88,-1.94,2.30,-.10,.10],
    [-2.14,-2.14,2.22,.07,-.10],[-1.31,-2.23,1.98,-.05,-.13],
    [-.48,-1.97,2.06,-.08,.08],[.43,-2.13,2.18,.06,-.05],
    [1.50,-2.09,2.04,-.09,.07],[2.53,-2.27,2.12,.13,-.10],
    [3.62,-2.18,1.96,.02,.08],[4.54,-2.04,2.12,-.07,-.19],
    [5.50,-2.16,1.91,.20,-.16],[6.26,-1.76,1.99,.23,-.09],
    [6.79,-1.59,1.18,.17,-.12],[7.09,-.95,.29,.12,-.26]
  ];
  const rows=sections.map(([z,l,r,dL,dR],i)=>{
    const inner=mix(l,r,.49+.07*Math.sin(i*.74));
    return [[l,.833,z+dL],[mix(l,inner,.56),.840,z+dL*.38],
      [inner,.843,z],[mix(inner,r,.51),.841,z+dR*.44],[r,.831,z+dR]];
  });
  const facets=['#5aa5bb','#5da9bb','#61aabf','#5da6bc','#61aabd','#65adbe','#5eabba'];
  for(let i=0;i<rows.length-1;i++)for(let j=0;j<4;j++) {
    const a=rows[i][j],b=rows[i+1][j],c=rows[i+1][j+1],d=rows[i][j+1];
    g.tri(a,b,c,facets[(i*3+j)%7]);g.tri(a,c,d,facets[(i*3+j+1)%7]);
  }

  const end=rows.length-1;
  const top=[...rows.map(r=>r[0]),...rows[end].slice(1),...rows.slice(0,-1).reverse().map(r=>r[4]),...rows[0].slice(1,-1).reverse()];
  const rim=[top],layers=[.08,.21,.38,.43,.75,1];
  for(const [j,t] of layers.entries()){
    rim.push(top.map(([x,y,z],i)=>{
      const fore=(z+7.5)/15, depth=1.89-.73*fore+.12*Math.sin(i*.9);
      const cut=1-.27*t*t +.025*Math.sin(i*1.14+j*.8)*t;
      return [x*cut-.13*t,y-depth*t+.042*t*Math.sin(i*.67+j*.36),z*(1-.054*t*t)-.18*t];
    }));
  }
  const strata=[
    ['#b2e0dc','#8fd3dd','#9ad9df','#a4dedb'],
    ['#51acc5','#599fbf','#68b7cb','#55acc9'],
    ['#3683a7','#418da9','#3a84a1','#4489aa'],
    ['#9acecf','#75baca','#9bdad7','#7ab7c6'],
    ['#38718f','#36779a','#377e99','#4b8aa3'],
    ['#315a75','#32657a','#2e667c','#376986']
  ];
  for(let j=0;j<layers.length;j++)for(let i=0;i<top.length;i++){
    const k=(i+1)%top.length,a=rim[j],b=rim[j+1],p=strata[j];
    g.tri(a[i],b[i],b[k],p[(i+j)%p.length]);g.tri(a[i],b[k],a[k],p[(i+j+1)%p.length]);
  }
  const bottom=rim[rim.length-1];
  for(let i=0;i<top.length;i++){
    const k=(i+1)%top.length,z=(bottom[i][2]+bottom[k][2])*.5;
    const keel=[-.19,-1.39+.036*z,z];
    // Long wedge faces meet along the keel. End closures follow the irregular tip.
    g.tri(bottom[i],bottom[k],keel,i%3===0?'#335f77':'#2b536e');
    g.tri(bottom[i],keel,[-.19,-1.39+.036*bottom[i][2],bottom[i][2]],'#315b71');
    g.tri(bottom[k],[-.19,-1.39+.036*bottom[k][2],bottom[k][2]],keel,'#345e76');
  }

  // A fissure is a pair of tapered ribbons rather than a row of bright cylinders.
  function ribbon(points,startWidth,y,colour) {
    const pairs=points.map(([x,z],i)=>{
      const a=points[Math.max(0,i-1)], b=points[Math.min(points.length-1,i+1)];
      const dx=b[0]-a[0], dz=b[1]-a[1], h=Math.hypot(dx,dz)||1;
      const w=startWidth*(1-.91*i/(points.length-1))*.5;
      return [[x-dz*w/h,y,z+dx*w/h],[x+dz*w/h,y,z-dx*w/h]];
    });
    for(let i=0;i<pairs.length-1;i++)g.quad(pairs[i][0],pairs[i+1][0],pairs[i+1][1],pairs[i][1],colour);
  }
  function fracture(path,width) {
    ribbon(path,width,.849,'#4591ad');
    ribbon(path.map(([x,z])=>[x-.014,z+.009]),width*.36,.851,'#d0eee6');
  }
  [
    [[[-2.12,-4.79],[-1.68,-4.54],[-1.63,-4.13],[-.92,-3.82],[-.73,-3.49],[-.19,-3.20]],.066],
    [[[1.98,-1.25],[1.55,-1.42],[1.14,-1.10],[.85,-1.12],[.36,-.77]],.078],
    [[[-2.10,1.53],[-1.54,1.39],[-1.10,1.69],[-.91,2.13],[-.39,2.50],[.07,2.48],[.54,2.91]],.082],
    [[[1.94,5.48],[1.57,5.02],[1.06,5.07],[.82,4.67],[.29,4.39],[-.24,4.40]],.108],
    [[[-1.73,6.45],[-1.40,6.32],[-1.31,5.96],[-.96,5.65],[-.56,5.66]],.061],
    [[[-.92,-3.82],[-.62,-4.04],[-.36,-4.02]],.033],
    [[[1.14,-1.10],[1.05,-.83],[.74,-.62]],.028],
    [[[-1.10,1.69],[-1.30,2.07],[-1.23,2.36]],.034],
    [[[1.06,5.07],[.94,5.49],[.66,5.76],[.71,6.11]],.040],
    [[[.29,4.39],[.37,4.02],[.13,3.83]],.029]
  ].forEach(([p,w])=>fracture(p,w));

  function crystal(x,z,h,r,leanX,leanZ,base=.81) {
    const n=6, cols=['#71bdd3','#a7dade','#4b98b9','#4486a9','#5ea9c2','#9ed3d7'];
    const ring=(y,rx,dx,dz)=>Array.from({length:n},(_,i)=>{
      const a=tau*(i+.22)/n;return [x+dx+Math.cos(a)*rx,y,z+dz+Math.sin(a)*rx*.74];
    });
    const low=ring(base,r*.71,0,0), shoulder=ring(base+h*.69,r,leanX*.56,leanZ*.56), cap=ring(base+h*.78,r*.78,leanX*.68,leanZ*.68);
    const tip=[x+leanX,base+h,z+leanZ];
    for(let i=0;i<n;i++){
      const k=(i+1)%n;g.quad(low[i],shoulder[i],shoulder[k],low[k],cols[i]);
      g.quad(shoulder[i],cap[i],cap[k],shoulder[k],cols[(i+1)%6]);g.tri(cap[i],tip,cap[k],cols[(i+2)%6]);
    }
  }
  for(const [x,z,h,sgn] of [[-1.89,-5.84,.92,-1],[2.03,-2.10,.76,1],[-1.91,2.88,.59,-1],[1.76,5.67,1.03,1]]){
    crystal(x,z,h,.19,sgn*.28,.13);
    crystal(x-sgn*.18,z+.14,h*.61,.14,sgn*.05,-.13);
    crystal(x+sgn*.09,z-.15,h*.55,.12,sgn*.24,.06);
  }
  function facetBubble(center,u,v,rx,ry,col) {
    const ring=Array.from({length:6},(_,i)=>{
      const a=i*tau/6;return center.map((d,k)=>d+u[k]*rx*Math.cos(a)+v[k]*ry*Math.sin(a));
    });
    for(let i=0;i<6;i++)g.tri(center,ring[(i+1)%6],ring[i],col);
  }
  // Trapped air is visible in the sheared front wall. Embed each pocket at
  // a facet position, rather than dotting the playable surface.
  for(let i=0;i<top.length;i++){
    const k=(i+1)%top.length;
    if(Math.max(top[i][2],top[k][2])<4.2)continue;
    const from=rim[2],to=rim[3], dx=top[k][0]-top[i][0], dz=top[k][2]-top[i][2],l=Math.hypot(dx,dz)||1;
    const u=[dx/l,0,dz/l], outward=[-dz/l,0,dx/l];
    for(let j=0;j<3;j++){
      const t=.14+.72*rand(),s=.2+.55*rand(), c=pointMix(pointMix(from[i],from[k],t),pointMix(to[i],to[k],t),s);
      c[0]+=.019*outward[0];c[2]+=.019*outward[2];
      facetBubble(c,u,[0,1,0],.025+rand()*.05,.013+rand()*.022,j%2?'#91c7d0':'#b0dcd8');
    }
    const a=pointMix(rim[5][i],rim[5][k],.38);
    if(i%2!==0)continue;
    const h=.23+rand()*.34;
    crystal(a[0],a[2],-h,.080+rand()*.034,.04,-.025,a[1]+.09);
  }
  // Pressure seal, scored directly into the ice along the midline.
  const R=.64, y=.854;
  const ring=Array.from({length:25},(_,i)=>[Math.cos(tau*i/24)*R,Math.sin(tau*i/24)*R]);
  ribbon(ring,.039,y,'#387e98');
  for(let j=0;j<6;j++){
    const a=tau*j/6,cs=Math.cos(a),sn=Math.sin(a);
    const axis=(q,s)=>[q*cs-s*sn,q*sn+s*cs];
    ribbon([axis(.08,0),axis(.47,0)],.034,y+.002,'#b3deda');
    for(const s of [-1,1])ribbon([axis(.29,0),axis(.39,.115*s)],.028,y+.002,'#c3e3da');
  }
}

/*
 * A path of separate tread stones across a perched tidal spring. The water runs
 * out over the notched seaward end into the lower ocean. Y is world up.
 */
function buildMistCauseway(g) {
  const tau = Math.PI * 2;
  let rng = 58323;
  const random = () => {
    rng = (Math.imul(rng, 1664525) + 1013904223) >>> 0;
    return rng / 4294967296;
  };
  const pick = colors => colors[Math.floor(colors.length * random())];
  const slate = ['#414e55', '#4d5a5c', '#47555a', '#586664', '#586765'];
  const wet = ['#425b5f', '#3b555a', '#42595c', '#485e61'];
  const pale = ['#93a498', '#99aba1', '#a7b3a5', '#93a59d', '#a6b0a1'];
  const olive = ['#607a61', '#708568', '#6a8064', '#829175'];
  const baseX = 5;

  // A forked margin and a narrow front lip keep the waterline visible against the ocean.
  // Each cross section has its own elevation, width and centre.
  const sections = [
    [-7.13,-.08,.72,.63,.505],[-6.65,-.06,1.53,1.31,.495],
    [-5.90, .10,1.92,1.88,.482],[-4.82,.07,2.09,2.1,.469],
    [-3.45,-.08,1.77,1.93,.453],[-2.15,.02,2.08,2.08,.447],
    [-1.17,.03,1.76,1.88,.438],[-.12,.08,1.43,1.71,.430],
    [ .94,.10,1.81,1.74,.424],[2.12,-.07,1.94,1.95,.408],
    [3.38,-.16,1.66,1.91,.384],[4.63,.02,1.99,2.06,.360],
    [5.74,.06,1.85,1.72,.295],[6.36,-.03,1.54,1.44,.177],
    [6.82,.03,.87,1.06,.038],[7.12,.16,.48,.52,-.088]
  ];
  function interpolate(a,b,t){return a+(b-a)*t;}
  function heightAt(z) {
    for(let i=1;i<sections.length;i++){
      if(z<=sections[i][0]){
        const a=sections[i-1],b=sections[i];
        return interpolate(a[4],b[4],Math.max(0,(z-a[0])/(b[0]-a[0])));
      }
    }
    return sections[sections.length-1][4];
  }
  function edge(section,side) {
    const [z,c,l,r,y]=section;
    return [baseX+c+(side<0?-l:r),y,z];
  }
  function ribbon(points,width,color) {
    for(let i=1;i<points.length;i++){
      const a=points[i-1],b=points[i],dx=b[0]-a[0],dz=b[2]-a[2];
      const length=Math.hypot(dx,dz);
      if(length<.0001)continue;
      const nx=-dz/length*width*.5,nz=dx/length*width*.5;
      g.quad([a[0]-nx,a[1],a[2]-nz],[a[0]+nx,a[1],a[2]+nz],
        [b[0]+nx,b[1],b[2]+nz],[b[0]-nx,b[1],b[2]-nz],color);
    }
  }

  // The ledge is eroded into concave coves at two different levels. Only the
  // thin spillway breaches the outer rim, leaving a drop below the last step.
  for(const side of [-1,1]){
    const rings=sections.map((s,i)=>{
      const w=edge(s,side),dist=.18+.115*Math.sin(i*1.41+side);
      return [
        w,
        [w[0]+side*dist,w[1]+.12+.05*Math.sin(i*.65),w[2]],
        [w[0]+side*(dist+.11),w[1]-.02,w[2]+.025*Math.cos(i)],
        [w[0]+side*(dist+.05+.085*Math.cos(i*1.14)),w[1]-.5,w[2]-.03],
        [w[0]+side*(dist-.19),-1.10+.15*Math.sin(i),w[2]-.05],
        [w[0]+side*(dist-.2+.23*Math.sin(i*1.8)),-2.61,w[2]+.09]
      ];
    });
    for(let i=1;i<rings.length;i++)for(let row=1;row<rings[i].length;row++){
      const p=rings[i-1],q=rings[i];
      const colors=row<=2?['#63796e','#677b70','#61756c']:row===3?wet:slate;
      g.quad(p[row-1],q[row-1],q[row],p[row],pick(colors));
    }
  }
  // Seamless strips form the shallow water. They deliberately stop at the sill.
  // Distinct material colours allow the Duello water shader to shade these strips independently.
  for(let i=1;i<sections.length;i++){
    const a=sections[i-1],b=sections[i];
    g.quad(edge(a,-1),edge(b,-1),edge(b,1),edge(a,1),'#397f86');
  }
  const sill=sections[sections.length-1], left=edge(sill,-1),right=edge(sill,1);
  const fall=[
    [left,right],
    [[left[0]-.04,-.24,7.23],[right[0]+.03,-.21,7.23]],
    [[left[0]+.08,-1.06,7.37],[right[0]-.08,-1.19,7.37]],
    [[left[0]+.11,-2.31,7.53],[right[0]+.01,-2.30,7.49]]
  ];
  for(let i=1;i<fall.length;i++){
    const a=fall[i-1],b=fall[i];
    g.quad(a[0],a[1],b[1],b[0],i===1?'#70aaac':'#509397');
    for(let j=0;j<5;j++){
      const k=(j+.55)/5,interpPair=([l,r])=>l.map((n,c)=>interpolate(n,r[c],k));
      const from=interpPair(a),to=interpPair(b);
      from[2]+=.012;to[2]+=.012;
      g.line(from,to,.010+(j%3)*.008,j%2?'#a1cfcb':'#70abaa',4);
    }
  }
  for(let a=0;a<3;a++){
    const p=[];
    for(let j=0;j<11;j++){
      const ang=-.02+j*.31;
      p.push([baseX+.16+(.74+a*.17)*Math.cos(ang),-2.324,7.46+(.17+a*.14)*Math.sin(ang)]);
    }
    ribbon(p,.037-a*.006,a===0?'#b4d7cb':'#82b5b3');
  }

  function rock(cx,cz,rx,rz,y,rotation,color,decor={}) {
    const sides=decor.sides||11;
    const co=Math.cos(rotation),si=Math.sin(rotation);
    const top=[],bevel=[],band=[],bottom=[];
    for(let i=0;i<sides;i++){
      const t=(i+random()*.15)*tau/sides;
      const a=Math.cos(t),b=Math.sin(t),s=.95+random()*.065;
      // Rounded corners and a broad level tread, rather than spherical pebbles.
      const lx=Math.sign(a)*Math.pow(Math.abs(a),.78)*rx*s;
      const lz=Math.sign(b)*Math.pow(Math.abs(b),.78)*rz*s;
      const x=lx*co-lz*si,z=lx*si+lz*co,lower=.82+.17*random();
      top.push([cx+x*.90,y+.009*(random()-.5),cz+z*.90]);
      bevel.push([cx+x,y-.062-.032*random(),cz+z]);
      band.push([cx+x*(1+.025*random()),heightAt(cz)-.02-.11*random(),cz+z]);
      bottom.push([cx+x*lower,decor.reachSea?-2.47:heightAt(cz)-.28,cz+z*lower]);
    }
    for(let i=0;i<sides;i++){
      const j=(i+1)%sides;
      g.tri([cx,y+.010,cz],top[j],top[i],color);
      g.quad(top[i],top[j],bevel[j],bevel[i],i%4===0?'#93a295':'#809286');
      g.quad(bevel[i],bevel[j],band[j],band[i],i%3===0?'#687a73':'#5f716d');
      g.quad(band[i],band[j],bottom[j],bottom[i],pick(wet));
    }
    if(decor.joint) {
      // A chipped fracture follows each edge for a few centimetres only.
      const i=decor.joint%sides, e=top[i],f=top[(i+1)%sides];
      const m=[(e[0]+f[0])*.5,y+.013,(e[2]+f[2])*.5];
      ribbon([m,[interpolate(m[0],cx,.20),y+.013,interpolate(m[2],cz,.24)],
        [interpolate(m[0],cx,.33)+.07,y+.014,interpolate(m[2],cz,.41)]],.018,'#77877a');
    }
    return {x:cx,z:cz,top,y};
  }
  const steps=[
    [-.59,-6.44,1.08,.67,.794,-.18],[1.00,-6.33,.68,.52,.755,.26],
    [-.94,-4.73,1.04,1.34,.836,.10],[1.01,-4.51,.91,1.14,.809,-.13],
    [-.97,-2.03,1.04,1.05,.805,-.14],[.92,-2.22,1.01,1.11,.838,.12],
    [-.12,-.14,1.20,.85,.790,.13],
    [-.96,2.04,1.02,1.11,.816,.13],[.87,2.05,.98,1.16,.838,-.18],
    [-.96,4.52,1.06,1.15,.831,-.18],[.99,4.75,.95,1.25,.813,.08],
    [-.49,6.35,.96,.58,.766,.19],[.94,6.31,.60,.45,.703,-.28]
  ];
  const treads=steps.map(([dx,z,rx,rz,y,rot],i)=>
    rock(baseX+dx,z,rx,rz,y,rot,pale[(i*3+2)%pale.length],{joint:i%3===0?0:1+i%9,reachSea:i>10}));
  // Isolated markers along the two coves break up the silhouette at water level.
  for(const [x,z,r,v] of [[2.98,-3.40,.26,.56],[6.82,-.51,.29,.57],[3.23,.57,.23,.54],[7.01,3.54,.30,.55],[3.30,5.96,.21,.45]]){
    rock(x,z,r,r*1.15,v,.32,'#808f84',{sides:7,reachSea:true});
  }
  const center=treads[6];
  for(let k=-1;k<=1;k++){
    const pts=[];
    for(let j=0;j<=16;j++){
      const t=j/16;
      pts.push([center.x-.51+1.02*t,center.y+.019,center.z+k*.19+.10*Math.sin(t*tau+.20*k)]);
    }
    ribbon(pts,.040,k===0?'#b5b298':'#a0a58d');
  }

  // Broken menisci against upstream faces put the stones visibly in the water.
  for(const [i,t0,t1] of [[2,3.12,4.86],[5,4.12,5.51],[6,.27,1.68],[8,4.02,5.50],[9,2.55,3.96],[11,1.18,2.70]]){
    const s=steps[i],path=[];
    for(let k=0;k<12;k++){
      const t=interpolate(t0,t1,k/11),lx=Math.cos(t)*s[2]*1.055,lz=Math.sin(t)*s[3]*1.055;
      const x=baseX+s[0]+Math.cos(s[5])*lx-Math.sin(s[5])*lz;
      const z=s[1]+Math.sin(s[5])*lx+Math.cos(s[5])*lz;
      path.push([x,heightAt(z)+.014,z]);
    }
    ribbon(path,.027,'#91baa9');
  }

  function moss(x,y,z,scale) {
    for(let j=0;j<4;j++) {
      const px=x+(random()-.5)*scale*.31,pz=z+(random()-.5)*scale*.37;
      g.sphere(px,y+.015,pz,scale*(.15+.09*random()),scale*(.035+.035*random()),scale*(.13+.10*random()),pick(olive),6,3);
    }
  }
  for(const [i,edgeIndex] of [[1,2],[3,0],[4,6],[5,2],[7,4],[9,5],[10,2],[12,3]]){
    const tread=treads[i],e=tread.top[edgeIndex];
    moss(interpolate(e[0],tread.x,.10),tread.y,interpolate(e[2],tread.z,.1),.68);
  }

  function reeds(x,z,size) {
    const ground=heightAt(z)+.045;
    g.sphere(x,ground,z,.32*size,.13*size,.30*size,'#677963',8,3);
    for(let i=0;i<11;i++){
      const px=x+(random()-.5)*.49*size,pz=z+(random()-.5)*.48*size;
      const h=size*(.35+.68*random()),lean=(.08+.21*random())*size,voice=pick(['#72886b','#829771','#7e906b']);
      const foot=[px,ground+.033,pz],tip=[px+lean,ground+h,pz+.06];
      const elbow=[px+lean*.42,ground+h*.52,pz+.02];
      g.tri(foot,[elbow[0]-.042,elbow[1],elbow[2]],tip,voice);
      g.tri(foot,tip,[elbow[0]+.025,elbow[1],elbow[2]+.016],'#647d66');
      if(i%3===1){
        g.line(foot,tip,.012*size,'#7c8868',5);
        g.sphere(tip[0],tip[1],tip[2],.030*size,.11*size,.035*size,'#b29f73',6,3);
      }
    }
  }
  reeds(6.91,-3.25,.78);reeds(3.21,1.29,.94);reeds(7.05,4.95,.91);
  function waylight(x,z,size) {
    const y=heightAt(z)+.055;
    rock(x,z,.35*size,.32*size,y+.15,.3,'#789081',{sides:8,reachSea:true});
    g.cylinder(x,y+.22*size,z,.235*size,.19*size,.22*size,7,'#657970');
    g.cylinder(x,y+.43*size,z,.13*size,.105*size,.31*size,7,'#79867a');
    g.cylinder(x,y+.60*size,z,.215*size,.19*size,.082*size,6,'#697c73');
    g.box(x,y+.731*size,z,.285*size,.22*size,.28*size,'#ffd18a');
    for(const dx of [-.14,.14])for(const dz of [-.14,.14])
      g.box(x+dx*size,y+.73*size,z+dz*size,.032*size,.245*size,.036*size,'#586c68');
    g.cylinder(x,y+.89*size,z,.275*size,.14*size,.11*size,6,'#63746e');
    g.sphere(x,y+.99*size,z,.072*size,.075*size,.072*size,'#7a8779',6,3);
  }
  waylight(3.19,-5.75,.92);waylight(6.91,2.78,1.02);waylight(3.57,6.40,.85);
}

function buildArchitecture(g) {
  const gateZ = -9.48;
  const tau = Math.PI * 2;
  const stone = "#778485";
  const stoneLight = "#acada0";
  const deepStone = "#48565c";
  const shadowWood = "#422c32";
  const red = "#db4932";
  const darkRed = "#a8352c";
  const redEdge = "#ed7450";
  const lacquer = "#302e38";
  const brass = "#bd955e";
  const ivory = "#fff0cd";

  // This permanent quay supports the gate, including at a low camera angle.
  g.box(0, -0.02, gateZ, 12.1, 0.94, 3.46, deepStone);
  g.box(0, 0.49, gateZ, 12.48, 0.18, 3.66, stone);
  for (let i = 0; i < 10; i++) {
    g.box(-5.59 + i * 1.24, 0.605, gateZ, 1.215, 0.115, 3.55,
      ["#8b9086", "#9d9f90", "#8f978c", "#93998d"][i % 4]);
  }
  g.box(0, 0.39, gateZ + 1.93, 7.98, 0.26, 0.48, "#88928b");
  g.box(0, 0.13, gateZ + 2.26, 8.19, 0.24, 0.37, "#667a7b");

  function ring(x, y, z, radius, sides) {
    return Array.from({ length: sides }, (_, i) => {
      const a = i * tau / sides;
      return [x + radius * Math.cos(a), y, z + radius * Math.sin(a)];
    });
  }
  function taperedPost(side) {
    const rootX = side * 4.12;
    const topX = side * 3.83;
    const lower = ring(rootX, 1.12, gateZ, 0.485, 14);
    const upper = ring(topX, 7.36, gateZ, 0.37, 14);
    const timber = [red, "#df4e34", "#e45637", "#d74930", "#e05033", "#d44732",
      "#c63e2d", "#bf3e2e", "#c64130", "#cb4331", "#c84332", red, "#df5138", "#db4630"];
    for (let i = 0; i < lower.length; i++) {
      const j = (i + 1) % lower.length;
      g.quad(lower[i], upper[i], upper[j], lower[j], timber[i]);
    }
    // Broad bases and short iron shoes are visible under the red lacquer.
    g.box(rootX, 0.755, gateZ, 1.5, 0.20, 1.5, stone);
    g.cylinder(rootX, 0.955, gateZ, 0.74, 0.63, 0.25, 8, stoneLight);
    g.cylinder(rootX, 1.125, gateZ, 0.54, 0.51, 0.15, 14, shadowWood);
    g.cylinder(rootX, 1.37, gateZ, 0.503, 0.498, 0.35, 14, lacquer);
    g.cylinder(rootX, 1.555, gateZ, 0.5, 0.496, 0.048, 14, brass);
    g.cylinder(topX, 7.08, gateZ, 0.55, 0.55, 0.105, 12, darkRed);
    g.cylinder(topX, 7.19, gateZ, 0.57, 0.62, 0.13, 12, red);
    g.cylinder(topX, 7.275, gateZ, 0.62, 0.57, 0.065, 12, redEdge);
    // Fixing pin and timber wedge where the lower lintel pierces the upright.
    const crossX = side * 3.94;
    g.box(crossX + side * 0.50, 5.78, gateZ, 0.17, 0.48, 0.25, "#713731");
    g.box(crossX + side * 0.50, 5.995, gateZ, 0.20, 0.075, 0.26, redEdge);
  }
  taperedPost(-1);
  taperedPost(1);

  g.box(0, 5.65, gateZ, 11.02, 0.43, 0.41, darkRed);
  g.box(0, 5.70, gateZ + 0.003, 11.06, 0.33, 0.45, red);
  g.box(0, 5.88, gateZ, 11.10, 0.065, 0.48, redEdge);
  g.box(0, 6.58, gateZ, 0.72, 1.64, 0.39, darkRed);
  g.box(0, 6.60, gateZ + 0.22, 0.86, 1.19, 0.11, "#986941");
  g.box(0, 6.60, gateZ + 0.29, 0.72, 1.05, 0.07, lacquer);
  // A circular split-tide crest is legible from either side of the arena.
  for (const facing of [-1, 1]) {
    const z = gateZ + facing * 0.332;
    if (facing < 0) g.box(0, 6.6, z + 0.04, 0.72, 1.05, 0.07, lacquer);
    let prev;
    for (let index = 0; index <= 16; index++) {
      const a = tau * index / 16;
      const point = [0.225 * Math.cos(a), 6.62 + 0.225 * Math.sin(a), z + facing * 0.012];
      if (prev) g.line(prev, point, 0.019, brass, 4);
      prev = point;
    }
    g.line([-0.16, 6.55, z], [0.04, 6.70, z], 0.026, brass, 4);
    g.line([0.04, 6.70, z], [0.16, 6.66, z], 0.023, brass, 4);
  }

  // Each timber is a swept solid with a genuine upward flick at both eaves.
  const stations = [-6.65, -5.95, -4.95, -3.4, -1.7, 0, 1.7, 3.4, 4.95, 5.95, 6.65];
  const bend = x => 0.44 * Math.pow(Math.abs(x) / 6.65, 3.8);
  function sweptLintel(span, height, bottom, topDepth, bottomDepth, face, under, crown) {
    const points = stations.map(s => {
      const x = s * span, b = bottom + bend(s);
      return [[x,b,gateZ+bottomDepth/2], [x,b+height,gateZ+topDepth/2],
        [x,b+height,gateZ-topDepth/2], [x,b,gateZ-bottomDepth/2]];
    });
    for (let i = 0; i < points.length - 1; i++) {
      const a = points[i], b = points[i+1];
      g.quad(a[0], b[0], b[1], a[1], face);
      g.quad(a[1], b[1], b[2], a[2], crown);
      g.quad(a[2], b[2], b[3], a[3], face);
      g.quad(a[3], b[3], b[0], a[0], under);
    }
    g.quad(...points[0], under);
    g.quad(...points[points.length - 1], under);
  }
  sweptLintel(0.962, 0.17, 7.25, 1.03, 0.67, darkRed, shadowWood, red);
  sweptLintel(0.987, 0.28, 7.40, 1.1, 0.98, red, darkRed, redEdge);
  sweptLintel(1.00, 0.082, 7.68, 1.23, 1.15, "#593b39", darkRed, lacquer);
  sweptLintel(1.02, 0.20, 7.76, 1.38, 1.25, lacquer, "#1c2a32", "#48505a");
  sweptLintel(1.022, 0.045, 7.955, 1.42, 1.37, "#72675e", lacquer, "#545763");

  // The shimenawa has two interlacing strands. Four shide fold out into space.
  const ropePoint = t => [-3.65 + 7.3*t, 5.47 - 0.98 * Math.sin(t*Math.PI), gateZ+0.36];
  for (let strand = 0; strand < 2; strand++) {
    let prev;
    for (let i = 0; i <= 88; i++) {
      const t = i / 88, a = t * tau * 15 + Math.PI * strand;
      const [x,y,z] = ropePoint(t);
      const next = [x, y + 0.033*Math.cos(a), z + 0.038*Math.sin(a)];
      if (prev) g.line(prev, next, 0.049, strand ? "#c8995e" : "#efca86", 5);
      prev = next;
    }
  }
  for (const t of [0.16, 0.38, 0.62, 0.84]) {
    const [x,y,z] = ropePoint(t), side = t < 0.5 ? -1 : 1;
    const k = 0.12 * side;
    g.quad([x-0.09,y,z], [x+0.08,y,z], [x+0.08+k,y-0.21,z+0.055],
      [x-0.09+k,y-0.21,z+0.055], "#efe5cc");
    g.quad([x-0.09+k,y-0.21,z+0.055], [x+0.18+k,y-0.21,z+0.055],
      [x+0.18+k*0.4,y-0.42,z+0.10], [x-0.09+k*0.4,y-0.42,z+0.10], ivory);
    g.quad([x+0.02+k*0.4,y-0.42,z+0.10], [x+0.18+k*0.4,y-0.42,z+0.10],
      [x+0.10-k,y-0.65,z+0.04], [x-0.03-k,y-0.58,z+0.04], "#f4ead6");
  }

  function lantern(x,z) {
    const base=0.83;
    g.box(x, 0.02, z, 1.63, 1.34, 1.60, deepStone, 0.07);
    g.box(x, 0.71, z, 1.65, 0.21, 1.68, stone);
    g.cylinder(x, base+0.06, z, 0.75, 0.73, 0.13, 6, stoneLight);
    g.cylinder(x, base+0.22, z, 0.66, 0.38, 0.19, 8, stone);
    g.cylinder(x, base+0.65, z, 0.31, 0.27, 0.76, 8, "#7b8583");
    g.cylinder(x, base+0.98, z, 0.39, 0.41, 0.10, 8, stoneLight);
    g.cylinder(x, base+1.15, z, 0.35, 0.69, 0.24, 4, stone);
    g.box(x, base+1.30, z, 0.98, 0.13, 0.98, deepStone);
    g.box(x, base+1.71, z, 0.74, 0.74, 0.74, "#ffd291");
    for (const dx of [-0.40,0.40]) for (const dz of [-0.40,0.40])
      g.box(x+dx,base+1.70,z+dz,0.115,0.80,0.115,deepStone);
    for (const dz of [-0.39,0.39])
      g.box(x,base+1.70,z+dz,0.045,0.64,0.055,"#ad8c64");
    g.box(x, base+2.10, z, 1.0, 0.15, 1.0, stone);
    // Upswept roof corners with an overhanging slate lip.
    const corners=[[-1,-1],[1,-1],[1,1],[-1,1]];
    for (let i=0;i<4;i++) {
      const [dx,dz]=corners[i], [ex,ez]=corners[(i+1)%4];
      const a=[x+dx*0.82,base+2.32,z+dz*0.82], b=[x+ex*0.82,base+2.32,z+ez*0.82];
      const mid=[x+(dx+ex)*0.41,base+2.20,z+(dz+ez)*0.41];
      const peak=[x,base+2.71,z];
      g.tri(a,mid,peak,"#667370"); g.tri(mid,b,peak,"#79817a");
      g.line(a, mid, 0.035, "#596767", 4); g.line(mid, b, 0.035, "#596767", 4);
    }
    g.cylinder(x, base+2.73, z, 0.24, 0.18, 0.10, 8, stoneLight);
    g.sphere(x, base+2.9, z, 0.16, 0.20, 0.16, "#637473", 8, 5);
  }
  lantern(-8.18,-4.20);
  lantern(8.18,-4.20);

  function banner(x,z,sign) {
    const postY=5.39;
    g.box(x,0.43,z,0.85,0.72,0.85,deepStone);
    g.cylinder(x, 2.88, z, 0.085,0.070, 4.92,8, "#554740");
    g.cylinder(x, 5.43, z, 0.088,0.07,0.1,8, brass);
    g.line([x-sign*0.16,postY,z],[x+sign*1.28,postY,z],0.054,shadowWood,7);
    const fabric = (u,v,offset=0) => [x+sign*(0.14+u*1.06+0.10*v*v),postY-0.12-2.40*v-0.10*v*u,
      z+0.09 + 0.14*Math.sin(u*7.5+v*1.8)*(.20+.80*v)+0.26*v*v +offset];
    const U=8,V=12;
    for(let i=0;i<U;i++) for(let j=0;j<V;j++){
      const u=i/U,v=j/V, u1=(i+1)/U,v1=(j+1)/V;
      const dye=j===10||i===0||i===U-1 ? "#ae614a" : ["#e6d9bb","#e0d1b4","#e8dabe"][i%3];
      g.quad(fabric(u,v),fabric(u1,v),fabric(u1,v1),fabric(u,v1),dye);
    }
    for(let i=0;i<3;i++) {
      const p=fabric(.13+i*.38,0);
      g.line([p[0],postY+0.01,z],p,0.021,"#c6ad86",5);
    }
    // A red sun printed on the cloth follows its folds as well as the fabric.
    const midU=0.52,midV=0.30;
    for(let j=0;j<20;j++){
      const a=tau*j/20, b=tau*(j+1)/20;
      g.tri(fabric(midU,midV,0.014),fabric(midU+.208*Math.cos(a),midV+.095*Math.sin(a),0.014),
        fabric(midU+.208*Math.cos(b),midV+.095*Math.sin(b),0.014),"#b7553f");
    }
    for(const level of [0.53,0.61,0.69]){
      for(let i=0;i<12;i++){
        const u=.25+i*.042, n=u+.042;
        const y=k=>level+.033*Math.sin(k*8.9+level*5.2);
        g.quad(fabric(u,y(u),.015),fabric(n,y(n),.015),fabric(n,y(n)+.016,.015),
          fabric(u,y(u)+.016,.015),"#596b70");
      }
    }
  }
  banner(-7.23,-10.0,-1);
  banner(7.23,-10.0,1);
}

/* Outlying cliffs, wind-pruned pines and a small coastal shrine. */
function buildWorld(g) {
  const tau = Math.PI * 2;
  let seed = 314592;
  function random() {
    seed = (1664525 * seed + 1013904223) >>> 0;
    return seed / 4294967296;
  }

  // Long, forested spurs frame the bay, with a clear passage to the open sea.
  function ridge(x,z,span,depth,height,turn,phase,palette) {
    const rows=[], m=29;
    const c=Math.cos(turn),s=Math.sin(turn);
    for(let i=0;i<=m;i++){
      const u=i/m, q=u*2-1;
      const taper=Math.pow(Math.max(.001,Math.sin(Math.PI*u)),.63);
      const skyline=(.59+.19*Math.sin(u*19+phase)+.12*Math.sin(u*39+phase*.6)
        +.10*Math.sin(u*8.6+phase)) * height * taper;
      const axis=depth*(.12*Math.sin(u*15+phase)+.15*Math.sin(u*7.7));
      const row=[];
      for(let j=0;j<=6;j++){
        const v=j/3-1, face=1-Math.pow(Math.abs(v),.7);
        const fold=.13*Math.sin(u*36+v*3+phase)+.08*Math.sin(u*23-v*4);
        const localX=q*span + taper*.35*Math.sin(j+phase);
        const localZ=axis+v*depth*(.38+.62*taper)*(1+.12*Math.sin(i*.65+j*.25));
        const y=-3.05 + skyline*Math.max(0,face*(1+fold));
        row.push([x+c*localX-s*localZ,y,z+s*localX+c*localZ]);
      }
      rows.push(row);
    }
    for(let i=0;i<m;i++)for(let j=0;j<6;j++){
      const a=rows[i],b=rows[i+1];
      const index=Math.max(0,Math.min(palette.length-1,Math.floor((1+Math.sin(i*.35+j*.85+phase))*.49*palette.length)));
      const col=palette[index];
      g.tri(a[j],a[j+1],b[j],col);
      g.tri(b[j],a[j+1],b[j+1],palette[Math.min(palette.length-1,index+(i%6===0?1:0))]);
    }
    // Broken tree silhouettes anchor the nearer ridge lines in scale. Gaps in
    // the grove preserve the distant waterline and the opening behind the gate.
    if(depth<8.5){
      const spruce='#57787a',side='#668483';
      for(let i=3;i<m-3;i++){
        if(Math.sin(i*.65+phase)<-.08)continue;
        const a=rows[i][3],b=rows[i+1][3];
        for(let k=0;k<3;k++){
          const t=(k+.35)/3, px=a[0]+t*(b[0]-a[0]),py=a[1]+t*(b[1]-a[1]),
            pz=a[2]+t*(b[2]-a[2]),h=.22+.26*(1+Math.sin(i*3.1+k));
          g.tri([px-.25,py-.05,pz],[px+.02,py+h,pz],[px+.12,py-.03,pz+.12],spruce);
          g.tri([px+.02,py+h,pz],[px+.26,py-.02,pz],[px+.12,py-.03,pz+.12],side);
        }
      }
    }
  }
  const farBlue=['#a3b8bd','#a9bdc2','#acc1c5','#a9bdc1'];
  const nearBlue=['#7b9d9f','#87a6a4','#8ba9a6','#89a6a5'];
  ridge(-64,-56,31,9,10.9,.35,1.3,farBlue);
  ridge(-73,-24,24,7,7.8,.93,.6,nearBlue);
  ridge(-48,-34,13,4.7,5.2,.73,3.8,nearBlue);
  ridge(29,-84,26,10,9.5,-.4,2.1,farBlue);
  ridge(43,-59,18,6,6.8,-.25,4.3,nearBlue);
  ridge(68,-30,29,8,7.9,.47,1.8,farBlue);

  const stone = ['#40545c','#485c61','#516469','#475764','#53676a','#374c56'];
  const moss = ['#738979','#929b80','#7e9382','#9ca68a','#859887'];
  function islet(x,z,rx,rz,top,r=12,rot=0,green=true) {
    const perimeter = [];
    for(let i=0;i<r;i++) {
      const a=i*tau/r + rot;
      const k=.88+.16*random();
      perimeter.push([Math.cos(a)*rx*k,Math.sin(a)*rz*k,.16*(random()-.5)]);
    }
    const layers=[[-3.9,.75,0],[-2.26,1.05,.08],[-1.60,.91,-.01],[-1.42,.97,0],[top-.52,.80,.045],[top-.22,.79,-.025],[top,.69,.07]];
    const rings=layers.map(([y,s,off])=>perimeter.map(([dx,dz,dy])=>[x+dx*s+off*rx,y+dy,z+dz*s]));
    for(let n=0;n<rings.length-1;n++) {
      const lo=rings[n],hi=rings[n+1];
      for(let i=0;i<r;i++) {
        const j=(i+1)%r;
        const col = n===2 ? '#6f7d79' : (n===5 && green ? moss[i%moss.length] : stone[(i+n)%stone.length]);
        g.quad(lo[i],hi[i],hi[j],lo[j],col);
      }
    }
    const rim=rings[rings.length-1];
    for(let i=0;i<r;i++) {
      g.tri([x,top+.07,z],rim[(i+1)%r],rim[i],green?moss[(i+1)%moss.length]:stone[(i+4)%stone.length]);
    }
  }

  // Compact rock ledge beneath the torii's two posts.
  islet(0,-10.05,6.6,2.38,.66,16,.22,false);
  islet(-12.15,-3.7,3.8,2.60,.65,13,.4);
  islet(-14.65,-4.95,1.65,1.45,-.58,9,.9,false);
  islet(-12.30,1.2,1.35,1.27,-1.30,8,.4,false);
  islet(11.9,-13.6,5.63,3.73,1.10,16,.15);
  islet(16.7,-14.5,2.1,1.6,-.16,10,.45);
  islet(10.2,-17.35,2.45,1.22,-.63,11,.7,false);
  islet(-23.6,-15.9,5.25,2.27,-.56,13,.75);
  islet(-28.5,-19.8,2.25,2.16,-.25,12,.15);
  islet(23.0,-29.9,6.2,2.70,-.34,13,.8);
  islet(28.0,-28.4,2.2,1.41,-1.15,10,.1,false);
  islet(-19.1,9.3,2.5,1.54,-1.60,9,.3,false);

  function pine(x,y,z,scale,mirror,lean) {
    const tip = (p) => [x + p[0]*scale*mirror,y+p[1]*scale,z+p[2]*scale];
    const bark = '#514941', barkLight = '#756354';
    const stems = [[0,0,0],[.12,.87,.10],[-.20,1.68,.17],[.24,2.40,-.05],[.45+lean,3.07,.04],[.60+lean,3.55,.09]];
    const radii = [.22,.18,.14,.12,.08];
    for(let i=0;i<radii.length;i++) {
      g.line(tip(stems[i]),tip(stems[i+1]),scale*radii[i],i%2 ? barkLight : bark,7);
    }
    const boughs = [
      {from:1,path:[[-.35,1.07,.02],[-.96,1.01,.18],[-1.31,1.48,.23]],width:1.04},
      {from:2,path:[[.52,1.62,.08],[1.16,1.51,-.05],[1.63,1.96,-.08]],width:1.28},
      {from:2,path:[[-.69,1.84,-.19],[-1.19,1.98,-.40],[-1.48,2.47,-.44]],width:1.04},
      {from:3,path:[[.78,2.46,.27],[1.01,2.54,.48],[1.20,2.86,.50]],width:.78},
      {from:4,path:[[-.08+lean,2.90,.06],[-.64+lean,2.92,-.10],[-.87+lean,3.28,-.12]],width:.80},
      {from:5,path:[[.77+lean,3.58,.08],[1.0+lean,3.69,.06]],width:1.05}
    ];
    const greens = ['#234f4c','#375d52','#4b715e','#69856b'];
    boughs.forEach((b,idx)=>{
      let from=stems[b.from];
      b.path.forEach((p,i)=>{
        g.line(tip(from),tip(p),scale*(.085-i*.019),i===0?bark:barkLight,6);
        from=p;
      });
      const center=tip(from), w=scale*b.width;
      const lobes=[[-.39,0,.03,.69],[.36,.06,-.03,.74],[-.08,.12,.18,.82],[-.11,.02,-.26,.57]];
      lobes.forEach(([dx,dy,dz,size],i)=>{
        const px=center[0]+dx*w,py=center[1]+dy*w,pz=center[2]+dz*w;
        g.sphere(px,py,pz,size*w,.19*w,.45*w,i===0?greens[0]:greens[1+(idx+i)%2],8,3);
        if(i===2 || i===1) g.sphere(px-.1*w,py+.12*w,pz-.04*w,size*w*.77,.12*w,.33*w,greens[2+(idx+i)%2],7,3);
        if(i===2 || i===1) for(let j=0;j<4;j++) {
          const a=j*1.571+idx*1.21+i;
          const nx=px+Math.cos(a)*size*w*.68,nz=pz+Math.sin(a)*w*.37;
          const shade=greens[1+(idx+i+j)%3],root=[nx,py+.12*w,nz];
          // Needled fans extend in the direction of their bough. Individual
          // sawtooth silhouettes catch light differently from the dark pad below.
          for(let k=0;k<5;k++){
            const angle=a+.45*(k-2),cs=Math.cos(angle),sn=Math.sin(angle);
            const reach=w*(.24+.055*Math.sin(2.3*k+a));
            const leaf=[nx+cs*reach,py+w*(.16+.04*Math.cos(k+a)),nz+sn*reach];
            g.tri(root,[nx+cs*reach*.51-sn*w*.095,py+.125*w,nz+sn*reach*.51+cs*w*.095],
              leaf,shade);
            g.tri(root,leaf,[nx+cs*reach*.48+sn*w*.086,py+.10*w,nz+sn*reach*.48-cs*w*.086],
              greens[(idx+j+k)%3]);
          }
        }
      });
    });
    for (const [dx,dz] of [[.45,.17],[-.45,.16],[.09,-.46]]) {
      g.line(tip([dx,.03,dz]),tip([0,.31,0]),scale*.083,bark,6);
    }
  }
  pine(-13.0,.68,-4.20,.95,-1,.18);
  pine(14.55,1.05,-14.2,1.15,1,-.13);
  pine(-23.4,-.54,-16.0,.62,-1,.10);
  pine(-25.5,-.55,-16.35,.42,1,-.12);
  pine(22.8,-.28,-30.00,.64,-1,-.06);
  pine(24.1,-.28,-30.2,.42,1,0);

  // The canopy grows in separate wind-swept fans. Branch and blossom clusters
  // share an axis, leaving open windows of sky between the lower and upper limbs.
  function floweringTree(x,y,z) {
    const world=([a,b,c])=>[x+a,y+b,z+c];
    const bark=['#3c313a','#503747','#684452','#815860'];
    function limb(points,radii,colors=bark) {
      for(let i=1;i<points.length;i++){
        g.tube(world(points[i-1]),world(points[i]),radii[i-1],radii[i],
          radii[0]>.25?8:5,colors[(i-1)%colors.length]);
      }
    }
    const trunk=[[0,0,0],[-.34,.50,.07],[-.33,1.08,-.06],[.02,1.47,-.13],
      [.09,1.92,-.10],[-.19,2.38,-.16],[-.12,2.86,-.23]];
    limb(trunk,[.45,.36,.33,.31,.26,.21,.17]);
    for(const [a,d] of [[.5,1.15],[1.8,.87],[3.3,1.22],[4.8,.94],[5.7,.76]]) {
      limb([[Math.cos(a)*d,.01,Math.sin(a)*d*.74],
        [Math.cos(a)*d*.47,.11,Math.sin(a)*d*.38],
        [-.15,.42,.04]],[.035,.13,.21]);
    }
    // Fractured bark ridges twist on the flanks, rather than forming rings.
    for(let i=0;i<5;i++){
      const a=i*1.23;
      const seam=trunk.slice(0,5).map(([xx,yy,zz],j)=>[xx+Math.cos(a+j*.23)*(.38-.028*j),
        yy+.08,zz+Math.sin(a+j*.23)*(.38-.028*j)]);
      limb(seam,[.019,.025,.02,.018,.009],['#8b6764','#6c4a4b']);
    }
    // Each bough has a different rhythm. Coordinates describe its growth rather
    // than a regular radial crown. Long side limbs flatten low before turning up.
    const boughs=[
      {root:2,elbow:[-.85,1.50,.24],knee:[-1.83,1.87,.35],tip:[-2.67,2.45,.27],w:1.04},
      {root:3,elbow:[.72,1.64,.27],knee:[1.83,1.99,.51],tip:[2.77,2.56,.54],w:1.03},
      {root:4,elbow:[.35,2.27,-.63],knee:[1.34,2.75,-1.03],tip:[2.14,3.39,-1.25],w:.89},
      {root:4,elbow:[-.48,2.24,.42],knee:[-1.15,2.57,.96],tip:[-1.62,3.17,1.15],w:.94},
      {root:6,elbow:[-.59,3.15,-.43],knee:[-1.29,3.29,-.62],tip:[-1.74,3.83,-.82],w:.84},
      {root:6,elbow:[.21,3.29,-.28],knee:[.81,3.61,-.41],tip:[1.30,4.14,-.27],w:1.00},
      {root:6,elbow:[-.12,3.31,-.23],knee:[-.55,3.72,-.03],tip:[-.66,4.33,.16],w:.78}
    ];
    const palette=['#713e61','#8f5373','#a96b87','#c98098','#d999a5','#ecc1bf','#ffe3cc'];
    function corolla(origin,r,turn) {
      const o=world(origin), normalAngle=turn*.35;
      // Flowers tilt partly toward the camera and partly toward the evening light.
      for(let i=0;i<5;i++){
        const a=tau*i/5+turn,cs=Math.cos(a),sn=Math.sin(a);
        const point=(d,side,lift)=>[o[0]+(cs*d-sn*side)*r,
          o[1]+(sn*d+cs*side)*r*.66+lift*r,
          o[2]+(sn*d+cs*side)*r*.69+normalAngle*.008];
        const mid=point(.81,0,.03),l=point(.65,.29,.02),rr=point(.65,-.29,.025);
        g.tri(o,rr,mid,i%3===0?'#ffeacb':'#f3c8c0');
        g.tri(o,mid,l,i%2===0?'#f7d8c6':'#dfa8b1');
      }
    }
    function cloud(v,w,angle,rank) {
      const rings=[],count=9;
      const co=Math.cos(angle),si=Math.sin(angle);
      const project=(u,h,k)=>world([v[0]+co*u-si*k,v[1]+h,v[2]+si*u+co*k]);
      const edge=Array.from({length:count},()=>.82+.30*random());
      for(const [scale,h] of [[.48,-.17],[.95,-.045],[1.,.04],[.70,.19],[.24,.26]]) {
        const ring=[];
        for(let i=0;i<count;i++){
          const a=tau*i/count;
          ring.push(project(Math.cos(a)*w*scale*edge[i],w*(h+.034*Math.sin(i*2.7+rank)),
            Math.sin(a)*w*.67*scale*edge[i]));
        }
        rings.push(ring);
      }
      for(let j=0;j<4;j++)for(let i=0;i<count;i++){
        const n=(i+1)%count;
        // A wine-coloured underside and pale ridgeline give direction to the mass.
        const level=Math.min(6,Math.max(0,j+(i%4===0?1:0)+(j>1&&i>4?1:0)));
        g.tri(rings[j][i],rings[j][n],rings[j+1][i],palette[level]);
        g.tri(rings[j][n],rings[j+1][n],rings[j+1][i],palette[Math.min(6,level+(i%3===1?1:0))]);
      }
      const top=project(-.08*w,.28*w,0);
      for(let i=0;i<count;i++)g.tri(rings[4][i],rings[4][(i+1)%count],top,palette[4+i%3]);
      for(let i=0;i<13;i++){
        const a=i*2.399+rank,rad=.96*Math.sqrt((i+.5)/13);
        const origin=[v[0]+(co*Math.cos(a)-si*Math.sin(a)*.67)*rad*w,
          v[1]+(.25-.095*rad)*w+.015,
          v[2]+(si*Math.cos(a)+co*Math.sin(a)*.67)*rad*w];
        corolla(origin,(.065+random()*.060)*w,a);
      }
    }
    boughs.forEach(({root,elbow,knee,tip,w},i)=>{
      const start=trunk[root],angle=Math.atan2(tip[2]-elbow[2],tip[0]-elbow[0]);
      limb([start,elbow,knee,tip],[.19,.12,.074,.025]);
      [knee,tip].forEach((base,j)=>{
        for(let side=-1;side<=1;side+=2){
          const a=angle+side*(j===0?.81:.70),range=w*(j===0?.62:.44);
          const twist=[base[0]+Math.cos(a)*range*.50,base[1]+.10,base[2]+Math.sin(a)*range*.50];
          const end=[base[0]+Math.cos(a)*range,base[1]+.25+.14*j,base[2]+Math.sin(a)*range];
          limb([base,twist,end],[.052,.027,.014],['#65424b','#77515b']);
          cloud(end,w*(j===0?.70:.86),a,i+j);
          if(side===-1){
            const bud=[end[0]+Math.cos(a)*w*.55,end[1]+w*.09,end[2]+Math.sin(a)*w*.55];
            limb([end,bud],[.029,.011],['#965f64']);
            corolla(bud,.09*w,a);
          }
        }
      });
    });
  }
  floweringTree(-11.35,.70,-3.55);

  // Loose clusters of sedges, weathered rocks and trailing plants tie the
  // level tops to their fractured shoreline. All foliage has a real silhouette.
  function sedge(x,y,z,size) {
    const colors=['#667d61','#82946a','#96a27a','#547361'];
    for(let j=0;j<8;j++){
      const a=j*2.40+random()*.35, length=size*(.55+.67*random()),w=size*.085;
      const b=[x+Math.cos(a)*size*.20,y,z+Math.sin(a)*size*.2];
      const t=[b[0]+Math.cos(a)*length*.55,b[1]+length,b[2]+Math.sin(a)*length*.55];
      const l=[b[0]-Math.sin(a)*w,b[1],b[2]+Math.cos(a)*w],r=[b[0]+Math.sin(a)*w,b[1],b[2]-Math.cos(a)*w];
      g.tri(l,t,r,colors[j%4]);
    }
  }
  for(const [x,y,z,rx,rz,count] of [[-12.15,.70,-3.7,2.35,1.51,30],[11.9,1.16,-13.6,3.85,2.30,32],[-23.6,-.49,-15.9,3.6,1.25,12],[0,.70,-10.05,4.90,1.33,21]]) {
    for(let i=0;i<count;i++){
      const a=i*tau/count+.17*random(),f=.84+.16*random();
      const xx=x+Math.cos(a)*rx*f,zz=z+Math.sin(a)*rz*f;
      if(i%4===0){
        const r=.21+random()*.37;
        g.sphere(xx,y+.04,zz,r,r*.49,r*.68,stone[2+i%3],7,3);
        g.sphere(xx-.035,y+r*.28,zz-.025,r*.71,r*.28,r*.55,moss[1+i%3],7,3);
      }else sedge(xx,y-.02,zz,.19+random()*.20);
    }
    for(let i=0;i<7;i++){
      const a=tau*(i+.33)/7,d=.7+random()*.35,xx=x+Math.cos(a)*rx*1.58,zz=z+Math.sin(a)*rz*1.6;
      g.sphere(xx,-2.16,zz,d,d*.61,d*.72,stone[i%4],7,3);
    }
  }

  function waysideShrine(x,y,z) {
    // Veranda, a three-step stoop, eaves, mortised rails and cypress doors.
    g.box(x,y+.10,z,3.35,.20,2.75,'#667579');
    g.box(x,y+.31,z,2.98,.22,2.40,'#6f5945');
    for(let i=0;i<3;i++) g.box(x,y+.06+i*.095,z+1.67-i*.17,1.42,.12,.25,'#a4a493');
    g.box(x,y+1.17,z-.13,2.28,1.53,1.52,'#d0b38b');
    for(const dx of [-1.22,1.22]) for(const dz of [-.88,.88]) {
      g.box(x+dx,y+1.25,z+dz,.16,1.72,.16,'#97503c');
      g.box(x+dx,y+.51,z+dz,.23,.17,.23,'#4a5050');
    }
    g.box(x,y+1.89,z+.93,2.73,.19,.16,'#744738');
    // Two recessed shōji panels are lit by the shrine's interior. Their wooden
    // battens cast small real shadows. The upper fascia has a different finish.
    g.box(x,y+1.14,z+.645,1.56,1.32,.08,'#433c42');
    for(const dir of [-1,1]){
      const door=x+dir*.368;
      g.box(door,y+1.20,z+.705,.626,1.11,.034,'#ffc986');
      for(const ix of [-.305,0,.305])g.box(door+ix,y+1.20,z+.735,.027,1.14,.043,'#684a43');
      for(const dy of [-.55,-.26,.045,.36,.55])
        g.box(door,y+1.20+dy,z+.737,.62,.030,.044,'#795846');
    }
    for(const dx of [-.82,.82])g.box(x+dx,y+1.16,z+.744,.086,1.42,.09,'#74483d');
    for(const h of [.46,1.85])g.box(x,y+h,z+.746,1.76,.075,.12,'#ba8d5f');
    for(const side of [-1,1]){
      // Rails leave the doorway open; each end has a bronze fastening.
      const railX=x+side*.97;
      g.box(railX,y+.80,z+1.07,.84,.06,.073,'#965340');
      g.box(railX+side*.37,y+.70,z+1.07,.082,.53,.08,'#74483e');
      g.box(railX+side*.37,y+.97,z+1.07,.11,.035,.11,'#aa8d60');
      g.box(x+side*1.35,y+.80,z+.24,.060,.06,1.70,'#81483d');
    }
    g.box(x,y+2.01,z,2.85,.13,2.20,'#53454b');
    // Copper tile courses follow a concave roof profile. Their line thins
    // toward the ridge, where a curved header picks up the evening light.
    const sections=[],span=12, colors=['#41575e','#51676b','#58726f','#617b77'];
    for(let i=0;i<=span;i++){
      const u=i/(span/2)-1,e=Math.abs(u),hip=e*e*e;
      sections.push([
        [x+u*2.00,y+2.17+.28*hip,z+1.55],[x+u*1.92,y+2.20+.22*hip,z+1.33],
        [x+u*1.74,y+2.32+.16*hip,z+.96],[x+u*1.51,y+2.55+.10*hip,z+.51],
        [x+u*1.35,y+2.91+.045*hip,z],[x+u*1.51,y+2.55+.1*hip,z-.51],
        [x+u*1.74,y+2.32+.16*hip,z-.96],[x+u*1.92,y+2.20+.22*hip,z-1.33],
        [x+u*2.00,y+2.17+.28*hip,z-1.55]]);
    }
    for(let i=0;i<span;i++){
      const a=sections[i],b=sections[i+1];
      for(let j=0;j<8;j++){
        const level=j<4?j:7-j, t=(i+level)%7;
        g.quad(a[j],a[j+1],b[j+1],b[j],t===0?'#687d78':colors[level]);
      }
      for(const j of [0,8]){
        const low=p=>[p[0],p[1]-.12,p[2]];
        g.quad(a[j],b[j],low(b[j]),low(a[j]),'#62463f');
        g.line(a[j],b[j],.041,'#b7a283',5);
      }
    }
    for(let i=0;i<=span;i++){
      const cut=sections[i],fr=i===0||i===span;
      for(let j=0;j<8;j++){
        const off=(p,h)=>[p[0],p[1]+h,p[2]];
        g.line(off(cut[j],.028),off(cut[j+1],.028),fr?.047:.025,
          fr?'#b59868':(i%3===0?'#85948a':'#708782'),5);
      }
      if(i%2===0)g.line([cut[0][0],cut[0][1]-.045,cut[0][2]],
        [cut[0][0],cut[0][1]-.045,cut[0][2]+.09],.041,'#baa077',6);
    }
    for(const sect of [sections[0],sections[span]]) {
      const lower=[sect[4][0],y+2.22,sect[4][2]];
      g.tri(sect[0],sect[4],lower,'#735d51');g.tri(sect[4],sect[8],lower,'#624f4a');
      g.beam(sect[0],lower,.05,.077,'#ae805e');g.beam(sect[8],lower,.05,.077,'#ae805e');
    }
    const ridgeLeft=sections[0][4],ridgeRight=sections[span][4];
    g.line(ridgeLeft,ridgeRight,.086,'#775f50',8);
    for(const [end,dir] of [[ridgeLeft,-1],[ridgeRight,1]]){
      const curl=[end[0]+dir*.24,end[1]+.09,end[2]];
      g.line(end,curl,.076,'#b99b6e',7);
      g.line(curl,[curl[0]+.13*dir,curl[1]+.16,curl[2]],.047,'#a38561',6);
    }
  }
  waysideShrine(11.55,1.15,-13.65);
}

/* Paper lantern installations. The curved strings frame both sides of the gate;
   their paper lantern centres are also the renderer's light positions. */
const festivalSetup = (() => {
  const hanging = [], piers = [], front = [];
  const curve = (side,t) => [
    side * (4.11 + 6.43*t),
    5.82 + .05*t - 1.03*Math.sin(Math.PI*t),
    -9.19 + 3.48*t + .21*Math.sin(Math.PI*t)
  ];
  for (const side of [-1,1]) {
    const post = curve(side,1);
    piers.push({side,post});
    [.16,.38,.61,.84].forEach((t,index) => {
      const attach = curve(side,t);
      const h = [.94,.85,1.00,.89][index];
      const drop = [.11,.24,.13,.21][index];
      hanging.push({p:[attach[0], attach[1]-drop-h*.5, attach[2]],
        h,rad:[.37,.35,.41,.37][index],attach,side,index});
    });
    const z=side<0 ? 2.85 : 2.10;
    const postX=side*6.94;
    const attach=[side*7.61,3.54,z-.08];
    const h=.98;
    front.push({p:[attach[0],2.76,attach[2]],h,rad:.40,attach,side,index:side<0?4:5,postX,z});
  }
  const floats = [
    {p:[-8.25,-1.92,5.25],s:.85,ry:.20}, {p:[-9.47,-1.89,6.94],s:1.04,ry:-.40},
    {p:[8.37,-1.90,6.32],s:.98,ry:.54}, {p:[10.25,-1.97,4.87],s:.75,ry:-.29},
    {p:[11.26,-1.98,-1.46],s:.69,ry:.22}
  ];
  return {curve,hanging,piers,front,floats};
})();
const festivalLights = [
  ...festivalSetup.front.map(l=>({p:l.p,r:2.9,intensity:.92})),
  ...[-1,1].map(s=>({p:[s*8.18,2.54,-4.20],r:3.0,intensity:.79})),
  ...festivalSetup.hanging.map(l=>({p:l.p,r:2.85,intensity:.76})),
  ...festivalSetup.floats.map(l=>({p:l.p,r:1.70*l.s,intensity:.60}))
];

function buildFestival(g) {
  const f=festivalSetup, tau=2*Math.PI;
  const cord='#695448', iron='#35333a', cordLight='#b09a78', timber='#67443d';
  const rim='#694436', darkRib='#9f6842', redSeal='#a94e37', brass='#b08b58';
  // This small family of warm paper colours is distinct from wax, stone or red lacquer.
  const cream=['#ffd18a','#ffe2a5','#ffd18a','#ffca78'];
  const amber=['#ffb355','#ffc476','#ffb355','#ffd18a'];

  function taperedSurface(x,z,h,base,rad,row,sides,phase) {
    return Array.from({length:sides},(_,i)=>{
      const a=i*tau/sides+phase;
      return [x+rad*row[1]*Math.cos(a),base+h*row[0],z+rad*.97*row[1]*Math.sin(a)];
    });
  }
  function paperLantern(item) {
    const {p:[x,y,z],h,rad,attach,index,side}=item;
    const base=y-h/2, sides=12, phase=.08*index;
    const palette=(index%3===0 || index===5)?cream:amber;
    // The change of radius through the washi body and its raised paper seams
    // remains legible from the side when the viewer walks around the scene.
    const rows=[[.02,.52],[.10,.79],[.23,.96],[.40,1.02],[.64,1.01],[.80,.95],[.91,.79],[.98,.54]];
    const rings=rows.map(row=>taperedSurface(x,z,h,base,rad,row,sides,phase));
    for(let j=0;j<rings.length-1;j++){
      const lo=rings[j],hi=rings[j+1];
      for(let i=0;i<sides;i++){
        const end=(i+1)%sides;
        g.quad(lo[i],hi[i],hi[end],lo[end],palette[(i+2*j)%palette.length]);
      }
    }
    const rib=(level,radius,col)=>{
      const low=taperedSurface(x,z,h,base,rad,[level-.009,radius],sides,phase);
      const high=taperedSurface(x,z,h,base,rad,[level+.009,radius],sides,phase);
      for(let i=0;i<sides;i++){
        const e=(i+1)%sides;
        g.quad(low[i],high[i],high[e],low[e],col);
      }
    };
    rib(.15,.874,darkRib);rib(.31,1.002,'#de9d63');rib(.71,1.004,'#d69157');rib(.87,.864,darkRib);
    g.cylinder(x,base+.048*h,z,rad*.66,rad*.74,h*.07,sides,rim);
    g.cylinder(x,base+.966*h,z,rad*.65,rad*.55,h*.09,sides,rim);
    g.cylinder(x,base+.992*h,z,rad*.57,rad*.52,h*.025,sides,brass);
    g.cylinder(x,base-.012*h,z,rad*.46,rad*.53,h*.05,sides,brass);
    // Small lozenge cut in the festival seal. It repeats on the lake-facing side.
    for(const dir of [-1,1]){
      const zz=z+dir*rad, cs=rad*.26;
      g.quad([x, y+cs*1.28, zz],[x+cs*.78,y+.012,zz+dir*.009],
        [x,y-cs*1.04,zz],[x-cs*.78,y+.012,zz+dir*.009],redSeal);
      g.tri([x-cs*.4,y-.008,zz+dir*.014],[x+cs*.32,y+cs*.4,zz+dir*.014],
        [x+cs*.08,y-.006,zz+dir*.015],palette[1]);
    }
    const top=base+h;
    for(const sign of [-1,1])
      g.line([x+sign*rad*.28,top,z],[x,top+.077,z],.014,iron,4);
    g.line([x,top+.077,z],attach,.018,cord,5);
    // A folded red paper tab casts a small, real shadow below each lantern.
    g.line([x,base-.017,z],[x+.009*side,base-.108,z],.011,redSeal,4);
    const tabY=base-.104;
    g.quad([x-.043,tabY,z],[x+.044,tabY,z],[x+.045+side*.015,tabY-.10,z+.012],
      [x-.042+side*.015,tabY-.10,z+.012],'#ac4837');
    g.quad([x-.042+side*.015,tabY-.10,z+.012],[x+.045+side*.015,tabY-.10,z+.012],
      [x+.023+side*.05,tabY-.20,z+.043],[x-.027+side*.05,tabY-.18,z+.043],'#ce5b43');
  }

  for(const {side,post:[x,y,z]} of f.piers){
    // Weathered pile and granite foot descend below water, visibly mooring the string.
    g.cylinder(x,-1.65,z,.39,.29,1.9,8,'#565d62');
    g.cylinder(x,2.31,z,.135,.102,7.23,9,timber);
    g.cylinder(x,4.15,z,.14,.14,.08,9,cordLight);
    g.cylinder(x,y-.07,z,.14,.14,.10,9,brass);
    g.cylinder(x,y+.10,z,.135,.09,.13,9,iron);
    const anchor=f.curve(side,0);
    g.line([side*4.11,5.82,-9.43],anchor,.041,iron,6);
    let prev=anchor;
    for(let i=1;i<=13;i++){
      const next=f.curve(side,i/13);
      g.line(prev,next,.028,cord,5);prev=next;
    }
  }
  for(const item of f.hanging)paperLantern(item);
  for(const item of f.front){
    const {postX:x,z,side,attach}=item;
    g.box(x,.87,z,.34,.17,.34,'#616762');
    g.cylinder(x,2.25,z,.080,.063,2.72,7,'#605043');
    g.line([x,3.56,z],attach,.053,'#60483a',6);
    g.line([x,3.03,z],[x+side*.40,3.54,z-.05],.039,timber,5);
    for(const yy of [1.01,2.69,3.47])g.cylinder(x,yy,z,.091,.088,.062,8,cordLight);
    paperLantern(item);
  }

  // Paper votives on thin floating timber trays. Each face has a differently
  // coloured edge so their square, translucent-paper construction reads in orbit.
  for(const {p:[x,y,z],s,ry} of f.floats){
    const a=Math.cos(ry),b=Math.sin(ry);
    const local=(u,h,v)=>[x+s*(u*a+v*b),y+s*h,z+s*(-u*b+v*a)];
    const tray=-2.35+.056*s;
    g.box(x,tray,z,.73*s,.12*s,.71*s,'#68483c',ry);
    g.box(x,tray+.065*s,z,.68*s,.045*s,.66*s,brass,ry);
    const half=.239, down=(tray-y)/s+.09;
    const corners=[[-half,-half],[half,-half],[half,half],[-half,half]];
    for(let i=0;i<4;i++){
      const [u,v]=corners[i],[uu,vv]=corners[(i+1)%4];
      g.quad(local(u,down,v),local(uu,down,vv),local(uu,.32,vv),local(u,.32,v),
        i%2?'#ffe2a5':'#ffd18a');
      g.line(local(u,down,v),local(u,.346,v),.018*s,rim,4);
      g.line(local(u,.334,v),local(uu,.334,vv),.017*s,darkRib,4);
    }
    g.sphere(x,y+.16*s,z,.065*s,.14*s,.065*s,'#ffdea2',8,3);
  }
}

/*
 * Ground-contact visibility for the terraced arena. Mesh coordinates are in
 * metres. Sampling only the shallow band immediately above the playing height
 * keeps hanging lamps and tree canopies from falsely darkening the floor.
 */
function makeArenaContact(world) {
  const width=192, height=176;
  const minX=-21, minZ=-23, dx=42/width, dz=39/height;
  const floor=.82, near=floor+.055, far=floor+.58;
  const occupancy=new Float32Array(width*height);

  function stamp(x,z,value) {
    const ix=Math.floor((x-minX)/dx), iz=Math.floor((z-minZ)/dz);
    if(ix<0||iz<0||ix>=width||iz>=height)return;
    const i=iz*width+ix;
    if(value>occupancy[i])occupancy[i]=value;
  }
  // Rasterize the line where an upright or very narrow face crosses the
  // receiving band. A top-down triangle rasterizer alone misses a vertical wall.
  function slice(ax,ay,az,bx,by,bz,cx,cy,cz,level,value) {
    const a=ay<=level,b=by<=level,c=cy<=level;
    if(a===b&&b===c)return;
    let x0,z0,x1,z1,t;
    if(a!==b) {
      t=(level-ay)/(by-ay); x0=ax+(bx-ax)*t; z0=az+(bz-az)*t;
      if(a!==c){t=(level-ay)/(cy-ay); x1=ax+(cx-ax)*t; z1=az+(cz-az)*t;}
      else {t=(level-by)/(cy-by); x1=bx+(cx-bx)*t; z1=bz+(cz-bz)*t;}
    } else {
      t=(level-ay)/(cy-ay); x0=ax+(cx-ax)*t; z0=az+(cz-az)*t;
      t=(level-by)/(cy-by); x1=bx+(cx-bx)*t; z1=bz+(cz-bz)*t;
    }
    const steps=Math.max(1,Math.ceil(Math.max(Math.abs(x1-x0)/dx,Math.abs(z1-z0)/dz)*1.5));
    for(let k=0;k<=steps;k++)stamp(x0+(x1-x0)*k/steps,z0+(z1-z0)*k/steps,value);
  }

  for(let i=0;i<world.length;i+=27) {
    const ay=world[i+1],by=world[i+10],cy=world[i+19];
    if(Math.max(ay,by,cy)<near||Math.min(ay,by,cy)>far)continue;
    const ax=world[i],az=world[i+2],bx=world[i+9],bz=world[i+11],cx=world[i+18],cz=world[i+20];
    const x0=Math.max(0,Math.floor((Math.min(ax,bx,cx)-minX)/dx));
    const x1=Math.min(width-1,Math.floor((Math.max(ax,bx,cx)-minX)/dx));
    const z0=Math.max(0,Math.floor((Math.min(az,bz,cz)-minZ)/dz));
    const z1=Math.min(height-1,Math.floor((Math.max(az,bz,cz)-minZ)/dz));
    if(x0>x1||z0>z1)continue;
    const abx=bx-ax, abz=bz-az, acx=cx-ax, acz=cz-az;
    const det=abx*acz-acx*abz;
    const strength=Math.min(1,Math.max(0,(Math.max(ay,by,cy)-floor)/.38));
    slice(ax,ay,az,bx,by,bz,cx,cy,cz,floor+.14,strength);
    if(Math.abs(det)<.00001)continue;
    for(let z=z0;z<=z1;z++){
      const pz=minZ+(z+.5)*dz-az;
      for(let x=x0;x<=x1;x++){
        const px=minX+(x+.5)*dx-ax;
        const u=(px*acz-pz*acx)/det,v=(abx*pz-abz*px)/det;
        if(u<0||v<0||u+v>1)continue;
        const y=ay+(by-ay)*u+(cy-ay)*v;
        if(y<near||y>far)continue;
        const weight=strength*Math.min(1,(y-near)/.14);
        const j=z*width+x;
        if(weight>occupancy[j])occupancy[j]=weight;
      }
    }
  }

  // Two spatial scales share the same binomial filter. Near support edges the
  // tight lobe grounds the mesh; the wider lobe softens the penumbra.
  function blur(source) {
    const h=new Float32Array(source.length), result=new Float32Array(source.length);
    for(let j=2*width;j<(height-2)*width;j++) {
      const col=j%width;
      if(col<2||col>=width-2)continue;
      h[j]=(source[j-2]+4*source[j-1]+6*source[j]+4*source[j+1]+source[j+2])/16;
    }
    for(let j=2*width;j<(height-2)*width;j++)
      result[j]=(h[j-2*width]+4*h[j-width]+6*h[j]+4*h[j+width]+h[j+2*width])/16;
    return result;
  }
  const tight=blur(occupancy),soft=blur(blur(tight));
  const data=new Uint8Array(width*height*4);
  for(let i=0;i<occupancy.length;i++) {
    const value=Math.round(255*(1-.28*tight[i]-.24*soft[i]));
    data[4*i]=data[4*i+1]=data[4*i+2]=value; data[4*i+3]=255;
  }
  return {data,width,height};
}

/* A 4-layer light volume shares the paper lanterns' positions with the actual meshes.
   It gives adjacent stone and timber a pool of warm light at a fixed shading cost. */
function makeLanternVolume(lights) {
  const size=96, levels=[-2.35,.8,4.0,7.2], side=2*size, data=new Uint8Array(side*side*4);
  for(let plane=0;plane<4;plane++)for(let j=0;j<size;j++)for(let i=0;i<size;i++){
    const x=-19+(i+.5)*38/size, z=-19+(j+.5)*31/size, y=levels[plane];
    let E=0,dx=0,dy=0,dz=0;
    for(const light of lights){
      const vx=light.p[0]-x,vy=light.p[1]-y,vz=light.p[2]-z,d2=vx*vx+vy*vy+vz*vz;
      const range=light.r*1.42, cut=Math.max(0,1-d2/(range*range));
      const power=light.intensity*cut*cut/(1+.40*d2),scale=power/Math.sqrt(Math.max(.12,d2));
      E+=power;dx+=vx*scale;dy+=vy*scale;dz+=vz*scale;
    }
    const l=Math.max(.001,Math.hypot(dx,dy,dz)),k=4*((i+(plane%2)*size)+(j+(plane>>1)*size)*side);
    data[k]=Math.round(255*Math.min(1,E/2));data[k+1]=Math.round(127.5*(1+dx/l));
    data[k+2]=Math.round(127.5*(1+dy/l));data[k+3]=Math.round(127.5*(1+dz/l));
  }
  return {data,width:side,height:side};
}
const glowVertex=`
attribute vec3 aPosition;attribute vec2 aCorner;attribute float aSize;
uniform mat4 uCamera;uniform vec3 uRight,uUp;
varying vec2 vUV;varying float vSeed;
void main(){vUV=aCorner;vSeed=aPosition.x+aPosition.z;
  vec3 center=aPosition;
  // A camera-facing halo centered on the glowing surface, in world space.
  vec3 close=normalize(cross(uRight,uUp));
  center+=close*.37;
  gl_Position=uCamera*vec4(center+(uRight*aCorner.x+uUp*aCorner.y)*aSize,1.);
}`;
const glowFragment=`precision mediump float;varying vec2 vUV;varying float vSeed;uniform float uTime;
void main(){float r=dot(vUV,vUV);if(r>=1.)discard;
 float outer=exp(-4.8*r)*(1.-smoothstep(.48,1.,r));
 float radiance=outer*(.22+.012*sin(uTime*1.6+vSeed));
 gl_FragColor=vec4(1.,.53,.21,radiance);
}`;

/* A small periodic height field. Red is mineral deposition, green/blue are
   the two height gradients, alpha is the distance to a subsurface vein. */
function mineralSurface() {
  const N=128, h=new Float32Array(N*N),veins=new Uint8Array(N*N);
  const bytes=new Uint8Array(N*N*4);
  function hash(x,y){
    let h=Math.imul(x+167,134775813)^Math.imul(y+71,1103515245);
    h=Math.imul(h^(h>>>16),2246822519);
    return ((h^(h>>>13))>>>0)/4294967296;
  }
  function noise(x,y,k){
    x*=k;y*=k;const i=Math.floor(x),j=Math.floor(y);
    let u=x-i,v=y-j;u*=u*(3-2*u);v*=v*(3-2*v);
    const pre=(a,b)=>hash(((i+a)%k+k)%k,((j+b)%k+k)%k);
    const a=pre(0,0),b=pre(1,0),c=pre(0,1),d=pre(1,1);
    return (a+u*(b-a))*(1-v)+(c+u*(d-c))*v;
  }
  for(let j=0;j<N;j++)for(let i=0;i<N;i++){
    const u=i/N,v=j/N, bent=noise(u,v,4), t=j*N+i;
    let x=u*3+.32*(bent-.5),y=v*3+.33*(noise(v,u,5)-.5);
    let near=8,next=9,ix=Math.floor(x),iy=Math.floor(y);
    for(let b=-1;b<=1;b++)for(let a=-1;a<=1;a++){
      const xx=ix+a,yy=iy+b,wx=(xx+6)%3,wy=(yy+6)%3;
      const dx=xx+.15+.70*hash(wx+27,wy)-x,dy=yy+.15+.70*hash(wy+43,wx)-y,q=dx*dx+dy*dy;
      if(q<near){next=near;near=q;}else if(q<next)next=q;
    }
    const veinWidth=Math.sqrt(next)-Math.sqrt(near);
    veins[t]=Math.round(255*Math.exp(-42*veinWidth));
    h[t]=.49*noise(u,v,3)+.26*noise(u,v,9)+.15*noise(u,v,21)+.10*noise(u,v,44);
  }
  const at=(x,y)=>h[((y+N)%N)*N+(x+N)%N];
  for(let j=0;j<N;j++)for(let i=0;i<N;i++){
    const t=j*N+i,k=t*4;
    bytes[k]=Math.round(255*h[t]);
    bytes[k+1]=Math.round(127+Math.max(-124,Math.min(124,570*(at(i+1,j)-at(i-1,j)))));
    bytes[k+2]=Math.round(127+Math.max(-124,Math.min(124,570*(at(i,j+1)-at(i,j-1)))));
    bytes[k+3]=veins[t];
  }
  return {data:bytes,width:N,height:N};
}

// The sky and its planar reflection share a low copper sun. All wave masks
// are evaluated in world space so the water keeps its scale during orbit.
const skyFragment = `
precision highp float;
varying vec2 vClip;
uniform vec3 uForward,uRight,uUp;
uniform float uAspect,uTanFov,uTime;
float skyHash(vec2 p){
  vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1117,.1267));
  q+=dot(q,q.yxz+31.32);return fract((q.x+q.y)*q.z);
}
float skyNoise(vec2 p){
  vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(skyHash(i),skyHash(i+vec2(1.,0.)),f.x),
             mix(skyHash(i+vec2(0.,1.)),skyHash(i+1.),f.x),f.y);
}
void main(){
  vec3 dir=normalize(uForward+vClip.x*uRight*uTanFov*uAspect+vClip.y*uUp*uTanFov);
  vec3 sun=normalize(vec3(-.57,.026,-.82));
  float h=max(0.,dir.y),warm=pow(max(0.,dot(dir,sun)),7.);
  vec3 horizon=mix(vec3(.47,.48,.64),vec3(.98,.65,.49),warm);
  vec3 dusk=mix(vec3(.40,.44,.68),vec3(.74,.53,.65),warm);
  vec3 sky=mix(horizon,dusk,smoothstep(.0,.11,h));
  sky=mix(sky,vec3(.28,.34,.61),smoothstep(.055,.24,h));
  sky=mix(sky,vec3(.12,.19,.41),smoothstep(.17,.70,h));

  // Broken, scalloped cloud shelves catch the last rim of warm light.
  vec2 p=dir.xz/(.26+h)+vec2(.00033,-.00015)*uTime;
  float drift=skyNoise(p*2.35+4.);
  vec2 layers=vec2(p.x*3.0+drift,p.y*6.8+1.4*drift);
  float field=.60*skyNoise(layers)+.29*skyNoise(layers*2.13)+.11*skyNoise(layers*4.65);
  float cloud=smoothstep(.49,.65,field)*smoothstep(.002,.047,h)*(1.-smoothstep(.34,.75,h));
  vec3 cloudInk=mix(vec3(.32,.33,.54),vec3(.60,.42,.55),warm);
  sky=mix(sky,cloudInk,cloud*.75);
  float edge=smoothstep(.46,.51,field)*(1.-smoothstep(.53,.60,field));
  sky+=mix(vec3(.033,.023,.052),vec3(.17,.065,.028),warm)*edge*smoothstep(.004,.035,h)*(1.-smoothstep(.16,.40,h));

  float ang=length(dir-sun);
  sky+=vec3(.11,.048,.023)*exp(-17.*ang);
  float disc=(1.-smoothstep(.022,.0238,ang))*smoothstep(-.003,.009,dir.y);
  sky=mix(sky,vec3(1.,.84,.64),disc*(1.-cloud*.74));
  sky+=(skyHash(gl_FragCoord.xy)-.5)/255.;
  gl_FragColor=vec4(sky,1.);
}`;

const waterFragment = `
precision highp float;
varying vec3 vWorld;
varying vec4 vReflectClip;
uniform sampler2D uReflection;
uniform vec3 uEye;
uniform float uTime;
float seaHash(vec2 p){
  vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1127,.1271));q+=dot(q,q.yzx+31.32);return fract((q.x+q.y)*q.z);
}
float seaNoise(vec2 p){
  vec2 i=floor(p), f=fract(p);f=f*f*(3.-2.*f);
  return mix(mix(seaHash(i),seaHash(i+vec2(1.,0.)),f.x),mix(seaHash(i+vec2(0.,1.)),seaHash(i+1.),f.x),f.y);
}
void main(){
  vec2 p=vWorld.xz;vec3 eye=normalize(uEye-vWorld),sun=normalize(vec3(-.57,.026,-.82));
  float t=uTime,dist=length(uEye-vWorld),near=1.-smoothstep(27.,98.,dist);
  float current=seaNoise(p*.117+vec2(-.024,.016)*t);
  float chop=seaNoise(p*.48+vec2(.043,-.063)*t);
  float a=dot(p,vec2(.65,1.14))-.83*t+2.5*current;
  float b=dot(p,vec2(-1.37,.91))-.76*t+1.95*current+.42*chop;
  float c=dot(p,vec2(2.84,3.98))-1.35*t+4.6*chop;
  vec2 slope=.045*vec2(.48,.88)*cos(a)+.034*vec2(-.83,.56)*cos(b)+.025*vec2(.58,.81)*cos(c)*near;
  vec3 n=normalize(vec3(slope.x,1.,slope.y));
  float grazing=1.-clamp(dot(n,eye),0.,1.);
  vec3 reflectedDir=reflect(-eye,n);
  float sunset=pow(max(0.,dot(reflectedDir,sun)),7.);
  vec3 horizon=mix(vec3(.44,.47,.61),vec3(.94,.63,.52),sunset);
  vec2 uv=vReflectClip.xy/max(.0001,vReflectClip.w)*.5+.5;
  uv+=slope*vec2(.086,.098)*(.60+.40*near);
  vec2 valid=smoothstep(vec2(0.),vec2(.025),uv)*(1.-smoothstep(vec2(.975),vec2(1.),uv));
  vec3 mirror=mix(horizon,texture2D(uReflection,clamp(uv,vec2(.001),vec2(.999))).rgb,valid.x*valid.y*step(.0001,vReflectClip.w));
  // Broad coastal shelf underneath the islands. Foam is drawn separately from
  // the mesh intersections so it follows the actual piers, rocks and banks.
  float shallow=1.-smoothstep(.70,1.42,length((p+vec2(.55,.38))/vec2(10.3,12.5))+.16*(current-.5));
  vec3 body=mix(vec3(.048,.104,.215),vec3(.048,.270,.304),.28*current+.64*shallow);
  float fresnel=.28+.64*pow(grazing,2.4);
  vec3 colour=mix(body,mirror,fresnel);

  // The actual warm reflections come from lit geometry in the reflection map.
  float wick=max(0.,mirror.r-max(mirror.g*.96,mirror.b*1.12));
  colour+=vec3(.32,.13,.048)*wick*near;
  float nearGlint=pow(max(0.,dot(n,normalize(sun+eye))),176.);
  float fragments=smoothstep(.32,.74,.57*chop+.43*seaNoise(p*vec2(.75,1.35)+vec2(.17*t,0.)));
  colour+=vec3(.38,.17,.078)*nearGlint*fragments;
  float ripple=smoothstep(.78,.97,sin(c))*(1.-smoothstep(.27,.60,chop))*smoothstep(.40,.75,current)*near;
  colour+=vec3(.03,.095,.103)*ripple;
  // Match the exact background ray at the outer edge of the finite sea mesh.
  vec3 ray=-eye;
  float distantSun=pow(max(0.,dot(ray,sun)),7.);
  vec3 horizonRay=mix(vec3(.47,.48,.64),vec3(.98,.65,.49),distantSun);
  horizonRay+=vec3(.11,.048,.023)*exp(-17.*length(ray-sun));
  colour=mix(colour,horizon,.81*smoothstep(40.,142.,dist));
  colour=mix(colour,horizonRay,smoothstep(83.,190.,dist));
  colour+=(seaHash(gl_FragCoord.xy)-.5)/255.;
  gl_FragColor=vec4(colour,1.);
}`;

const landVertex=`
attribute vec3 aPosition,aNormal,aColor;
uniform mat4 uCamera,uSun;
varying vec3 vWorld,vNormal,vColor;
varying vec4 vShadow;
void main(){
  vWorld=aPosition; vNormal=aNormal; vColor=aColor;
  vShadow=uSun*vec4(aPosition,1.0);gl_Position=uCamera*vec4(aPosition,1.0);
}`;
const landFragment=`
precision highp float;
varying vec3 vWorld,vNormal,vColor;
varying vec4 vShadow;
uniform sampler2D uShadow,uLanternVolume,uContact,uMinerals;
uniform vec3 uEye;
uniform float uShadowStep,uMirror,uFocusX,uFocusPhase,uTime;
float hash(vec2 p){return fract(sin(dot(mod(p,419.0),vec2(73.9823,35.248)))*4738.56);}
float noise(vec2 p){vec2 id=floor(p),f=fract(p); f=f*f*(3.0-2.0*f);return mix(mix(hash(id),hash(id+vec2(1.,0.)),f.x),mix(hash(id+vec2(0.,1.)),hash(id+vec2(1.)),f.x),f.y);}
float lightAt(vec2 uv,float z){
  return step(z, dot(texture2D(uShadow,uv).rgb,vec3(1.,1./255.,1./65025.)));
}

vec4 layer(vec2 uv,vec2 offset){
  return texture2D(uLanternVolume,((clamp(uv,0.,1.)*95.+.5)/96.+offset)*.5);
}
vec4 lanternField(vec3 point){
  vec2 uv=(point.xz+vec2(19.,19.))/vec2(38.,31.);
  if(any(lessThan(uv,vec2(0.)))||any(greaterThan(uv,vec2(1.))))return vec4(0.,.5,1.,.5);
  float h=point.y;
  if(h<.8)return mix(layer(uv,vec2(0.)),layer(uv,vec2(1.,0.)),clamp((h+2.35)/3.15,0.,1.));
  if(h<4.)return mix(layer(uv,vec2(1.,0.)),layer(uv,vec2(0.,1.)),(h-.8)/3.2);
  return mix(layer(uv,vec2(0.,1.)),layer(uv,vec2(1.)),clamp((h-4.)/3.2,0.,1.));
}
void main(){
  if(uMirror>0.5 && vWorld.y < -2.40)discard;
  vec3 n=normalize(vNormal);if(!gl_FrontFacing)n=-n;
  // Orient the visible half of each double-sided surface toward the physical observer.
  vec3 toEye=normalize(uEye-vWorld);
  if(dot(n,toEye)<0.)n=-n;
  vec3 light=normalize(vec3(-0.65,0.88,-0.43));
  float nl=max(dot(n,light),0.0);
  vec3 p=vShadow.xyz/vShadow.w*.5+.5;
  float s=1.;
  if(all(greaterThan(p,vec3(0.))) && all(lessThan(p,vec3(1.)))){
    float z=p.z-max(.00020,.00072*(1.-nl));
    vec2 d=vec2(uShadowStep,0.);
    s=(lightAt(p.xy,z)*2.+lightAt(p.xy+d.xy,z)+lightAt(p.xy-d.xy,z)+lightAt(p.xy+d.yx,z)+lightAt(p.xy-d.yx,z)+lightAt(p.xy+d.xy+d.yx,z)+lightAt(p.xy-d.xy-d.yx,z))/8.;
  }
  float upper=clamp(.5+.5*n.y,0.,1.);
  vec3 ambient=mix(vec3(.35,.38,.53),vec3(.62,.67,.87),upper);
  float occlusion=mix(.77,1.,smoothstep(-2.2,1.2,vWorld.y));
  vec2 floorUV=(vWorld.xz+vec2(21.,23.))/vec2(42.,39.);
  float onFloor=smoothstep(.66,.79,vWorld.y)*(1.-smoothstep(.97,1.16,vWorld.y))*smoothstep(.55,.9,n.y);
  float ao=texture2D(uContact,clamp(floorUV,vec2(0.),vec2(1.))).r;
  occlusion*=mix(1.,ao,onFloor);
  vec2 domain=vWorld.xz+vWorld.y*vec2(.31,1.06);
  float grain=noise(domain*13.7)-.5;
  vec4 surface=texture2D(uMinerals,domain*.39);
  float patches=noise(domain*.94+vec2(noise(domain*.53),.24));
  float stone=1.-smoothstep(.2,.48,max(max(vColor.r,vColor.g),vColor.b)-min(min(vColor.r,vColor.g),vColor.b));
  float strata=noise(vec2(vWorld.y*3.1+patches*.6,domain.x*.43+domain.y*.31));
  float weather=(surface.r-.50)*.135*stone+stone*((patches-.5)*.069+(strata-.5)*.11*(1.-abs(n.y)))+grain*.022;
  float eveningKey=nl*s;
  vec3 col=vColor*(ambient*occlusion+vec3(.46,.29,.21)*eveningKey)+weather;
  float splashZone=(1.-smoothstep(-2.15,-.6,vWorld.y))*stone;
  col=mix(col,col*vec3(.61,.80,.89),splashZone*.75);
  vec4 field=lanternField(vWorld);
  vec3 lampDir=normalize(field.gba*2.-1.+vec3(.0001,.001,0.));
  float facingLamp=.28+.72*max(dot(lampDir,n),0.);
  col+=(.30+vColor*.70)*vec3(1.,.37,.105)*field.r*2.35*facingLamp;
  vec3 halfV=normalize(light+toEye),lampHalf=normalize(lampDir+toEye);
  float reflectivity=clamp((vColor.g+vColor.b)*.5-vColor.r,0.,.6);
  float grazing=pow(1.-clamp(dot(n,toEye),0.,1.),2.);
  float within=step(abs(vWorld.z),7.3);
  float ice=within*(1.-smoothstep(2.05,2.38,abs(vWorld.x)))*smoothstep(.08,.27,reflectivity);
  if(ice>.01){
    // Offset the lower mineral grain in the view direction. It reads through
    // the paler surface markings as the observer moves around the slabs.
    vec2 inset=domain-.13*toEye.xz/max(.33,abs(toEye.y));
    vec4 beneath=texture2D(uMinerals,inset*.36+vec2(.31,-.23));
    float inner=noise(inset*1.72+vec2(noise(inset*3.21),.16));
    float seam=pow(1.-abs(inner-.50)*1.95,9.);
    float sheer=.55+.45*max(n.y,0.);
    col=mix(col,col*vec3(.71,.91,1.15),ice*.59);
    col+=vec3(.06,.18,.22)*ice*(seam*.47+grazing*.65)*sheer;
    float buried=beneath.a*(.22+.48*smoothstep(.35,.68,surface.r));
    vec3 polished=normalize(n+vec3(surface.g-.5,0.,surface.b-.5)*.24*upper);
    col+=ice*vec3(.27,.58,.68)*buried*(.70+.30*grazing);
    col+=ice*vec3(.56,.83,1.)*pow(max(dot(polished,halfV),0.),30.)*.67*s;
    col+=ice*vec3(.92,.56,.27)*pow(max(dot(n,lampHalf),0.),20.)*field.r*.7;
  }
  float wetStone=within*step(2.65,vWorld.x)*step(vWorld.x,7.4)*stone*upper*smoothstep(.30,.72,patches);
  col*=1.-wetStone*.075;
  col+=wetStone*(vec3(.16,.27,.39)*grazing + vec3(.97,.54,.24)*pow(max(dot(n,lampHalf),0.),23.)*field.r);
  // The spring is a distinct mesh material. Narrow lines follow the current
  // downstream, confined to its surface and the waterfall over the front sill.
  if(vWorld.x>2.65 && vWorld.x<7.4 && abs(vWorld.z)<7.54 && vWorld.y<.53){
    float spring=1.-step(.004,distance(vColor,vec3(57.,127.,134.)/255.));
    float spill=1.-step(.004,min(distance(vColor,vec3(112.,170.,172.)/255.),distance(vColor,vec3(80.,147.,151.)/255.)));
    if(spring+spill>.5){
      vec2 flow=vec2(vWorld.x,vWorld.z-min(0.,vWorld.y)*1.5);
      float phase=flow.y*4.4-uTime*1.04+.95*sin(flow.x*3.1+flow.y*.78)+.47*sin(flow.x*5.2-uTime*.33);
      float current=smoothstep(.64,.99,sin(phase))*(.36+.64*noise(flow*2.7+vec2(0.,-.25)*uTime));
      vec3 jade=mix(vec3(.090,.292,.327),vec3(.130,.394,.403),s*nl);
      col=mix(jade,vec3(.325,.544,.563),.25*grazing+.32*current)+vec3(.07,.08,.08)*spill;
      col+=vec3(.38,.23,.09)*field.r*(.28+.50*current);
    }
  }
  float hotZone=within*(1.-smoothstep(1.98,2.32,abs(vWorld.x+5.)));
  float molten=hotZone*smoothstep(.64,.94,vColor.r)*smoothstep(.28,.65,vColor.r-vColor.b)*smoothstep(.16,.66,vColor.g);
  col=mix(col,vColor*vec3(1.10,1.06,.92)+vec3(.04,.04,.025),molten*.97);
  // Only painted lamp paper and the gridded shoji material are emissive.
  float paper=step(.994,vColor.r)*smoothstep(.63,.77,vColor.g)*smoothstep(.25,.37,vColor.b)
             *(1.-smoothstep(.69,.85,vColor.b))*(1.-hotZone);
  col=mix(col,vec3(1.,.54+.34*vColor.g,.19+.52*vColor.b)*(1.-.03*(.5-grain)),paper);
  float blossom=smoothstep(.12,.32,vColor.r-vColor.g)*smoothstep(.6,.81,vColor.r)*smoothstep(.32,.54,vColor.b);
  col+=blossom*vec3(.16,.075,.105)*(.3+.7*upper);
  // The seal set into the stone catches light when that particular lane is selected.
  vec2 spot=vWorld.xz-vec2(uFocusX,0.);
  float radius=length(spot),wave=uFocusPhase;
  float seal=(1.-smoothstep(.045,.15,abs(radius-.84)))*.28;
  float ripple=(1.-smoothstep(.025,.20,abs(radius-wave*3.1)))*(1.-wave)*.46;
  float plane=smoothstep(.72,.80,vWorld.y)*(1.-smoothstep(.86,1.10,vWorld.y))*smoothstep(.68,.95,n.y);
  vec3 ink=uFocusX< -2.?vec3(.98,.34,.08):(uFocusX>2.?vec3(.65,.94,.73):vec3(.45,.94,1.));
  col=mix(col,ink,plane*(seal+ripple));
  float dist=length(uEye-vWorld);
  float fog=clamp((1.-exp(-.014*max(0.,dist-24.)))*1.10,0.,.96);
  vec3 haze=mix(vec3(.41,.44,.60),vec3(.71,.57,.60),max(dot(normalize(vWorld-uEye),light),0.));
  gl_FragColor=vec4(mix(col,haze,fog),1.);
}`;
const shadowVertex=`attribute vec3 aPosition;uniform mat4 uCamera;void main(){gl_Position=uCamera*vec4(aPosition,1.);}`;
const shadowFragment=`precision highp float;void main(){float v=gl_FragCoord.z;vec3 p=fract(v*vec3(1.,255.,65025.));p.xy-=p.yz/255.;gl_FragColor=vec4(p,1.);}`;
const skyVertex=`attribute vec2 aClip;varying vec2 vClip;void main(){vClip=aClip;gl_Position=vec4(aClip,.99999,1.);}`;
const waterVertex=`attribute vec3 aPosition;uniform mat4 uCamera,uRef;varying vec4 vReflectClip;varying vec3 vWorld;void main(){vWorld=aPosition;vReflectClip=uRef*vec4(aPosition,1.);gl_Position=uCamera*vec4(aPosition,1.);}`;
const mistVertex=`
attribute vec3 aPosition;
attribute vec2 aCorner;
attribute float aKind,aSeed;
uniform mat4 uCamera;
uniform vec3 uRight,uUp;
uniform float uTime;
varying vec2 vUv;varying float vKind,vAlpha,vSeed;
void main(){
  vec3 pos=aPosition;vUv=aCorner;vKind=aKind;vSeed=aSeed;
  float phase=fract(aSeed+uTime*mix(.048,.116,step(.5,aKind)));
  float alpha=sin(phase*3.1415926);
  if(aKind<.5){
    pos.x+=sin(phase*6.28+aSeed*11.)*.43;pos.z+=phase*1.05;pos.y+=phase*.23;
    pos+=uRight*aCorner.x*(.72+aSeed*.85)+uUp*aCorner.y*(.10+aSeed*.17);
  }else if(aKind<1.5){
    pos.x+=sin(phase*6.28+aSeed*13.)*.22;pos.y+=phase*1.30;
    pos+=uRight*aCorner.x*.017+uUp*aCorner.y*.041;
  }else if(aKind>2.5){
    pos.x+=phase*2.7+.35*sin(phase*8.+aSeed*24.);pos.y-=phase*2.7;pos.z+=phase*1.54+.20*cos(phase*10.);
    float roll=phase*8.+aSeed*24.;vec2 petal=vec2(aCorner.x*.047,aCorner.y*.076);
    petal.x*=.35+.65*abs(cos(phase*8.));
    pos+=uRight*(cos(roll)*petal.x-sin(roll)*petal.y)+uUp*(sin(roll)*petal.x+cos(roll)*petal.y);
  }else{
    pos.x+=sin(phase*6.28)*.06;pos.y+=phase*.43;pos+=uRight*aCorner.x*.021+uUp*aCorner.y*.034;
  }
  vAlpha=alpha;gl_Position=uCamera*vec4(pos,1.);
}`;
const mistFragment=`precision mediump float;varying vec2 vUv;varying float vKind,vAlpha,vSeed;
void main(){float r=dot(vUv,vUv);if(r>1.)discard;float mask=1.-smoothstep(.04,1.,r);
if(vKind<.5){float k=.76+.24*sin(vUv.x*6.+vSeed*43.+vUv.y*2.);gl_FragColor=vec4(.79,.90,.86,mask*k*vAlpha*.15);}
else if(vKind<1.5)gl_FragColor=vec4(1.,.51,.19,mask*vAlpha*.92);
else if(vKind<2.5)gl_FragColor=vec4(.79,.98,1.,mask*vAlpha*.86);
else {float notch=1.-smoothstep(.35,.78,vUv.y)*(1.-smoothstep(.01,.20,abs(vUv.x)));gl_FragColor=vec4(.99,.74,.79,notch*vAlpha*(1.-smoothstep(.62,1.,r)));}}`;

const shoreVertex=`
attribute vec3 aPosition;attribute float aEdge;
uniform mat4 uCamera;varying vec3 vWorld;varying float vEdge;
void main(){vEdge=aEdge;vWorld=aPosition;gl_Position=uCamera*vec4(aPosition,1.0);}`;
const shoreFragment=`
precision mediump float;
varying vec3 vWorld;varying float vEdge;uniform float uTime;
void main(){float k=dot(vWorld.xz,vec2(.55,.38));float phase=k+uTime*1.35;
float width=.25+.22*sin(phase)+.10*sin(vWorld.z*2.7-uTime);
float ribbon=1.-smoothstep(.10,.52,abs(abs(vEdge)-width));
float broken=.56+.44*sin(1.67*k-.48*uTime+sin(vWorld.z));
float a=ribbon*(1.-smoothstep(.68,1.,abs(vEdge)))*(.20+.49*broken);
gl_FragColor=vec4(.71,.92,.88,a);}`;

function createArenaRenderer(canvas,gl,extra){
  const g=new ArenaGeometry();
  buildVolcanicBridge(g);buildIceShelf(g);buildMistCauseway(g);
  buildArchitecture(g);buildWorld(g);buildFestival(g);
  if(extra)extra(g); // Inkiri: oggetti del gioco (le basi), con la stessa luce del resto
  const world=new Float32Array(g.data);g.data=[];
  const prog=(vs,fs)=>{
    const sh=(t,s)=>{const h=gl.createShader(t); gl.shaderSource(h,s);gl.compileShader(h);if(!gl.getShaderParameter(h,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(h));return h};
    const p=gl.createProgram(); const v=sh(gl.VERTEX_SHADER,vs),f=sh(gl.FRAGMENT_SHADER,fs);
    gl.attachShader(p,v);gl.attachShader(p,f);gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
    gl.deleteShader(v);gl.deleteShader(f);const u={},a={};
    for(let i=0;i<gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);i++){const n=gl.getActiveUniform(p,i).name;u[n]=gl.getUniformLocation(p,n);}
    for(let i=0;i<gl.getProgramParameter(p,gl.ACTIVE_ATTRIBUTES);i++){const n=gl.getActiveAttrib(p,i).name;a[n]=gl.getAttribLocation(p,n);}
    return {p,u,a};
  };
  const mkBuffer=(array)=>{const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,array,gl.STATIC_DRAW);return b;};
  const geometry=mkBuffer(world),skyQuad=mkBuffer(new Float32Array([-1,-1,3,-1,-1,3]));
  const y=-2.35;const vertices=[];for(const [x,z] of [[-350,-350],[-350,350],[350,350],[-350,-350],[350,350],[350,-350]])vertices.push(x,y,z);
  const seaQuad=mkBuffer(new Float32Array(vertices));
  let seed=873;const rng=()=>{seed=(Math.imul(seed,1664525)+1013904223)|0;return (seed>>>0)/4294967296};
  const particleData=[];
  for(let i=0;i<141;i++){
    const kind=i<34?0:i<75?1:i<109?2:3, offset=kind===0?5:kind===1?-5:0;
    const pos=kind===3?[-11.6+3.1*rng(),2.3+2.6*rng(),-5.3+3.1*rng()]:
      [offset+(rng()-.5)*3.95,.93+rng()*.52,(rng()-.5)*11.8],k=rng();
    for(const c of [[-1,-1],[1,-1],[1,1],[-1,-1],[1,1],[-1,1]])particleData.push(...pos,...c,kind,k);
  }
  const particles=mkBuffer(new Float32Array(particleData));
  const imageTexture=(image)=>{
    const tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,image.width,image.height,0,gl.RGBA,gl.UNSIGNED_BYTE,image.data);
    for(const param of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,param,gl.CLAMP_TO_EDGE);
    for(const param of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,param,gl.LINEAR);
    return tex;
  };
  // The short lights beside the ford have small pools that fall away before the card slots.
  const lights=festivalLights.concat([
    {p:[3.19,1.21,-5.75],r:.94,intensity:.52,halo:.36},
    {p:[6.91,1.2,2.78],r:.99,intensity:.54,halo:.40},
    {p:[3.57,.84,6.40],r:.9,intensity:.46,halo:.33}
  ]);
  const lanternVolume=imageTexture(makeLanternVolume(lights)), contactOcclusion=imageTexture(makeArenaContact(world));
  const minerals=imageTexture(mineralSurface());
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.REPEAT);
  gl.generateMipmap(gl.TEXTURE_2D);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  const glowGeometry=[];
  for(const light of lights)for(const uv of [[-1,-1],[1,-1],[1,1],[-1,-1],[1,1],[-1,1]]){
    const size=light.halo??(light.p[1]<0?.78:light.p[1]<3.2?.99:1.04);
    glowGeometry.push(...light.p,...uv,size);
  }
  const lampBillboards=mkBuffer(new Float32Array(glowGeometry)),glow=prog(glowVertex,glowFragment);
  // Intersect cliff triangles at the waterline. The foam follows their actual silhouettes.
  const shoreData=[], cut=-2.20;
  for(let off=0;off<world.length;off+=27){
    const hits=[];
    for(const [a,b] of [[0,9],[9,18],[18,0]]){
      const ay=world[off+a+1],by=world[off+b+1];
      if((ay<cut)===(by<cut))continue;
      const t=(cut-ay)/(by-ay);hits.push([world[off+a]+(world[off+b]-world[off+a])*t,world[off+a+2]+(world[off+b+2]-world[off+a+2])*t]);
    }
    if(hits.length!==2)continue;
    const [a,b]=hits,dx=b[0]-a[0],dz=b[1]-a[1],l=Math.hypot(dx,dz);
    if(l<.0001||Math.abs(a[0])>45||Math.abs(a[1])>48)continue;
    const nx=-dz/l*.30,nz=dx/l*.30;
    for(const [pt,edge] of [[a,-1],[a,1],[b,1],[a,-1],[b,1],[b,-1]])shoreData.push(pt[0]+nx*edge,y+.018,pt[1]+nz*edge,edge);
  }
  const shores=mkBuffer(new Float32Array(shoreData)),shoreMaterial=prog(shoreVertex,shoreFragment);
  const land=prog(landVertex,landFragment),sky=prog(skyVertex,skyFragment),shadow=prog(shadowVertex,shadowFragment),sea=prog(waterVertex,waterFragment),mist=prog(mistVertex,mistFragment);
  let enabled=[];
  const bind=(pr,b,layout,stride)=>{
    gl.useProgram(pr.p);gl.bindBuffer(gl.ARRAY_BUFFER,b);
    for(const a of enabled)gl.disableVertexAttribArray(a); enabled=[];
    for(const [name,size,offset] of layout){const a=pr.a[name];if(a===undefined)continue;gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,size,gl.FLOAT,false,stride*4,offset*4);enabled.push(a);}
  };
  const locMat=(p,n,m)=>gl.uniformMatrix4fv(p.u[n],false,m);
  const vec=(p,n,v)=>gl.uniform3fv(p.u[n],v);
  const f1=(p,n,v)=>gl.uniform1f(p.u[n],v);
  const target=(w,h,linear)=>{
    const fb=gl.createFramebuffer(),tex=gl.createTexture(),depth=gl.createRenderbuffer();
    gl.bindTexture(gl.TEXTURE_2D,tex);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,w,h,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
    for(const n of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,n,linear?gl.LINEAR:gl.NEAREST);
    for(const n of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,n,gl.CLAMP_TO_EDGE);
    gl.bindRenderbuffer(gl.RENDERBUFFER,depth);gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT16,w,h);
    gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,tex,0);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,depth);
    if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Framebuffer incompleto');
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);return {fb,tex,depth,w,h};
  };
  const disposeTarget=t=>{gl.deleteFramebuffer(t.fb);gl.deleteTexture(t.tex);gl.deleteRenderbuffer(t.depth);};
  const shadowSize=Math.min(1536,gl.getParameter(gl.MAX_TEXTURE_SIZE));
  const sunMap=target(shadowSize,shadowSize,false);
  const sun=matMult(orthographic(-24,24,-22,22,1,100),cameraBasis([-30,42,-22],[0,0,-1]).view);
  gl.bindFramebuffer(gl.FRAMEBUFFER,sunMap.fb);gl.viewport(0,0,shadowSize,shadowSize);
  gl.clearColor(1,1,1,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);
  bind(shadow,geometry,[['aPosition',3,0]],9);locMat(shadow,'uCamera',sun);gl.drawArrays(gl.TRIANGLES,0,world.length/9);gl.bindFramebuffer(gl.FRAMEBUFFER,null);
  let ref=null,lastKey='',refCamera,focusX=300,focusStart=-10,lastTime=0;
  const clear=()=>{gl.clearColor(.67,.75,.80,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);};
  const renderSky=(basis,aspect,fov,time)=>{
    gl.disable(gl.DEPTH_TEST);gl.depthMask(false);bind(sky,skyQuad,[['aClip',2,0]],2);
    vec(sky,'uForward',basis.f);vec(sky,'uRight',basis.r);vec(sky,'uUp',basis.u);
    f1(sky,'uAspect',aspect);f1(sky,'uTanFov',Math.tan(fov/2));f1(sky,'uTime',time);
    gl.drawArrays(gl.TRIANGLES,0,3);gl.depthMask(true);gl.enable(gl.DEPTH_TEST);
  };
  const drawLand=(m,eye,mirror)=>{
    bind(land,geometry,[['aPosition',3,0],['aNormal',3,3],['aColor',3,6]],9);
    gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,sunMap.tex);gl.uniform1i(land.u.uShadow,0);
    f1(land,'uTime',lastTime);f1(land,'uFocusX',focusX);f1(land,'uFocusPhase',Math.max(0,Math.min(1,(lastTime-focusStart)/1.5)));
    gl.activeTexture(gl.TEXTURE2);gl.bindTexture(gl.TEXTURE_2D,lanternVolume);gl.uniform1i(land.u.uLanternVolume,2);
    gl.activeTexture(gl.TEXTURE3);gl.bindTexture(gl.TEXTURE_2D,contactOcclusion);gl.uniform1i(land.u.uContact,3);
    gl.activeTexture(gl.TEXTURE4);gl.bindTexture(gl.TEXTURE_2D,minerals);gl.uniform1i(land.u.uMinerals,4);
    gl.activeTexture(gl.TEXTURE0);
    locMat(land,'uCamera',m);locMat(land,'uSun',sun);vec(land,'uEye',eye);f1(land,'uShadowStep',1/shadowSize);f1(land,'uMirror',mirror);gl.drawArrays(gl.TRIANGLES,0,world.length/9);
  };
  function render(az,el,d,look,time,tactical=false,frame=null){
    lastTime=time;
    const aspect=canvas.width/canvas.height, fov=43*Math.PI/180;
    const eye=V3.add(look,[Math.sin(az)*Math.cos(el)*d,Math.sin(el)*d,Math.cos(az)*Math.cos(el)*d]);
    const basis=cameraBasis(eye,look),halfHeight=Math.max(frame?frame[0]:9.8,(frame?frame[1]:7.8)/aspect);
    const projection=tactical
      ? orthographic(-halfHeight*aspect,halfHeight*aspect,-halfHeight,halfHeight,.2,310)
      : perspective(fov,aspect,.2,310);
    const camera=matMult(projection,basis.view);
    // Static geometry reflections are refreshed only after camera or viewport changes.
    const rw=Math.max(128,Math.round(canvas.width*.40)),rh=Math.max(128,Math.round(canvas.height*.40));
    if(!ref||ref.w!==rw||ref.h!==rh){if(ref)disposeTarget(ref);ref=target(rw,rh,true);lastKey='';}
    const key=[az,el,d,...look,aspect,Number(tactical),...(frame||[0,0])].map(x=>x.toFixed(5)).join(',');
    if(key!==lastKey){
      const reflect=p=>[p[0],2*y-p[1],p[2]], mirrorEye=reflect(eye);
      const mirrored=cameraBasis(mirrorEye,reflect(look),[0,-1,0]);
      refCamera=matMult(projection,mirrored.view);
      gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,null);gl.activeTexture(gl.TEXTURE0);
      gl.bindFramebuffer(gl.FRAMEBUFFER,ref.fb);gl.viewport(0,0,rw,rh);clear();
      renderSky(mirrored,aspect,fov,time);drawLand(refCamera,mirrorEye,1);
      lastKey=key;
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,canvas.width,canvas.height);clear();
    renderSky(basis,aspect,fov,time);drawLand(camera,eye,0);
    bind(sea,seaQuad,[['aPosition',3,0]],3);locMat(sea,'uCamera',camera);locMat(sea,'uRef',refCamera);
    vec(sea,'uEye',eye);f1(sea,'uTime',time);gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,ref.tex);gl.uniform1i(sea.u.uReflection,1);
    gl.drawArrays(gl.TRIANGLES,0,6);gl.activeTexture(gl.TEXTURE0);
    gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);
    bind(shoreMaterial,shores,[['aPosition',3,0],['aEdge',1,3]],4);
    locMat(shoreMaterial,'uCamera',camera);f1(shoreMaterial,'uTime',time);
    gl.drawArrays(gl.TRIANGLES,0,shoreData.length/4);
    bind(mist,particles,[['aPosition',3,0],['aCorner',2,3],['aKind',1,5],['aSeed',1,6]],7);
    locMat(mist,'uCamera',camera);vec(mist,'uRight',basis.r);vec(mist,'uUp',basis.u);f1(mist,'uTime',time);
    gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);
    gl.drawArrays(gl.TRIANGLES,0,particleData.length/7);
    bind(glow,lampBillboards,[['aPosition',3,0],['aCorner',2,3],['aSize',1,5]],6);
    locMat(glow,'uCamera',camera);vec(glow,'uRight',basis.r);vec(glow,'uUp',basis.u);f1(glow,'uTime',time);
    gl.blendFunc(gl.SRC_ALPHA,gl.ONE);gl.drawArrays(gl.TRIANGLES,0,glowGeometry.length/6);
    gl.depthMask(true);gl.disable(gl.BLEND);
    return {basis,eye,fov,camera};
  }
  return {render,setFocus(x,t,animate){focusX=x;focusStart=animate?t:t-2;lastKey='';},triangles:world.length/27};

}

export { createArenaRenderer };
