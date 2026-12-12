/* Offline smoke test of the shipped dashboard script and data. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const html = fs.readFileSync("index.html", "utf8");
class Element {
  constructor() { this.children=[]; this.style={}; this.handlers={}; this.textContent=""; }
  get value() { return this.chosen ?? (this.children[0]?.tag==="option" ? this.children[0].value : ""); }
  set value(v) { this.chosen=v; }
  append(e) { this.children.push(e); }
  replaceChildren() { this.children=[]; }
  setAttribute(k,v) { this[k]=v; }
  addEventListener(type, fn) { this.handlers[type]=fn; }
  click() { if(this.tag==="a") download=this.download; }
}
const elements = new Map();
let download, exported;
const get = id => { if(!elements.has(id)) elements.set(id,new Element()); return elements.get(id); };
get("dataset").textContent=html.match(/<script id="dataset" type="application\/json">([\s\S]*?)<\/script>/)[1];
const script=html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
const document={getElementById:get,createElement(tag){const e=new Element(); e.tag=tag; return e;}};
vm.runInNewContext(script,{document,Intl,Blob,URL:{createObjectURL(b){exported=b;return "blob:demo"},revokeObjectURL(){}},setTimeout:fn=>fn()});
assert.match(get("range").textContent,/of 217 records/);
assert.equal(get("model-base").textContent,"217");
get("tolerance").value="24.99";get("tolerance").handlers.input();
assert.equal(get("model-released").textContent,"0");
get("tolerance").value="25.00";get("tolerance").handlers.input();
assert.equal(get("model-released").textContent,"41");
assert.equal(get("model-remaining").textContent,"176");
assert.equal(get("model-held").textContent,"41");
get("tolerance").value="-25";get("tolerance").handlers.input();
assert.equal(get("tolerance")["aria-invalid"],"true");
assert.equal(get("model-remaining").textContent,"217");
get("tolerance").value="25";get("tolerance").handlers.input();
assert.equal(get("rows").children.length,15);
get("next").onclick();
assert.match(get("range").textContent,/^16–30/);
get("search").value="PAY-00002";get("search").handlers.input();
assert.equal(get("rows").children.length,1);
assert.equal(get("rows").children[0].children[1].textContent,"Amount mismatch");
get("export").onclick();
assert.equal(download,"reconciliation-filtered.csv");
(async()=>{
  assert.match(await exported.text(),/"PAY-00002"/);
  assert.match(await exported.text(),/"Amount mismatch"/);
  assert.match(await exported.text(),/"Tolerance review \(simulated\)","2500"/);
  get("status").value="remaining";get("status").handlers.change();
  assert.equal(get("range").textContent,"No matching records");
  get("status").value="tolerance";get("status").handlers.change();
  assert.match(get("range").textContent,/of 1 records/);
  get("currency").value="XXX";get("currency").handlers.change();
  assert.equal(get("range").textContent,"No matching records");
  assert.equal(get("export").disabled,true);
  console.log("Dashboard default, pagination, search, filter, tolerance and CSV export passed.");
})().catch(e=>{console.error(e);process.exitCode=1;});
