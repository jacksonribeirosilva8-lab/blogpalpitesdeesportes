/* ================= Lógica do blog =================
   Os dados (POSTS, UPCOMING, SITE_UPDATED) ficam em js/posts.js,
   gerado por scripts/update_posts.py a partir de data/posts.json.
   Este arquivo só tem a lógica e os textos de afiliado. */

/* ================= Afiliado / promos (textos fornecidos pelo usuario) ================= */
var AFFILIATE = {
  link: "http://b.ingoem.casa/t/NTk0ODk1XzM=/",
  label: "Bingo em Casa (18+)",
  disclosure: "Publicidade (link de afiliado, 18+): podemos receber comissão se você se cadastrar por este link.",
  responsible: "Aposte com responsabilidade. Apenas para maiores de 18 anos. Defina limites e nao use dinheiro destinado a despesas essenciais.",
  promos: [
    {
      id: "primeiro-deposito",
      title: "Primeiro deposito",
      lines: [
        "Seu primeiro deposito na Bingo em Casa ja comeca com bonus!",
        "Deposite e jogue R$50 nos jogos selecionados e ganhe:",
        "R$5 em free bet para as apostas esportivas",
        "20 giros extras",
        "No futebol ou nos slots, voce escolhe como comecar."
      ],
      cta: "Cadastre-se pelo meu link (18+)",
      note: "Consulte as regras completas na plataforma. Texto promocional fornecido pelo parceiro; confirme regras, elegibilidade, prazo e condicoes antes de publicar. Proibido para menores de 18 anos. Jogue com responsabilidade."
    },
    {
      id: "8-anos",
      title: "8 anos no ar",
      banner: "img/BINGOEMCASA_8ANOS_FEED.png",
      bannerAlt: "Banner Bingo em Casa 8 anos",
      lines: [
        "8 anos no ar, todo dia.",
        "Plataforma segura, saque liberado na hora, deposito em cripto e vantagens exclusivas pra quem e de casa.",
        "Vem jogar."
      ],
      cta: "Acessar (18+)",
      note: "Texto promocional fornecido pelo parceiro; confirme condicoes operacionais e oferta na plataforma antes de publicar. +18. Jogue com responsabilidade."
    },
    {
      id: "cashback",
      title: "Cashback",
      lines: [
        "Cashback todo dia na Bingo em Casa",
        "Ate 20% de volta, sem precisar pedir. Jogou, voltou."
      ],
      cta: "Acessar (18+)",
      note: "Texto promocional fornecido pelo parceiro; confirme percentual, regras, elegibilidade e condicoes na plataforma antes de publicar. +18. Jogue com responsabilidade."
    },
    {
      id: "roleta",
      title: "Roleta da Fortuna",
      lines: [
        "Roleta da Fortuna",
        "Toda terca-feira, a cada R$100 apostados nos jogos participantes voce libera 1 giro. Premio especial de R$10.000, alem de giros gratis e BCoins.",
        "Gira ai."
      ],
      cta: "Acessar (18+)",
      note: "Texto promocional fornecido pelo parceiro; confirme dia, jogos participantes, regras, prazo e condicoes na plataforma antes de publicar. +18. Jogue com responsabilidade."
    },
    {
      id: "torneio",
      title: "Torneio Multiplicador",
      lines: [
        "Torneio Multiplicador",
        "Top 100 premiados, mais de R$30.000 em premios - e um iPhone 18 Pro pro primeiro lugar.",
        "Multiplique, suba, venca."
      ],
      cta: "Acessar (18+)",
      note: "Texto promocional fornecido pelo parceiro; confirme periodo, regras, elegibilidade, premiacao e condicoes na plataforma antes de publicar. +18. Jogue com responsabilidade."
    },
    {
      id: "campeonatos",
      title: "Campeonatos",
      lines: [
        "Os maiores campeonatos estao na Bingo em Casa",
        "Odds ao vivo em todos os jogos, do apito inicial ao ultimo lance."
      ],
      cta: "Acessar (18+)",
      note: "Texto promocional fornecido pelo parceiro; confirme condicoes na plataforma antes de publicar. +18. Jogue com responsabilidade."
    }
  ]
};

var PUBLIC_NOTE = "Consulte as regras completas na plataforma. Proibido para menores de 18 anos. Jogue com responsabilidade.";

