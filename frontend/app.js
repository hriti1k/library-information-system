const $ = (id) => document.getElementById(id);
let currentIssueFilter = "all";
let cachedBooks = [], cachedMembers = [], cachedIssues = [], cachedOverdue = [];

function showNotice(message, kind="success") {
  const el=$("notice"); el.textContent=message; el.className=`notice ${kind}`;
  window.clearTimeout(showNotice.timer); showNotice.timer=window.setTimeout(()=>el.classList.add("hidden"),5000);
}
async function api(url, options={}) {
  const response=await fetch(url,{headers:{"Content-Type":"application/json"},...options});
  let data={}; try { data=await response.json(); } catch {}
  if(!response.ok) throw new Error(data.detail || data.message || `Request failed (${response.status})`);
  return data;
}
function esc(v){return String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
function fmtDate(v){return v?new Date(`${v}T00:00:00`).toLocaleDateString("en-IN",{day:"2-digit",month:"short",year:"numeric"}):"—";}
function statusPill(status,due){if(status==="Returned")return '<span class="pill returned">Returned</span>';if(due && due<new Date().toISOString().slice(0,10))return '<span class="pill overdue">Overdue</span>';return '<span class="pill">Issued</span>';}
function emptyRow(cols,msg="No records found"){return `<tr><td colspan="${cols}" class="empty">${esc(msg)}</td></tr>`;}

function navigate(view){
  document.querySelectorAll(".view").forEach(v=>v.classList.add("hidden"));
  $(`${view}-view`).classList.remove("hidden");
  document.querySelectorAll(".nav-item").forEach(b=>b.classList.toggle("active",b.dataset.view===view));
  $("page-title").textContent=({dashboard:"Dashboard",books:"Book Catalogue",members:"Members",issues:"Issue / Return",reports:"Reports"})[view];
  if(view==="dashboard")loadDashboard(); if(view==="books")loadBooks(); if(view==="members")loadMembers(); if(view==="issues")loadIssues(); if(view==="reports")loadReports();
}
document.querySelectorAll(".nav-item").forEach(b=>b.addEventListener("click",()=>navigate(b.dataset.view)));
document.querySelectorAll("[data-go]").forEach(b=>b.addEventListener("click",()=>navigate(b.dataset.go)));
document.querySelectorAll("[data-close]").forEach(b=>b.addEventListener("click",()=>b.closest(".modal-backdrop").classList.add("hidden")));
document.querySelectorAll(".modal-backdrop").forEach(b=>b.addEventListener("click",e=>{if(e.target===b)b.classList.add("hidden")}));

async function loadDashboard(){
 try{const d=await api("/api/dashboard");$("stat-titles").textContent=d.total_titles;$("stat-available").textContent=d.available_copies;$("stat-members").textContent=d.total_members;$("stat-issues").textContent=d.active_issues;$("stat-overdue").textContent=d.overdue;
 $("recent-table").innerHTML=d.recent_issues.map(i=>`<tr><td>#${i.issue_id}</td><td><strong>${esc(i.title)}</strong></td><td>${esc(i.member_name)}</td><td>${fmtDate(i.issue_date)}</td><td>${fmtDate(i.due_date)}</td><td>${statusPill(i.issue_status,i.due_date)}</td></tr>`).join("")||emptyRow(6);
 }catch(e){showNotice(e.message,"error");}}
async function loadBooks(){
 try{cachedBooks=await api(`/api/books?search=${encodeURIComponent($("book-search").value||"")}`);$("book-count").textContent=`${cachedBooks.length} titles`;
 $("books-table").innerHTML=cachedBooks.map(b=>`<tr><td>${b.book_id}</td><td><strong>${esc(b.title)}</strong><br><span class="muted">${esc(b.publisher_name||"Publisher not set")}</span></td><td>${esc(b.authors||"—")}</td><td>${esc(b.category_name||"—")}</td><td>${esc(b.isbn||"—")}</td><td>${b.available_copies} / ${b.total_copies}</td><td>${b.available_copies>0?'<span class="pill">Available</span>':'<span class="pill overdue">Out of stock</span>'}</td><td><button class="text-button delete-book" data-id="${b.book_id}">Delete</button></td></tr>`).join("")||emptyRow(8);
 document.querySelectorAll(".delete-book").forEach(btn=>btn.addEventListener("click",async()=>{if(!confirm("Delete this book from the catalogue?"))return;try{await api(`/api/books/${btn.dataset.id}`,{method:"DELETE"});showNotice("Book deleted.");loadBooks();}catch(e){showNotice(e.message,"error");}}));
 }catch(e){showNotice(e.message,"error");}}
$("book-search").addEventListener("input",()=>{clearTimeout(loadBooks.timer);loadBooks.timer=setTimeout(loadBooks,250);});

async function loadMembers(){
 try{cachedMembers=await api(`/api/members?search=${encodeURIComponent($("member-search").value||"")}`);$("member-count").textContent=`${cachedMembers.length} members`;
 $("members-table").innerHTML=cachedMembers.map(m=>`<tr><td>${m.member_id}</td><td><strong>${esc(m.member_name)}</strong></td><td>${esc(m.member_no)}</td><td>${esc(m.email||"—")}</td><td>${esc(m.phone||"—")}</td><td>${esc(m.member_type)}</td><td>${fmtDate(m.membership_date)}</td></tr>`).join("")||emptyRow(7);
 }catch(e){showNotice(e.message,"error");}}
$("member-search").addEventListener("input",()=>{clearTimeout(loadMembers.timer);loadMembers.timer=setTimeout(loadMembers,250);});

async function loadIssues(){
 try{cachedIssues=await api(`/api/issues?status=${currentIssueFilter}`);$("issues-table").innerHTML=cachedIssues.map(i=>`<tr><td>#${i.issue_id}</td><td><strong>${esc(i.title)}</strong></td><td>${esc(i.member_name)}<br><span class="muted">${esc(i.member_no)}</span></td><td>${fmtDate(i.issue_date)}</td><td>${fmtDate(i.due_date)}</td><td>${statusPill(i.issue_status,i.due_date)}</td><td>₹${Number(i.fine_amount||0).toFixed(2)}</td><td>${i.issue_status==="Issued"?`<button class="text-button return-book" data-id="${i.issue_id}">Return</button>`:"—"}</td></tr>`).join("")||emptyRow(8);
 document.querySelectorAll(".return-book").forEach(btn=>btn.addEventListener("click",async()=>{if(!confirm("Confirm this book has been returned?"))return;try{const result=await api(`/api/issues/${btn.dataset.id}/return`,{method:"POST"});showNotice(`${result.message}. Fine: ₹${Number(result.fine_amount).toFixed(2)} (${result.overdue_days} overdue days).`);loadIssues();}catch(e){showNotice(e.message,"error");}}));
 }catch(e){showNotice(e.message,"error");}}
document.querySelectorAll(".filter").forEach(btn=>btn.addEventListener("click",()=>{currentIssueFilter=btn.dataset.filter;document.querySelectorAll(".filter").forEach(b=>b.classList.toggle("active",b===btn));loadIssues();}));

async function loadReports(){
 try{const [d,overdue]=await Promise.all([api("/api/dashboard"),api("/api/reports/overdue")]);cachedOverdue=overdue;
 $("report-overdue-count").textContent=overdue.length;$("report-fines").textContent="₹"+overdue.reduce((s,x)=>s+Number(x.estimated_fine||0),0).toFixed(2);$("report-copies").textContent=d.total_copies;
 $("overdue-table").innerHTML=overdue.map(i=>`<tr><td>#${i.issue_id}</td><td><strong>${esc(i.title)}</strong></td><td>${esc(i.member_name)}<br><span class="muted">${esc(i.member_no)}</span></td><td>${fmtDate(i.due_date)}</td><td>${i.overdue_days}</td><td>₹${Number(i.estimated_fine).toFixed(2)}</td></tr>`).join("")||emptyRow(6,"Great! No overdue books currently.");
 }catch(e){showNotice(e.message,"error");}}

$("open-book-modal").addEventListener("click",async()=>{try{const [cats,pubs]=await Promise.all([api("/api/categories"),api("/api/publishers")]);$("book-category").innerHTML='<option value="">Select category</option>'+cats.map(x=>`<option value="${x.category_id}">${esc(x.category_name)}</option>`).join("");$("book-publisher").innerHTML='<option value="">Select publisher</option>'+pubs.map(x=>`<option value="${x.publisher_id}">${esc(x.publisher_name)}</option>`).join("");$("book-modal").classList.remove("hidden");}catch(e){showNotice(e.message,"error");}});
$("book-form").addEventListener("submit",async e=>{e.preventDefault();const f=new FormData(e.target);const body={title:f.get("title"),isbn:f.get("isbn")||null,publication_year:f.get("publication_year")?Number(f.get("publication_year")):null,category_id:f.get("category_id")?Number(f.get("category_id")):null,publisher_id:f.get("publisher_id")?Number(f.get("publisher_id")):null,total_copies:Number(f.get("total_copies"))};try{await api("/api/books",{method:"POST",body:JSON.stringify(body)});$("book-modal").classList.add("hidden");e.target.reset();showNotice("Book added successfully.");loadBooks();}catch(err){showNotice(err.message,"error");}});
$("open-member-modal").addEventListener("click",()=>$("member-modal").classList.remove("hidden"));
$("member-form").addEventListener("submit",async e=>{e.preventDefault();const f=new FormData(e.target);const body=Object.fromEntries(f.entries());try{await api("/api/members",{method:"POST",body:JSON.stringify(body)});$("member-modal").classList.add("hidden");e.target.reset();showNotice("Member registered successfully.");loadMembers();}catch(err){showNotice(err.message,"error");}});
$("open-issue-modal").addEventListener("click",async()=>{try{const [books,members]=await Promise.all([api("/api/books"),api("/api/members")]);const available=books.filter(b=>b.available_copies>0);$("issue-book").innerHTML=available.map(b=>`<option value="${b.book_id}">${esc(b.title)} (${b.available_copies} available)</option>`).join("");$("issue-member").innerHTML=members.map(m=>`<option value="${m.member_id}">${esc(m.member_name)} — ${esc(m.member_no)}</option>`).join("");$("due-date").value=new Date(Date.now()+14*86400000).toISOString().slice(0,10);if(!available.length||!members.length){showNotice("You need an available book and at least one member to issue a book.","error");return;}$("issue-modal").classList.remove("hidden");}catch(e){showNotice(e.message,"error");}});
$("issue-form").addEventListener("submit",async e=>{e.preventDefault();const f=new FormData(e.target);const body={book_id:Number(f.get("book_id")),member_id:Number(f.get("member_id")),due_date:f.get("due_date")};try{await api("/api/issues",{method:"POST",body:JSON.stringify(body)});$("issue-modal").classList.add("hidden");showNotice("Book issued successfully.");loadIssues();}catch(err){showNotice(err.message,"error");}});
$("export-report").addEventListener("click",()=>{const rows=[["Issue ID","Book title","Member","Member number","Due date","Overdue days","Estimated fine"],...cachedOverdue.map(x=>[x.issue_id,x.title,x.member_name,x.member_no,x.due_date,x.overdue_days,x.estimated_fine])];const csv=rows.map(r=>r.map(v=>`"${String(v??"").replace(/"/g,'""')}"`).join(",")).join("\r\n");const blob=new Blob([csv],{type:"text/csv;charset=utf-8;"});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="library-overdue-report.csv";a.click();URL.revokeObjectURL(a.href);});
loadDashboard();
