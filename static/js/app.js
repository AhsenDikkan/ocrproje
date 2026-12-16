const fields = [
  ["name","Ad"],["brand","Marka"],["energy_kcal","Enerji kcal"],["energy_kj","Enerji kJ"],
  ["fat_g","Yağ g"],["saturated_fat_g","Doymuş yağ g"],["carbohydrate_g","Karbonhidrat g"],
  ["sugars_g","Şeker g"],["fiber_g","Lif g"],["protein_g","Protein g"],["salt_g","Tuz g"],["portion_g","Porsiyon g"]
];
const nutrientFields = ["energy_kcal","energy_kj","fat_g","saturated_fat_g","carbohydrate_g","sugars_g","fiber_g","protein_g","salt_g","portion_g"];
let currentProductId = null;
let editingProductId = null;

function showMessage(text) {
  const el = document.getElementById("message");
  el.textContent = text; el.hidden = false;
}
function clearMessage() { document.getElementById("message").hidden = true; }
async function api(url, options) {
  clearMessage();
  const response = await fetch(url, options);
  if (!response.ok) {
    const body = await response.json().catch(() => ({error:"İstek işlenemedi."}));
    throw new Error(body.error || "İstek işlenemedi.");
  }
  return response.status === 204 ? null : response.json();
}
function buildFields(values={}, low=[], missing=[], ocrRaw=null, recognized={}) {
  document.getElementById("product-form").hidden = false;
  const container = document.getElementById("fields");
  container.innerHTML = nutrientFields.map(key => {
    const label = fields.find(x => x[0] === key)[1];
    const isLow = low.includes(key);
    const value = values[key] ?? "";
    const source = recognized[key] ? `OCR okuması: ${escapeHtml(recognized[key])}` : (missing.includes(key) ? "OCR satırı eşleşmedi" : "");
    return `<label class="nutrient-field" title="${label}">${label}<br><input name="${key}" type="number" step="0.1" value="${value}" class="${isLow ? "low" : ""}">${isLow ? " Kontrol edin" : (!value && missing.includes(key) ? " Bulunamadı" : "")}<small class="ocr-source">${source}</small></label>`;
  }).join("");
  if (ocrRaw) document.getElementById("raw-text").textContent = ocrRaw;
}