function promoById(id){
  for(var i=0;i<AFFILIATE.promos.length;i++) if(AFFILIATE.promos[i].id===id) return AFFILIATE.promos[i];
  return AFFILIATE.promos[0];
}
function promoHTML(id){
  var p = promoById(id);
  var lines = p.lines.map(function(l){ return '<p>'+l+'</p>'; }).join("");
  var banner = (p.banner ? '<a class="aff-banner" href="'+AFFILIATE.link+'" rel="nofollow sponsored noopener" target="_blank" aria-label="Abrir oferta Bingo em Casa (18+)"><img src="'+p.banner+'" alt="'+p.bannerAlt+'" loading="lazy"></a>' : '');
  return '<div class="aff-box">'+
    '<p class="aff-label">Publicidade (link de afiliado, 18+)</p>'+
    '<p class="aff-disclosure">'+AFFILIATE.disclosure+'</p>'+
    banner+
    '<div class="aff-promo">'+lines+
      '<p><a class="aff-cta" href="'+AFFILIATE.link+'" rel="nofollow sponsored noopener" target="_blank">'+p.cta+'</a></p>'+
      '<p class="aff-note">'+PUBLIC_NOTE+'</p>'+
    '</div>'+
  '</div>';
}
function responsibleHTML(){
  return '<p class="rg-note"><strong>Jogo responsavel:</strong> '+AFFILIATE.responsible+'</p>';
}
function promoForPost(post, index){
  var map = ["8-anos","primeiro-deposito","campeonatos","cashback","torneio","roleta"];
  return map[index % map.length];
}

var CATS = (function(){
  var seen = {Todos:1}, cats = ["Todos"];
  for(var i=0;i<POSTS.length;i++){ var c=POSTS[i].cat; if(!seen[c]){ seen[c]=1; cats.push(c); } }
  return cats;
})();
var activeCat = "Todos";
var query = "";

var grid = document.getElementById("postGrid");
var featuredSlot = document.getElementById("featuredSlot");
var filtersEl = document.getElementById("filters");
var countEl = document.getElementById("resultCount");
var emptyEl = document.getElementById("emptyState");
var topNav = document.getElementById("topNav");

