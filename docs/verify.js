"use strict";
const byId = id => document.getElementById(id);
function result(title,reason,match=false) {
  document.querySelector("section").toggleAttribute("data-match",match);
  document.querySelector("h2").textContent=title;
  byId("reason").textContent=reason;
}
function link(id,label,url) {
  const a=document.createElement("a");
  a.href=url;
  a.textContent=label;
  byId(id).append(a);
}
function requireEvidence(ok,message) {
  if (!ok) throw new Error(message);
}
const valid=n=>Number.isSafeInteger(n)&&n>0;
async function verify() {
  const input=location.hash.match(/^#v1\/([a-zA-Z0-9-]+\/[\w.-]+)\/([1-9]\d*)\/([a-f0-9]{40})(?:\/([1-9]\d*)\/([1-9]\d*))?$/);
  requireEvidence(input && !/\/\.{1,2}$/.test(input[1]),"Open this page from a public PR in oss-triage.");
  const [,repo,num,sha,run,attempt]=input;
  requireEvidence([num,...(run?[run,attempt]:[])].every(x=>valid(Number(x))),"Invalid identifiers.");
  const root="https://github.com/"+repo;
  link("ref",repo+" #"+num,root+"/pull/"+num);
  byId("ref").append(" · "+sha);
  async function read(path) {
    try {
      const response=await fetch("https://api.github.com/repos/"+repo+path,{
        credentials:"omit",cache:"no-store",redirect:"error",referrerPolicy:"no-referrer",
        signal:AbortSignal.timeout(12000)
      });
      if (!response.ok || response.headers.get("link")?.includes('rel="next"')) throw Error();
      return await response.json();
    } catch {
      throw Error("GitHub evidence unavailable or incomplete. Check GitHub directly.");
    }
  }
  async function head() {
    const p=await read("/pulls/"+num);
    requireEvidence(p?.number===Number(num) && p.head?.sha===sha &&
      p.base?.repo?.full_name?.toLowerCase()===repo.toLowerCase(),"PR identity or head changed. Inspect again.");
    return p;
  }
  const p=await head();
  if (p.state!=="open") return result("Head matched · PR closed","No current workflow hold verified. Historical decisions require the original snapshot.");
  if (!run) return result("Head matched · workflow unknown","The inspector supplied no specific run attempt. Check GitHub before drawing a conclusion.");
  const list=await read("/actions/runs?event=pull_request&head_sha="+sha+"&per_page=100&page=1");
  const rows=list?.workflow_runs;
  requireEvidence(Array.isArray(rows)&&rows.length===list.total_count&&rows.length<=100&&
    rows.every(r=>valid(r?.id)&&valid(r.workflow_id)&&valid(r.run_number))&&
    new Set(rows.map(r=>r.id)).size===rows.length,"Workflow list incomplete or ambiguous.");
  const r=rows.find(x=>x.id===Number(run));
  requireEvidence(r && r.event==="pull_request" && r.head_sha===sha &&
    r.run_attempt===Number(attempt) && r.status==="completed" && r.conclusion==="action_required" &&
    !rows.some(x=>x!==r && x.workflow_id===r.workflow_id && x.run_number>=r.run_number),
    "The specified run, trigger, attempt or action requirement could not be confirmed. Inspect again.");
  function matches(pr) {
    const h=pr.head,b=pr.base;
    return pr.state==="open" && valid(h.repo?.id) && valid(b.repo?.id) && h.ref && b.ref &&
      h.repo.id===r.head_repository?.id && b.repo.id===r.repository?.id && h.ref===r.head_branch &&
      Array.isArray(r.pull_requests) && r.pull_requests.some(q=>q?.number===pr.number &&
        q.head?.sha===sha && q.head.ref===h.ref && q.head.repo?.id===h.repo.id &&
        q.base?.ref===b.ref && q.base.repo?.id===b.repo.id);
  }
  requireEvidence(matches(p)&&matches(await head()),"The run could not be tied to the current PR branches.");
  result("Confirmed · workflow needs action","GitHub reports action_required for this pull_request run. Ask a maintainer to inspect the exact attempt.",true);
  link("source","Run "+run+" · attempt "+attempt,root+"/actions/runs/"+run+"/attempts/"+attempt);
}
window.addEventListener("hashchange",()=>location.reload());
verify().catch(error=>result("Unknown",error.message));
