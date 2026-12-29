const $ = (id) => document.getElementById(id);
async function api(url, options={}) {
  const res = await fetch(url,{headers:{"Content-Type":"application/json"},...options});
  const data = await res.json();
  if(!res.ok) throw new Error(data.detail || "Request failed");
  return data;
}
function esc(s){return String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
async function load(){
  const [s,rows]=await Promise.all([api("/api/stats"),api("/api/reports")]);
  $("total").textContent=s.new_reports;
  $("needs").textContent=s.needs_review;
  $("corroborated").textContent=s.corroborated;
  $("disputed").textContent=s.disputed;
  $("reports").innerHTML=rows.map(r=>`<tr>
    <td>#${r.id}</td><td><b>${esc(r.message)}</b><br><small>${esc(r.source)} · ${esc(r.location||"Location not provided")}</small></td>
    <td>${esc(r.category)}</td><td>${esc(r.urgency)}</td>
    <td><span class="status ${r.status.replaceAll(" ","")}">${esc(r.status)}</span></td>
    <td>${Math.round(r.confidence*100)}%</td>
    <td><div class="actions">
      <button onclick="review(${r.id},'corroborate')">Corroborate</button>
      <button onclick="review(${r.id},'verify')">Verify</button>
      <button class="ghost" onclick="review(${r.id},'dispute')">Dispute</button>
      <button class="ghost" onclick="review(${r.id},'reject')">Reject</button>
    </div></td></tr>`).join("") || `<tr><td colspan="7">No reports yet. Add a sample report above.</td></tr>`;
}
async function review(id,action){
  const note=prompt("Optional reviewer note:")||"";
  try{await api(`/api/reports/${id}/review`,{method:"POST",body:JSON.stringify({action,note})});await load();}
  catch(e){alert(e.message);}
}
$("reportForm").addEventListener("submit",async e=>{
  e.preventDefault();$("formMessage").textContent="Processing...";
  try{
    const result=await api("/api/reports",{method:"POST",body:JSON.stringify({
      message:$("message").value,source:$("source").value,location:$("location").value
    })});
    $("formMessage").textContent=result.duplicate?"Exact duplicate found; existing report shown.":"Report analysed and added.";
    if(!result.duplicate){$("message").value="";$("location").value="";}
    await load();
  }catch(err){$("formMessage").textContent=err.message;}
});
$("refresh").addEventListener("click",load);
load().catch(e=>alert("Could not load dashboard: "+e.message));
