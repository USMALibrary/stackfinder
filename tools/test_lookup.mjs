/* Regression tests for call-number routing.
   Pulls the logic straight out of index.html so the tests cannot drift
   from the shipped code.   Run:  node tools/test_lookup.mjs            */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const html = readFileSync(join(root, "index.html"), "utf8");

const script = html.match(/<script type="module">([\s\S]*?)<\/script>/)?.[1];
if (!script) throw new Error("no module script found in index.html");

const START = "const PLAN_ASPECT";
const END = "   Scene";
const a = script.indexOf(START);
const b = script.indexOf(END);
if (a < 0 || b < 0) throw new Error("logic markers moved; update tools/test_lookup.mjs");

// the data + lookup half, with browser storage stubbed out
const core = script
  .slice(a, script.lastIndexOf("/*", b))
  .replace("localStorage.getItem(SKEY)", "null")
  .replace("localStorage.setItem(SKEY,JSON.stringify(survey))", "0");

const mod = await import(
  "data:text/javascript," +
    encodeURIComponent(
      core +
        "\nexport {findByCall, findByName, collFromLoc, lcKey, lcCmp, FLOORS, COLLECTIONS};"
    )
);

let fails = 0;
const ok = (label, got, want) => {
  const pass = got === want;
  if (!pass) fails++;
  console.log(`${pass ? "pass" : "FAIL"}  ${label.padEnd(34)} ${got}${pass ? "" : `   want ${want}`}`);
};

// floor routing, from the lift-lobby directory
const floorOf = (cn) => {
  const h = mod.findByCall(cn);
  return h.floor ? `${h.floor.n}/${h.zone ? h.zone.id : "-"}` : `miss:${h.miss}`;
};
console.log("-- floor and wing routing --");
[["A1", "3/NE"], ["CT275", "3/NE"], ["D743 .K43", "3/SE"], ["DZ1", "3/SE"],
 ["E181 .W47", "3/SW"], ["G70", "3/SW"],
 // floor 4: one shelving wing, east, rooms 427-430
 ["H1.A472", "4/E"], ["HD30.28", "4/E"], ["JA42.M313", "4/E"], ["JZ6010.S43 2002", "4/E"],
 // floor 5 wings come from the wall signs photographed 2026-12-07
 ["JZ6045.64 2003", "5/NE"], ["K5256.O58", "5/NE"], ["KF3941.46", "5/NE"],
 ["PR63 .C66", "5/NE"], ["PZ7", "5/NE"], ["Q175", "5/SE"], ["QA76.73 .P98", "5/SE"],
 ["S494", "5/SE"], ["T1.F825 S56", "5/SW"], ["U21", "5/SW"], ["Z678", "5/SW"]
].forEach(([cn, want]) => ok(cn, floorOf(cn), want));

console.log("-- out of range --");
ok("1234 (not a call number)", String(mod.findByCall("1234")), "null");

console.log("-- gap between floors 4 and 5 --");
ok("JZ6020 flags the gap", String(mod.findByCall("JZ6020").gap), "true");
ok("JZ6010.S43 does not", String(!!mod.findByCall("JZ6010.S43 2002").gap), "false");

console.log("-- short queries must not match mid-word --");
// "PR" used to return Howitzers, matching "pr" inside "present"
ok("'pr' is not an exact name match", String(mod.findByName("pr", true)), "null");
ok("'PR' routes as a class letter", floorOf("PR"), "5/NE");
ok("'D' routes as a class letter", floorOf("D"), "3/SE");
const named = (q) => { const r = mod.findByName(q);
  if (!r) return "none";
  if (r.offsite) return "offsite";
  if (!r.floor) return "none";
  return `${r.floor.n}/${r.zone ? r.zone.id : "place"}`; };
ok("'DVD' still finds DVDs", named("DVD"), "2/SE");

console.log("-- rooms --");
const place = (q) => { const r = mod.findByName(q); return r && r.place ? `${r.floor.n}:${r.place.where}` : "none"; };
ok("JH414 is floor 4 west wing", place("414"), "4:west wing, rooms 407-426");
ok("JH423 is floor 4 west wing", place("423"), "4:west wing, rooms 407-426");
ok("CTE finds 423",              place("CTE"), "4:west wing, rooms 407-426");
ok("JH514 is floor 5 west wing", place("514"), "5:west wing, northwest corner");

console.log("-- Alma location strings --");
[["Dept History - Jefferson 2nd Floor", "dept"], ["Main Collection", "main"],
 ["Course Reserves", "reserves"], ["Government Documents", "gov"],
 ["Oversize Folio", "over"]].forEach(([loc, want]) => ok(loc, mod.collFromLoc(loc), want));

console.log("-- named collections --");
[["Atlases", "2/NE"], ["Newspapers", "2/NE"], ["Microfilm", "2/SE"],
 ["Howitzers", "2/C"], ["Dissertations", "4/C"],
 ["Oversized", "5/SE"], ["paperback", "5/C"]].forEach(([q, want]) => ok(q, named(q), want));
console.log("-- kiosk shortcuts --");
[["Howitzers","2/C"],["Course Reserves","2/"],["Poe Memorial","4/"],
 ["Mathematical String Models","6/"],["West Point Press","4/"],["Haig Room","6/"],["Class of 1975 Terrace","6/"],
 ["Mounger Writing Center","2/NE"],["Ring Case","2/"]].forEach(([q,want])=>{
   const got=named(q);
   ok("shortcut: "+q, got && String(got).startsWith(want) ? want : got, want);
 });
[["yearbooks","2/C"],["math models","6/"],["poe","4/"],
 ["string models","6/"],["geometric sculptures","6/"],["the press","4/"]].forEach(([q,want])=>{
   const got=named(q);
   ok("typed: "+q, got && String(got).startsWith(want) ? want : got, want);
 });
ok("Special Collections is off-site", String(!!mod.findByName("special collections").offsite), "true");

console.log(fails ? `\n${fails} FAILURE(S)` : "\nall tests pass");
process.exit(fails ? 1 : 0);