function confLabel(p){ return p.source==="auto" ? "Prob. do mercado" : "Confiança"; }
function confHTML(p){
  return '<span class="conf">'+confLabel(p)+' <span class="conf-bar"><i style="width:'+p.conf+'%"></i></span> '+p.conf+'%</span>';
}
function filtered(){
  var q = query.trim().toLowerCase();
  return POSTS.filter(function(p){
    var okCat = activeCat==="Todos" || p.cat===activeCat;
    var okQ = !q || (p.title+" "+p.excerpt+" "+p.cat+" "+p.pick).toLowerCase().indexOf(q)>-1;
    return okCat && okQ;
  });
}
function renderFeatured(){
  var p = POSTS[0];
  var show = (activeCat==="Todos"||activeCat===p.cat) && filtered().indexOf(p)>-1;
  featuredSlot.style.display = show ? "" : "none";
  if(!show) return;
  featuredSlot.innerHTML =
    '<button class="featured" type="button" data-open="'+p.id+'" aria-label="Ler analise: '+p.title+'">'+
      '<img src="'+p.img+'" alt="'+p.alt+'">'+
      '<span class="featured-body">'+
        '<span class="cat">'+p.cat+' - Destaque</span>'+
        '<h2>'+p.title+'</h2>'+
        '<p>'+p.excerpt+'</p>'+
        '<span class="pick-box"><span><span class="lbl">Palpite</span><br><span class="val">'+p.pick+'</span></span>'+confHTML(p)+'</span>'+
        '<span class="byline">'+p.author+' - '+p.date+' - '+p.read+'</span>'+
      '</span>'+
    '</button>';
}
function renderGrid(){
  var list = filtered().filter(function(p){ return !(featuredSlot.style.display!=="none" && p.id===POSTS[0].id); });
  if(featuredSlot.style.display==="none") list = filtered();
  grid.innerHTML = list.map(function(p){
    return '<button class="card" type="button" data-open="'+p.id+'" aria-label="Ler analise: '+p.title+'">'+
      '<img src="'+p.img+'" alt="'+p.alt+'" loading="lazy">'+
      '<span class="card-body">'+
        '<span class="cat">'+p.cat+'</span>'+
        '<h3>'+p.title+'</h3>'+
        '<p>'+p.excerpt+'</p>'+
        '<span class="card-foot"><span class="card-pick">Palpite <b>'+p.pick+'</b></span>'+confHTML(p)+'</span>'+
        '<span class="byline">'+p.date+' - '+p.read+'</span>'+
      '</span></button>';
  }).join("");
  var total = filtered().length;
  countEl.textContent = total===0 ? "Nenhuma analise encontrada" : total + (total===1 ? " analise" : " analises") + (activeCat!=="Todos" ? " em "+activeCat : "") + (query.trim() ? ' para "'+query.trim()+'"' : "");
  emptyEl.style.display = total===0 ? "block" : "none";
  bindOpen();
}
function renderFilters(){
  filtersEl.innerHTML = CATS.map(function(c){
    return '<button type="button" data-cat="'+c+'" class="'+(c===activeCat?"active":"")+'">'+c+'</button>';
  }).join("");
  topNav.innerHTML = CATS.slice(1).map(function(c){
    return '<button type="button" data-cat="'+c+'" class="'+(c===activeCat?"active":"")+'">'+c+'</button>';
  }).join("");
  var btns = document.querySelectorAll("[data-cat]");
  for(var i=0;i<btns.length;i++){
    btns[i].addEventListener("click", function(){
      setCat(this.getAttribute("data-cat"));
      document.getElementById("homeView").scrollIntoView({behavior:"smooth", block:"start"});
    });
  }
}
function setCat(c){
  activeCat = c;
  renderFilters(); renderFeatured(); renderGrid();
}
function renderSide(){
  document.getElementById("upcomingList").innerHTML = UPCOMING.map(function(m){
    return '<div class="match"><span class="when">'+m.when+'</span><span class="teams">'+m.teams+'</span><span class="mpick">'+m.pick+'</span></div>';
  }).join("");
  var top = [POSTS[0], POSTS[2], POSTS[4], POSTS[8]].filter(Boolean);
  document.getElementById("rankList").innerHTML = top.map(function(p,i){
    return '<button class="rank-row" type="button" data-open="'+p.id+'"><span class="n">0'+(i+1)+'</span><span class="t">'+p.title+'</span></button>';
  }).join("");
  bindOpen();
}
function renderTicker(){
  var items = POSTS.slice(0,6).map(function(p){
    return '<span class="tick-item"><b>'+p.cat.toUpperCase()+'</b> '+p.pick+' <i>'+p.conf+'%</i></span>';
  }).join("");
  document.getElementById("tickerTrack").innerHTML = items + items;
}
function bindOpen(){
  var els = document.querySelectorAll("[data-open]");
  for(var i=0;i<els.length;i++){
    els[i].addEventListener("click", function(){ openArticle(this.getAttribute("data-open")); });
  }
}

