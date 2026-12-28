const $ = id => document.getElementById(id);
let selectedFile = null, stream = null, liveTimer = null, busy = false;
const tabs = document.querySelectorAll(".tab");
tabs.forEach(t => t.addEventListener("click", () => {
  tabs.forEach(x => x.classList.toggle("selected", x === t));
  $("uploadArea").classList.toggle("hidden", t.dataset.tab !== "upload");
  $("cameraArea").classList.toggle("hidden", t.dataset.tab !== "camera");
}));
$("fileInput").addEventListener("change", e => {
  selectedFile = e.target.files[0] || null;
  $("fileName").textContent = selectedFile ? selectedFile.name : "";
  $("detectBtn").disabled = !selectedFile;
});
$("confidence").addEventListener("input", e => {
  $("confidenceValue").textContent = e.target.value + "%";
});
async function detectFile(){
  if(!selectedFile) return;
  const data = new FormData(); data.append("image", selectedFile);
  await requestDetection("/api/detect", {method:"POST",body:data});
}
$("detectBtn").addEventListener("click", detectFile);
function showLoading(){
  $("emptyState").classList.add("hidden"); $("resultContent").classList.add("hidden");
  $("loading").classList.remove("hidden"); $("resultStatus").textContent="PROCESSING";
}
function renderResult(data){
  $("loading").classList.add("hidden"); $("emptyState").classList.add("hidden");
  $("resultContent").classList.remove("hidden"); $("resultStatus").textContent="ANALYSIS COMPLETE";
  $("resultImage").src=data.image; $("objectTotal").textContent=data.total;
  $("objectBreakdown").innerHTML=Object.entries(data.counts).map(([k,v])=>`<span class="chip">${escapeHtml(k)} × ${v}</span>`).join("") || '<span class="chip">No objects detected</span>';
  $("objectList").innerHTML=data.objects.map(o=>`<div class="object-row"><span>${escapeHtml(o.label)}</span><span>${(o.confidence*100).toFixed(1)}% confidence</span></div>`).join("") || '<div class="object-row">No objects found above threshold.</div>';
}
async function requestDetection(url, options){
  showLoading();
  try{
    const res=await fetch(url,options), data=await res.json();
    if(!res.ok) throw new Error(data.error || "Request failed");
    renderResult(data);
  }catch(err){
    $("loading").classList.add("hidden"); $("emptyState").classList.remove("hidden");
    $("emptyState").innerHTML=`<div class="target">!</div><b>Could not complete detection</b><span>${escapeHtml(err.message)}</span>`;
  }
}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
$("startCamera").addEventListener("click", async()=>{
  try{
    stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:"environment"},audio:false});
    $("video").srcObject=stream; $("startCamera").disabled=true; $("stopCamera").disabled=false;
    liveTimer=setInterval(sendFrame,1100);
  }catch(e){alert("Camera unavailable: "+e.message);}
});
$("stopCamera").addEventListener("click",stopCamera);
function stopCamera(){
  clearInterval(liveTimer); liveTimer=null;
  if(stream) stream.getTracks().forEach(t=>t.stop());
  stream=null; $("video").srcObject=null; $("startCamera").disabled=false; $("stopCamera").disabled=true;
}
async function sendFrame(){
  if(busy || !stream || $("video").readyState<2) return;
  busy=true;
  try{
    const video=$("video"), canvas=document.createElement("canvas");
    canvas.width=640; canvas.height=Math.round(640*video.videoHeight/video.videoWidth);
    canvas.getContext("2d").drawImage(video,0,0,canvas.width,canvas.height);
    const res=await fetch("/api/live",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({image:canvas.toDataURL("image/jpeg",.72)})});
    const data=await res.json(); if(res.ok) renderResult(data);
  }catch(e){console.warn(e);}finally{busy=false;}
}
window.addEventListener("beforeunload",stopCamera);
