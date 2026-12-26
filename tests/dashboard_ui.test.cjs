/*
 * Lightweight client-side interaction tests. A small DOM double is used
 * because the dashboard has no JavaScript dependencies or browser requirement.
 * These are not visual browser tests.
 */
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const html = fs.readFileSync(path.join(__dirname, "../docs/dashboard-demo.html"), "utf8");
const payload = html.match(/<script type="application\/json" id="snapshot-data">([\s\S]*?)<\/script>/)[1];
const source = html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];

class Element {
  constructor() {
    this.children = [];
    this.style = {};
    this.handlers = {};
    this.textContent = "";
    this.value = "";
    this.disabled = false;
    this.clientWidth = 500;
    this.clientHeight = 258;
  }
  append(...items) {this.children.push(...items);}
  replaceChildren(...items) {this.children = items;}
  addEventListener(event, callback) {this.handlers[event] = callback;}
  setAttribute() {}
  getContext() {
    return Object.fromEntries(["scale", "clearRect", "beginPath", "setLineDash", "moveTo", "lineTo",
                               "stroke", "arc", "fill", "fillText"].map(k => [k, () => {}]));
  }
}

function start() {
  const elements = new Map();
  const el = key => {
    if (!elements.has(key)) elements.set(key, new Element());
    return elements.get(key);
  };
  el("snapshot-data").textContent = payload;
  const document = {getElementById: el, createElement: () => new Element()};
  const window = {devicePixelRatio: 1, addEventListener: () => {}};
  vm.runInNewContext(source, {document, window});
  const visible = () => el("findings").children;
  return {el, visible};
}

test("dashboard loads and supports pagination", () => {
  const {el, visible} = start();
  assert.equal(visible().length, 12);
  assert.match(el("result-count").textContent, /of 16 findings/);
  el("next").handlers.click();
  assert.equal(visible().length, 4);
  assert.equal(el("next").disabled, true);
});

test("filtering by severity and search updates the table", () => {
  const {el, visible} = start();
  el("severity").value = "high";
  el("severity").handlers.change();
  assert.equal(visible().length, 6);
  el("search").value = "BGP";
  el("search").handlers.input();
  assert.equal(visible().length, 1);
  assert.match(visible()[0].children[3].textContent, /BGP/);
  el("search").value = "not in report";
  el("search").handlers.input();
  assert.equal(visible()[0].children[0].textContent, "No matching findings");
});
