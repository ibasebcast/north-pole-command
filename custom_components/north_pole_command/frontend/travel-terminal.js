/* Child-facing terminal: independent read-only secret, no planner code. */
"use strict";
const $=id=>document.getElementById(id);
const token=location.hash.slice(1)||sessionStorage.getItem("npc-terminal-token")||"";
if(location.hash){try{sessionStorage.setItem("npc-terminal-token",token);}catch{}history.replaceState(null,"",location.pathname);}
let busy=false;
async function refresh(){
  if(busy)return;busy=true;
  try{
    if(token.length!==43)throw Error("Open your North Pole terminal invitation.");
    const response=await fetch(location.pathname,{method:"POST",credentials:"omit",
      headers:{"X-NPC-Terminal":token},cache:"no-store",referrerPolicy:"no-referrer"});
    if(!response.ok)throw Error("The North Pole signal is unavailable.");
    const result=await response.json();
    $("title").textContent=result.terminal.title;$("message").textContent=result.terminal.message;
    $("count").textContent=result.days_to_christmas+" DAYS TO CHRISTMAS";
    $("signal").textContent="HOLIDAY FIELD OPERATIONS • SIGNAL ACTIVE";
    const {operationsMarkup}=await import("./operations.mjs?v=0.5.0");
    $("operations").innerHTML=operationsMarkup(result.operations);
  }catch(e){
    $("title").textContent="North Pole Terminal";$("message").textContent=e.message;
    $("operations").replaceChildren();
    $("count").textContent="";$("signal").textContent="SIGNAL UNAVAILABLE";
  }finally{busy=false;}
}
$("fullscreen").onclick=()=>{if(document.fullscreenElement)document.exitFullscreen?.();else document.documentElement.requestFullscreen?.();};
refresh();setInterval(refresh,15000);
