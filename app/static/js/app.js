document.querySelectorAll("form[data-confirm]").forEach((form)=>form.addEventListener("submit",(event)=>{if(!confirm(form.dataset.confirm))event.preventDefault()}));
document.querySelectorAll("[data-filter-toggle]").forEach((button)=>button.addEventListener("click",()=>{
  const panel=document.getElementById(button.getAttribute("aria-controls"));
  if(!panel)return;
  const hidden=panel.classList.toggle("filters-collapsed");
  button.setAttribute("aria-expanded",String(!hidden));
  if(!hidden)panel.querySelector("input:not([type=hidden]),select")?.focus();
}));
