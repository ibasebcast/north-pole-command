/* Standalone guest portal. Never loads Home Assistant credentials or scripts. */
"use strict";
const $ = id => document.getElementById(id);
const token = location.hash.slice(1);
// Remove the secret from the address bar; reopening the original invitation works.
history.replaceState(null, "", location.pathname);
const status = text => { $("status").textContent = text; };
let office = null, current = null, busy = false;
async function api(action, data = {}) {
  const res = await fetch(location.pathname, {method:"POST", credentials:"omit",
    headers:{"Content-Type":"application/json","X-NPC-Invite":token},
    body:JSON.stringify({action,...data}), cache:"no-store", referrerPolicy:"no-referrer"});
  const result = await res.json();
  if (!res.ok) throw new Error(result.error || "Field office unavailable");
  return result;
}
async function run(fn) {
  if (busy) return;
  busy = true;
  try { status("Working…"); await fn(); }
  catch (e) { status(e.message || "Operation failed"); }
  finally { busy = false; }
}
function showHistory() {
  $("history").replaceChildren();
  for (const e of [...office.entries].sort((a,b)=>b.date.localeCompare(a.date))) {
    const card=document.createElement("article"), title=document.createElement("h3"), text=document.createElement("p");
    title.textContent=e.date+" · "+e.title; text.textContent=e.actual; card.append(title,text);
    if(e.photo) {const b=document.createElement("button");b.textContent="View photo";b.onclick=()=>run(async()=>{
      const r=await api("photo",{date:e.date});const img=document.createElement("img");img.alt="Adventure photo";img.src="data:image/jpeg;base64,"+r.photo;b.replaceWith(img);status("Photo loaded.");});card.append(b);}
    $("history").append(card);
  }
}
async function load() {
  const r=await api("view");office=r.office;
  $("name").textContent=office.name;$("dates").textContent=office.start+" to "+office.end;
  $("recap").textContent=office.recap;$("cast").textContent=office.cast;
  $("day").min=office.start;$("day").max=office.end;
  $("day").value=r.today<office.start?office.start:r.today>office.end?office.end:r.today;
  $("ai").hidden=!office.allow_ai;$("ai-note").hidden=!office.allow_ai;
  $("published").textContent="Current kids’ terminal: "+office.terminal.title;
  $("publish-title").value=office.terminal.title==="North Pole Terminal"?"":office.terminal.title;
  $("publish-message").value=office.terminal.title==="North Pole Terminal"?"":office.terminal.message;
  for(const k of ["household","crew","mission"]) $("ops-"+k).value=office.operations?.[k]||"";
  $("office").hidden=false;showHistory();status("Private field office connected.");
}
async function generate(ai) {
  const r=await api("generate",{date:$("day").value,minutes:Number($("minutes").value),prompt:$("prompt").value,ai});
  current=r.mission;$("title").textContent=current.title;$("setup").textContent=current.setup;
  $("materials").textContent="Materials: "+current.materials;$("message").value=current.message;
  $("actual-title").value=current.title;$("publish-title").value=current.title;$("publish-message").value=current.message;$("draft").hidden=false;status("Adventure ready. Record it after staging.");
}
async function encodePhoto(file) {
  if (!file) return "";
  if(file.size>15000000) throw new Error("Choose a photo under 15 MB.");
  const bitmap=await createImageBitmap(file);
  const canvas=document.createElement("canvas"), scale=Math.min(1,1200/Math.max(bitmap.width,bitmap.height));
  canvas.width=Math.max(1,Math.round(bitmap.width*scale));canvas.height=Math.max(1,Math.round(bitmap.height*scale));
  const ctx=canvas.getContext("2d");ctx.fillStyle="#fff";ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.drawImage(bitmap,0,0,canvas.width,canvas.height);bitmap.close();
  for(const quality of [.8,.65,.5,.35]) {
    const data=canvas.toDataURL("image/jpeg",quality).split(",")[1];
    if(data.length<660000) return data;
  }
  throw new Error("Photo is too large. Choose a smaller image.");
}
$("generate").onclick=()=>run(()=>generate(false));$("ai").onclick=()=>run(()=>generate(true));
$("show").onclick=()=>{$("terminal-title").textContent=$("actual-title").value;$("terminal-message").textContent=$("message").value;$("terminal").showModal();};
$("close").onclick=()=>$("terminal").close();
$("message").addEventListener("input",()=>{$("publish-message").value=$("message").value;});
$("ops-save").onclick=()=>run(async()=>{await api("operations",{household:$("ops-household").value,crew:$("ops-crew").value,mission:$("ops-mission").value,members:[]});status("Public mission details updated.");});
$("publish").onclick=()=>run(async()=>{
  if(!confirm("Publish this message to the kids' terminal now?"))return;
  const r=await api("publish_terminal",{date:$("day").value,title:$("publish-title").value,message:$("publish-message").value});
  $("published").textContent="Current kids’ terminal: "+r.terminal.title;status("Transmission published.");
});
$("child-link").onclick=()=>run(async()=>{
  if(!confirm("Create a new kids’ link? Any previous kids’ link will stop working."))return;
  const r=await api("terminal_link");const input=$("child-url");input.value=location.origin+r.terminal_path;input.hidden=false;input.select();
  status("Kids’ link ready. Copy and share only this read-only link.");
});
$("record").onclick=()=>run(async()=>{
  if(!$("actual-title").value.trim()||!$("actual").value.trim())throw new Error("Enter the title and what actually happened.");
  if(!confirm("Save this adventure to the shared story?"))return;
  await api("record",{date:$("day").value,title:$("actual-title").value,actual:$("actual").value,
    message:$("message").value,photo:await encodePhoto($("photo").files[0])});
  $("actual").value="";$("photo").value="";await load();status("Adventure saved. Thank you!");
});
if(token.length===43)run(load);else status("Open the original private invitation link to enter.");
