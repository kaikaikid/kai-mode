var STALE=0;
function RM(){return !!(window.matchMedia&&matchMedia("(prefers-reduced-motion: reduce)").matches)}
function $(s,p){return (p||document).querySelector(s)}
function $$(s,p){return [].slice.call((p||document).querySelectorAll(s))}
var st={stage:"all",repo:"all",q:"",open:{},view:"board"};
function rows(){return $$("#tbody tr.flight")}
function kcards(){return $$("#boardView .kcard")}
function apply(){
  var shown=0,total=0;
  rows().forEach(function(tr){
    var okS=st.stage==="all"||tr.dataset.stage===st.stage;
    var okR=st.repo==="all"||tr.dataset.repo===st.repo;
    var okQ=!st.q||(tr.dataset.search||"").indexOf(st.q)>-1;
    var on=okS&&okR&&okQ;tr.hidden=!on;total++;
    var d=document.querySelector('tr.det[data-d="'+tr.dataset.k+'"]');
    if(d){d.hidden=!on||!st.open[tr.dataset.k];}
    if(on)shown++;
  });
  kcards().forEach(function(c){
    var okS=st.stage==="all"||c.dataset.stage===st.stage;
    var okR=st.repo==="all"||c.dataset.repo===st.repo;
    var okQ=!st.q||(c.dataset.search||"").indexOf(st.q)>-1;
    c.hidden=!(okS&&okR&&okQ);});
  $$("#boardView .col").forEach(function(col){
    var n=kcards().filter(function(c){return c.closest(".col")===col&&!c.hidden}).length;
    var cnt=col.querySelector(".cnt");if(cnt)cnt.textContent=n;
    col.hidden=n===0&&(st.stage!=="all"||st.repo!=="all");});
  $$("#tbody tr.grp").forEach(function(g){
    var n=0,s=g.nextElementSibling;
    while(s&&s.classList.contains("flight")){if(!s.hidden)n++;s=s.nextElementSibling}
    g.hidden=n===0;});
  $("#crumb").textContent=(st.stage==="all"?"":"阶段＝"+st.stage+" · ")
    +(st.repo==="all"?"":"仓＝"+st.repo.split("/").pop()+" · ")
    +(st.q?"搜「"+st.q+"」· ":"")+shown+" / "+total+" 张";
  $$(".card[data-stage]").forEach(function(c){
    c.classList.toggle("on",c.dataset.stage===st.stage);
    if(c.hasAttribute("role"))c.setAttribute("aria-pressed",c.dataset.stage===st.stage?"true":"false");});
  $$("#stages a").forEach(function(a){
    if(a.dataset.stage===st.stage)a.setAttribute("aria-current","page");
    else a.removeAttribute("aria-current")});
  $$("#repos a").forEach(function(a){
    if(a.dataset.repo===st.repo)a.setAttribute("aria-current","page");
    else a.removeAttribute("aria-current")});
  var q=$("#q");if(q&&q.value!==st.q)q.value=st.q;}
function hash(){var h=[];if(st.stage!=="all")h.push("stage="+st.stage);
  if(st.repo!=="all")h.push("repo="+encodeURIComponent(st.repo));
  if(st.q)h.push("q="+encodeURIComponent(st.q));
  history.replaceState(null,"",h.length?"#"+h.join("&"):location.pathname);}
function unhash(){(location.hash||"").replace(/^#/,"").split("&").forEach(function(p){
  var kv=p.split("=");if(kv[0]==="stage")st.stage=decodeURIComponent(kv[1]||"all");
  if(kv[0]==="repo")st.repo=decodeURIComponent(kv[1]||"all");
  if(kv[0]==="q")st.q=decodeURIComponent(kv[1]||"");});}
function jump(){var s=$("#s-board");if(s){s.open=true;
  s.scrollIntoView({behavior:RM()?"auto":"smooth",block:"start"});}}
$$("#stages").length&&$("#stages").addEventListener("click",function(e){
  var a=e.target.closest("a[data-stage]");if(!a)return;e.preventDefault();
  st.stage=a.dataset.stage;hash();apply();jump();});
$$("#repos").length&&$("#repos").addEventListener("click",function(e){
  var a=e.target.closest("a[data-repo]");if(!a)return;e.preventDefault();
  st.repo=a.dataset.repo;hash();apply();jump();});
$$(".card[data-stage]").forEach(function(c){
  function go(){st.stage=c.dataset.stage;hash();apply();jump();}
  c.addEventListener("click",go);
  c.addEventListener("keydown",function(e){if(e.key==="Enter"||e.key===" "){e.preventDefault();go()}});});
