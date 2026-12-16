import assert from "node:assert/strict";
import plugin, {localProvider} from "../src/index.js";

function load(profile) {
  if (profile) process.env.OMP_MOBILE_PROFILE = profile;
  else delete process.env.OMP_MOBILE_PROFILE;
  const shortcuts = [], events = [], tools = [], providers = [], commands = {};
  plugin({
    registerShortcut: name => shortcuts.push(name),
    registerCommand: (k, v) => commands[k] = v,
    registerTool: t => tools.push(t.name),
    registerProvider: (name, p) => providers.push([name, p]),
    on: event => events.push(event)
  });
  return {shortcuts, events, tools, providers, commands};
}
const stock = load();
assert.deepEqual(stock.tools, []);
assert.deepEqual(stock.shortcuts, []);
assert.deepEqual(stock.events, []);
assert.deepEqual(stock.providers, []);
let message;
const ctx = {ui: {notify: msg => message = msg}};
await stock.commands.phone.handler("photos", ctx);
assert.match(message, /fresh shell/);
const dgx = load("dgx");
assert.deepEqual(dgx.providers, []);
assert.deepEqual(dgx.tools, ["workbench"]);
assert.ok(!dgx.events.includes("session_stop"));
process.env.OMP_MOBILE_MODEL = "fixture";
const local = load("local");
assert.deepEqual(local.tools, ["workbench"]);
assert.deepEqual(local.shortcuts, ["f12"]);
assert.ok(local.commands.hex);
assert.ok(local.events.includes("session_stop"));
assert.equal(local.providers[0][0], "mobile");
assert.equal(local.providers[0][1].baseUrl, "http://127.0.0.1:8080/v1");
assert.equal(local.providers[0][1].models[0].id, "fixture");
for (const port of ["0", "65536", "1.2", "example.org"]) {
  assert.throws(() => localProvider("local", {OMP_MOBILE_MODEL: "a", OMP_MOBILE_PORT: port}));
}
await local.commands.phone.handler("photos 11", ctx);
assert.match(message, /1-10/);
process.env.OMP_MOBILE_USE_EXISTING = "1";
const managed = load("phone");
assert.deepEqual(managed.providers, []);
assert.deepEqual(managed.tools, ["workbench"]);
assert.equal(load("local").providers.length, 1);
