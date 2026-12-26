/* Client interaction tests with a DOM/canvas double, not a visual browser test. */
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const html = fs.readFileSync(path.join(__dirname, "../docs/sniper-demo.html"), "utf8");
const payload = html.match(/<script type="application\/json" id="sniper-data">([\s\S]*?)<\/script>/)[1];
const source = html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];

class Element {
  constructor() {
    this.children = []; this.style = {}; this.handlers = {}; this.value = "";
    this.textContent = ""; this.disabled = false; this.checked = false;
    this.clientWidth = 720; this.clientHeight = 460;
  }
  append(...items) {this.children.push(...items);}
  replaceChildren(...items) {this.children = items;}
  addEventListener(event, callback) {this.handlers[event] = callback;}
  setAttribute() {}
  getBoundingClientRect() {return {left:0,top:0};}
  getContext() {
    const methods = Object.fromEntries(["scale","clearRect","beginPath","setLineDash","moveTo",
      "lineTo","stroke","arc","fill","fillText","fillRect","roundRect","rect"].map(k=>[k,()=>{}]));
    return {...methods,measureText:s=>({width:s.length*6})};
  }
}
function start(embed=false) {
  const elements = new Map();
  const el = key => {if(!elements.has(key))elements.set(key,new Element());return elements.get(key);};
  el("sniper-data").textContent=payload;el("neighbors").checked=true;
  const classes=new Set();
  const document={getElementById:el,createElement:()=>new Element(),body:{classList:{add:name=>classes.add(name)}}};
  const window={devicePixelRatio:1,addEventListener:()=>{}};
  vm.runInNewContext(source,{document,window,location:{search:embed?"?embed=1":""},URLSearchParams});
  return {el,classes,clickLink:(id)=>{
    const row=el("link-table").children.find(r=>r.children[0]?.children[0]?.textContent===id);
    assert.ok(row,"link exists in table");
    row.children[0].children[0].handlers.click();
  }};
}
test("initial counts and filters",()=>{
  const {el}=start();
  assert.equal(el("router-count").textContent,12);
  assert.equal(el("link-count").textContent,21);
  assert.equal(el("high-count").textContent,4);
  assert.equal(el("elevated-count").textContent,5);
  assert.equal(el("components").textContent,1);
  assert.equal(el("bridges").textContent,1);
  assert.equal(el("link-table").children.length,21);
  el("status").value="high";el("status").handlers.change();
  assert.equal(el("link-table").children.length,4);
  el("status").value="";el("region").value="Region A";el("neighbors").checked=false;
  el("region").handlers.change();
  assert.match(el("visible-count").textContent,/5 of 12 routers/);
  assert.equal(el("link-table").children.length,7);
});
test("bridge failure simulation disconnects a router and resets",()=>{
  const {el,clickLink}=start();
  clickLink("link-14");
  el("simulate").handlers.click();
  assert.equal(el("components").textContent,2);
  assert.equal(el("down-count").textContent,2);
  assert.match(el("simulation-note").textContent,/1 simulated failure/);
  el("reset").handlers.click();
  assert.equal(el("components").textContent,1);
  assert.equal(el("down-count").textContent,1);
});
test("router selection and no matches",()=>{
  const {el}=start();
  el("router-select").value="agg-a1";el("router-select").handlers.change();
  assert.equal(el("detail").children[0].textContent,"agg-a1");
  assert.equal(el("simulate").disabled,true);
  el("search").value="never a match";el("search").handlers.input();
  assert.match(el("visible-count").textContent,/0 of 12 routers/);
  assert.equal(el("link-table").children[0].children[0].textContent,"No links match these filters.");
});

test("embedded topology preview uses the compact layout",()=>{
  const {el,classes}=start(true);
  assert.ok(classes.has("embed"));
  assert.match(el("topology-summary").textContent,/12 routers/);
});
