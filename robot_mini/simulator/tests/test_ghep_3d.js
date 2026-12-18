/* Test logic kiểm tra đấu dây bàn ghép 3D — chạy: node tests/test_ghep_3d.js */
const fs = require("fs"), path = require("path");
const html = fs.readFileSync(path.join(__dirname, "..", "mo_phong_robot.html"), "utf8");
const m = html.match(/\/\*LOGIC-START\*\/([\s\S]*?)\/\*LOGIC-END\*\//);
if (!m) { console.log("FAIL khong tim thay khoi logic"); process.exit(1); }
eval(m[1] + ";global.CATALOG=CATALOG;global.REQUIRED=REQUIRED;global.checkWiring=checkWiring;");
let pass = 0, fail = 0;
const t = (name, cond) => { cond ? pass++ : fail++; console.log((cond ? "PASS" : "FAIL"), name); };
const allInst = Object.keys(CATALOG).map((type, i) => ({id: "m" + i, type}));
const byType = t => allInst.find(i => i.type === t);
const fullWires = REQUIRED.map(([ta, pa, tb, pb]) =>
  ({a: {inst: byType(ta).id, pin: pa}, b: {inst: byType(tb).id, pin: pb}}));
let r = checkWiring(allInst, fullWires);
t("lap mau chuan 100%", r.percent === 100 && r.missing.length === 0);
t("voice/led/motor ready", r.voiceReady && r.ledReady && r.motorReady);
t("khong canh bao nguy hiem", r.dangers.length === 0);
r = checkWiring(allInst, fullWires.concat(
  [{a: {inst: byType("mic").id, pin: "VDD"}, b: {inst: byType("esp32").id, pin: "5Vin"}}]));
t("5V vao micro bi canh bao", r.dangers.some(d => d.includes("INMP441")));
r = checkWiring(allInst, [{a: {inst: byType("speaker").id, pin: "+"},
                           b: {inst: byType("esp32").id, pin: "GPIO7"}}]);
t("loa vao GPIO bi canh bao", r.dangers.some(d => d.includes("loa")));
r = checkWiring(allInst, [{a: {inst: byType("battery").id, pin: "+"},
                           b: {inst: byType("esp32").id, pin: "GND"}}]);
t("nguoc nguon pin bi canh bao", r.dangers.some(d => d.includes("ngược nguồn")));
r = checkWiring(allInst, fullWires.slice(0, 10));
t("thieu day bao thieu + % thap", r.missing.length > 0 && r.percent < 50);
r = checkWiring([], []);
t("ban trong 0%", r.percent === 0 && !r.voiceReady);
console.log(`Tong: ${pass} PASS, ${fail} FAIL`);
process.exit(fail ? 1 : 0);