$("#nav").addEventListener("click",function(e){var a=e.target.closest("a[data-sec]");if(!a)return;
  e.preventDefault();var s=document.getElementById(a.dataset.sec);if(!s)return;s.open=true;
  s.scrollIntoView({behavior:RM()?"auto":"smooth",block:"start"});
  $$("#nav a").forEach(function(x){x.removeAttribute("aria-current")});
  a.setAttribute("aria-current","page");});
$("#tbody").addEventListener("click",function(e){var tr=e.target.closest("tr.flight");
  if(!tr||e.target.closest("a"))return;toggle(tr.dataset.k);});
function setView(v){
  st.view=v;
  var bv=$("#boardView"),lv=$("#listView");
  if(bv)bv.hidden=v!=="board";if(lv)lv.hidden=v!=="list";
  var bb=$("#boardBtn"),lb2=$("#listBtn");
  if(bb)bb.classList.toggle("active",v==="board");
  if(lb2)lb2.classList.toggle("active",v==="list");
  var ex=$("#expand");if(ex)ex.style.display=v==="list"?"":"none";
  apply();
  try{localStorage.setItem("fi-view",v)}catch(e){}
}
var _bb=$("#boardBtn"),_lb=$("#listBtn");
if(_bb)_bb.addEventListener("click",function(){setView("board")});
if(_lb)_lb.addEventListener("click",function(){setView("list")});
/* 自刷新：三档。① File System Access 每秒看 index.html 的 lastModified —— 重建后自动重载；
   ② 不支持 API 时退回 60 秒 location.reload()；③ 手动按钮永远可用。 */
var _lastMod=0,_watch=null;
function _startWatch(){
  if(_watch)clearInterval(_watch);
  _watch=setInterval(function(){_beat()},30000);
}
(function initView(){
  var v="board";try{v=localStorage.getItem("fi-view")||"board"}catch(e){}
  setView(v==="list"?"list":"board");
  _startWatch();
})();
$("#tbody").addEventListener("keydown",function(e){var tr=e.target.closest("tr.flight");
  if(!tr)return;if(e.key==="Enter"||e.key===" "){e.preventDefault();toggle(tr.dataset.k);}});
function toggle(k){var d=document.querySelector('tr.det[data-d="'+k+'"]');if(!d)return;
  var on=d.classList.toggle("open");d.hidden=!on;st.open[k]=on?1:0;
  var tr=document.querySelector('tr.flight[data-k="'+k+'"]');
  if(tr)tr.setAttribute("aria-expanded",on?"true":"false");}
$("#expand").addEventListener("click",function(){
  var closed=$$("#tbody tr.det").filter(function(d){return !d.classList.contains("open")});
  var open=closed.length>0;
  $$("#tbody tr.det").forEach(function(d){d.classList.toggle("open",open);
    if(!open)d.hidden=true;st.open[d.dataset.d]=open?1:0;})
  $$("#tbody tr.flight").forEach(function(t){t.setAttribute("aria-expanded",open?"true":"false")});
  this.textContent=open?"收起细节":"展开细节";});
$("#qbtn").addEventListener("click",function(){pal(true)});
function pal(on){var ov=$("#ov");ov.classList.toggle("open",on);
  document.body.classList.toggle("ov-open",on);
  if(on){lastFocus=document.activeElement;setTimeout(function(){$("#q").focus()},30);}
  else if(lastFocus&&lastFocus.focus)lastFocus.focus();}
var lastFocus=null;
$("#ov").addEventListener("keydown",function(e){if(e.key!=="Tab")return;
  var f=$$("input,button,[tabindex]:not([tabindex='-1'])",this);if(!f.length)return;
  e.preventDefault();var i=f.indexOf(document.activeElement);
  var nx=e.shiftKey?(i<=0?f[f.length-1]:f[i-1]):(i>=f.length-1?f[0]:f[i+1]);if(nx)nx.focus();});
$("#q").addEventListener("input",function(){st.q=this.value.trim().toLowerCase();hash();apply();});
$("#ov").addEventListener("click",function(e){if(e.target===this)pal(false);});
$("#refresh").addEventListener("click",function(){
  if(location.protocol==="file:"){location.reload();return}
  fetch("board.json?_="+Date.now(),{cache:"no-store"}).then(function(){location.reload()})
  .catch(function(){location.reload()});});
/* 重建心跳：页面自己不看文件系统也能知道"盘上已换了一版"——
   重建时 write_outputs 会写 generated_at；这里每 60 秒取一次 board.json 的
   generated_at（file:// 下取不到就安静跳过，靠手动刷新）。 */
