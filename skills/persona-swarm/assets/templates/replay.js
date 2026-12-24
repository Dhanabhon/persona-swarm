// Private, explicitly requested replay. No live tracking, requests or automatic playback.
const visual = display.visuals;
let replayTimer, cursor = 0;
const routeChoice = el("route-choice"), heatChoice = el("heat-choice");
const routeTrace = r => display.traces[lang.value][r.assignment][r.scenario];
const activeRoute = () => visual.routes[Number(routeChoice.value)];
const ms = value => value == null ? "N/A" : formatCount(value) + " ms";
const deviceName = key => key === "mobile" ? t("Mobile","มือถือ") : t("Desktop","เดสก์ท็อป");
function drawPicture(id, frame, points) {
  const holder = clear(id);
  holder.style.width = "";
  if (!frame) {
    add(holder, "p", t("No reviewed frame for this step.","ไม่มีภาพที่ผ่านการตรวจสำหรับขั้นนี้"), "note");
    return;
  }
  holder.style.width = frame.width + "px";
  const img = add(holder,"img");
  img.alt = join(t("Reviewed screen","ภาพที่ผ่านการตรวจ"),frame.screen,frame.width+" × "+frame.height);
  img.src = "data:image/png;base64," + visual.images[frame.sha256];
  const max = points.reduce((n,p)=>Math.max(n,p.clicks),1);
  for (const p of points) {
    const mark = add(holder,"span",undefined,"hit");
    mark.setAttribute("aria-hidden","true");
    const size = 12 + 24*Math.sqrt(p.clicks/max);
    Object.assign(mark.style,{width:size+"px",height:size+"px",left:100*p.x/frame.width+"%",top:100*p.y/frame.height+"%"});
  }
}
function showHeat() {
  const group = visual.heatmaps[Number(heatChoice.value)];
  el("heat-info").textContent = join(t("Clicks","คลิก")+" "+formatCount(group.clicks),
    t("Distinct personas","โปรไฟล์ไม่ซ้ำ")+" "+formatCount(group.participants),group.sha256.slice(0,12));
  drawPicture("heat-picture",group,group.points);
  drawTable(clear("heat-text"),{
    title:t("Click positions","ตำแหน่งคลิก"),
    header:["X, Y",t("Clicks","คลิก"),t("Distinct personas","โปรไฟล์ไม่ซ้ำ"),t("Persona · scenario · step · evidence · target","โปรไฟล์ · โจทย์ · ขั้น · หลักฐาน · เป้าหมาย")],
    rows:group.points.map(p=>[p.x+", "+p.y,p.clicks,p.participants,""])
  });
  const cells=el("heat-text").querySelectorAll("tbody tr td:last-child");
  group.points.forEach((p,i)=>{
    for (const ref of p.refs) {
      const [persona,scenario,step]=ref;
      const button=add(cells[i],"button",join(...ref));
      button.onclick=()=>{
        const index=visual.routes.findIndex(r=>r.persona===persona && r.scenario===scenario);
        setChoices(routeChoice,routeChoice.rows,String(index));
        showRoute(step-1);
        el("route-steps").querySelector('[aria-current="step"]').focus();
      };
    }
  });
}
function stopReplay() {
  clearInterval(replayTimer);
  replayTimer = null;
  el("play-steps").textContent=t("Play","เล่น");
}
function showStep(index) {
  const route = activeRoute(), steps = route.steps;
  cursor = index;
  const item = steps[index], f = item.frame, point = f?.point;
  const buttons = el("route-steps").querySelectorAll("button");
  buttons.forEach((b,i)=>b.setAttribute("aria-current",i===index ? "step" : "false"));
  const track = el("route-steps"), active = buttons[index];
  const dy = active.getBoundingClientRect().top - track.getBoundingClientRect().top;
  if (dy<0 || dy+active.offsetHeight>track.clientHeight) track.scrollTop+=dy;
  el("back-step").disabled = index===0;
  el("next-step").disabled = index===steps.length-1;
  el("play-steps").disabled = steps.length < 2;
  if (index===steps.length-1) stopReplay();
  el("inspect-click").hidden = !point;
  el("inspect-click").onclick = point ? ()=>{
    stopReplay();
    setChoices(heatChoice,heatChoice.rows,String(f.heatmap));
    showHeat();
    heatChoice.focus();
  } : null;
  el("step-info").textContent = join(ratio(index+1,steps.length),routeTrace(route).rows[index][1],
    item.target,item.evidence_id,item.occurrence ? t("Click on target #","คลิกเป้าหมายครั้งที่ ")+formatCount(item.occurrence) : undefined,
    f?.screen,point ? "X, Y "+point.join(", ") : undefined,
    t("Offset","เวลาจากจุดเริ่ม")+" "+ms(f?.offset_ms),t("Total","รวม")+" "+ms(route.elapsed_ms));
  drawPicture("step-picture",f,point ? [{x:point[0],y:point[1],clicks:1}] : []);
}
function showRoute(index=0) {
  stopReplay();
  const r=activeRoute(), list=clear("route-steps");
  const trace=routeTrace(r);
  r.steps.forEach((s,i)=>{
    const label = join(i+1,trace.rows[i][1],s.target,s.evidence_id,
      !s.frame ? t("Missing frame","ไม่มีภาพ") : undefined);
    const button=add(add(list,"li"),"button",label);
    button.onclick=()=>{stopReplay(); showStep(i)};
  });
  showStep(index);
}
el("back-step").onclick=()=>{stopReplay();showStep(cursor-1)};
el("next-step").onclick=()=>{stopReplay();showStep(cursor+1)};
el("play-steps").onclick=()=>{
  if (replayTimer) return stopReplay();
  if (cursor===activeRoute().steps.length-1) showStep(0);
  el("play-steps").textContent=t("Pause","หยุดชั่วคราว");
  replayTimer=setInterval(()=>showStep(cursor+1),2000);
};
document.addEventListener("visibilitychange",stopReplay);
routeChoice.onchange=()=>showRoute();
heatChoice.onchange=showHeat;
function renderReplay() {
  const v=visual, facts=clear("visual-facts");
  fact(facts,t("Clicks","คลิกทั้งหมด"),v.clicks);
  fact(facts,t("Repeated clicks","คลิกซ้ำ"),v.repeat_clicks);
  fact(facts,t("Distinct clickers","โปรไฟล์ที่คลิกไม่ซ้ำ"),v.participants);
  fact(facts,t("Located clicks","คลิกที่มีตำแหน่ง"),ratio(v.located,v.clicks));
  fact(facts,t("Clickers with positions","โปรไฟล์ที่มีตำแหน่ง"),ratio(v.located_participants,v.participants));
  fact(facts,t("Missing frames","ภาพที่ขาด"),ratio(v.steps-v.frames,v.steps));
  fact(facts,t("Timed journeys","เส้นทางที่จับเวลา"),ratio(v.timed,v.routes.length));
  fact(facts,t("Measured run cost","ค่าใช้จ่ายจริงทั้งรอบ"),v.cost ?? "N/A");
  fact(facts,t("Metered tokens · attempts","โทเคนที่วัดได้ · จำนวนครั้ง"),v.reported_attempts ? join(formatCount(v.reported_tokens),v.reported_attempts) : "N/A");
  el("visual-scope").textContent = t("Timing scope","ขอบเขตการจับเวลา")+" · "+({
    "agent-wall":t("Includes agent deliberation","รวมเวลาที่ Agent ใช้คิด"),
    "active-input":t("Active input only","เฉพาะช่วงโต้ตอบ"),
    unknown:t("Unspecified","ไม่ระบุ")
  })[v.timing_scope];
  const funnel=clear("funnel");
  const labels={planned:t("Planned","ตามแผน"),reported:t("Reported","รายงานแล้ว"),direct:t("Direct","โต้ตอบเอง"),completed:t("Completed","สำเร็จจริง")};
  for (const [sid, counts] of Object.entries(v.funnel)) {
    add(funnel,"strong",sid);
    const stages=add(funnel,"ol");
    for (const [stage, amount] of Object.entries(counts)) {
      const li=add(stages,"li",join(labels[stage],ratio(amount,counts.planned)));
      const track=add(li,"span",undefined,"track");
      track.setAttribute("aria-hidden","true");
      add(track,"i").style.width=100*amount/counts.planned+"%";
    }
  }
  el("replay").hidden=!v.routes.length;
  if(v.routes.length) {
    setChoices(routeChoice,v.routes.map((r,i)=>[String(i),join(r.persona,r.scenario,deviceName(r.device),routeTrace(r).facts[0][1])]));
    showRoute(cursor);
  }
  el("heat-empty").hidden=!!v.heatmaps.length;
  el("heat").hidden=!v.heatmaps.length;
  if(v.heatmaps.length) {
    setChoices(heatChoice,v.heatmaps.map((g,i)=>[String(i),join(i+1,g.screen,deviceName(g.device),g.width+" × "+g.height,g.sha256.slice(0,8))]));
    showHeat();
  }
}