/* ================= Artigo ================= */
var homeView = document.getElementById("homeView");
var articleView = document.getElementById("articleView");
function confExplain(p){
  if(p.source==="auto"){
    var n = p.books ? " (média de "+p.books+" casas de apostas, já sem a margem)" : "";
    return 'A probabilidade abaixo vem das odds do mercado'+n+'. Ela mostra o que o mercado espera, não é promessa de acerto.';
  }
  return 'A confiança abaixo reflete o quanto os fatores da análise apontam na mesma direção. Não é promessa de acerto.';
}
function openArticle(id){
  var p = null;
  var pIndex = 0;
  for(var i=0;i<POSTS.length;i++) if(POSTS[i].id===id){ p = POSTS[i]; pIndex = i; }
  if(!p) return;
  var rel = POSTS.filter(function(x){ return x.id!==p.id && x.cat===p.cat; });
  if(rel.length<2) rel = rel.concat(POSTS.filter(function(x){ return x.id!==p.id && x.cat!==p.cat; })).slice(0,2);
  var bodyHTML = p.body.map(function(par, idx){
    if(idx===2) return "<h3>O que pode mudar o palpite</h3><p>"+par+"</p>";
    return "<p>"+par+"</p>";
  }).join("");
  var promoId = promoForPost(p, pIndex);
  document.getElementById("articleSlot").innerHTML =
    '<div class="art-hero"><img src="'+p.img+'" alt="'+p.alt+'"></div>'+
    '<div class="art-head"><span class="cat">'+p.cat+'</span><h2>'+p.title+'</h2><p class="dek">'+p.excerpt+'</p>'+
    '<span class="byline">'+p.author+' - '+p.date+' - '+p.read+'</span></div>'+
    '<div class="art-pick"><h4>Palpite da analise</h4><div class="big">'+p.pick+'</div>'+
    '<p>Mercado observado: <b style="color:var(--ink)">'+p.market+'</b>. '+confExplain(p)+'</p>'+
    '<div class="row"><span>'+confLabel(p)+' <b>'+p.conf+'%</b></span><span>Categoria <b>'+p.cat+'</b></span><span>Publicado <b>'+p.date+'</b></span></div></div>'+
    promoHTML(promoId)+
    responsibleHTML()+
    '<div class="art-body">'+bodyHTML+'</div>'+
    '<div class="aff-inline">'+promoHTML("roleta")+'</div>'+
    responsibleHTML()+
    '<div class="related"><h4>Continue lendo</h4><div class="related-list">'+
      rel.slice(0,2).map(function(r){
        return '<button class="rel-card" type="button" data-open="'+r.id+'"><img src="'+r.img+'" alt="'+r.alt+'"><span><span class="cat">'+r.cat+'</span><br><span class="t">'+r.title+'</span></span></button>';
      }).join("")+
    '</div></div>';
  homeView.style.display="none";
  articleView.style.display="block";
  window.scrollTo({top:0, behavior:"instant"});
  bindOpen();
}
document.getElementById("backBtn").addEventListener("click", function(){
  articleView.style.display="none";
  homeView.style.display="";
  window.scrollTo({top:0, behavior:"instant"});
});
document.getElementById("brandHome").addEventListener("click", function(e){
  e.preventDefault();
  articleView.style.display="none";
  homeView.style.display="";
  setCat("Todos");
  window.scrollTo({top:0, behavior:"smooth"});
});
document.getElementById("searchInput").addEventListener("input", function(){
  query = this.value;
  if(articleView.style.display==="block"){ articleView.style.display="none"; homeView.style.display=""; }
  renderFeatured(); renderGrid();
});
document.querySelectorAll(".hwf-link[data-cat]").forEach(function(a){
  a.addEventListener("click", function(e){ e.preventDefault(); setCat(a.getAttribute("data-cat")); window.scrollTo({top:0, behavior:"smooth"}); });
});
document.querySelectorAll(".hwf-link[data-goto]").forEach(function(a){
  a.addEventListener("click", function(e){ e.preventDefault(); articleView.style.display="none"; homeView.style.display=""; window.scrollTo({top:0, behavior:"smooth"}); });
});
document.getElementById("backTopBtn").addEventListener("click", function(){ window.scrollTo({top:0, behavior:"smooth"}); });
var footerTopBtn = document.getElementById("footerTopBtn");
if(footerTopBtn) footerTopBtn.addEventListener("click", function(){ window.scrollTo({top:0, behavior:"smooth"}); });
document.getElementById("statPosts").textContent = POSTS.length;
document.getElementById("statCats").textContent = CATS.length-1;
if(typeof SITE_UPDATED!=="undefined") document.getElementById("statUpdated").textContent = SITE_UPDATED;

renderFilters(); renderFeatured(); renderGrid(); renderSide(); renderTicker();/* ================= Halftone Wordmark Footer =================
   Porta fiel da lÃ³gica do modelo: palavra desenhada numa mÃ¡scara,
   grade de pontos com raio proporcional Ã  cobertura, molas de retorno,
   ponteiro empurra e esquenta para laranja, clique solta onda de choque,
   grÃ£o de impressÃ£o por cima e pausa fora da tela / sem movimento. */
