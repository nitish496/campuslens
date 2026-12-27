"use strict";
const $=id=>document.getElementById(id);
const form=$("ask-form"),question=$("question"),submit=$("submit");
let ready=false,busy=false;
function updateButton(){submit.disabled=busy||!ready;}
async function get(path){
  const response=await fetch(path);if(!response.ok)throw Error("Local server unavailable");return response.json();
}
function setHealth(state,label){
  $("health-dot").className="dot "+state;
  $("health-text").textContent=label;
  $("health-retry").hidden=state==="live";
}
async function health(){
  $("health-retry").disabled=true;
  setHealth("checking","Checking local model…");
  try{
    const state=await get("/api/health");
    ready=Boolean(state.ready);
    setHealth(ready?"live":"error",ready?"Local model ready":"Local model unavailable");
  }catch{ready=false;setHealth("error","Local server unavailable");}
  finally{$("health-retry").disabled=false;updateButton();}
}
get("/api/meta").then(meta=>{
  $("pages").textContent=meta.pages+" pages";
  $("passages").textContent=meta.chunks+" passages";
  if(meta.engine==="structured"){
    $("model-label").textContent=meta.model_display;
    $("model-subtitle").textContent="Local fallback · "+meta.model_license;
    $("variant").options[0].textContent="Hybrid · structured facts + BM25";
    $("variant").options[1].textContent="Original · keyword retrieval";
  }
}).catch(()=>{});
health();
$("health-retry").addEventListener("click",health);
question.addEventListener("input",()=>$("count").textContent=question.value.length+"/1000");
question.addEventListener("keydown",event=>{
  if(event.key==="Enter"&&(event.metaKey||event.ctrlKey)){
    event.preventDefault();
    if(!submit.disabled)form.requestSubmit();
  }
});
function element(tag,text,cls){
  const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;
}
function emptyEvidence(label,description){
  const box=element("div",undefined,"empty"),icon=element("span","¶","empty-icon");
  icon.setAttribute("aria-hidden","true");
  const copy=element("div");copy.append(element("strong",label),element("small",description));box.append(icon,copy);return box;
}
function showSources(sources,emptyLabel="Evidence appears here.",emptyDescription="Ask a document question to begin."){
  const container=$("sources");container.replaceChildren();
  $("source-count").textContent=sources.length+" SOURCE"+(sources.length===1?"":"S");
  if(!sources.length){container.append(emptyEvidence(emptyLabel,emptyDescription));return;}
  for(const source of sources){
    const article=element("article",undefined,"source");
    const header=element("div",undefined,"source-head"),heading=element("div");
    heading.append(element("span","PDF page "+source.page,"source-page"),element("span",source.id,"source-id"));
    const link=element("a","Open page ↗","source-link");
    link.href="/curriculum.pdf#page="+Number(source.page);link.target="_blank";link.rel="noopener";
    link.setAttribute("aria-label","Open PDF page "+source.page+" in a new tab");
    header.append(heading,link);article.append(header);
    if(source.quote)article.append(element("blockquote",source.quote,"quote"));
    const details=element("details");details.append(element("summary","Read surrounding passage"),element("p",source.passage));
    article.append(details);container.append(article);
  }
}
function formatMetrics(result){
  const box=$("metrics-result");box.replaceChildren();
  const values=[(result.latency_seconds<0.01?"<0.01":result.latency_seconds.toFixed(2))+" s response",result.route==="structured"?"Typed document facts":result.route==="scope_abstained"?"Document scope check":result.variant==="bm25"?"BM25":result.variant==="bm25_structured"?"BM25 fallback":"Keyword overlap"];
  if(result.model_memory_mib!==null)values.push(result.model_memory_mib.toFixed(0)+" MiB model allocation");
  if(result.prompt_tokens!==null)values.push(result.prompt_tokens+" input tokens");
  for(const v of values){
    const metric=element("span",v);
    if(v.includes("MiB"))metric.title="Ollama loaded-model memory estimate, not total system memory.";
    box.append(metric);
  }
  box.hidden=false;
  const retrieval=$("retrieval-details");retrieval.replaceChildren();
  const details=element("details");details.append(element("summary","Inspect retrieved pages"));
  details.append(element("p",result.retrieved.map(r=>"Page "+r.page+" ("+r.id+")").join(" · ")||"No matches"));
  retrieval.append(details);retrieval.hidden=false;
}
function status(label,kind=""){
  const badge=$("result-status");
  badge.textContent=label;badge.className="status "+kind;
}
function hint(value){
  $("answer-hint").textContent=value;
  $("answer-hint").hidden=!value;
}
form.addEventListener("submit",async event=>{
  event.preventDefault();
  const value=question.value.trim();
  if(!value){question.value="";question.reportValidity();return;}
  if(!ready||busy)return;
  busy=true;updateButton();$("result").setAttribute("aria-busy","true");
  status("Searching locally","pending");$("answer").textContent="Retrieving passages and reasoning over them…";$("answer").classList.add("placeholder");
  $("loading-line").hidden=false;$("metrics-result").hidden=true;$("retrieval-details").hidden=true;$("source-jump").hidden=true;
  hint("No information is sent off-device.");showSources([],"Finding source passages…","Evidence will appear after the local model finishes.");
  try{
    const response=await fetch("/api/ask",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question:value,variant:$("variant").value})});
    const r=await response.json();if(!response.ok)throw Error(r.error||"Request failed");
    $("answer").textContent=r.answer;$("answer").classList.remove("placeholder");
    if(r.reason==="answered"){
      status("Source quoted","cited");hint(r.route==="structured"?"Computed directly from verified curriculum fields; no model inference needed for this request.":r.route==="original_rag"?"Local model answered from retrieved passages.":"");
      showSources(r.sources);
      const pages=[...new Set(r.sources.map(s=>s.page))].sort((a,b)=>a-b);
      $("source-jump").textContent="Evidence: PDF page"+(pages.length===1?" ":"s ")+pages.join(", ")+" ↓";
      $("source-jump").hidden=false;
    }else{
      status("Not enough evidence","abstention");
      hint("Try a more specific course code or wording, or inspect the original document. An abstention does not prove the answer is absent.");
      showSources([],"No supporting quote found.","The assistant did not return an answer without evidence.");
    }
    formatMetrics(r);
  }catch(e){
    status("Local error","error");$("answer").textContent="CampusLens couldn't complete this request.";$("answer").classList.remove("placeholder");
    hint(e.message+" Check Ollama is running, then try again.");
    showSources([],"No result returned.","Resolve the local error, then ask again.");
    await health();
  }
  finally{
    $("loading-line").hidden=true;busy=false;updateButton();$("result").setAttribute("aria-busy","false");
    if(document.activeElement===submit||document.activeElement===question||document.activeElement===document.body){
      $("answer-heading").focus({preventScroll:true});
      const rect=$("result").getBoundingClientRect();
      if(rect.top>window.innerHeight-110||rect.top<60)$("result").scrollIntoView({block:"start",behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth"});
    }
  }
});
$("source-jump").addEventListener("click",()=>{$("evidence-heading").focus({preventScroll:true});});