document.getElementById("manual-btn").addEventListener("click", () => buildFields());
document.getElementById("image").addEventListener("change", e => preview(e.target.files[0]));
function preview(file) {
  if (!file) return;
  const img = document.getElementById("preview");
  img.src = URL.createObjectURL(file); img.hidden = false;
}
const dropzone = document.getElementById("dropzone");
dropzone.addEventListener("dragover", e => e.preventDefault());
dropzone.addEventListener("drop", e => {
  e.preventDefault();
  const file = e.dataTransfer.files[0];
  const dt = new DataTransfer(); dt.items.add(file);
  document.getElementById("image").files = dt.files; preview(file);
});
document.getElementById("read-btn").addEventListener("click", async () => {
  const file = document.getElementById("image").files[0];
  if (!file) return showMessage("Önce bir etiket görseli seçin.");
  const form = new FormData(); form.append("image", file);
  try {
    const data = await api("/api/ocr", {method:"POST", body:form});
    buildFields(data.values, data.low_confidence, data.missing, data.raw_text, data.recognized_text);
    document.getElementById("ocr-warnings").textContent = data.warnings.join(" ");
  } catch (e) { showMessage(e.message); }
});
document.getElementById("product-form").addEventListener("submit", async e => {
  e.preventEventDefault();
  const form = new FormData(e.target);
  const data = {source:"ocr"};
  for (const [key, value] of form.entries()) data[key] = key === "name" || key === "brand" ? value : (value === "" ? null : Number(value));
  try {
    const url = editingProductId ? `/api/products/${editingProductId}` : "/api/products";
    await api(url, {method:editingProductId ? "PUT" : "POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
    editingProductId = null;
    e.target.reset(); e.target.hidden = true; await loadProducts();
  } catch (err) { showMessage(err.message); }
});

async function loadProducts() {
  try {
    const products = await api("/api/products");
    document.getElementById("product-list").innerHTML = products.map(p => `<tr>
      <td>${escapeHtml(p.name)}</td><td>${escapeHtml(p.brand || "")}</td><td>${p.energy_kcal}</td>
      <td id="badges-${p.id}"></td>
      <td><button onclick="openCalculator(${p.id}, '${escapeHtml(p.name)}')">Hesapla</button><button onclick="editProduct(${p.id})">Düzenle</button><button onclick="deleteProduct(${p.id})">Sil</button></td></tr>`).join("");
  } catch (e) { showMessage(e.message); }
}
function escapeHtml(value) { const d=document.createElement("div"); d.textContent=value; return d.innerHTML; }
async function deleteProduct(id) {
  if (!confirm("Ürün silinsin mi?")) return;
  try { await api(`/api/products/${id}`, {method:"DELETE"}); await loadProducts(); await loadLog(); } catch(e){showMessage(e.message);}
}
async function editProduct(id) {
  try {
    const p = await api(`/api/products/${id}`);
    editingProductId = id;
    buildFields(p);
    document.querySelector('[name="name"]').value=p.name || "";
    document.querySelector('[name="brand"]').value=p.brand || "";
  } catch(e){showMessage(e.message);}
}
async function openCalculator(id, name) {
  currentProductId=id;
  document.getElementById("calculator").hidden=false;
  document.getElementById("calc-name").textContent=name;
  const p=await api(`/api/products/${id}`);
  const btn=document.getElementById("portion-btn");
  if(p.portion_g){btn.hidden=false;btn.textContent=`1 porsiyon (${p.portion_g} g)`;btn.onclick=()=>{document.getElementById("amount-g").value=p.portion_g;calculate();};}
  else btn.hidden=true;
  calculate();
}
async function calculate() {
  if(!currentProductId)return;
  const amount=document.getElementById("amount-g").value;
  try {
    const data=await api(`/api/products/${currentProductId}/calc?amount_g=${encodeURIComponent(amount)}`);
    document.getElementById("calc-results").innerHTML=renderBars(data.values,"values")+renderBars(data.ri,"ri")+Object.entries(data.traffic_light).map(([k,v])=>`<span class="${v}" title="${k}">${k}: ${v}</span> `).join("");
  } catch(e){showMessage(e.message);}
}
document.getElementById("amount-g").addEventListener("change",calculate);
function renderBars(values, type) {
  return Object.entries(values).map(([k,v])=>type==="ri"?`<div title="${k}">%RI ${k}: ${v}%<div class="bar"><div class="bar-fill ${v>100?"over":""}" style="width:${Math.min(v,100)}%"></div></div></div>`:`<div>${k}: ${v}</div>`).join("");
}
document.getElementById("add-log-btn").addEventListener("click",async()=>{
  if(!currentProductId)return;
  const amount=Number(document.getElementById("amount-g").value);
  const date=document.getElementById("log-date").value;
  try {await api("/api/consumption",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({product_id:currentProductId,amount_g:amount,consumed_on:date})});await loadLog();}catch(e){showMessage(e.message);}
});
async function loadLog() {
  const date=document.getElementById("log-date").value;
  try {
    const data=await api(`/api/consumption?date=${encodeURIComponent(date)}`);
    document.getElementById("log-list").innerHTML=data.records.map(r=>`<tr><td>${escapeHtml(r.name)}</td><td>${r.amount_g}</td><td><button onclick="deleteLog(${r.id})">Sil</button></td></tr>`).join("");
    document.getElementById("day-results").innerHTML=renderBars(data.totals,"values")+renderBars(data.ri,"ri");
  } catch(e){showMessage(e.message);}
}
async function deleteLog(id){try{await api(`/api/consumption/${id}`,{method:"DELETE"});await loadLog();}catch(e){showMessage(e.message);}}
document.getElementById("log-date").addEventListener("change",loadLog);
document.getElementById("log-date").value=new Date().toISOString().slice(0,10);
loadProducts(); loadLog();