var _gen=null;
/* 一次调度、两条腿：先问 index.html 的 lastModified（重建必然变）；
   file:// 下拿不到响应头就退回问 board.json 的 generated_at。 */
function _beat(){
  if(document.hidden)return;
  fetch(location.href,{method:"HEAD",cache:"no-store"}).then(function(r){
    var lm=Date.parse(r.headers.get("last-modified")||"");
    if(lm&&_lastMod&&lm>_lastMod){location.reload();return}
    if(lm&&!_lastMod){_lastMod=lm}
    if(!lm)return _genBeat();
  }).catch(function(){return _genBeat()});}
function _genBeat(){
  return fetch("board.json?_="+Date.now(),{cache:"no-store"}).then(function(r){return r.json()})
  .then(function(j){var g=j.generated_at||"";
    if(_gen===null){_gen=g;return}
    if(g&&g!==_gen){location.reload()}}).catch(function(){});}
$("#theme").addEventListener("click",function(){var el=document.documentElement;
  var nx=el.getAttribute("data-theme")==="dark"?"light":"dark";
  el.setAttribute("data-theme",nx);try{localStorage.setItem("fi-theme",nx)}catch(e){}});
$$("details.sect").forEach(function(s){s.addEventListener("toggle",function(){
  var a=s.querySelector(".arw");if(a)a.textContent=s.open?"收起":"展开";});});
function tick(){var el=$("#age");if(!el||!el.dataset.ts)return;
  var m=Math.max(0,Math.floor((Date.now()-Number(el.dataset.ts))/60000));
  el.textContent=m<1?"刚刚":(m<60?m+" 分钟前":Math.floor(m/60)+" 小时 "+(m%60)+" 分前");
  $("#stamp").classList.toggle("is-warn",m>15);}
document.addEventListener("keydown",function(e){
  if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==="k"){e.preventDefault();pal(true);}
  if(e.key==="Escape"){if($("#ov").classList.contains("open")){pal(false);}
    else if(st.q||st.stage!=="all"){st.q="";st.stage="all";hash();apply();}}});

/* C3：阶段名兜底 + 阶段链点亮。生成器给 queued 行留了空的 .stg，
   这里按行的 data-stage 补真文本（CSS 生成内容不可被稳定朗读，故走 JS）。 */
var STG={queued:"排队",ready:"可领",flying:"施工中",review:"审查",to_ship:"待发货",
hold:"卡点",stale:"停滞",assigned:"已派未动",unresolved:"残留分支",closed:"已收尾"};
var CHAIN_AT={queued:0,flying:1,review:2,to_ship:3,closed:4,
stale:1,hold:1,ready:0,assigned:0,unresolved:0};
function fillStages(){
  $$("#tbody tr.flight").forEach(function(tr){
    var s=tr.querySelector(".stg");
    if(s&&!s.textContent.trim())s.textContent=STG[tr.dataset.stage]||"—";
    var cs=$$(".chain i",tr),i=CHAIN_AT[tr.dataset.stage];
    if(cs.length&&i!=null)cs.forEach(function(c,n){c.classList.toggle("on",n<=i)});
    var ch=tr.querySelector(".chain");
    if(ch)ch.setAttribute("title","阶段链 排队→施工中→审查→待发货→已收尾；当前＝"+(STG[tr.dataset.stage]||"—"));
    tr.setAttribute("aria-expanded","false");
    var dd=document.querySelector('tr.det[data-d="'+tr.dataset.k+'"]');
    if(dd){var did="det-"+String(tr.dataset.k).replace(/[^0-9A-Za-z_-]/g,"-");
      dd.id=did;tr.setAttribute("aria-controls",did);}
  });}
(function init(){
  var _t=null;try{_t=localStorage.getItem("fi-theme")}catch(e){}
  if(!_t&&window.matchMedia&&matchMedia("(prefers-color-scheme:dark)").matches)_t="dark";
  if(_t)document.documentElement.setAttribute("data-theme",_t);

/* M1：被截断的长判据挂 title，鼠标悬停可读全文（视觉收 3 行，信息不丢）。 */
$$(".shift li em,.urgent-box li em,.ttl .why,.kcard .kw").forEach(function(e){
  if(!e.title)e.title=e.textContent.trim();});
  unhash();fillStages();apply();tick();setInterval(tick,30000);})();

/* P4：看板列是 section 却没有名字；这里按列头补 aria-label。 */
$$("#board .col").forEach(function(c){
  if(c.getAttribute("aria-label"))return;
  var h=c.querySelector(".colhead");
  if(h)c.setAttribute("aria-label",(h.textContent||"").trim()+" 看板列");});