(function(){
  var root = document.getElementById("hwfRoot");
  var canvas = document.getElementById("hwfCanvas");
  var ctx = canvas.getContext("2d");
  if(!root || !ctx) return;
  var WORD = "palpites";
  var BG = "#0c0c0b", INK = [233,228,218], WARM = [233,118,43], INKCSS = "#e9e4da";
  var GAP = 6, RADIUS = 80, CROP = 0.2, GRAIN = 0.5;
  var FONT = '800 %SIZE%px "Archivo","Inter Tight","Helvetica Neue",Arial,sans-serif';
  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var w=0,h=0,dpr=1, px=-1e5, py=-1e5, raf=0, visible=true, awake=true;
  var ring = {x:0,y:0,t:-1};
  var dots = new Float32Array(0), count=0, grainTile=null;

  function radiusFor(cov, gap){ var c=Math.max(0,Math.min(1,cov)); return Math.sqrt(c)*gap*0.56; }
  function step(x,y,vx,vy,hx,hy){
    var dx=x-px, dy=y-py, d2=dx*dx+dy*dy;
    if(RADIUS>0 && d2<RADIUS*RADIUS){
      var d=Math.sqrt(d2)+0.001, f=(1-d/RADIUS)*2.6;
      vx+=(dx/d)*f; vy+=(dy/d)*f;
    }
    vx=(vx+(hx-x)*0.05)*0.84; vy=(vy+(hy-y)*0.05)*0.84;
    return [x+vx, y+vy, vx, vy];
  }
  function layout(){
    w=Math.max(1, root.clientWidth); h=Math.max(1, root.clientHeight);
    dpr=Math.min(window.devicePixelRatio||1, 2);
    canvas.width=Math.round(w*dpr); canvas.height=Math.round(h*dpr);
    var mask=document.createElement("canvas"); mask.width=w; mask.height=h;
    var m=mask.getContext("2d",{willReadFrequently:true}); if(!m) return;
    m.font=FONT.replace("%SIZE%","100");
    var measured=m.measureText(WORD).width;
    // A palavra fica um pouco mais estreita que a largura total, em qualquer tela,
    // para nenhuma letra encostar ou vazar pelas bordas laterais.
    var targetW = w*0.95;
    var fit= measured>0 ? (targetW/measured)*100 : 0;
    m.font=FONT.replace("%SIZE%", String(fit));
    var box=m.measureText(WORD);
    // Segunda passada: mede jÃ¡ no tamanho final e corrige a escala pelo que a fonte
    // realmente rendeu, para a palavra preencher a largura em qualquer fonte.
    if(box.width>0 && Math.abs(box.width - targetW) > 2){
      fit = fit * (targetW/box.width);
      m.font=FONT.replace("%SIZE%", String(fit));
      box=m.measureText(WORD);
    }
    var cap=box.actualBoundingBoxAscent || fit*0.72;
    var descent=box.actualBoundingBoxDescent || fit*0.24;
    // Terceira passada: se a altura total da palavra (cap + descendente) nÃ£o couber
    // no bloco com folga em cima e embaixo, reduz a fonte atÃ© caber inteira.
    var availH = h - 64;
    if(cap + descent > availH && cap + descent > 0){
      fit = fit * (availH/(cap + descent));
      m.font=FONT.replace("%SIZE%", String(fit));
      box=m.measureText(WORD);
      cap=box.actualBoundingBoxAscent || fit*0.72;
      descent=box.actualBoundingBoxDescent || fit*0.24;
    }
    m.fillStyle="#000"; m.textBaseline="alphabetic"; m.textAlign="center";
    // Sem corte em nenhuma tela: a linha de base sobe o suficiente para a palavra
    // inteira â€” incluindo a perna do "p" â€” ficar acima da borda de baixo.
    var baselineY = h - descent - 14;
    m.fillText(WORD, w/2, baselineY);
    var img=m.getImageData(0,0,w,h).data;
    var cols=Math.ceil(w/GAP), rows=Math.ceil(h/GAP), tmp=[];
    for(var gy=0; gy<rows; gy++){
      for(var gx=0; gx<cols; gx++){
        var sum=0;
        for(var sy=0; sy<3; sy++) for(var sx=0; sx<3; sx++){
          var X=Math.min(w-1, Math.floor(gx*GAP+((sx+0.5)*GAP)/3));
          var Y=Math.min(h-1, Math.floor(gy*GAP+((sy+0.5)*GAP)/3));
          sum+=img[(Y*w+X)*4+3];
        }
        var cov=sum/(9*255);
        if(cov<0.06) continue;
        var hx=gx*GAP+GAP/2, hy=gy*GAP+GAP/2;
        tmp.push(hx,hy,0,0,hx,hy,radiusFor(cov,GAP));
      }
    }
    dots=new Float32Array(tmp); count=tmp.length/7;
    grainTile=document.createElement("canvas"); grainTile.width=256; grainTile.height=256;
    var g=grainTile.getContext("2d");
    if(g){
      var id=g.createImageData(256,256);
      for(var i=0;i<id.data.length;i+=4){
        var v=Math.random()*255;
        id.data[i]=id.data[i+1]=id.data[i+2]=v;
        id.data[i+3]=Math.random()<0.5?0:255;
      }
      g.putImageData(id,0,0);
    }
    awake=true;
  }
  function draw(now){
    ctx.setTransform(dpr,0,0,dpr,0,0);
    ctx.fillStyle=BG; ctx.fillRect(0,0,w,h);
    var ringAge = ring.t<0 ? 1e9 : now-ring.t;
    var ringR = ringAge*0.9;
    var moving=false;
    for(var i=0;i<count;i++){
      var j=i*7;
      var x=dots[j], y=dots[j+1], vx=dots[j+2], vy=dots[j+3];
      var hx=dots[j+4], hy=dots[j+5];
      if(!reduced){
        if(ringAge<900){
          var dx=hx-ring.x, dy=hy-ring.y, d=Math.sqrt(dx*dx+dy*dy)+0.001;
          var band=1-Math.min(1, Math.abs(d-ringR)/26);
          if(band>0){ var f=band*3.2*(1-ringAge/900); vx+=(dx/d)*f; vy+=(dy/d)*f; }
        }
        var s=step(x,y,vx,vy,hx,hy); x=s[0]; y=s[1]; vx=s[2]; vy=s[3];
        if(Math.abs(vx)+Math.abs(vy)>0.02 || Math.abs(x-hx)+Math.abs(y-hy)>0.05) moving=true;
        else { x=hx; y=hy; vx=0; vy=0; }
        dots[j]=x; dots[j+1]=y; dots[j+2]=vx; dots[j+3]=vy;
      }
      var ddx=x-hx, ddy=y-hy;
      var k=Math.min(1, Math.hypot(ddx,ddy)/28);
      ctx.fillStyle = k>0.02
        ? "rgb("+Math.round(INK[0]+(WARM[0]-INK[0])*k)+","+Math.round(INK[1]+(WARM[1]-INK[1])*k)+","+Math.round(INK[2]+(WARM[2]-INK[2])*k)+")"
        : INKCSS;
      ctx.beginPath(); ctx.arc(x,y,dots[j+6],0,6.2832); ctx.fill();
    }
    if(grainTile && GRAIN>0){
      ctx.globalAlpha=Math.min(1,GRAIN)*0.09;
      ctx.globalCompositeOperation="overlay";
      var pat=ctx.createPattern(grainTile,"repeat");
      if(pat){ ctx.fillStyle=pat; ctx.fillRect(0,0,w,h); }
      ctx.globalAlpha=1; ctx.globalCompositeOperation="source-over";
    }
    awake = moving || ringAge<900 || px>-1e4;
  }
  function loop(now){ raf=0; if(!visible) return; draw(now); if(awake) raf=requestAnimationFrame(loop); }
  function wake(){ awake=true; if(!raf && visible) raf=requestAnimationFrame(loop); }
  function toLocal(e){
    var b=canvas.getBoundingClientRect();
    return [((e.clientX-b.left)*w)/(b.width||w), ((e.clientY-b.top)*h)/(b.height||h)];
  }
  root.addEventListener("pointermove", function(e){ var p=toLocal(e); px=p[0]; py=p[1]; wake(); });
  root.addEventListener("pointerleave", function(){ px=-1e5; py=-1e5; wake(); });
  root.addEventListener("pointerdown", function(e){
    if(reduced) return;
    if(e.target.closest("a,button")) return;
    var p=toLocal(e); ring={x:p[0], y:p[1], t:performance.now()}; wake();
  });
  new ResizeObserver(function(){ layout(); wake(); }).observe(root);
  new IntersectionObserver(function(en){ visible = en[0] ? en[0].isIntersecting : true; if(visible){ layout(); draw(performance.now()); wake(); } }).observe(root);
  layout(); draw(performance.now()); wake();
  window.addEventListener("load", function(){ layout(); draw(performance.now()); wake(); });
  if(document.fonts && document.fonts.ready) document.fonts.ready.then(function(){ layout(); draw(performance.now()); wake(); });
})();
