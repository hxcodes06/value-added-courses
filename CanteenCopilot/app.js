"use strict";
const $ = id => document.getElementById(id);
let csvText = null, filename = "Sample week", report = null, ai = false, page = 0, busy = false;
const size = 8;
const create = (tag,text,css="") => {
  const el = document.createElement(tag);
  el.textContent = text;
  if (css) el.className = css;
  return el;
};
const say = text => { $("notice").textContent = text; $("notice").hidden = !text; };
const format = n => "₹" + n.toLocaleString("en-IN",{maximumFractionDigits:2});
function ideas(){
  const days=report.series.map(x=>x.day);
  const last=days[days.length-1], prev=days[days.length-2];
  const examples=[
    [last+" sales","What were "+last+"’s net sales?"],
    ["Best sales day","Which day had the highest sales?"],
    ["Top item","What was the most popular item?"],
    ["Refunds","How much money was refunded this week?"],
    ["Average bill","What was the average order value?"]
  ];
  if(prev) examples.push(["Compare days","Compare "+prev+" and "+last+" net sales"]);
  const holder=$("ideas");
  holder.replaceChildren();
  for(const [title,q] of examples){
    const button=create("button",title);
    button.onclick=()=>ask(q);
    holder.append(button);
  }
}
async function ask(question, nextCSV=csvText, name=filename){
  if (busy) return;
  question=question.trim();
  if(!question) return say("Type a canteen question first.");
  busy=true;
  const replacing=nextCSV!==csvText;
  $("question").value=question;
  $("question").title=question;
  $("question").disabled=true;
  $("engine").textContent=ai?"Qwen3 + SQL":"Local SQL";
  $("send").disabled=true;
  $("import").disabled=true;
  $("results").hidden=true;
  $("print").disabled=true;
  $("send").querySelector("span").textContent="Running…";
  say(ai?"Calculating and checking the local model’s explanation…":"");
  try {
    const response=await fetch("/ask",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question,csv:nextCSV,ai})});
    const result=await response.json();
    if(!response.ok){
      say(result.error);
      if(replacing && report){ $("results").hidden=false; $("question").value=report.question; }
      return;
    }
    report=result;
    csvText=nextCSV;
    filename=name;
    say("");
    $("fileInfo").textContent=filename+"  ·  "+report.records.length+" orders";
    $("caption").textContent=(csvText===null?"Sample data":"Imported data")+" · One order per row · Amounts in INR";
    $("reset").hidden=csvText===null;
    $("engine").textContent=report.engine;
    if(report.engine.includes("fallback")) ai=false;
    $("metric").textContent=report.title;
    $("period").textContent=report.period;
    $("amount").textContent=report.stat;
    $("amount").classList.toggle("long",report.stat.length>8);
    $("question").title=report.question;
    $("reason").textContent=report.explanation && report.kind==="number" && report.operation!=="top"
      ? report.explanation : report.note;
    $("citation").textContent="Rule "+report.source+" · View calculation";
    $("scope").value="period";
    $("results").hidden=false;
    page=0;
    ideas();chart();table();
  } catch(error) {
    say("Could not load the report. Check that the Canteen Copilot terminal is still open.");
    console.error(error);
  } finally {
    busy=false;
    $("question").disabled=false;
    $("send").disabled=false;
    $("import").disabled=false;
    $("send").querySelector("span").textContent="Ask";
    $("print").disabled=$("results").hidden;
  }
}
function metricQuery(){
  const metric=report.metric;
  return metric+(report.item?" for "+report.item:"");
}
function chart(){
  const holder=$("bars");
  holder.replaceChildren();
  $("chartTitle").textContent=report.operation==="top"?"Paid orders by day":report.title+" by day";
  const max=Math.max(1,...report.series.map(p=>p.value||0));
  for(const point of report.series){
    const btn=create("button","","column");
    const selected=report.days.includes(point.day);
    btn.setAttribute("aria-pressed",String(selected));
    btn.setAttribute("aria-label",point.day+" "+point.label);
    btn.title=point.day+" · "+point.label;
    const track=create("span","","track"), bar=create("span","","bar");
    bar.style.height=Math.max(0,(point.value||0)/max*100)+"%";
    let label=point.value===null?"—":point.label;
    if(label.length>6 || (window.innerWidth<500 && label.length>4)){
      const n=point.value;
      const scale=n>=1e6?1e6:n>=1000?1000:1;
      label=(["count","top"].includes(report.operation)?"":"₹")+Number((n/scale).toFixed(scale>1?1:0))+(scale===1e6?"M":scale===1000?"k":"");
    }
    bar.append(create("span",label,"barVal"));
    track.append(bar);
    btn.append(track,create("span",point.day.slice(0,3)));
    btn.onclick=()=>ask(point.day+" "+metricQuery());
    holder.append(btn);
  }
}
function visibleRows(){
  const ids=new Set(report.ids);
  return report.records.filter(row=>{
    if($("scope").value==="all") return true;
    if($("scope").value==="included") return ids.has(row.order_id);
    return (!report.days.length || report.days.includes(row.day)) && (!report.item || report.item===row.item);
  });
}
function table(printAll=false){
  const rows=visibleRows(), set=new Set(report.ids);
  const start=printAll?0:page*size, end=printAll?rows.length:Math.min(start+size,rows.length);
  $("orders").replaceChildren();
  for(const row of rows.slice(start,end)){
    const tr=create("tr",""), status=create("td","");
    status.append(create("span",row.status[0].toUpperCase()+row.status.slice(1),"badge "+row.status));
    const included=set.has(row.order_id);
    tr.append(create("td",row.order_id),create("td",row.day),create("td",row.item),status,create("td",format(row.amount_inr),"num"),create("td",included?"✓ Yes":"No",included?"yes":"no"));
    $("orders").append(tr);
  }
  $("nRows").textContent=rows.length+" shown";
  $("pageInfo").textContent=rows.length?(start+1)+"–"+end+" of "+rows.length:"No matching orders";
  $("next").disabled=end===rows.length;
  $("back").disabled=page===0;
}
function details(){
  const box=$("trace");
  box.replaceChildren();
  const parts=[["Handbook rule "+report.source,report.rule],["Matched phrase",report.match],
    ["SQLite query",report.sql],["Bound values",JSON.stringify(report.parameters)],
    ["Result",report.stat+" · "+report.ids.length+" matching orders"],
    ["Calculation",report.note],["Answer mode",report.engine]];
  if(report.explanation) parts.push(["Local model explanation",report.explanation]);
  for(const [label,value] of parts){
    box.append(create("h4",label),create(label==="SQLite query"?"pre":"p",value));
  }
  $("drawer").showModal();
}
$("ask").onsubmit=event=>{event.preventDefault();ask($("question").value);};
$("scope").onchange=()=>{page=0;table();};
$("back").onclick=()=>{page--;table();};
$("next").onclick=()=>{page++;table();};
$("week").onclick=()=>ask("Weekly "+metricQuery());
$("details").onclick=details;
$("print").onclick=()=>window.print();
window.addEventListener("beforeprint",()=>{if(report)table(true);});
window.addEventListener("afterprint",()=>{if(report)table();});
window.addEventListener("resize",()=>{if(report)chart();});
$("import").onclick=()=>$("csv").click();
$("csv").onchange=async()=>{
  const file=$("csv").files[0];
  $("csv").value="";
  if(!file)return;
  if(file.size>500000)return say("Choose a CSV under 500 KB.");
  try {await ask("Weekly net sales",await file.text(),file.name);}
  catch {say("Unable to open that CSV.");}
};
$("reset").onclick=()=>ask("What were Friday’s net sales?",null,"Sample week");
$("save").onclick=()=>{
  const fields=["order_id","day","item","status","amount_inr"];
  const quote=value=>'"'+String(value).replaceAll('"','""')+'"';
  const lines=[fields.join(","),...visibleRows().map(row=>fields.map(f=>quote(row[f])).join(","))];
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([lines.join("\r\n")],{type:"text/csv;charset=utf-8;"}));
  a.download="canteen-orders.csv";a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1500);
};
$("ai").onclick=()=>{$("modelStatus").textContent="";$("settings").showModal();};
$("off").onclick=()=>{ai=false;$("settings").close();ask($("question").value);};
$("connect").onclick=async()=>{
  $("modelStatus").textContent="Checking for the local model…";
  try{
    const r=await fetch("/model");
    if((await r.json()).ready){
      ai=true;$("settings").close();ask($("question").value);return;
    }
  }catch{}
  $("modelStatus").textContent="Qwen3 1.7B was not found. Check that Ollama is running and the model is installed.";
};
document.querySelectorAll(".close").forEach(btn=>btn.onclick=()=>btn.closest("dialog").close());
ask($("question").value);
